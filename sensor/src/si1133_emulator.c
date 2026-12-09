// The Pico answers on the station's I2C bus as an Si1133.
//
// Register map (Si1133 datasheet table 5.2):
//   0x00 PART_ID (0x33)   0x01 HW_ID   0x02 REV_ID
//   0x0A INPUT0           0x0B COMMAND 0x0F IRQ_ENABLE
//   0x10 RESPONSE1        0x11 RESPONSE0 (command counter in bits 3:0)
//   0x12 IRQ_STATUS (cleared when read)   0x13..0x2C HOSTOUT0..25
//
// The station writes "0A <value> <command>" for each PARAM_SET, sends FORCE once
// per LoRa packet, and reads 13 bytes from IRQ_STATUS. On each FORCE the
// emulator loads the next frame into HOSTOUT.
#include "si1133_emulator.h"

#include <string.h>

#include "config.h"
#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "pico/critical_section.h"
#include "pico/i2c_slave.h"

#define REG_PART_ID 0x00
#define REG_HW_ID 0x01
#define REG_REV_ID 0x02
#define REG_INPUT0 0x0A
#define REG_COMMAND 0x0B
#define REG_IRQ_ENABLE 0x0F
#define REG_RESPONSE1 0x10
#define REG_RESPONSE0 0x11
#define REG_IRQ_STATUS 0x12
#define REG_HOSTOUT0 0x13
#define NUM_REGS 0x2D

#define RSP0_SLEEP 0x20

#define CMD_RESET_CMD_CTR 0x00
#define CMD_RESET_SW 0x01
#define CMD_FORCE 0x11
#define CMD_PAUSE 0x12
#define CMD_START 0x13

static uint8_t regs[NUM_REGS];
static uint8_t params[64];
static uint8_t frames[FRAME_COUNT][12];
static int next_frame;
static uint8_t reg_ptr;
static bool got_reg_ptr;
static critical_section_t lock;
static si1133_emulator_stats_t stats;

static void set_int(bool asserted) {
#if STATION_INT_PIN >= 0
    gpio_set_dir(STATION_INT_PIN, asserted ? GPIO_OUT : GPIO_IN);  // open drain, low = asserted
#else
    (void)asserted;
#endif
}

static void power_on_state(void) {
    memset(regs, 0, sizeof regs);
    memset(params, 0, sizeof params);
    regs[REG_PART_ID] = 0x33;
    regs[REG_HW_ID] = 0x00;
    regs[REG_REV_ID] = 0x11;
    // Bits 7:5 are the chip state (RUNNING / SUSPEND / SLEEP). The Silicon Labs
    // driver in the station waits for SLEEP (bit 5) before every command, so
    // it must stay set. Counter reads 0b1111 after reset.
    regs[REG_RESPONSE0] = RSP0_SLEEP | 0x0F;
    set_int(false);
}

static void bump_counter(void) {
    uint8_t r0 = regs[REG_RESPONSE0];
    regs[REG_RESPONSE0] = (r0 & 0xE0) | ((r0 + 1) & 0x0F);
}

static void run_command(uint8_t cmd) {
    if (cmd == CMD_RESET_CMD_CTR) {
        regs[REG_RESPONSE0] &= 0xE0;
    } else if (cmd == CMD_RESET_SW) {
        stats.resets++;
        power_on_state();
    } else if (cmd == CMD_FORCE) {
        critical_section_enter_blocking(&lock);
        memcpy(&regs[REG_HOSTOUT0], frames[next_frame], 12);
        stats.last_frame = (uint8_t)next_frame;
        next_frame = (next_frame + 1) % FRAME_COUNT;
        critical_section_exit(&lock);
        stats.forces++;
        regs[REG_IRQ_STATUS] = params[0x01] & 0x3F;  // one bit per channel in CHAN_LIST
        if (regs[REG_IRQ_STATUS] & regs[REG_IRQ_ENABLE]) set_int(true);
        bump_counter();
    } else if (cmd == CMD_PAUSE || cmd == CMD_START) {
        bump_counter();
    } else if ((cmd & 0xC0) == 0x80) {  // PARAM_SET
        params[cmd & 0x3F] = regs[REG_INPUT0];
        regs[REG_RESPONSE1] = regs[REG_INPUT0];
        stats.param_sets++;
        bump_counter();
    } else if ((cmd & 0xC0) == 0x40) {  // PARAM_QUERY
        regs[REG_RESPONSE1] = params[cmd & 0x3F];
        bump_counter();
    } else {
        regs[REG_RESPONSE0] |= 0x10;  // error: unknown command
    }
}

static void write_reg(uint8_t reg, uint8_t value) {
    stats.writes++;
    if (reg >= NUM_REGS) return;
    regs[reg] = value;
    if (reg == REG_COMMAND) run_command(value);
}

static uint8_t read_reg(uint8_t reg) {
    stats.reads++;
    if (reg >= NUM_REGS) return 0;
    uint8_t v = regs[reg];
    if (reg == REG_IRQ_STATUS) {
        regs[REG_IRQ_STATUS] = 0;
        set_int(false);
    }
    return v;
}

// Runs in the I2C0 interrupt on core 0. Keep it short.
static void i2c_handler(i2c_inst_t *i2c, i2c_slave_event_t event) {
    switch (event) {
        case I2C_SLAVE_RECEIVE: {
            uint8_t b = i2c_read_byte_raw(i2c);
            if (!got_reg_ptr) {
                reg_ptr = b;
                got_reg_ptr = true;
            } else {
                write_reg(reg_ptr++, b);
            }
            break;
        }
        case I2C_SLAVE_REQUEST:
            i2c_write_byte_raw(i2c, read_reg(reg_ptr++));
            break;
        case I2C_SLAVE_FINISH:
            got_reg_ptr = false;
            break;
        default:
            break;
    }
}

void si1133_emulator_init(void) {
    critical_section_init(&lock);
    power_on_state();
    // Until core 1 has real readings, every frame says "no data".
    static const uint8_t tags[FRAME_COUNT] = {FRAME_TAG_LUX, FRAME_TAG_UV, FRAME_TAG_WATER_TEMP,
                                              FRAME_TAG_WATER_DIST};
    for (int i = 0; i < FRAME_COUNT; i++) frame_build(tags[i], FRAME_NO_DATA, frames[i]);

#if STATION_INT_PIN >= 0
    gpio_init(STATION_INT_PIN);
    gpio_put(STATION_INT_PIN, 0);
    gpio_set_dir(STATION_INT_PIN, GPIO_IN);
#endif
    gpio_init(STATION_SDA_PIN);
    gpio_set_function(STATION_SDA_PIN, GPIO_FUNC_I2C);
    gpio_pull_up(STATION_SDA_PIN);
    gpio_init(STATION_SCL_PIN);
    gpio_set_function(STATION_SCL_PIN, GPIO_FUNC_I2C);
    gpio_pull_up(STATION_SCL_PIN);
    i2c_init(STATION_I2C, 400000);
    i2c_slave_init(STATION_I2C, SI1133_I2C_ADDR, &i2c_handler);
}

void si1133_emulator_set_frame(int index, const uint8_t hostout[12]) {
    critical_section_enter_blocking(&lock);
    memcpy(frames[index], hostout, 12);
    critical_section_exit(&lock);
}

si1133_emulator_stats_t si1133_emulator_stats(void) { return stats; }
