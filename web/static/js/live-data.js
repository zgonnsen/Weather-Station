/**
 * live-data.js — replaces the mock sensor readings with data from the station.
 *
 * Load after mock-data.js and before main.js. WeatherData.load() fetches the
 * latest reading and 48 hours of history from the web app's API, then swaps
 * the wind, temperature, rain, light, UV, water and status functions for real ones. Forecast and
 * map stay on the mock data (they come from other sources).
 *
 * If the API can't be reached or has no readings yet (for example when you
 * open index.html straight from disk), the mock data is kept so the page
 * still renders.
 */
(function () {
  "use strict";

  var HISTORY_HOURS = 48;
  var BUCKET_SECONDS = 600;   // 10-minute averages -> 288 points over 48 h
  var LABEL_COUNT = 5;

  var mock = window.WeatherData;

  function getJSON(url) {
    return fetch(url, { cache: "no-store" }).then(function (r) {
      if (!r.ok) throw new Error(url + " -> " + r.status);
      return r.json();
    });
  }

  function round(v, d) {
    var m = Math.pow(10, d);
    return Math.round(v * m) / m;
  }

  // Evenly spaced time labels across the history window, e.g. "08:00 pm".
  function xLabels(rows) {
    if (!rows.length) return [];
    var first = rows[0].t * 1000;
    var last = rows[rows.length - 1].t * 1000;
    var out = [];
    for (var i = 0; i < LABEL_COUNT; i++) {
      var t = first + ((last - first) * i) / (LABEL_COUNT - 1);
      out.push(new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }).toLowerCase());
    }
    return out;
  }

  // Rain since the start of the window. The station reports a running total,
  // so a drop means the counter reset; count from the new value after that.
  function rainSince(rows) {
    var out = [];
    var total = 0;
    var prev = null;
    rows.forEach(function (r) {
      if (r.rain_in === null) { out.push(total); return; }
      if (prev !== null) total += r.rain_in >= prev ? r.rain_in - prev : r.rain_in;
      prev = r.rain_in;
      out.push(total);
    });
    return out;
  }

  // Rain over the last `hours` of the series (rows are BUCKET_SECONDS apart).
  function rainOver(series, hours) {
    if (!series.length) return 0;
    var back = Math.round((hours * 3600) / BUCKET_SECONDS);
    var start = series[Math.max(0, series.length - 1 - back)];
    return series[series.length - 1] - start;
  }

  // Rounded value, or null when the station hasn't reported it (sensor missing).
  function num(v, d) {
    return v === null || v === undefined ? null : round(v, d);
  }

  // Highest value over the last `hours` of the history, or null.
  function seriesMax(rows, key, hours) {
    var since = Date.now() / 1000 - hours * 3600;
    var best = null;
    rows.forEach(function (r) {
      if (r.t >= since && r[key] !== null && (best === null || r[key] > best)) best = r[key];
    });
    return best;
  }

  function useLive(latest, rows) {
    var labels = xLabels(rows);
    var rain = rainSince(rows);
    var pick = function (key) {
      return rows.map(function (r) { return r[key]; }).filter(function (v) { return v !== null; });
    };

    window.WeatherData = Object.assign({}, mock, {
      wind: function () {
        var deg = latest.wind_direction_deg;
        return {
          current: round(latest.wind_avg_mph, 1),
          gust: round(latest.wind_gust_mph, 1),
          dirDeg: deg,
          dirText: mock.compass(deg),
          series: pick("wind_avg_mph"),
          xLabels: labels
        };
      },
      temperature: function () {
        return {
          current: round(latest.temperature, 1),
          humidity: latest.humidity,
          temp: pick("temperature"),
          humiditySeries: pick("humidity"),
          xLabels: labels
        };
      },
      rain: function () {
        return {
          rate: round(rainOver(rain, 1), 2),     // inches in the last hour
          total: round(rainOver(rain, 24), 2),   // inches in the last 24 hours
          series: rain,
          xLabels: labels
        };
      },
      light: function () {
        return {
          lux: num(latest.lux, 0),
          series: pick("lux"),
          max: seriesMax(rows, "lux", 24),
          xLabels: labels
        };
      },
      uv: function () {
        return {
          index: num(latest.uv_index, 1),
          series: pick("uv_index"),
          max: seriesMax(rows, "uv_index", 24),
          xLabels: labels
        };
      },
      water: function () {
        return {
          tempF: latest.water_temp_c === null ? null : round(latest.water_temp_c * 9 / 5 + 32, 1),
          distanceMm: latest.water_distance_mm,
          tempSeries: pick("water_temp_c").map(function (c) { return c * 9 / 5 + 32; }),
          distanceSeries: pick("water_distance_mm"),
          xLabels: labels
        };
      },
      status: function () {
        return getJSON("/api/latest").then(function (r) {
          if (!r) return { lastUpdate: NaN, batteryPct: null };
          // The station only sends a low-battery flag, not a percentage.
          return { lastUpdate: r.received_at * 1000, batteryPct: r.low_battery ? 0 : 100 };
        });
      }
    });
  }

  mock.load = function () {
    return Promise.all([
      getJSON("/api/latest"),
      getJSON("/api/history?hours=" + HISTORY_HOURS + "&bucket=" + BUCKET_SECONDS)
    ]).then(function (res) {
      if (res[0] && res[1].length) useLive(res[0], res[1]);
    }).catch(function (err) {
      console.warn("Live data unavailable, showing demo data:", err);
    });
  };
})();
