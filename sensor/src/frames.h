// Frame format: what the Pico makes the station send in each LoRa packet.
//
// The station reads the Si1133 once per packet and sends two numbers from it:
// "light" (18-bit field, the Pico can produce any whole number 0..74000) and
// "UV" (one byte, 0..90 reachable). The Pico sends one sensor value per packet,
// rotating through the frames below. The UV byte is a tag saying which value
// the light field holds. Keep this in sync with receiver/decoder.py.
#pragma once

#include <stdint.h>

#include "si1133_math.h"

enum {
    FRAME_TAG_LUX = 30,         // light = lux, see frame_lux_to_value()
    FRAME_TAG_UV = 50,          // light = UV index x 100
    FRAME_TAG_WATER_TEMP = 70,  // light = (water temp C + 10) x 100
    FRAME_TAG_WATER_DIST = 90,  // light = distance from the VL53L1CX to the water, mm
};

#define FRAME_COUNT 4
#define FRAME_VALUE_MAX 69999u
#define FRAME_NO_DATA 70000u  // sensor missing or reading failed

// Lux: 1-lux steps up to 20000, then 4-lux steps, up to about 220000 lux.
static inline uint32_t frame_lux_to_value(double lux) {
    if (lux < 0) lux = 0;
    double v = lux <= 20000 ? lux : 20000 + (lux - 20000) / 4;
    return v >= FRAME_VALUE_MAX ? FRAME_VALUE_MAX : (uint32_t)(v + 0.5);
}

static inline uint32_t frame_uvi_to_value(double uvi) {
    double v = uvi * 100;
    if (v < 0) v = 0;
    return v >= FRAME_VALUE_MAX ? FRAME_VALUE_MAX : (uint32_t)(v + 0.5);
}

static inline uint32_t frame_water_temp_to_value(double celsius) {
    double v = (celsius + 10) * 100;
    if (v < 0) v = 0;
    return v >= FRAME_VALUE_MAX ? FRAME_VALUE_MAX : (uint32_t)(v + 0.5);
}

static inline uint32_t frame_distance_to_value(uint32_t mm) {
    return mm > FRAME_VALUE_MAX ? FRAME_VALUE_MAX : mm;
}

// Build the 12 HOSTOUT bytes for one frame.
static inline void frame_build(uint8_t tag, uint32_t value, uint8_t hostout[12]) {
    si1133_channels_t c;
    si1133_encode(value, tag, &c);
    si1133_pack_hostout(&c, hostout);
}
