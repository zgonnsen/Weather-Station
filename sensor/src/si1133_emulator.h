// Si1133 emulation on the station's I2C bus.
#pragma once

#include <stdint.h>

#include "frames.h"

void si1133_emulator_init(void);

// Replace the HOSTOUT bytes for one frame (safe to call from core 1).
void si1133_emulator_set_frame(int index, const uint8_t hostout[12]);

// Counters for the debug printout.
typedef struct {
    uint32_t forces;      // FORCE commands seen (one per LoRa packet)
    uint32_t param_sets;  // PARAM_SET commands seen
    uint32_t resets;      // RESET_SW commands seen
    uint32_t writes;      // register bytes written by the station
    uint32_t reads;       // register bytes read by the station
    uint8_t last_frame;   // frame index sent on the last FORCE
} si1133_emulator_stats_t;

si1133_emulator_stats_t si1133_emulator_stats(void);
