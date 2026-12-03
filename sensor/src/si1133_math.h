// Si1133 lux / UV-index math, matching the Silicon Labs reference driver that the
// Rainman FT020T runs. No Pico dependencies, so it also builds on a PC for tests.
#pragma once

#include <stdbool.h>
#include <stdint.h>

// Channel values as the Rainman reads them (24-bit signed, sign-extended).
typedef struct {
    int32_t ch0_uv;        // UV photodiode
    int32_t ch1_vis_high;  // large white, short integration (bright light)
    int32_t ch2_ir;        // medium IR
    int32_t ch3_vis_low;   // large white, long integration (dim light)
} si1133_channels_t;

// What the station puts in its LoRa packet for these channels. These copy the
// station's 32-bit integer math, overflow included.
uint32_t si1133_station_light(const si1133_channels_t *c);  // whole lux, rounded down
uint32_t si1133_station_uv10(const si1133_channels_t *c);   // UV index x 10, rounded down

// True values for a real sensor reading (64-bit math, no overflow).
double si1133_true_lux(const si1133_channels_t *c);
double si1133_true_uvi(const si1133_channels_t *c);

// Highest light value the station can be made to send.
#define SI1133_STATION_LIGHT_MAX 74000u
// Highest UV x 10 value the station can be made to send (UV curve peaks here).
#define SI1133_STATION_UV10_MAX 90u

// Find channel values that make the station send exactly `light` and `uv10`.
// IR is always 0. Returns false if an exact match was not found (the closest
// match is still written).
bool si1133_encode(uint32_t light, uint32_t uv10, si1133_channels_t *out);

// Pack channels into the 12 HOSTOUT bytes (big-endian, 3 bytes per channel).
void si1133_pack_hostout(const si1133_channels_t *c, uint8_t out[12]);
// Unpack 12 HOSTOUT bytes (as read after IRQ_STATUS) into channels.
void si1133_unpack_hostout(const uint8_t in[12], si1133_channels_t *c);
