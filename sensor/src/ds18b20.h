// DS18B20 on a 1-Wire pin (single sensor, so ROM addressing is skipped).
#pragma once

#include <stdbool.h>

void ds18b20_init(void);
bool ds18b20_start_conversion(void);         // takes up to 750 ms at 12-bit
bool ds18b20_read_celsius(double *celsius);  // call after the conversion finishes
