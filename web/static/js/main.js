(function () {
  "use strict";

  var BLUE = "#4fa8e0";
  var ORANGE = "#ff7a59";
  var PURPLE = "#a979e0";
  var YELLOW = "#f2c94c";
  var VIOLET = "#d47be8";
  var WATER_ORANGE = "#f2a65a";   // same colors the tide card uses for water
  var TEAL = "#35d0b5";
  var MM_PER_FT = 304.8;

  var REFRESH_MINUTES = 5;  // reload the page to pick up new station readings

  WeatherData.load().then(build);
  setTimeout(function () { location.reload(); }, REFRESH_MINUTES * 60 * 1000);

  // "–" for a reading the station hasn't sent (e.g. a sensor not plugged in).
  function show(v, format) {
    return v === null || v === undefined || !isFinite(v) ? "–" : (format ? format(v) : v);
  }

  function thousands(v) { return Math.round(v).toLocaleString(); }

  function uvRisk(i) {
    return i < 3 ? "Low" : i < 6 ? "Moderate" : i < 8 ? "High" : i < 11 ? "Very high" : "Extreme";
  }

  function build() {
  var grid = document.getElementById("dashboard");

  // --- 5-day forecast (left of the map) ---
  grid.appendChild(ForecastCard.create({
    title: "5-day forecast",
    days: WeatherData.forecast()
  }));

  // --- Map (top, two-thirds width) ---
  grid.appendChild(WindyMap.create(WeatherData.map()));

  // --- Temperature ---
  var temp = WeatherData.temperature();
  grid.appendChild(WeatherCard.create({
    title: "Temperature",
    primaryValue: temp.current,
    primaryUnit: "°F",
    primaryLabel: "Temperature",
    secondaryValue: temp.humidity,
    secondaryUnit: "%",
    secondaryLabel: "Humidity",
    series: [
      { data: temp.temp, color: ORANGE },
      { data: temp.humiditySeries, color: BLUE, axis: "right", decimals: 0, suffix: "%" }
    ],
    yMin: "auto",
    rightAxis: { yMin: "auto", decimals: 0, suffix: "%" },
    xLabels: temp.xLabels
  }));

  // --- Wind ---
  var wind = WeatherData.wind();
  grid.appendChild(WeatherCard.create({
    title: "Wind",
    primaryValue: wind.current,
    primaryUnit: "mph",
    primaryLabel: "Wind Speed",
    middleValue: wind.dirText,
    middleUnit: wind.dirDeg + "°",
    middleLabel: "Wind Direction",
    secondaryValue: wind.gust,
    secondaryUnit: "mph",
    secondaryLabel: "Gust",
    series: [{ data: wind.series, color: BLUE }],
    xLabels: wind.xLabels
  }));

  // --- Rain ---
  var rain = WeatherData.rain();
  grid.appendChild(WeatherCard.create({
    title: "Rain",
    primaryValue: rain.rate,
    primaryUnit: "in/h",
    primaryLabel: "Rain Rate",
    secondaryValue: rain.total,
    secondaryUnit: "in",
    secondaryLabel: "Rain Total",
    series: [{ data: rain.series, color: PURPLE }],
    decimals: 2,
    xLabels: rain.xLabels
  }));

  // --- Light ---
  var light = WeatherData.light();
  grid.appendChild(WeatherCard.create({
    title: "Light",
    primaryValue: show(light.lux, thousands),
    primaryUnit: "lux",
    primaryLabel: "Brightness",
    secondaryValue: show(light.max, thousands),
    secondaryUnit: "lux",
    secondaryLabel: "24h peak",
    series: [{ data: light.series, color: YELLOW, decimals: 0 }],
    xLabels: light.xLabels
  }));

  // --- UV ---
  var uv = WeatherData.uv();
  grid.appendChild(WeatherCard.create({
    title: "UV",
    primaryValue: show(uv.index, function (v) { return v.toFixed(1); }),
    primaryUnit: "",
    primaryLabel: "UV Index",
    middleValue: show(uv.index, uvRisk),
    middleUnit: "",
    middleLabel: "Risk",
    secondaryValue: show(uv.max, function (v) { return v.toFixed(1); }),
    secondaryUnit: "",
    secondaryLabel: "24h peak",
    series: [{ data: uv.series, color: VIOLET }],
    decimals: 1,
    xLabels: uv.xLabels
  }));

  // --- Water (temperature + level from the station's water sensors) ---
  var water = WeatherData.water();
  var mountFt = WeatherConfig.tide.sensor && WeatherConfig.tide.sensor.mountHeightFt;
  var hasMount = typeof mountFt === "number" && isFinite(mountFt);
  // With the sensor's mounting height known, show water height; otherwise the raw distance.
  var levelFt = function (mm) { return hasMount ? mountFt - mm / MM_PER_FT : mm / MM_PER_FT; };
  var levelLabel = hasMount ? "Water level" : "Distance to water";
  var hasLevel = water.distanceMm !== null && water.distanceMm !== undefined;
  grid.appendChild(WeatherCard.create({
    title: "Water",
    primaryValue: show(water.tempF, function (v) { return v.toFixed(1); }),
    primaryUnit: "°F",
    primaryLabel: "Water Temperature",
    secondaryValue: hasLevel ? levelFt(water.distanceMm).toFixed(2) : "–",
    secondaryUnit: hasLevel ? "ft" : "",
    secondaryLabel: hasLevel ? levelLabel : levelLabel + " · no sensor",
    series: [
      { data: water.tempSeries, color: WATER_ORANGE },
      { data: water.distanceSeries.map(levelFt), color: TEAL, axis: "right", decimals: 2, suffix: "ft" }
    ],
    yMin: "auto",
    decimals: 1,
    rightAxis: { yMin: "auto", decimals: 1, suffix: "ft" },
    xLabels: water.xLabels
  }));

  // --- Tide (full width) ---
  grid.appendChild(TideCard.create(WeatherConfig.tide));

  // --- Status (full width, bottom) ---
  grid.appendChild(StatusCard.create({
    getStatus: WeatherData.status,
    lowBatteryPct: 20,    // at or below this the battery shows "Low battery"
    staleMinutes: 30      // sensors older than this are flagged as stale
  }));
  }
})();
