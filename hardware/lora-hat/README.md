# Raspberry Pi 4B LoRa HAT (915 MHz)

A full-size Raspberry Pi HAT (65 x 56 mm, KiCad's Pi HAT outline with the camera and display cut-outs)
for the Pi 4B. It carries the Adafruit RFM95W breakout (product 3072) on two sockets that match both of its pin rows, an edge SMA for an external antenna,
and a green RX LED. There is no amplifier or filter: the antenna goes straight to the breakout.

![3D view](docs/3d-iso.png)

Open `lora-hat.kicad_pro` in KiCad 8 or newer. Schematic: [docs/lora-hat-schematic.pdf](docs/lora-hat-schematic.pdf).
Gerbers and drill files for ordering are in [`fab/`](fab/) (2 layers, 1.6 mm FR4, 1 oz copper). BOM: [bom.csv](bom.csv).

## Status

* ERC (KiCad 8.0.9): 0 errors, 0 warnings.
* DRC with schematic parity: 0 errors, 0 unconnected pads. One warning: KiCad reports the rotated u.FL footprint (J4)
  as "different from the library copy" because of its built-in keep-out area; it is unmodified.
* Not yet built. Treat rev A as a prototype.

## Connections

| Function | Pi pin | Pi GPIO | Goes to |
|---|---|---|---|
| 5 V | 2, 4 | | J2 VIN (the breakout has its own 3.3 V regulator) |
| GND | 6, 9, 14, ... | | J2 GND, ground pour |
| SPI MOSI | 19 | GPIO10 | J2 MOSI |
| SPI MISO | 21 | GPIO9 | J2 MISO |
| SPI SCLK | 23 | GPIO11 | J2 SCK |
| Chip select | 26 | GPIO7 (CE1) | J2 CS |
| Reset | 22 | GPIO25 | J2 RST |
| DIO0 / IRQ | 15 | GPIO22 | J2 G0 |
| RX LED | 13 | GPIO27 | R1 470 ohm -> green LED D1 -> GND |
| G1-G5 (DIO1-DIO5) | | | J5, not connected (holds the breakout level) |

CS and RESET match `receiver/receiver_service.py`. The receiver service flashes the LED (GPIO27) for 0.3 s each time a
packet arrives; use `--led-gpio 0` to turn that off. EN on the breakout is left open (it has a pull-up).

## Antenna

`SMA J3 (board edge) -> 50 ohm trace -> u.FL J4 -> short u.FL to u.FL jumper -> u.FL on the RFM95W breakout`

* The trace is grounded coplanar waveguide: 1.2 mm wide, 0.2 mm gap to the ground pour, solid ground plane on the bottom,
  and ground vias along both sides.
* Solder a u.FL connector onto the breakout's antenna pads (Adafruit sells it separately) and keep the jumper short (50 to 100 mm).
* For range, use a 915 MHz antenna mounted high and outdoors with low-loss coax, plus a lightning arrestor where the coax enters the building.

## Assembly

* J1 (2x20 socket) goes on the **bottom** so the HAT plugs onto the Pi's header. Use 11 mm M2.5 standoffs.
* J2 (1x9) and J5 (1x5) sockets go on top, 25.4 mm (1.0 in) apart, pin 1 of each on the left, matching the two rows on the
  breakout (dimensions from Adafruit's Eagle board). Solder male headers on both rows of the breakout, components up.
  The breakout's u.FL ends up next to J4, so the jumper can be short. 
* R1, D1 and C1 are through-hole:
  * R1: 470 ohm 1/4 W axial resistor, 0.4 in (10.16 mm) hole spacing.
  * D1: green 5 mm LED, 0.1 in lead spacing (a 3 mm LED fits the same holes). Short lead / flat side = cathode = square pad, toward the board edge.
  * C1: 10 uF 16 V electrolytic, 4 mm dia, 1.5 mm lead spacing (a 5 mm / 2 mm-spacing cap also fits). Long lead (+) in the square pad. It sits left of the breakout, so its height doesn't matter.
* This HAT has no ID EEPROM. The Pi does not need one for SPI and GPIO.

## 3D view

The 3D models are in [`3dmodels/`](3dmodels/) and referenced through `${KIPRJMOD}`, so KiCad's 3D viewer (Alt+3)
works without extra libraries. `BRK1` is a 3D-only footprint that shows a simplified RFM95W breakout in J2; untick Show
in its 3D Models tab to hide it. [`lora-hat.step`](lora-hat.step) is the whole board for enclosure design.

| Top | Bottom |
|---|---|
| ![](docs/3d-top.png) | ![](docs/3d-bottom.png) |

## Regenerating

Made with the scripts in `scripts/` in the `kicad/kicad:8.0` Docker image (same flow as `../lora-carrier`).
After the first edit in KiCad, the KiCad files are the source of truth.
