/**
 * forecast-card.js — multi-day forecast card with weather icons, plain JavaScript.
 *
 * Exposes: ForecastCard.create({ title, days }) -> HTMLElement
 *
 * days: [{
 *   date:      Date,
 *   condition: "sunny" | "partly-cloudy" | "cloudy" | "rain" | "storm" | "snow" | "fog",
 *   high:      number (°F),
 *   low:       number (°F),
 *   windMph:   number,
 *   windDir:   string, e.g. "NW"
 * }]
 */
(function () {
  "use strict";

  var SUN = "#ffc933";
  var CLOUD = "#b9c2d0";
  var CLOUD_DARK = "#8a94a6";
  var RAIN = "#4fa8e0";
  var BOLT = "#ffd34d";
  var SNOW = "#e8f1fa";

  // --- icon building blocks (56x56 viewBox) ---
  function cloud(fill, transform) {
    return '<g fill="' + fill + '"' + (transform ? ' transform="' + transform + '"' : "") + ">" +
      '<circle cx="21" cy="33" r="7"/><circle cx="30" cy="28" r="10"/>' +
      '<circle cx="40" cy="34" r="6"/><rect x="21" y="33" width="19" height="7"/></g>';
  }

  function sun(cx, cy, r, rayLen) {
    var rays = "";
    for (var i = 0; i < 8; i++) {
      var a = (Math.PI / 4) * i;
      var x1 = cx + Math.cos(a) * (r + 3);
      var y1 = cy + Math.sin(a) * (r + 3);
      var x2 = cx + Math.cos(a) * (r + 3 + rayLen);
      var y2 = cy + Math.sin(a) * (r + 3 + rayLen);
      rays += '<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) +
              '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '"/>';
    }
    return '<g stroke="' + SUN + '" stroke-width="2.5" stroke-linecap="round">' + rays + "</g>" +
           '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + SUN + '"/>';
  }

  function drops(color) {
    var out = '<g stroke="' + color + '" stroke-width="2.5" stroke-linecap="round">';
    [[24, 44], [32, 44], [40, 44]].forEach(function (p) {
      out += '<line x1="' + p[0] + '" y1="' + p[1] + '" x2="' + (p[0] - 3) + '" y2="' + (p[1] + 7) + '"/>';
    });
    return out + "</g>";
  }

  var ICONS = {
    "sunny": sun(28, 28, 10, 5),
    "partly-cloudy": sun(21, 21, 8, 4) + cloud(CLOUD, "translate(3 3)"),
    "cloudy": cloud(CLOUD_DARK, "translate(-3 -4)") + cloud(CLOUD, "translate(4 3)"),
    "rain": cloud(CLOUD, "translate(0 -6)") + drops(RAIN),
    "storm": cloud(CLOUD_DARK, "translate(0 -6)") +
      '<polygon points="31,38 25,48 30,48 27,56 37,44 32,44 35,38" fill="' + BOLT + '"/>',
    "snow": cloud(CLOUD, "translate(0 -6)") +
      '<g fill="' + SNOW + '"><circle cx="23" cy="46" r="2.3"/><circle cx="31" cy="49" r="2.3"/><circle cx="39" cy="46" r="2.3"/></g>',
    "fog": cloud(CLOUD, "translate(0 -8)") +
      '<g stroke="' + CLOUD + '" stroke-width="2.5" stroke-linecap="round">' +
      '<line x1="14" y1="42" x2="42" y2="42"/><line x1="18" y1="48" x2="46" y2="48"/></g>'
  };

  var LABELS = {
    "sunny": "Sunny",
    "partly-cloudy": "Partly cloudy",
    "cloudy": "Cloudy",
    "rain": "Rain",
    "storm": "Thunderstorms",
    "snow": "Snow",
    "fog": "Fog"
  };

  function el(tag, className, text) {
    var e = document.createElement(tag);
    if (className) e.className = className;
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function iconEl(condition) {
    var wrap = el("span", "fc-icon");
    var label = LABELS[condition] || "Weather";
    wrap.setAttribute("role", "img");
    wrap.setAttribute("aria-label", label);
    wrap.innerHTML = '<svg viewBox="7 7 44 46" width="46" height="46" aria-hidden="true">' +
      (ICONS[condition] || ICONS.cloudy) + "</svg>";
    return wrap;
  }

  function dayRow(day, index) {
    var row = el("li", "fc-day");

    var name = el("div", "fc-name");
    var weekday = day.date.toLocaleDateString("en-US", { weekday: "long" });
    name.appendChild(el("div", "fc-weekday", weekday));
    name.appendChild(el("div", "fc-condition", LABELS[day.condition] || ""));
    row.appendChild(name);

    row.appendChild(iconEl(day.condition));

    var temps = el("div", "fc-temps");
    temps.appendChild(el("span", "fc-high", Math.round(day.high) + "°"));
    temps.appendChild(el("span", "fc-low", Math.round(day.low) + "°"));
    var tempLabel = el("div", "fc-sub", "High / low");
    var tempWrap = el("div", "fc-col");
    tempWrap.appendChild(temps);
    tempWrap.appendChild(tempLabel);
    row.appendChild(tempWrap);

    var windWrap = el("div", "fc-col fc-wind");
    windWrap.appendChild(el("div", "fc-wind-speed", Math.round(day.windMph) + " mph"));
    windWrap.appendChild(el("div", "fc-sub", "Wind " + day.windDir));
    row.appendChild(windWrap);

    return row;
  }

  function create(opts) {
    var card = el("section", "card forecast-card");
    card.appendChild(el("h2", "card-title", opts.title || "Forecast"));
    var list = el("ul", "fc-list");
    (opts.days || []).forEach(function (d, i) { list.appendChild(dayRow(d, i)); });
    card.appendChild(list);
    return card;
  }

  window.ForecastCard = { create: create };
})();
