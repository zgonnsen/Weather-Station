#include "vl53l1x.h"

#include "config.h"
#include "hardware/i2c.h"
#include "pico/stdlib.h"
#include "vl53l1x_default_config.h"

#define TIMEOUT_US 5000

#define REG_SOFT_RESET 0x0000
#define REG_VHV_TIMEOUT_LOOP_BOUND 0x0008
#define REG_GPIO_HV_MUX_CTRL 0x0030
#define REG_GPIO_TIO_HV_STATUS 0x0031
#define REG_PHASECAL_TIMEOUT 0x004B
#define REG_TIMEOUT_MACROP_A_HI 0x005E
#define REG_VCSEL_PERIOD_A 0x0060
#define REG_TIMEOUT_MACROP_B_HI 0x0061
#define REG_VCSEL_PERIOD_B 0x0063
#define REG_VALID_PHASE_HIGH 0x0069
#define REG_INTERMEASUREMENT 0x006C
#define REG_WOI_SD0 0x0078
#define REG_INITIAL_PHASE_SD0 0x007A
#define REG_INTERRUPT_CLEAR 0x0086
#define REG_MODE_START 0x0087
#define REG_RANGE_STATUS 0x0089
#define REG_RANGE_MM 0x0096
#define REG_OSC_CALIBRATE 0x00DE
#define REG_FIRMWARE_STATUS 0x00E5
#define REG_MODEL_ID 0x010F

static bool wr(uint16_t reg, const uint8_t *data, size_t n) {
    uint8_t buf[8];
    buf[0] = reg >> 8;
    buf[1] = reg & 0xFF;
    for (size_t i = 0; i < n; i++) buf[2 + i] = data[i];
    return i2c_write_timeout_us(SENSOR_I2C, VL53L1X_ADDR, buf, n + 2, false, TIMEOUT_US) == (int)(n + 2);
}

static bool wr8(uint16_t reg, uint8_t v) { return wr(reg, &v, 1); }
static bool wr16(uint16_t reg, uint16_t v) { return wr(reg, (uint8_t[]){v >> 8, v & 0xFF}, 2); }
static bool wr32(uint16_t reg, uint32_t v) {
    return wr(reg, (uint8_t[]){v >> 24, (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF}, 4);
}

static bool rd(uint16_t reg, uint8_t *buf, size_t n) {
    uint8_t a[2] = {reg >> 8, reg & 0xFF};
    if (i2c_write_timeout_us(SENSOR_I2C, VL53L1X_ADDR, a, 2, true, TIMEOUT_US) != 2) return false;
    return i2c_read_timeout_us(SENSOR_I2C, VL53L1X_ADDR, buf, n, false, TIMEOUT_US) == (int)n;
}

static bool rd8(uint16_t reg, uint8_t *v) { return rd(reg, v, 1); }
static bool rd16(uint16_t reg, uint16_t *v) {
    uint8_t b[2];
    if (!rd(reg, b, 2)) return false;
    *v = (uint16_t)(b[0] << 8 | b[1]);
    return true;
}

static bool data_ready(bool *ready) {
    uint8_t mux, status;
    if (!rd8(REG_GPIO_HV_MUX_CTRL, &mux) || !rd8(REG_GPIO_TIO_HV_STATUS, &status)) return false;
    uint8_t active_level = !((mux & 0x10) >> 4);
    *ready = (status & 1) == active_level;
    return true;
}

bool vl53l1x_init(void) {
    uint16_t model;
    if (!rd16(REG_MODEL_ID, &model) || model != 0xEACC) return false;

    // Wait for the sensor to finish booting.
    uint8_t booted = 0;
    for (int i = 0; i < 100 && !booted; i++) {
        if (!rd8(REG_FIRMWARE_STATUS, &booted)) return false;
        if (!booted) sleep_ms(2);
    }
    if (!booted) return false;

    for (uint16_t reg = 0x2D; reg <= 0x87; reg++)
        if (!wr8(reg, VL53L1X_DEFAULT_CONFIG[reg - 0x2D])) return false;

    // One throwaway ranging to run the VHV calibration (as ST's SensorInit does).
    wr8(REG_INTERRUPT_CLEAR, 0x01);
    wr8(REG_MODE_START, 0x40);
    bool ready = false;
    for (int i = 0; i < 200 && !ready; i++) {
        if (!data_ready(&ready)) return false;
        sleep_ms(1);
    }
    wr8(REG_INTERRUPT_CLEAR, 0x01);
    wr8(REG_MODE_START, 0x00);
    wr8(REG_VHV_TIMEOUT_LOOP_BOUND, 0x09);
    wr8(0x000B, 0x00);

    // Long distance mode.
    wr8(REG_PHASECAL_TIMEOUT, 0x0A);
    wr8(REG_VCSEL_PERIOD_A, 0x0F);
    wr8(REG_VCSEL_PERIOD_B, 0x0D);
    wr8(REG_VALID_PHASE_HIGH, 0xB8);
    wr16(REG_WOI_SD0, 0x0F0D);
    wr16(REG_INITIAL_PHASE_SD0, 0x0E0E);
    // 100 ms timing budget (long mode values).
    wr16(REG_TIMEOUT_MACROP_A_HI, 0x01CC);
    wr16(REG_TIMEOUT_MACROP_B_HI, 0x01EA);
    // 200 ms between readings.
    uint16_t pll;
    if (!rd16(REG_OSC_CALIBRATE, &pll)) return false;
    wr32(REG_INTERMEASUREMENT, (uint32_t)((pll & 0x3FF) * 200 * 1.075));

    wr8(REG_INTERRUPT_CLEAR, 0x01);
    return wr8(REG_MODE_START, 0x40);  // continuous ranging
}

bool vl53l1x_poll(uint16_t *mm, bool *valid) {
    bool ready;
    if (!data_ready(&ready) || !ready) return false;
    uint8_t status;
    if (!rd8(REG_RANGE_STATUS, &status) || !rd16(REG_RANGE_MM, mm)) return false;
    wr8(REG_INTERRUPT_CLEAR, 0x01);
    *valid = (status & 0x1F) == 9;  // 9 = range valid in the raw status codes
    return true;
}
