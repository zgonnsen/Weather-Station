# Water sensor injector (Raspberry Pi Pico, C SDK)

The Pico takes the place of the Rainman's Si1133 light/UV sensor. The station
still configures and reads what it thinks is its Si1133, but the Pico answers
with values from four sensors, one per LoRa packet:

| Frame | UV byte (tag) | Light field holds | Range |
|---|---|---|---|
| Light | 30 | lux from the real Si1133 (1-lux steps to 20,000, then 4-lux steps) | 0 to about 220,000 lux |
| UV | 50 | UV index × 100 | 0 to 699.99 |
| Water temperature | 70 | (DS18B20 °C + 10) × 100 | −10 to 689 °C, 0.01 °C steps |
| Water level | 90 | VL53L1CX distance to the water, mm (median of the last 9 readings) | 0 to 4,000 mm |

A light value of 70000 means that sensor is missing or failing. The station
reads the Si1133 once per packet, so the Pico moves to the next frame on every
FORCE command. With a packet about every 16 s, each value refreshes about once
a minute. The receiver (`receiver/decoder.py`) turns the pair back into a
named value.

## Why it works this way

The station doesn't forward the raw Si1133 bytes. It converts them to lux and
UV index with the Silicon Labs reference formulas and sends only those two
numbers (light in an 18-bit field, UV × 10 in one byte). The Pico works out
which raw channel values make the station send exactly the number it wants
(`src/si1133_math.c`). Only 0 to 90 can be produced in the UV byte, so it can
only carry a tag; the light field carries the value. `tools/si1133_decode.py`
decodes sniffed I2C traffic and models the station's math.

## Wiring

![Pico wiring diagram](wiring.svg)

| Pico pin | Goes to |
|---|---|
| GP4 (I2C0 SDA), GP5 (I2C0 SCL) | The Rainman board's Si1133 SDA (purple wire) and SCL (grey wire); the Pico answers at 0x55 |
| GP2 (I2C1 SDA), GP3 (I2C1 SCL) | The real Si1133 (0x55; its purple/grey wires) and the VL53L1CX (0x29) |
| GP15 | DS18B20 data (yellow wire), with a 4.7 kΩ pull-up to 3.3 V; red to 3V3 OUT, blue to GND |
| GND | Rainman ground, sensor grounds |

The real Si1133 has to come off the Rainman's bus, since the Pico now uses its
address there. Check the Rainman's bus runs at 3.3 V before connecting; the
Pico's pins are not 5 V tolerant. Pins are set in `src/config.h`.

Power the Pico from the same supply as the station, or at least make sure it is
running before the station starts: the station sets up the Si1133 right after
power-up, and the Pico starts answering within a few milliseconds of boot.

## Build and flash

You need the [Pico SDK](https://github.com/raspberrypi/pico-sdk) 2.0 or newer and
the `arm-none-eabi` GCC toolchain (the VS Code Raspberry Pi Pico extension
installs both).

```bash
cd sensor
mkdir build && cd build
PICO_SDK_PATH=/path/to/pico-sdk cmake ..
make -j4
```

Hold BOOTSEL while plugging in the Pico and copy `build/water_sensor_injector.uf2`
onto the drive that appears.

## Check it

Open the Pico's USB serial port (115200 baud). Every 5 s it prints how many
FORCE and PARAM_SET commands the station has sent, which frame went out last,
and the current value of each frame:

```
station: 12 FORCE, 13 PARAM_SET, 1 reset, last frame 3 | lux 812, uv 4, water temp 2825, distance 1530 (70000 = no data)
```

13 PARAM_SETs after a station reset means the station's setup went through.
On the Pi, `rainmanweather.py` shows the light and UV fields: the UV column
should cycle 30, 50, 70, 90.

## Tests

`test/run_tests.sh` builds the encoder on a PC and checks it against the sniffed
readings, and that every light value 0 to 74,000 and every UV value 0 to 90
round-trips exactly. The repo's `pytest` run includes it.

`test/temp_sensor/` is a separate Pico program that reads only the DS18B20 and
prints the temperature over USB serial; the build above also makes
`build/temp_sensor_test.uf2`. See its README for details.
