// Polynomials and coefficients from the Silicon Labs Si1133 driver
// (Thunderboard Sense BSP, also in Linux drivers/iio/light/si1133.c).
#include "si1133_math.h"

#include <stdlib.h>

typedef struct {
    int16_t info;
    uint16_t mag;
} coeff_t;

static const coeff_t LUX_HIGH[] = {{0, 209}, {1665, 93}, {2064, 65}, {-2671, 234}};
static const coeff_t LUX_LOW[] = {{0, 0},       {1921, 29053}, {-1022, 36363},
                                  {2320, 20789}, {-367, 57909}, {-1774, 38240},
                                  {-608, 46775}, {-1503, 51831}, {-1886, 58928}};
static const coeff_t UV_K[] = {{1281, 30902}, {-638, 46301}};

#define ADC_THRESHOLD 16000
#define INPUT_FRACTION_HIGH 7
#define INPUT_FRACTION_LOW 15
#define UV_INPUT_FRACTION 15
#define OUTPUT_FRACTION 12

// ---- 32-bit version: wraps like the C code on the station's MCU ----

static int32_t wrap(uint32_t v) { return (int32_t)v; }

static int32_t inner32(int32_t input, int fraction, uint16_t mag, int8_t shift) {
    int32_t v = wrap((uint32_t)input << fraction) / (int32_t)mag;
    if (shift < 0) return v >> -shift;  // arithmetic shift, as on ARM
    return wrap((uint32_t)v << shift);
}

static int32_t poly32(int32_t x, int32_t y, int in_frac, const coeff_t *k, int n) {
    int32_t out = 0;
    for (int i = 0; i < n; i++) {
        uint16_t info = (uint16_t)k[i].info;
        int x_order = (info & 0x70) >> 4, y_order = info & 0x07;
        int32_t sign = (info & 0x80) ? -1 : 1;
        int8_t shift = (int8_t)(info >> 8);
        if (x_order == 0 && y_order == 0) {
            out = wrap((uint32_t)out + (uint32_t)(sign * (int32_t)k[i].mag) * (1u << OUTPUT_FRACTION));
            continue;
        }
        int32_t x1 = x_order > 0 ? inner32(x, in_frac, k[i].mag, shift) : 1;
        int32_t x2 = x_order > 1 ? inner32(x, in_frac, k[i].mag, shift) : 1;
        int32_t y1 = y_order > 0 ? inner32(y, in_frac, k[i].mag, shift) : 1;
        int32_t y2 = y_order > 1 ? inner32(y, in_frac, k[i].mag, shift) : 1;
        uint32_t term = (uint32_t)x1 * (uint32_t)x2 * (uint32_t)y1 * (uint32_t)y2;
        out = wrap((uint32_t)out + (uint32_t)sign * term);
    }
    return out < 0 ? -out : out;
}

// ---- 64-bit version for real readings ----

static int64_t inner64(int64_t input, int fraction, uint16_t mag, int8_t shift) {
    int64_t v = (input * ((int64_t)1 << fraction)) / mag;
    return shift < 0 ? v >> -shift : v * ((int64_t)1 << shift);
}

static int64_t poly64(int64_t x, int64_t y, int in_frac, const coeff_t *k, int n) {
    int64_t out = 0;
    for (int i = 0; i < n; i++) {
        uint16_t info = (uint16_t)k[i].info;
        int x_order = (info & 0x70) >> 4, y_order = info & 0x07;
        int64_t sign = (info & 0x80) ? -1 : 1;
        int8_t shift = (int8_t)(info >> 8);
        if (x_order == 0 && y_order == 0) {
            out += sign * k[i].mag * ((int64_t)1 << OUTPUT_FRACTION);
            continue;
        }
        int64_t x1 = x_order > 0 ? inner64(x, in_frac, k[i].mag, shift) : 1;
        int64_t x2 = x_order > 1 ? inner64(x, in_frac, k[i].mag, shift) : 1;
        int64_t y1 = y_order > 0 ? inner64(y, in_frac, k[i].mag, shift) : 1;
        int64_t y2 = y_order > 1 ? inner64(y, in_frac, k[i].mag, shift) : 1;
        out += sign * x1 * x2 * y1 * y2;
    }
    return out < 0 ? -out : out;
}

#define N(a) ((int)(sizeof(a) / sizeof((a)[0])))

static bool use_high(const si1133_channels_t *c) {
    return c->ch1_vis_high > ADC_THRESHOLD || c->ch2_ir > ADC_THRESHOLD;
}

uint32_t si1133_station_light(const si1133_channels_t *c) {
    int32_t v = use_high(c)
                    ? poly32(c->ch1_vis_high, c->ch2_ir, INPUT_FRACTION_HIGH, LUX_HIGH, N(LUX_HIGH))
                    : poly32(c->ch3_vis_low, c->ch2_ir, INPUT_FRACTION_LOW, LUX_LOW, N(LUX_LOW));
    return (uint32_t)v >> OUTPUT_FRACTION;
}

