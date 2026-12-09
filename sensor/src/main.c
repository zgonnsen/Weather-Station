// Pico water sensor injector for the Rainman FT020T.
//
// Core 0: answers the station as its Si1133 (I2C0 slave, interrupt driven).
// Core 1: reads the real Si1133, the DS18B20 and the VL53L1CX, and turns each
//         reading into a frame for the emulator to hand out.
// Status prints on USB serial every 5 seconds.
#include <stdio.h>
#include <stdlib.h>

#include "config.h"
#include "ds18b20.h"
#include "frames.h"
#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "pico/multicore.h"
#include "pico/stdlib.h"
#include "si1133_emulator.h"
#include "si1133_host.h"
#include "vl53l1x.h"

enum { FRAME_LUX, FRAME_UV, FRAME_WATER_TEMP, FRAME_WATER_DIST };
static const uint8_t TAGS[FRAME_COUNT] = {FRAME_TAG_LUX, FRAME_TAG_UV, FRAME_TAG_WATER_TEMP,
                                          FRAME_TAG_WATER_DIST};

// Latest values, written by core 1, printed by core 0 (a torn read only affects the printout).
static volatile uint32_t values[FRAME_COUNT] = {FRAME_NO_DATA, FRAME_NO_DATA, FRAME_NO_DATA,
                                                FRAME_NO_DATA};

// Sensor health, for the status line.
static volatile bool si1133_found, tof_found, temp_found;

// Print every address that answers on the sensor bus (I2C1).
static void scan_sensor_bus(void) {
    printf("I2C1 scan (GP%d SDA, GP%d SCL):", SENSOR_SDA_PIN, SENSOR_SCL_PIN);
    int found = 0;
    for (uint8_t addr = 0x08; addr < 0x78; addr++) {
        uint8_t b;
        if (i2c_read_timeout_us(SENSOR_I2C, addr, &b, 1, false, 2000) >= 0) {
            printf(" 0x%02X", addr);
            found++;
        }
    }
    printf(found ? "  (want 0x55 Si1133, 0x29 VL53L1CX)\n" : " nothing answered: check wiring, power and pull-ups\n");
}

static void publish(int frame, uint32_t value) {
    uint8_t hostout[12];
    frame_build(TAGS[frame], value, hostout);
    si1133_emulator_set_frame(frame, hostout);
    values[frame] = value;
}

static int cmp_u16(const void *a, const void *b) {
    return (int)*(const uint16_t *)a - (int)*(const uint16_t *)b;
}

static void core1_main(void) {
    i2c_init(SENSOR_I2C, SENSOR_I2C_HZ);
    gpio_set_function(SENSOR_SDA_PIN, GPIO_FUNC_I2C);
    gpio_set_function(SENSOR_SCL_PIN, GPIO_FUNC_I2C);
    gpio_pull_up(SENSOR_SDA_PIN);
    gpio_pull_up(SENSOR_SCL_PIN);
    ds18b20_init();

    bool light_ok = false, tof_ok = false;
    uint16_t dist[DISTANCE_MEDIAN_N];
    int dist_count = 0, dist_next = 0;
    absolute_time_t last_dist = get_absolute_time();
    absolute_time_t retry_at = get_absolute_time();

    while (true) {
        absolute_time_t cycle_start = get_absolute_time();

        // Sensors that failed to start are retried every 10 s, so a loose
        // connector recovers without a reboot.
        if (time_reached(retry_at)) {
            if (!light_ok || !tof_ok) scan_sensor_bus();
            if (!light_ok) light_ok = si1133_host_init();
            if (!tof_ok) tof_ok = vl53l1x_init();
            si1133_found = light_ok;
            tof_found = tof_ok;
            retry_at = make_timeout_time_ms(10000);
        }

        bool temp_started = ds18b20_start_conversion();
        bool light_started = light_ok && si1133_host_force();
        sleep_ms(250);  // Si1133 needs about 200 ms with this setup

        si1133_channels_t ch;
        if (light_started && si1133_host_read(&ch)) {
            publish(FRAME_LUX, frame_lux_to_value(si1133_true_lux(&ch)));
            publish(FRAME_UV, frame_uvi_to_value(si1133_true_uvi(&ch)));
        } else {
            light_ok = false;
            si1133_found = false;
            publish(FRAME_LUX, FRAME_NO_DATA);
            publish(FRAME_UV, FRAME_NO_DATA);
        }

        // Collect distance readings until the DS18B20 has had 800 ms.
        while (absolute_time_diff_us(cycle_start, get_absolute_time()) < 800000) {
            uint16_t mm;
            bool valid;
            if (tof_ok && vl53l1x_poll(&mm, &valid) && valid) {
                dist[dist_next] = mm;
                dist_next = (dist_next + 1) % DISTANCE_MEDIAN_N;
                if (dist_count < DISTANCE_MEDIAN_N) dist_count++;
                last_dist = get_absolute_time();
            }
            sleep_ms(20);
        }
        if (dist_count > 0 && absolute_time_diff_us(last_dist, get_absolute_time()) < 10000000) {
            uint16_t sorted[DISTANCE_MEDIAN_N];
            for (int i = 0; i < dist_count; i++) sorted[i] = dist[i];
            qsort(sorted, dist_count, sizeof sorted[0], cmp_u16);
            publish(FRAME_WATER_DIST, frame_distance_to_value(sorted[dist_count / 2]));
        } else {
            dist_count = 0;
            publish(FRAME_WATER_DIST, FRAME_NO_DATA);
        }

        double celsius;
        temp_found = temp_started;
        if (temp_started && ds18b20_read_celsius(&celsius)) {
            publish(FRAME_WATER_TEMP, frame_water_temp_to_value(celsius));
        } else {
            publish(FRAME_WATER_TEMP, FRAME_NO_DATA);
        }

        sleep_until(delayed_by_ms(cycle_start, SENSOR_PERIOD_MS));
    }
}

int main(void) {
    // Start answering the station first: it configures the Si1133 right after power-up.
    si1133_emulator_init();
    stdio_init_all();
    multicore_launch_core1(core1_main);

    while (true) {
        sleep_ms(5000);
        si1133_emulator_stats_t s = si1133_emulator_stats();
        printf("station: %lu writes, %lu reads, %lu FORCE, %lu PARAM_SET, %lu reset, last frame %u\n",
               (unsigned long)s.writes, (unsigned long)s.reads, (unsigned long)s.forces,
               (unsigned long)s.param_sets, (unsigned long)s.resets, s.last_frame);
        printf("sensors: Si1133 %s (%s), VL53L1CX %s, DS18B20 %s\n",
               si1133_found ? "ok" : "NOT FOUND", si1133_host_error(),
               tof_found ? "ok" : "NOT FOUND", temp_found ? "ok" : "NOT FOUND");
        printf("values: lux %lu, uv %lu, water temp %lu, distance %lu (70000 = no data)\n", (unsigned long)values[FRAME_LUX], (unsigned long)values[FRAME_UV],
               (unsigned long)values[FRAME_WATER_TEMP], (unsigned long)values[FRAME_WATER_DIST]);
    }
}
