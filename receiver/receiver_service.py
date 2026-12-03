"""Headless receiver: listen on the RFM9x, decode packets, send them to the web app.

Run on the Pi Zero W:
    python3 receiver_service.py --url http://localhost:5000/api/readings

Readings that fail to send are kept in a local file and retried, so a web app
restart or network drop does not lose data.
"""

import argparse
import json
import logging
import os
import time
import urllib.request

from decoder import FRAME_TAGS, PACKET_LENGTH, decode

FREQUENCY_MHZ = 915.8
BANDWIDTH_HZ = 500000

log = logging.getLogger("receiver")


def open_radio():
    # Imported here so the rest of the module works off the Pi.
    import adafruit_rfm9x
    import board
    import busio
    from digitalio import DigitalInOut

    spi = busio.SPI(board.SCK, MOSI=board.MOSI, MISO=board.MISO)
    cs = DigitalInOut(board.CE1)
    reset = DigitalInOut(board.D25)
    radio = adafruit_rfm9x.RFM9x(spi, cs, reset, FREQUENCY_MHZ)
    radio.signal_bandwidth = BANDWIDTH_HZ
    return radio


def post(url, payload, timeout=5):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status


class Outbox:
    """Append-only JSON-lines file of readings that have not been sent yet."""

    def __init__(self, path):
        self.path = path

    def add(self, payload):
        with open(self.path, "a") as f:
            f.write(json.dumps(payload) + "\n")

    def flush(self, url):
        if not os.path.exists(self.path):
            return
        with open(self.path) as f:
            pending = [json.loads(line) for line in f if line.strip()]
        remaining = []
        for i, payload in enumerate(pending):
            try:
                post(url, payload)
            except Exception:
                remaining = pending[i:]
                break
        if remaining:
            with open(self.path, "w") as f:
                f.writelines(json.dumps(p) + "\n" for p in remaining)
        else:
            os.remove(self.path)


class FrameTracker:
    """Keep the latest value of each Pico frame, so every reading carries all four.

    Each packet holds only one of them, so the others are filled in from earlier
    packets. Values older than max_age seconds are dropped (sent as None).
    """

    def __init__(self, max_age=600):
        self.max_age = max_age
        self.latest = {}  # name -> (value, time)

    def apply(self, payload, now):
        name = payload.get("frame")
        if name:
            self.latest[name] = (payload.get("frame_value"), now)
        for name in FRAME_TAGS.values():
            value, seen = self.latest.get(name, (None, None))
            payload[name] = value if seen is not None and now - seen <= self.max_age else None
        return payload


frames = FrameTracker()


def handle_packet(packet, rssi, url, outbox):
    if len(packet) != PACKET_LENGTH:
        log.info("ignored %d-byte packet %s", len(packet), bytes(packet).hex())
        return None
    payload = decode(packet).to_dict()
    payload["rssi"] = rssi
    payload["received_at"] = time.time()
    frames.apply(payload, payload["received_at"])
    try:
        outbox.flush(url)
        post(url, payload)
    except Exception as exc:
        log.warning("send failed (%s), queued", exc)
        outbox.add(payload)
    log.info("%s", payload)
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5000/api/readings")
    ap.add_argument("--outbox", default=os.path.expanduser("~/weather-outbox.jsonl"))
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    radio = open_radio()
    outbox = Outbox(args.outbox)
    log.info("listening on %.1f MHz", FREQUENCY_MHZ)
    while True:
        packet = radio.receive(with_header=True, timeout=1.0)
        if packet:
            handle_packet(packet, radio.last_rssi, args.url, outbox)


if __name__ == "__main__":
    main()