uint32_t si1133_station_uv10(const si1133_channels_t *c) {
    int32_t v = poly32(0, c->ch0_uv, UV_INPUT_FRACTION, UV_K, N(UV_K));
    return (uint32_t)(((uint64_t)(uint32_t)v * 10) >> OUTPUT_FRACTION);
}

double si1133_true_lux(const si1133_channels_t *c) {
    int64_t v = use_high(c)
                    ? poly64(c->ch1_vis_high, c->ch2_ir, INPUT_FRACTION_HIGH, LUX_HIGH, N(LUX_HIGH))
                    : poly64(c->ch3_vis_low, c->ch2_ir, INPUT_FRACTION_LOW, LUX_LOW, N(LUX_LOW));
    return (double)v / (1 << OUTPUT_FRACTION);
}

double si1133_true_uvi(const si1133_channels_t *c) {
    if (c->ch0_uv <= 0) return 0.0;  // dark noise reads slightly negative
    return (double)poly64(0, c->ch0_uv, UV_INPUT_FRACTION, UV_K, N(UV_K)) / (1 << OUTPUT_FRACTION);
}

// ---- encoder ----

typedef uint32_t (*station_fn)(int32_t);

static uint32_t light_low(int32_t ch3) {
    si1133_channels_t c = {0, 0, 0, ch3};
    return si1133_station_light(&c);
}

static uint32_t light_high(int32_t ch1) {
    si1133_channels_t c = {0, ch1, 0, 0};
    return si1133_station_light(&c);
}

static uint32_t uv10_of(int32_t ch0) {
    si1133_channels_t c = {ch0, 0, 0, 0};
    return si1133_station_uv10(&c);
}

// The functions rise overall but wobble by a count or two from integer rounding,
// so binary search to the right area, then scan nearby for an exact hit.
static bool search(station_fn f, int32_t lo, int32_t hi, uint32_t target, int32_t *out) {
    int32_t a = lo, b = hi;
    while (a < b) {
        int32_t m = a + (b - a) / 2;
        if (f(m) < target) a = m + 1;
        else b = m;
    }
    int32_t best = a;
    uint32_t best_err = UINT32_MAX;
    for (int32_t d = 0; d <= 512; d++) {
        for (int s = -1; s <= 1; s += 2) {
            int32_t c = a + s * d;
            if (c < lo || c > hi) continue;
            uint32_t v = f(c);
            uint32_t err = v > target ? v - target : target - v;
            if (err == 0) {
                *out = c;
                return true;
            }
            if (err < best_err) {
                best_err = err;
                best = c;
            }
        }
    }
    *out = best;
    return false;
}

// ch3 stays below the 16000 high-range threshold up to about 2600 lux.
#define LOW_RANGE_MAX_LIGHT 2500u
#define LOW_CH3_MAX 16000
#define HIGH_CH1_MIN (ADC_THRESHOLD + 1)
#define HIGH_CH1_MAX 700000
#define UV_CH0_MAX 2168  // peak of the UV curve

bool si1133_encode(uint32_t light, uint32_t uv10, si1133_channels_t *out) {
    bool ok = true;
    out->ch2_ir = 0;
    if (uv10 > SI1133_STATION_UV10_MAX) {
        uv10 = SI1133_STATION_UV10_MAX;
        ok = false;
    }
    if (light > SI1133_STATION_LIGHT_MAX) {
        light = SI1133_STATION_LIGHT_MAX;
        ok = false;
    }
    ok &= search(uv10_of, 0, UV_CH0_MAX, uv10, &out->ch0_uv);
    if (light <= LOW_RANGE_MAX_LIGHT) {
        out->ch1_vis_high = 0;
        ok &= search(light_low, 0, LOW_CH3_MAX, light, &out->ch3_vis_low);
    } else {
        out->ch3_vis_low = 0;
        ok &= search(light_high, HIGH_CH1_MIN, HIGH_CH1_MAX, light, &out->ch1_vis_high);
    }
    return ok;
}

void si1133_pack_hostout(const si1133_channels_t *c, uint8_t out[12]) {
    const int32_t v[4] = {c->ch0_uv, c->ch1_vis_high, c->ch2_ir, c->ch3_vis_low};
    for (int i = 0; i < 4; i++) {
        uint32_t u = (uint32_t)v[i];
        out[3 * i] = (u >> 16) & 0xFF;
        out[3 * i + 1] = (u >> 8) & 0xFF;
        out[3 * i + 2] = u & 0xFF;
    }
}

void si1133_unpack_hostout(const uint8_t in[12], si1133_channels_t *c) {
    int32_t v[4];
    for (int i = 0; i < 4; i++) {
        uint32_t u = (uint32_t)in[3 * i] << 16 | (uint32_t)in[3 * i + 1] << 8 | in[3 * i + 2];
        v[i] = (u & 0x800000) ? (int32_t)(u | 0xFF000000u) : (int32_t)u;
    }
    c->ch0_uv = v[0];
    c->ch1_vis_high = v[1];
    c->ch2_ir = v[2];
    c->ch3_vis_low = v[3];
}
