# Weather Station

A home weather station built on a RainmanWeather IoT LoRa station (FT020T
sensor array), with a custom Raspberry Pi receiver and a web dashboard.
The receiver is based on the
[RainmanWeather LoRa 32 example](https://www.rainmanweather.com/lora-32-example-rainmanweather-iot-lora-weather-station),
ported from an ESP32 to a Raspberry Pi Zero W.

```
 custom sensor ──► Pico ──► Rainman transmitter ──LoRa 915.8 MHz──► Pi Zero W + RFM9x ──HTTP──► web app + SQLite
   (sensor/)                                                         (receiver/)                 (web/)
```

## Sections

| Folder | Runs on | What it does |
|---|---|---|
| [`sensor/`](sensor/) | Raspberry Pi Pico | Reads a custom sensor and injects its signal into the station transmitter. |
| [`receiver/`](receiver/) | Raspberry Pi Zero W + RFM9x 900 MHz | Receives and decodes the station's LoRa packets, then sends them to the web app. |
| [`web/`](web/) | Pi Zero W (or any machine) | Stores readings in SQLite and serves the dashboard (forecast, Windy map, temperature, wind, rain, tide, station status). |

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

## Run at boot

```bash
sudo cp web/weather-web.service receiver/weather-receiver.service /etc/systemd/system/
sudo systemctl enable --now weather-web weather-receiver
```

The unit files assume the repo is at `/home/pi/Weather-Station` and the user is `pi`.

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
