#include "si1133_host.h"

#include "config.h"
#include "hardware/i2c.h"
#include "pico/stdlib.h"

#define TIMEOUT_US 5000

static bool write_bytes(const uint8_t *buf, size_t n) {
    return i2c_write_timeout_us(SENSOR_I2C, SI1133_I2C_ADDR, buf, n, false, TIMEOUT_US) == (int)n;
}

static bool read_reg(uint8_t reg, uint8_t *buf, size_t n) {
    if (i2c_write_timeout_us(SENSOR_I2C, SI1133_I2C_ADDR, &reg, 1, true, TIMEOUT_US) != 1) return false;
    return i2c_read_timeout_us(SENSOR_I2C, SI1133_I2C_ADDR, buf, n, false, TIMEOUT_US) == (int)n;
}

// Send a command and wait for the RESPONSE0 counter to move.
static bool command(uint8_t cmd, int has_input, uint8_t input) {
    uint8_t r0;
    if (!read_reg(0x11, &r0, 1)) return false;
    bool ok = has_input ? write_bytes((uint8_t[]){0x0A, input, cmd}, 3)
                        : write_bytes((uint8_t[]){0x0B, cmd}, 2);
    if (!ok) return false;
    for (int i = 0; i < 50; i++) {
        uint8_t now;
        if (!read_reg(0x11, &now, 1)) return false;
        if (now & 0x10) return false;  // error bit
        if ((now & 0x0F) != (r0 & 0x0F)) return true;
        sleep_ms(1);
    }
    return false;
}

static bool param_set(uint8_t addr, uint8_t value) { return command(0x80 | addr, 1, value); }

bool si1133_host_init(void) {
    uint8_t id;
    if (!read_reg(0x00, &id, 1) || id != 0x33) return false;
    write_bytes((uint8_t[]){0x0B, 0x01}, 2);  // RESET_SW
    sleep_ms(10);
    // Same parameters the station writes (see thread decode / tools/si1133_decode.py).
    static const uint8_t setup[][2] = {
        {0x01, 0x0F},                              // CHAN_LIST: channels 0-3
        {0x02, 0x78}, {0x03, 0x71}, {0x04, 0x40},  // ch0 UV
        {0x06, 0x4D}, {0x07, 0xE1}, {0x08, 0x40},  // ch1 large white, bright
        {0x0A, 0x41}, {0x0B, 0xE1}, {0x0C, 0x50},  // ch2 medium IR
        {0x0E, 0x4D}, {0x0F, 0x87}, {0x10, 0x40},  // ch3 large white, dim
    };
    for (size_t i = 0; i < sizeof setup / sizeof setup[0]; i++)
        if (!param_set(setup[i][0], setup[i][1])) return false;
    return write_bytes((uint8_t[]){0x0F, 0x0F}, 2);  // IRQ_ENABLE
}

bool si1133_host_force(void) { return command(0x11, 0, 0); }

bool si1133_host_read(si1133_channels_t *out) {
    uint8_t buf[13];
    if (!read_reg(0x12, buf, sizeof buf)) return false;
    if ((buf[0] & 0x0F) != 0x0F) return false;  // not all four channels finished
    si1133_unpack_hostout(buf + 1, out);
    return true;
}
