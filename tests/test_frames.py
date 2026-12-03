import os
import shutil
import sqlite3
import subprocess
import sys

import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "receiver"))
sys.path.insert(0, os.path.join(HERE, "..", "web"))
sys.path.insert(0, os.path.join(HERE, "..", "sensor", "tools"))
from app import create_app  # noqa: E402
from decoder import decode, decode_frame  # noqa: E402
from receiver_service import FrameTracker  # noqa: E402
from test_decoder import make_packet  # noqa: E402

import si1133_decode  # noqa: E402


def packet_with(light, uv):
    p = bytearray(make_packet())
    p[8] = (p[8] & 0x0F) | ((light >> 16) & 0x03) << 4
    p[11], p[12] = (light >> 8) & 0xFF, light & 0xFF
    p[13] = uv
    return bytes(p)


@pytest.mark.parametrize(
    "light, uv, expected",
    [
        (1234, 30, ("lux", 1234)),
        (45000, 30, ("lux", 120000)),
        (350, 51, ("uv_index", 3.5)),
        (2825, 70, ("water_temp_c", 18.25)),
        (0, 69, ("water_temp_c", -10.0)),
        (1530, 90, ("water_distance_mm", 1530)),
        (70000, 90, ("water_distance_mm", None)),
        (500, 10, None),  # not a tag: plain station UV reading
    ],
)
def test_decode_frame(light, uv, expected):
    assert decode_frame(light, uv) == expected


def test_packet_carries_frame():
    r = decode(packet_with(2825, 70))
    assert r.light == 2825
    assert (r.frame, r.frame_value) == ("water_temp_c", 18.25)


def test_tracker_fills_and_expires():
    t = FrameTracker(max_age=60)
    a = t.apply({"frame": "lux", "frame_value": 500}, now=0)
    assert a["lux"] == 500 and a["water_temp_c"] is None
    b = t.apply({"frame": "water_temp_c", "frame_value": 12.5}, now=30)
    assert b["lux"] == 500 and b["water_temp_c"] == 12.5
    c = t.apply({"frame": "uv_index", "frame_value": 1.0}, now=100)
    assert c["lux"] is None and c["uv_index"] == 1.0


def test_python_station_model_matches_capture():
    # The Python model of the station's math agrees with the sniffed readings.
    r = si1133_decode.decode_read(
        [int(x, 16) for x in "00 FF FF AF 00 03 23 00 01 AF 00 03 3F".split()]
    )
    assert int(r["lux"]) == 145
    assert int(si1133_decode.lux(0, 65536, 0)) == 20953  # station's 32-bit overflow


@pytest.mark.skipif(shutil.which("cc") is None, reason="no C compiler")
def test_pico_encoder():
    script = os.path.join(HERE, "..", "sensor", "test", "run_tests.sh")
    out = subprocess.run(["sh", script], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_web_adds_new_columns_to_old_db(tmp_path):
    path = str(tmp_path / "old.db")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE readings (id INTEGER PRIMARY KEY, received_at REAL NOT NULL, "
                 "station_id INTEGER, low_battery INTEGER, wind_avg_mph REAL, wind_gust_mph REAL, "
                 "wind_direction_deg INTEGER, rain_in REAL, temperature REAL, humidity INTEGER, "
                 "light INTEGER, uv INTEGER, rssi INTEGER, raw_hex TEXT)")
    conn.commit()
    conn.close()
    c = create_app(path).test_client()
    assert c.post("/api/readings", json={"water_temp_c": 14.5}).status_code == 201
    assert c.get("/api/latest").get_json()["water_temp_c"] == 14.5
