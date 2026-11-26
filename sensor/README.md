# Custom sensor (Raspberry Pi Pico)

The Pico reads a custom sensor and injects its signal into the Rainman
transmitter, so the reading travels in the station's normal LoRa packet.

This section is a placeholder until the details below are filled in:

- Which sensor the Pico reads, and how it is wired (I2C, analog, digital).
- How the Pico injects into the transmitter: which transmitter input it
  drives (for example, emulating the rain gauge reed switch, a wind sensor
  line, or an analog input), and which packet field the value shows up in.
- Firmware language (MicroPython or C SDK).

Put the Pico firmware in this folder (for example `main.py` for MicroPython).
