/**
 * tide-data.js — loads tide heights from NOAA and from a dedicated sensor.
 *
 * Exposes: TideData.load(cfg, hoursBack, hoursForward) -> Promise<result>
 *
 * result: {
 *   observed:  [{t, v}]            NOAA measured water level (past)
 *   predicted: [{t, v}]            NOAA tide prediction (past and future)
 *   hilo:      [{t, v, type}]      NOAA predicted highs ("H") and lows ("L")
 *   sensor:    [{t, v, temp}]      dedicated sensor readings (past); v is feet or null
 *                                  (temperature only), temp is water °F or null
 *   sensorIsDemo: boolean          true when no sensor URL is configured
 *   errors:    { observed, predicted, hilo, sensor }   message strings
 *   fetchedAt: ms timestamp
 * }
 *
 * Times (t) are epoch milliseconds. Heights (v) are feet.
 */
(function () {
  "use strict";

  var NOAA_URL = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter";
  var HOUR = 3600 * 1000;
  var M_TO_FT = 3.28084;
  var MM_PER_FT = 304.8;

  function pad(n) { return n < 10 ? "0" + n : "" + n; }

  // NOAA wants "yyyyMMdd HH:mm" in the time zone we request (GMT).
  function noaaDate(ms) {
    var d = new Date(ms);
    return d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()) +
           " " + pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes());
  }

  // NOAA returns "yyyy-MM-dd HH:mm" in GMT.
  function parseNoaaTime(t) {
    return Date.parse(t.replace(" ", "T") + ":00Z");
  }

  function query(params) {
    return Object.keys(params).map(function (k) {
      return encodeURIComponent(k) + "=" + encodeURIComponent(params[k]);
    }).join("&");
  }

  function getJson(url) {
    return fetch(url, { cache: "no-store" }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    });
  }

  function noaa(cfg, params) {
    var all = {
      application: "weather_station",
      station: cfg.stationId,
      datum: cfg.datum,
      time_zone: "gmt",
      units: "english",
      format: "json"
    };
    Object.keys(params).forEach(function (k) { all[k] = params[k]; });
    return getJson(NOAA_URL + "?" + query(all)).then(function (json) {
      if (json && json.error) throw new Error(json.error.message || "NOAA returned an error");
      return json;
    });
  }

  function toPoints(list, timeKey, valueKey) {
    return (list || []).map(function (d) {
      return { t: parseNoaaTime(d[timeKey]), v: parseFloat(d[valueKey]), type: d.type };
    }).filter(function (p) { return isFinite(p.t) && isFinite(p.v); });
  }

  function fetchObserved(cfg, from, to) {
    return noaa(cfg, {
      product: "water_level",
      begin_date: noaaDate(from),
      end_date: noaaDate(to)
    }).then(function (json) { return toPoints(json.data, "t", "v"); });
  }

  function fetchPredicted(cfg, from, to) {
    function request(interval) {
      return noaa(cfg, {
        product: "predictions",
        interval: interval,
        begin_date: noaaDate(from),
        end_date: noaaDate(to)
      }).then(function (json) { return toPoints(json.predictions, "t", "v"); });
    }
    // 6-minute predictions match the gauge; hourly is a fallback.
    return request("6").catch(function () { return request("h"); });
  }

  function fetchHilo(cfg, from, to) {
    return noaa(cfg, {
      product: "predictions",
      interval: "hilo",
      begin_date: noaaDate(from),
      end_date: noaaDate(to)
    }).then(function (json) { return toPoints(json.predictions, "t", "v"); });
  }

  // ---- dedicated sensor ----

  function parseSensor(json, sensorCfg) {
    var list = Array.isArray(json) ? json :
      (json && (json.data || json.readings || json.points)) || [];
    var scale = sensorCfg.unit === "m" ? M_TO_FT : 1;
    var offset = sensorCfg.offsetFt || 0;

    return list.map(function (item) {
      var rawT = item.t !== undefined ? item.t :
                 item.time !== undefined ? item.time : item.timestamp;
      var rawV = item.v !== undefined ? item.v :
                 item.height !== undefined ? item.height :
                 item.value !== undefined ? item.value : item.height_ft;
      // A downward-looking distance sensor (the station's VL53L1CX) reports the
      // distance to the water; height = how high the sensor sits - that distance.
      var dist = parseFloat(item.distance_mm);
      if (rawV === undefined && isFinite(dist) && isFinite(sensorCfg.mountHeightFt)) {
        rawV = sensorCfg.mountHeightFt - dist / MM_PER_FT;
        if (sensorCfg.unit === "m") rawV /= M_TO_FT;
      }
      var rawW = item.water_temp !== undefined ? item.water_temp :
                 item.water_temperature !== undefined ? item.water_temperature :
                 item.water_temp_c !== undefined ? item.water_temp_c :
                 item.temp !== undefined ? item.temp : item.temperature;
      var temp = parseFloat(rawW);
      if (isFinite(temp) && sensorCfg.tempUnit === "C") temp = temp * 9 / 5 + 32;
      var t;
      if (typeof rawT === "number") t = rawT < 1e12 ? rawT * 1000 : rawT;
      else t = Date.parse(rawT);
      var v = parseFloat(rawV) * scale + offset;
      // v is null when only the temperature is known (e.g. level sensor unplugged).
      return { t: t, v: isFinite(v) ? v : null, temp: isFinite(temp) ? temp : null };
    }).filter(function (p) { return isFinite(p.t) && (p.v !== null || p.temp !== null); })
      .sort(function (a, b) { return a.t - b.t; });
  }

  function fetchSensor(sensorCfg, from, to) {
    var url = sensorCfg.url;
    var extra = {};
    if (sensorCfg.fromParam) extra[sensorCfg.fromParam] = new Date(from).toISOString();
    if (sensorCfg.toParam) extra[sensorCfg.toParam] = new Date(to).toISOString();
    if (Object.keys(extra).length) {
      url += (url.indexOf("?") === -1 ? "?" : "&") + query(extra);
    }
    return getJson(url).then(function (json) { return parseSensor(json, sensorCfg); });
  }

  // Placeholder readings so the card is useful before a real sensor is wired up.
  function demoSensor(predicted, from, to) {
    var out = [];
    var seed = 11;
    function rand() { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; }

    function baseline(t) {
      if (predicted && predicted.length > 1) {
        for (var i = 1; i < predicted.length; i++) {
          if (predicted[i].t >= t) {
            var a = predicted[i - 1], b = predicted[i];
            var f = (t - a.t) / ((b.t - a.t) || 1);
            return a.v + (b.v - a.v) * f;
          }
        }
        return predicted[predicted.length - 1].v;
      }
      return 1.0 + 0.7 * Math.sin((2 * Math.PI * t) / (12.42 * HOUR));
    }

    for (var t = from; t <= to; t += 10 * 60 * 1000) {
      out.push({
        t: t,
        v: baseline(t) + 0.15 + (rand() - 0.5) * 0.12,
        temp: 61.5 + 1.2 * Math.sin((2 * Math.PI * t) / (24 * HOUR)) + (rand() - 0.5) * 0.2
      });
    }
    return out;
  }

  // ---- public ----

  function settle(promise) {
    return promise.then(
      function (value) { return { ok: true, value: value }; },
      function (err) { return { ok: false, error: err && err.message ? err.message : String(err) }; }
    );
  }

  function load(cfg, hoursBack, hoursForward) {
    var now = Date.now();
    var from = now - hoursBack * HOUR;
    var to = now + hoursForward * HOUR;
    var hasSensor = !!(cfg.sensor && cfg.sensor.url);

    return Promise.all([
      settle(fetchObserved(cfg, from, now)),
      settle(fetchPredicted(cfg, from, to)),
      settle(fetchHilo(cfg, now - 6 * HOUR, to + 6 * HOUR)),
      hasSensor ? settle(fetchSensor(cfg.sensor, from, now)) : Promise.resolve(null)
    ]).then(function (r) {
      var errors = {};
      function take(res, key) {
        if (!res) return [];
        if (res.ok) return res.value;
        errors[key] = res.error;
        return [];
      }
      var observed = take(r[0], "observed");
      var predicted = take(r[1], "predicted");
      var hilo = take(r[2], "hilo");
      var sensor = hasSensor ? take(r[3], "sensor") : demoSensor(predicted, from, now);

      return {
        observed: observed,
        predicted: predicted,
        hilo: hilo,
        sensor: sensor,
        sensorIsDemo: !hasSensor,
        errors: errors,
        fetchedAt: Date.now()
      };
    });
  }

  window.TideData = { load: load, parseSensor: parseSensor };
})();
