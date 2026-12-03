// Bit-banged 1-Wire. Runs on core 1, so turning interrupts off for each
// time slot does not delay the Si1133 emulation on core 0.
#include "ds18b20.h"

#include "config.h"
#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "pico/stdlib.h"

static inline void bus_low(void) { gpio_set_dir(DS18B20_PIN, GPIO_OUT); }
static inline void bus_release(void) { gpio_set_dir(DS18B20_PIN, GPIO_IN); }

static bool reset_pulse(void) {
    bus_low();
    busy_wait_us(480);
    uint32_t irq = save_and_disable_interrupts();
    bus_release();
    busy_wait_us(70);
    bool present = !gpio_get(DS18B20_PIN);
    restore_interrupts(irq);
    busy_wait_us(410);
    return present;
}

static void write_bit(int bit) {
    uint32_t irq = save_and_disable_interrupts();
    bus_low();
    busy_wait_us(bit ? 6 : 60);
    bus_release();
    restore_interrupts(irq);
    busy_wait_us(bit ? 64 : 10);
}

static int read_bit(void) {
    uint32_t irq = save_and_disable_interrupts();
    bus_low();
    busy_wait_us(6);
    bus_release();
    busy_wait_us(9);
    int bit = gpio_get(DS18B20_PIN);
    restore_interrupts(irq);
    busy_wait_us(55);
    return bit;
}

static void write_byte(uint8_t b) {
    for (int i = 0; i < 8; i++) write_bit((b >> i) & 1);
}

static uint8_t read_byte(void) {
    uint8_t b = 0;
    for (int i = 0; i < 8; i++) b |= (uint8_t)(read_bit() << i);
    return b;
}

static uint8_t crc8(const uint8_t *data, int len) {
    uint8_t crc = 0;
    for (int i = 0; i < len; i++) {
        uint8_t b = data[i];
        for (int j = 0; j < 8; j++) {
            uint8_t mix = (crc ^ b) & 1;
            crc >>= 1;
            if (mix) crc ^= 0x8C;
            b >>= 1;
        }
    }
    return crc;
}

void ds18b20_init(void) {
    gpio_init(DS18B20_PIN);
    gpio_put(DS18B20_PIN, 0);  // when set to output the pin drives low
    bus_release();
}

bool ds18b20_start_conversion(void) {
    if (!reset_pulse()) return false;
    write_byte(0xCC);  // SKIP ROM
    write_byte(0x44);  // CONVERT T
    return true;
}

bool ds18b20_read_celsius(double *celsius) {
    if (!reset_pulse()) return false;
    write_byte(0xCC);  // SKIP ROM
    write_byte(0xBE);  // READ SCRATCHPAD
    uint8_t s[9];
    for (int i = 0; i < 9; i++) s[i] = read_byte();
    if (crc8(s, 8) != s[8]) return false;
    int16_t raw = (int16_t)(s[1] << 8 | s[0]);
    if (raw == 0x0550) return false;  // 85.0 C power-on value: no conversion happened
    *celsius = raw / 16.0;
    return true;
}
