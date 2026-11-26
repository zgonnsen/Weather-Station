(function () {
  "use strict";

  var BLUE = "#4fa8e0";
  var ORANGE = "#ff7a59";
  var PURPLE = "#a979e0";

  var REFRESH_MINUTES = 5;  // reload the page to pick up new station readings

  WeatherData.load().then(build);
  setTimeout(function () { location.reload(); }, REFRESH_MINUTES * 60 * 1000);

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
