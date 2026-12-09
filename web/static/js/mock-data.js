/**
 * mock-data.js — placeholder readings until the weather station feed is wired in.
 * Replace the functions on WeatherData with fetch() calls later; main.js only
 * depends on the returned shapes.
 */
(function () {
  "use strict";

  // Deterministic pseudo-random so charts look the same on every load.
  function rng(seed) {
    var s = seed;
    return function () {
      s = (s * 9301 + 49297) % 233280;
      return s / 233280;
    };
  }

  var HOURS_48 = ["12:00 pm", "08:00 pm", "04:00 am", "12:00 pm", "08:00 pm"];

  function windSeries(points) {
    var rand = rng(42);
    var out = [];
    for (var i = 0; i < points; i++) {
      var base = 1 + Math.sin(i / 6) * 1.5 + rand() * 1.5;
      var gust = rand() > 0.88 ? rand() * 12 : 0;
      out.push(Math.max(0, base + gust));
    }
    return out;
  }

  // Temperature with a daily swing.
  function tempSeries(points) {
    var rand = rng(7);
    var temp = [];
    for (var i = 0; i < points; i++) {
      var daily = Math.sin((i / points) * Math.PI * 4 - 1.2) * 6;
      temp.push(27 + daily + (rand() - 0.5) * 2.5);
    }
    return temp;
  }

  // Humidity tends to fall as the temperature rises.
  function humiditySeries(temps) {
    var rand = rng(21);
    return temps.map(function (t) {
      var h = 70 - (t - 27) * 1.8 + (rand() - 0.5) * 4;
      return Math.max(30, Math.min(100, h));
    });
  }

  var COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                 "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];

  // 0-360 degrees -> 16-point compass text, e.g. 315 -> "NW"
  function compass(deg) {
    return COMPASS[Math.round((((deg % 360) + 360) % 360) / 22.5) % 16];
  }

  // Cumulative rain total: flat, then a short burst.
  function rainSeries(points) {
    var out = [];
    var total = 0;
    for (var i = 0; i < points; i++) {
      if (i > points * 0.55 && i < points * 0.62) total += 0.025;
      out.push(total);
    }
    return out;
  }

  // Two days of a sun-shaped curve (zero at night) scaled to `peak`.
  function daylight(points, peak) {
    var rand = rng(5);
    var out = [];
    for (var i = 0; i < points; i++) {
      var sun = Math.sin((i / points) * Math.PI * 4 - 0.6);
      out.push(sun > 0 ? peak * Math.pow(sun, 1.5) * (0.85 + rand() * 0.15) : 0);
    }
    return out;
  }

  window.WeatherData = {
    compass: compass,
    wind: function () {
      var deg = 315;
      return {
        current: 0,
        gust: 1,
        dirDeg: deg,
        dirText: compass(deg),
        series: windSeries(60),
        xLabels: HOURS_48
      };
    },
    temperature: function () {
      var temps = tempSeries(72);
      return {
        current: 23.9,
        humidity: 69,
        temp: temps,
        humiditySeries: humiditySeries(temps),
        xLabels: HOURS_48
      };
    },
    rain: function () {
      return { rate: 0, total: 0.1, series: rainSeries(60), xLabels: HOURS_48 };
    },
    forecast: function () {
      function inDays(n) {
        var d = new Date();
        d.setHours(12, 0, 0, 0);
        d.setDate(d.getDate() + n);
        return d;
      }
      return [
        { date: inDays(0), condition: "partly-cloudy", high: 34, low: 21, windMph: 8,  windDir: "NW" },
        { date: inDays(1), condition: "rain",          high: 41, low: 33, windMph: 14, windDir: "SW" },
        { date: inDays(2), condition: "sunny",         high: 45, low: 28, windMph: 6,  windDir: "W" },
        { date: inDays(3), condition: "cloudy",        high: 39, low: 30, windMph: 9,  windDir: "NW" },
        { date: inDays(4), condition: "snow",          high: 31, low: 24, windMph: 12, windDir: "N" }
      ];
    },
    // Daylight curve, peaking mid-afternoon.
    light: function () {
      var series = daylight(60, 60000);
      return { lux: 18240, series: series, max: Math.max.apply(null, series), xLabels: HOURS_48 };
    },
    uv: function () {
      var series = daylight(60, 6.5);
      return { index: 4.2, series: series, max: Math.max.apply(null, series), xLabels: HOURS_48 };
    },
    // Water temperature (°F) and the VL53L1CX distance to the water (mm, null if unplugged).
    water: function () {
      var rand = rng(3);
      var temps = [];
      for (var i = 0; i < 60; i++) temps.push(52 + Math.sin(i / 60 * Math.PI * 4 - 1.5) + (rand() - 0.5) * 0.3);
      return { tempF: 52.4, distanceMm: null, tempSeries: temps, distanceSeries: [], xLabels: HOURS_48 };
    },
    // Station health. Replace with a fetch() to your station when it's ready.
    // lastUpdate: when the sensors last reported (ms since epoch)
    // batteryPct: 0-100, or null if unknown
    status: function () {
      var step = 5 * 60 * 1000; // the mock station "reports" every 5 minutes
      return {
        lastUpdate: Math.floor((Date.now() - 60 * 1000) / step) * step,
        batteryPct: 78
      };
    },
    map: function () {
      // Center the Windy map on the contiguous US until a station location is set.
      return { lat: 39.0, lon: -98.0, zoom: 4 };
    }
  };
})();
