"""Weather station web app: stores readings in SQLite and serves a dashboard.

Run:
    pip install -r requirements.txt
    python3 app.py            # http://<pi-address>:5000

API:
    POST /api/readings        JSON reading from receiver_service.py
    GET  /api/readings?hours=24   readings from the last N hours (max 720)
    GET  /api/latest          most recent reading
    GET  /api/history?hours=48&bucket=600
                              readings averaged into time buckets (seconds), for charts
    GET  /api/water?from=ISO&to=ISO
                              water temperature and distance in 5-minute averages,
                              in the format the tide card's sensor line reads
    GET  /                    the dashboard in static/
"""

import os
import sqlite3
import time
from datetime import datetime

from flask import Flask, g, jsonify, request

DB_PATH = os.environ.get("WEATHER_DB", os.path.join(os.path.dirname(__file__), "weather.db"))

FIELDS = [
    "station_id", "low_battery", "wind_avg_mph", "wind_gust_mph", "wind_direction_deg",
    "rain_in", "temperature", "humidity", "light", "uv", "rssi", "raw_hex",
    "lux", "uv_index", "water_temp_c", "water_distance_mm",
]

# Columns added after the first release; created on start-up if missing.
ADDED_COLUMNS = {
    "lux": "REAL",
    "uv_index": "REAL",
    "water_temp_c": "REAL",
    "water_distance_mm": "INTEGER",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    received_at REAL NOT NULL,
    station_id INTEGER,
    low_battery INTEGER,
    wind_avg_mph REAL,
    wind_gust_mph REAL,
    wind_direction_deg INTEGER,
    rain_in REAL,
    temperature REAL,
    humidity INTEGER,
    light INTEGER,
    uv INTEGER,
    rssi INTEGER,
    raw_hex TEXT,
    lux REAL,
    uv_index REAL,
    water_temp_c REAL,
    water_distance_mm INTEGER
);
CREATE INDEX IF NOT EXISTS idx_readings_time ON readings(received_at);
"""


def create_app(db_path=DB_PATH):
    # Serve the dashboard files from static/ at the site root (styles.css, js/...).
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.config["DB_PATH"] = db_path

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    with app.app_context():
        db().executescript(SCHEMA)
        have = {row["name"] for row in db().execute("PRAGMA table_info(readings)")}
        for column, kind in ADDED_COLUMNS.items():
            if column not in have:
                db().execute(f"ALTER TABLE readings ADD COLUMN {column} {kind}")
        db().commit()

    @app.route("/api/readings", methods=["POST"])
    def add_reading():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="expected a JSON object"), 400
        received_at = float(data.get("received_at") or time.time())
        values = [data.get(f) for f in FIELDS]
        db().execute(
            f"INSERT INTO readings (received_at, {', '.join(FIELDS)}) "
            f"VALUES (?, {', '.join('?' for _ in FIELDS)})",
            [received_at, *values],
        )
        db().commit()
        return jsonify(ok=True), 201

    @app.route("/api/readings")
    def list_readings():
        try:
            hours = min(max(float(request.args.get("hours", 24)), 0), 720)
        except ValueError:
            return jsonify(error="hours must be a number"), 400
        since = time.time() - hours * 3600
        rows = db().execute(
            "SELECT * FROM readings WHERE received_at >= ? ORDER BY received_at", (since,)
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.route("/api/latest")
    def latest():
        row = db().execute("SELECT * FROM readings ORDER BY received_at DESC LIMIT 1").fetchone()
        return jsonify(dict(row) if row else None)

    @app.route("/api/history")
    def history():
        try:
            hours = min(max(float(request.args.get("hours", 48)), 0), 720)
            bucket = min(max(int(request.args.get("bucket", 600)), 16), 86400)
        except ValueError:
            return jsonify(error="hours and bucket must be numbers"), 400
        since = time.time() - hours * 3600
        rows = db().execute(
            """
            SELECT CAST(received_at / :b AS INTEGER) * :b AS t,
                   AVG(temperature) AS temperature,
                   AVG(humidity) AS humidity,
                   AVG(wind_avg_mph) AS wind_avg_mph,
                   MAX(wind_gust_mph) AS wind_gust_mph,
                   MAX(rain_in) AS rain_in,
                   AVG(lux) AS lux,
                   AVG(uv_index) AS uv_index,
                   AVG(water_temp_c) AS water_temp_c,
                   AVG(water_distance_mm) AS water_distance_mm,
                   COUNT(*) AS n
            FROM readings WHERE received_at >= :since
            GROUP BY t ORDER BY t
            """,
            {"b": bucket, "since": since},
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    def epoch(value, default):
        if not value:
            return default
        try:
            return float(value)
        except ValueError:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()

    @app.route("/api/water")
    def water():
        now = time.time()
        try:
            end = epoch(request.args.get("to"), now)
            start = max(epoch(request.args.get("from"), end - 24 * 3600), end - 720 * 3600)
        except ValueError:
            return jsonify(error="from and to must be ISO times or epoch seconds"), 400
        rows = db().execute(
            """
            SELECT CAST(received_at / 300 AS INTEGER) * 300 AS t,
                   AVG(water_temp_c) AS water_temp_c,
                   AVG(water_distance_mm) AS distance_mm
            FROM readings
            WHERE received_at >= ? AND received_at <= ?
              AND (water_temp_c IS NOT NULL OR water_distance_mm IS NOT NULL)
            GROUP BY CAST(received_at / 300 AS INTEGER) ORDER BY t
            """,
            (start, end),
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.route("/")
    def index():
        return app.send_static_file("index.html")

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
