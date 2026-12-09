#include "si1133_host.h"

#include "config.h"
#include "hardware/i2c.h"
#include "pico/stdlib.h"

#define TIMEOUT_US 5000

#define REG_PART_ID 0x00
#define REG_INPUT0 0x0A
#define REG_COMMAND 0x0B
#define REG_IRQ_ENABLE 0x0F
#define REG_RESPONSE1 0x10
#define REG_RESPONSE0 0x11
#define REG_IRQ_STATUS 0x12

#define RSP0_ERR 0x10
#define RSP0_CTR 0x0F

static const char *last_error = "not started";

const char *si1133_host_error(void) { return last_error; }

static bool fail(const char *why) {
    last_error = why;
    return false;
}

static bool write_bytes(const uint8_t *buf, size_t n) {
    return i2c_write_timeout_us(SENSOR_I2C, SI1133_I2C_ADDR, buf, n, false, TIMEOUT_US) == (int)n;
}

static bool read_reg(uint8_t reg, uint8_t *buf, size_t n) {
    if (i2c_write_timeout_us(SENSOR_I2C, SI1133_I2C_ADDR, &reg, 1, true, TIMEOUT_US) != 1) return false;
    return i2c_read_timeout_us(SENSOR_I2C, SI1133_I2C_ADDR, buf, n, false, TIMEOUT_US) == (int)n;
}

// Send a command and wait up to 25 ms for the RESPONSE0 counter to move
// (same handshake and timeout as the Linux si1133 driver).
static bool command(uint8_t cmd, bool has_input, uint8_t input) {
    uint8_t r0;
    if (!read_reg(REG_RESPONSE0, &r0, 1)) return fail("no reply reading RESPONSE0");
    bool ok = has_input ? write_bytes((uint8_t[]){REG_INPUT0, input, cmd}, 3)
                        : write_bytes((uint8_t[]){REG_COMMAND, cmd}, 2);
    if (!ok) return fail("command write not acknowledged");
    absolute_time_t until = make_timeout_time_ms(25);
    while (!time_reached(until)) {
        uint8_t now;
        if (read_reg(REG_RESPONSE0, &now, 1)) {
            if (now & RSP0_ERR) {
                write_bytes((uint8_t[]){REG_COMMAND, 0x00}, 2);  // RESET_CMD_CTR clears the error
                return fail("sensor reported a command error");
            }
            if ((now & RSP0_CTR) != (r0 & RSP0_CTR)) return true;
        }
        sleep_ms(1);
    }
    return fail("command timed out");
}

static bool param_set(uint8_t addr, uint8_t value) { return command(0x80 | addr, true, value); }

static bool reset(void) {
    if (!write_bytes((uint8_t[]){REG_COMMAND, 0x01}, 2)) return fail("reset not acknowledged");
    // The chip restarts and ignores I2C for up to 25 ms. When it is back, the
    // counter reads 0b1111.
    sleep_ms(30);
    absolute_time_t until = make_timeout_time_ms(100);
    while (!time_reached(until)) {
        uint8_t r0;
        if (read_reg(REG_RESPONSE0, &r0, 1) && (r0 & RSP0_CTR) == RSP0_CTR) return true;
        sleep_ms(5);
    }
    return fail("did not come back after reset");
}

bool si1133_host_init(void) {
    uint8_t id;
    if (!read_reg(REG_PART_ID, &id, 1)) return fail("no reply at 0x55");
    if (id != 0x33) return fail("PART_ID is not 0x33");
    if (!reset()) return false;
    // Same parameters the station writes (see tools/si1133_decode.py).
    static const uint8_t setup[][2] = {
        {0x01, 0x0F},                              // CHAN_LIST: channels 0-3
        {0x02, 0x78}, {0x03, 0x71}, {0x04, 0x40},  // ch0 UV
        {0x06, 0x4D}, {0x07, 0xE1}, {0x08, 0x40},  // ch1 large white, bright
        {0x0A, 0x41}, {0x0B, 0xE1}, {0x0C, 0x50},  // ch2 medium IR
        {0x0E, 0x4D}, {0x0F, 0x87}, {0x10, 0x40},  // ch3 large white, dim
    };
    for (size_t i = 0; i < sizeof setup / sizeof setup[0]; i++) {
        if (!param_set(setup[i][0], setup[i][1])) return false;
        uint8_t echo;
        if (!read_reg(REG_RESPONSE1, &echo, 1) || echo != setup[i][1])
            return fail("parameter did not read back");
    }
    if (!write_bytes((uint8_t[]){REG_IRQ_ENABLE, 0x0F}, 2)) return fail("IRQ_ENABLE write failed");
    last_error = "ok";
    return true;
}

bool si1133_host_force(void) {
    uint8_t irq;
    read_reg(REG_IRQ_STATUS, &irq, 1);  // clear anything left from a missed reading
    // The counter only moves once the measurement is done (about 150 ms with
    // this setup), so don't wait for it here. si1133_host_read() waits instead.
    if (!write_bytes((uint8_t[]){REG_COMMAND, 0x11}, 2)) return fail("FORCE not acknowledged");
    return true;
}

bool si1133_host_read(si1133_channels_t *out) {
    // Wait up to 500 ms for all four channels to finish.
    absolute_time_t until = make_timeout_time_ms(500);
    uint8_t buf[13], done = 0;
    while (true) {
        // Reading IRQ_STATUS clears it, so collect the bits across reads.
        if (!read_reg(REG_IRQ_STATUS, buf, sizeof buf)) return fail("no reply reading results");
        done |= buf[0];
        if ((done & 0x0F) == 0x0F) break;
        if (time_reached(until)) return fail("measurement did not finish");
        sleep_ms(10);
    }
    si1133_unpack_hostout(buf + 1, out);
    last_error = "ok";
    return true;
}
