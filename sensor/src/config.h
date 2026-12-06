// Pin and timing settings. Change these to match your wiring.
#pragma once

// I2C0: the Pico acts as the Si1133 toward the Rainman MCU.
// Wire these to the Rainman's Si1133 SDA/SCL pads (the real Si1133 is moved off this bus).
#define STATION_I2C i2c0
#define STATION_SDA_PIN 4
#define STATION_SCL_PIN 5
#define SI1133_I2C_ADDR 0x55  // 0x52 if the station's board strapped the alternate address

// Optional: drive the Si1133 INT line toward the station (active low, open drain).
// The reference driver the station uses waits a fixed time instead, so this is off.
#define STATION_INT_PIN -1

// I2C1: the Pico is the master for the real Si1133 and the VL53L1CX.
#define SENSOR_I2C i2c1
#define SENSOR_SDA_PIN 2
#define SENSOR_SCL_PIN 3
#define SENSOR_I2C_HZ 100000
#define VL53L1X_ADDR 0x29

// DS18B20 data line, with a 4.7k pull-up to 3.3V.
#define DS18B20_PIN 15

// How often core 1 refreshes the sensor readings.
#define SENSOR_PERIOD_MS 1000

// VL53L1CX: number of readings in the median filter (smooths ripples on the water).
#define DISTANCE_MEDIAN_N 9
