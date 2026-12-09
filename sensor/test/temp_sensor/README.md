# Temperature sensor test

A small Pico program that reads only the DS18B20 water temperature sensor and
prints the temperature over USB serial once a second. Use it to check the
sensor and its wiring on their own, without the Rainman station or the other
sensors connected.

It uses the same driver (`src/ds18b20.c`) and pin (`DS18B20_PIN` in
`src/config.h`, GP15 by default) as the main firmware.

## Wiring

| DS18B20 wire | Pico |
|---|---|
| Red | 3V3 OUT (pin 36) |
| Blue/black | GND |
| Yellow (data) | GP15 (pin 20), with a 4.7 kΩ resistor from GP15 to 3V3 OUT |

## Build

It builds with the main firmware, from the same build folder:

```bash
cd sensor
mkdir -p build && cd build
PICO_SDK_PATH=/path/to/pico-sdk cmake ..
make -j4 temp_sensor_test
```

Leave off `temp_sensor_test` to build both programs.

## Flash and read

1. Hold BOOTSEL while plugging in the Pico, then copy
   `build/temp_sensor_test.uf2` onto the drive that appears.
2. Open the Pico's USB serial port at 115200 baud, for example with PuTTY or the
   Arduino serial monitor on Windows (a `COM` port), or
   `screen /dev/ttyACM0 115200` on Linux.

You should see:

```
DS18B20 temperature test on GP15
#1: 21.44 C  (70.59 F)
#2: 21.44 C  (70.59 F)
```

"no sensor found" means the DS18B20 did not answer: check the data wire and the
pull-up resistor. To go back to the station firmware, flash
`water_sensor_injector.uf2` again.
