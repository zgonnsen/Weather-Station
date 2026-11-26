import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "web"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "receiver"))
from app import create_app  # noqa: E402
from decoder import decode  # noqa: E402
from test_decoder import make_packet  # noqa: E402


def client(tmp_path):
    return create_app(str(tmp_path / "test.db")).test_client()


def test_post_and_read_back(tmp_path):
    c = client(tmp_path)
    payload = decode(make_packet()).to_dict()
    payload.update(rssi=-80, received_at=time.time())
    assert c.post("/api/readings", json=payload).status_code == 201

    latest = c.get("/api/latest").get_json()
    assert latest["temperature"] == 30.0
    assert latest["rssi"] == -80
    assert latest["low_battery"] == 1

    rows = c.get("/api/readings?hours=1").get_json()
    assert len(rows) == 1


def test_old_readings_filtered(tmp_path):
    c = client(tmp_path)
    c.post("/api/readings", json={"temperature": 1.0, "received_at": time.time() - 48 * 3600})
    assert c.get("/api/readings?hours=24").get_json() == []


def test_rejects_bad_input(tmp_path):
    c = client(tmp_path)
    assert c.post("/api/readings", data="nope", content_type="application/json").status_code == 400
    assert c.get("/api/readings?hours=abc").status_code == 400


def test_empty_db_and_index(tmp_path):
    c = client(tmp_path)
    assert c.get("/api/latest").get_json() is None
    assert c.get("/").status_code == 200


def test_history_buckets(tmp_path):
    c = client(tmp_path)
    now = time.time()
    for i, temp in enumerate([10.0, 20.0, 30.0]):
        c.post("/api/readings", json={"temperature": temp, "wind_gust_mph": i, "received_at": now - i})
    rows = c.get("/api/history?hours=1&bucket=3600").get_json()
    assert sum(r["n"] for r in rows) == 3
    assert c.get("/api/history?bucket=x").status_code == 400


def test_serves_dashboard_assets(tmp_path):
    c = client(tmp_path)
    assert b"live-data.js" in c.get("/").data
    assert c.get("/js/live-data.js").status_code == 200
    assert c.get("/styles.css").status_code == 200
