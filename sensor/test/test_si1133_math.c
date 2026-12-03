// Host test for the encoder. Build and run with sensor/test/run_tests.sh.
#include <stdio.h>
#include <stdlib.h>

#include "../src/frames.h"
#include "../src/si1133_math.h"

static int failures = 0;

#define CHECK(cond, ...)                \
    do {                                \
        if (!(cond)) {                  \
            printf("FAIL: " __VA_ARGS__); \
            printf("\n");               \
            failures++;                 \
        }                               \
    } while (0)

static void from_bytes(const char *hex, si1133_channels_t *c) {
    uint8_t b[13];
    for (int i = 0; i < 13; i++) b[i] = (uint8_t)strtoul(hex + 3 * i, NULL, 16);
    si1133_unpack_hostout(b + 1, c);  // skip IRQ_STATUS
}

int main(void) {
    // Captured reads and what the station sent (from the sniffer spreadsheet).
    struct { const char *hex; uint32_t light; } captured[] = {
        {"00 FF FF AF 00 03 23 00 01 AF 00 03 3F", 145},
        {"00 FF FF F3 00 0D 1E 00 0A E7 00 08 41", 290},
        {"00 FF FF C8 00 07 84 00 04 C8 00 07 6E", 315},
        {"00 00 00 00 00 00 00 00 10 00 00 01 00", 86},
        {"00 00 00 00 00 00 00 00 00 00 00 50 FF", 3280},
        {"00 00 00 00 00 00 00 00 00 00 00 F0 00", 5038},
        {"00 00 00 00 00 00 00 00 00 00 0F 00 00", 20953},  // station 32-bit overflow
    };
    for (size_t i = 0; i < sizeof captured / sizeof captured[0]; i++) {
        si1133_channels_t c;
        from_bytes(captured[i].hex, &c);
        uint32_t got = si1133_station_light(&c);
        CHECK(got == captured[i].light, "captured %s: light %u, want %u", captured[i].hex, got,
              captured[i].light);
    }
    struct { uint32_t ch0, uv10; } uv_cases[] = {{0x900, 90}, {0xF00, 37}, {0x400, 64}, {0xF90, 27}};
    for (size_t i = 0; i < sizeof uv_cases / sizeof uv_cases[0]; i++) {
        si1133_channels_t c = {(int32_t)uv_cases[i].ch0, 0, 0, 0};
        CHECK(si1133_station_uv10(&c) == uv_cases[i].uv10, "uv ch0 0x%X: %u want %u", uv_cases[i].ch0,
              si1133_station_uv10(&c), uv_cases[i].uv10);
    }

    // Every light and UV value the frames use must round-trip exactly.
    for (uint32_t light = 0; light <= SI1133_STATION_LIGHT_MAX; light++) {
        si1133_channels_t c;
        bool ok = si1133_encode(light, FRAME_TAG_LUX, &c);
        CHECK(ok && si1133_station_light(&c) == light, "encode light %u -> %u", light,
              si1133_station_light(&c));
        if (failures > 20) break;
    }
    for (uint32_t uv10 = 0; uv10 <= SI1133_STATION_UV10_MAX; uv10++) {
        si1133_channels_t c;
        bool ok = si1133_encode(100, uv10, &c);
        CHECK(ok && si1133_station_uv10(&c) == uv10, "encode uv10 %u -> %u", uv10,
              si1133_station_uv10(&c));
    }

    // Frame value scaling.
    CHECK(frame_lux_to_value(15000.4) == 15000, "lux 15000");
    CHECK(frame_lux_to_value(120000) == 45000, "lux 120000 -> %u", frame_lux_to_value(120000));
    CHECK(frame_lux_to_value(1e9) == FRAME_VALUE_MAX, "lux clamp");
    CHECK(frame_water_temp_to_value(18.25) == 2825, "water temp");
    CHECK(frame_water_temp_to_value(-20) == 0, "water temp clamp");

    printf(failures ? "%d failures\n" : "all tests passed\n", failures);
    return failures ? 1 : 0;
}
