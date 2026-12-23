# Pi Zero W LoRa carrier (915 MHz)

A 65 x 30 mm board the size of a Raspberry Pi Zero W v1.1 that stacks on the Pi's 40-pin header
and carries an Adafruit RFM95W LoRa breakout plus a receive front end for long range.
It is the receiver for the Rainman FT020T station at 915.8 MHz (`receiver/`).

![3D view](docs/3d-iso.png)

Open `lora-carrier.kicad_pro` in KiCad 8 or newer. Schematic: [docs/lora-carrier-schematic.pdf](docs/lora-carrier-schematic.pdf).
Gerbers and drill files for ordering are in [`fab/`](fab/) (2 layers, 1.6 mm FR4, 1 oz copper).

## 3D view

The 3D models live in [`3dmodels/`](3dmodels/) and every footprint points at them through `${KIPRJMOD}`,
so **View > 3D Viewer** (Alt+3) in KiCad shows the full board without installing KiCad's 3D library.
A simplified Adafruit RFM95W breakout is drawn plugged into J2 by `BRK1`, a 3D-only footprint
(board only, not in the BOM). To hide it, open BRK1's properties, go to the 3D Models tab and untick Show.
The SAW filter and breakout models are simple shapes made with CadQuery (`scripts/models.py`); the rest are KiCad library models.

[`lora-carrier.step`](lora-carrier.step) is the whole board as a STEP file for enclosure design (FreeCAD, Fusion, etc.).

| With the breakout | Top | Bottom |
|---|---|---|
| ![](docs/3d-iso-with-breakout.png) | ![](docs/3d-top.png) | ![](docs/3d-bottom.png) |

Flat 2D layer render: [docs/board-render.png](docs/board-render.png).

## Status

* ERC (KiCad 8.0.9): 0 errors, 0 warnings.
* DRC with schematic parity: 0 errors, 0 unconnected pads. One warning remains: KiCad reports the
  rotated u.FL footprint (J4) as "different from the library copy" because of its built-in keep-out area; it is unmodified.
* Not yet built or measured. Treat rev A as a prototype.

## Connections

| Function | Pi pin | Pi GPIO | Breakout pin (J2) |
|---|---|---|---|
| 5 V | 2, 4 | | VIN (breakout has its own 3.3 V regulator) |
| GND | 6, 9, 14, ... | | GND |
| SPI MOSI | 19 | GPIO10 | MOSI |
| SPI MISO | 21 | GPIO9 | MISO |
| SPI SCLK | 23 | GPIO11 | SCK |
| Chip select | 26 | GPIO7 (CE1) | CS |
| Reset | 22 | GPIO25 | RST |
| DIO0 / IRQ | 15 | GPIO22 | G0 |

CS and RESET match `receiver/receiver_service.py` (`board.CE1`, `board.D25`), so no code changes are needed.
DIO0 goes to GPIO22, the same pin Adafruit's RFM9x Pi bonnet uses; the CircuitPython driver does not need it.
EN is left open (it has a pull-up on the breakout).

**Assumption:** the radio is the Adafruit RFM95W breakout (product 3072) with its 9-pin row
VIN GND EN G0 SCK MISO MOSI CS RST. Check that order against the silkscreen on your breakout before soldering J2.
Solder the breakout's header on whichever side makes the breakout lie over the carrier (it then sits above the Pi's header).

## RF path (receive only)

`SMA J3 -> ESD D1 -> pi match C1/L1/C2 -> SAW FL1 -> LNA U1 -> u.FL J4 -> short u.FL jumper -> u.FL on the breakout`

* **Edge SMA (J3)** for an external 915 MHz antenna, so the antenna can sit outside and up high.
* **50 ohm feed:** every RF track is grounded coplanar waveguide, 1.2 mm wide with a 0.2 mm gap to the ground pour,
  over a solid bottom ground plane (1.6 mm FR4, er about 4.5). A rule area keeps all tracks off B.Cu under the RF path,
  and ground vias line both sides of the track.
* **Pi match (C1, L1, C2):** fitted as a 0 ohm link (L1) with C1 and C2 left off. Fit parts only if you measure a mismatch.
* **SAW filter (FL1):** TDK/Qualcomm B39921B3588U410, 915 MHz, 3 x 3 mm. It removes strong 850/900 MHz cellular and
  paging signals that would otherwise desensitise the receiver. Check the pinout (IN 2, OUT 5, GND 1/3/4/6) against the datasheet of the part you buy.
* **LNA (U1):** Mini-Circuits PGA-103+, about 0.6 dB noise figure and 16 dB gain near 1 GHz, 5 V at about 97 mA
  through L2 (bias choke, 0603 wire-wound, self-resonance above 1.2 GHz). The discontinued Qorvo SPF5189Z has the same pinout.
* **ESD (D1):** low-capacitance suppressor (e.g. Bourns CG0603MLC-05E). Fit it if the antenna is outdoors. Also fit a proper
  lightning arrestor at the point where the coax enters the building.

Build options:

| Want | Fit | Leave off |
|---|---|---|
| Full chain (default) | FL1, U1, L2, R3 | R1, R2 |
| No SAW filter | R1 (0 ohm) | FL1 |
| No LNA | R2 (0 ohm) | U1, L2, R3 |

**Never transmit from the RFM95W while U1 is fitted.** The transmitter would drive the LNA's output and can damage it.
The receiver code only listens, so this is fine as is.

## Range tips

* The antenna matters more than anything on the board: a 915 MHz collinear (5 to 8 dBi) mounted as high as possible with clear line of sight.
* Keep the coax short and low loss (LMR-240 or better); 10 m of RG-58 loses about 4 dB at 915 MHz, which cancels most of the LNA's benefit.
* Keep the u.FL jumper between J4 and the breakout short (50 to 100 mm).

## Regenerating

The design was generated with the scripts in `scripts/` inside the `kicad/kicad:8.0` Docker image:
`gen_sch.py` writes the schematic from `design.py`, then the netlist exported by `kicad-cli` feeds `gen_pcb.py`, which places,
routes, pours and stitches the board. After the first edit in KiCad, the KiCad files are the source of truth.
