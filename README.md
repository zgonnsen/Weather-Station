# Weather Station

A home weather station built on a RainmanWeather IoT LoRa station (FT020T
sensor array), with a custom Raspberry Pi receiver and a web dashboard.
The receiver is based on the
[RainmanWeather LoRa 32 example](https://www.rainmanweather.com/lora-32-example-rainmanweather-iot-lora-weather-station),
ported from an ESP32 to a Raspberry Pi Zero W.

```
 water + light sensors ──► Pico ──► Rainman transmitter ──LoRa 915.8 MHz──► Pi Zero W + RFM9x ──HTTP──► web app + SQLite
                           (sensor/)                                                 (receiver/)                 (web/)
```

## Sections

| Folder | Runs on | What it does |
|---|---|---|
| [`sensor/`](sensor/) | Raspberry Pi Pico | Stands in for the station's Si1133 light sensor and sends water temperature (DS18B20), water level (VL53L1CX), lux and UV through the station's light and UV fields. |
| [`receiver/`](receiver/) | Raspberry Pi Zero W + RFM9x 900 MHz | Receives and decodes the station's LoRa packets, then sends them to the web app. |
| [`web/`](web/) | Pi Zero W (or any machine) | Stores readings in SQLite and serves the dashboard (forecast, Windy map, temperature, wind, rain, tide, station status). |
| [`hardware/lora-hat/`](hardware/lora-hat/) | KiCad 8 PCB | Full-size Pi 4B HAT for the RFM95W breakout with an edge SMA antenna jack and an RX LED. |
| [`hardware/lora-carrier/`](hardware/lora-carrier/) | KiCad 8 PCB | Pi Zero W carrier board for the RFM95W breakout with an edge SMA, 915 MHz SAW filter and LNA for long range. |

## Radio settings

- Frequency 915.8 MHz, bandwidth 500 kHz (other settings are the RFM9x library defaults).
- The station sends a 15-byte packet about every 16 seconds. The layout is documented in
  [`receiver/decoder.py`](receiver/decoder.py).

## Receiver (Pi Zero W)

Wiring: RFM9x on SPI0, CS on CE1, reset on GPIO25.

```bash
cd receiver
pip3 install -r requirements.txt
python3 rainmanweather.py        # interactive: prints each packet as a table
python3 receiver_service.py      # headless: sends readings to the web app
```

`receiver_service.py` queues readings in `~/weather-outbox.jsonl` if the web
app can't be reached and sends them once it is back.

## Web app

```bash
cd web
pip3 install -r requirements.txt
python3 app.py                   # http://<pi-address>:5000
```

Set `WEATHER_DB` to choose where the SQLite file lives (default `web/weather.db`).

The dashboard lives in `web/static/` (see [`web/DASHBOARD.md`](web/DASHBOARD.md)).
`js/live-data.js` loads the latest reading and 48 hours of 10-minute averages from
`/api/latest` and `/api/history`, and the page reloads every 5 minutes. The forecast
and map still use demo data. If the API has no readings yet, or you open
`index.html` straight from disk, the sensor cards fall back to demo data too.

## Set up on the Pi Zero W

On the Pi (Raspberry Pi OS, with the RFM9x wired as above):

```bash
git clone -b initial-layout https://github.com/zgonnsen/Weather-Station.git
cd Weather-Station
./setup_pi.sh             # add --web-only if no radio is attached
sudo reboot               # only needed the first time, if SPI was off
```

`setup_pi.sh` installs the packages, turns on SPI, and installs two services that start at boot:
`weather-web` (the website on port 5000) and `weather-receiver` (radio to website).
Then open `http://<pi-hostname>.local:5000` from any computer on your network.

Stop any copy of `rainmanweather.py` you have running first: only one program can use the radio.

Useful commands:

```bash
journalctl -u weather-receiver -f      # watch packets arrive
journalctl -u weather-web -f           # website log
sudo systemctl restart weather-web weather-receiver
git pull && ./setup_pi.sh              # update
```

## Tests

```bash
pip3 install flask pytest
python3 -m pytest
```

## Open questions

- Temperature is `(raw - 400) / 10`. The original code labels it °F, but Fine Offset
  stations usually report °C in this format. Check it against a thermometer.
- Light and UV are stored as raw values. Their scale factors are not confirmed yet.
- The last byte is likely a checksum, but it is not validated yet.
- The station only sends a low-battery flag, so the dashboard's battery shows 100% or 0%.
