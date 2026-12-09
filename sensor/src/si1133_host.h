// The real Si1133, read by the Pico on I2C1 with the same setup the station used.
#pragma once

#include <stdbool.h>

#include "si1133_math.h"

bool si1133_host_init(void);
bool si1133_host_force(void);                       // start one measurement
bool si1133_host_read(si1133_channels_t *out);      // call 200+ ms after force

// Why the last init or read failed ("ok" when it worked), for the status line.
const char *si1133_host_error(void);
