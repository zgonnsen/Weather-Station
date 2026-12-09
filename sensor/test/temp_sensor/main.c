// Temperature sensor test: reads only the DS18B20 (pin set by DS18B20_PIN in
// src/config.h, GP15 by default) and prints the temperature over USB serial
// once a second. Uses the same driver as the main firmware.
#include <stdio.h>

#include "config.h"
#include "ds18b20.h"
#include "pico/stdlib.h"

int main(void) {
    stdio_init_all();

    // Give the PC a few seconds to open the USB serial port so the
    // first lines are not lost.
    for (int i = 0; i < 30 && !stdio_usb_connected(); i++) sleep_ms(100);

    printf("\nDS18B20 temperature test on GP%d\n", DS18B20_PIN);
    ds18b20_init();

    uint32_t reading = 0;
    while (true) {
        reading++;
        if (!ds18b20_start_conversion()) {
            printf("#%lu: no sensor found (check wiring and the 4.7k pull-up to 3.3V)\n",
                   (unsigned long)reading);
            sleep_ms(1000);
            continue;
        }

        sleep_ms(800);  // a 12-bit conversion takes up to 750 ms

        double celsius;
        if (ds18b20_read_celsius(&celsius)) {
            printf("#%lu: %.2f C  (%.2f F)\n", (unsigned long)reading, celsius,
                   celsius * 9.0 / 5.0 + 32.0);
        } else {
            printf("#%lu: read failed (bad CRC or conversion did not finish)\n",
                   (unsigned long)reading);
        }

        sleep_ms(200);
    }
}
