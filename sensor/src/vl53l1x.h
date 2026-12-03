// VL53L1CX time-of-flight sensor, minimal driver based on ST's Ultra Lite Driver.
#pragma once

#include <stdbool.h>
#include <stdint.h>

// Sets long distance mode (up to about 4 m), 100 ms timing budget, a reading
// every 200 ms, and starts ranging.
bool vl53l1x_init(void);

// If a new reading is ready, returns true and sets *mm and *valid
// (valid = the sensor's range status says the reading is good).
bool vl53l1x_poll(uint16_t *mm, bool *valid);
