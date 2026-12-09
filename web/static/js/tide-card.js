/**
 * tide-card.js — tide height chart: NOAA observed + predicted, plus a dedicated sensor.
 *
 * Exposes: TideCard.create(cfg) -> HTMLElement   (cfg = WeatherConfig.tide)
 * Needs TideData (tide-data.js).
 */
(function () {
  "use strict";

  var SVG_NS = "http://www.w3.org/2000/svg";
  var HOUR = 3600 * 1000;
  var FUTURE_HOURS = 24;
  var CHART_HEIGHT = 260;
  var MARGIN = { top: 14, right: 12, bottom: 28, left: 42 };

  var RANGES = [
    { label: "24h", hours: 24 },
    { label: "48h", hours: 48 },
    { label: "7d", hours: 168 }
  ];

  var COLORS = { observed: "#4fa8e0", predicted: "#8b93a1", sensor: "#35d0b5", waterTemp: "#f2a65a" };
  var GAP_MS = 40 * 60 * 1000; // break a line if readings are further apart than this

  function html(tag, className, text) {
    var e = document.createElement(tag);
    if (className) e.className = className;
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function svg(tag, attrs) {
    var e = document.createElementNS(SVG_NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }

  function clock(ms) {
    return new Date(ms).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  }

  function niceTicks(min, max, target) {
    var span = (max - min) || 1;
    var raw = span / target;
    var mag = Math.pow(10, Math.floor(Math.log10(raw)));
    var norm = raw / mag;
    var step = (norm < 1.5 ? 1 : norm < 3 ? 2 : norm < 7 ? 5 : 10) * mag;
    var start = Math.floor(min / step) * step;
    var end = Math.ceil(max / step) * step;
    var ticks = [];
    for (var v = start; v <= end + step / 2; v += step) ticks.push(v);
    return {
      ticks: ticks,
      min: start,
      max: end,
      decimals: Math.max(0, -Math.floor(Math.log10(step)))
    };
  }

  function create(cfg) {
    var sensorLabel = (cfg.sensor && cfg.sensor.label) || "Sensor";
    var state = {
      rangeHours: 24,
      visible: { observed: true, predicted: true, sensor: true },
      data: null,
      loading: true,
      token: 0
    };

    // ---- DOM ----
    var card = html("section", "card tide-card");
    card.appendChild(html("h2", "card-title", "Tide · " + cfg.stationName));

    var row = html("div", "stats-row");
    var primary = html("div", "stat-primary");
    var primaryValue = html("div", "value", "–");
    var primaryLabel = html("div", "stat-label", "Current height");
    primary.appendChild(primaryValue);
    primary.appendChild(primaryLabel);
    var secondary = html("div", "stat-secondary");
    var secondaryValue = html("div", "value", "–");
    var secondaryLabel = html("div", "stat-label", "Next high or low");
    secondary.appendChild(secondaryValue);
    secondary.appendChild(secondaryLabel);
    // Water temperature sits right next to the current height, same format.
    var waterTemp = html("div", "stat-primary");
    var waterTempValue = html("div", "value", "–");
    var waterTempLabel = html("div", "stat-label", "Water temperature");
    waterTemp.appendChild(waterTempValue);
    waterTemp.appendChild(waterTempLabel);
    var group = html("div", "stat-group");
    group.appendChild(primary);
    group.appendChild(waterTemp);
    row.appendChild(group);
    row.appendChild(secondary);
    card.appendChild(row);

    var controls = html("div", "tide-controls");
    var rangeGroup = html("div", "chip-group");
    rangeGroup.setAttribute("role", "group");
    rangeGroup.setAttribute("aria-label", "Time range");
    var legendGroup = html("div", "chip-group");
    legendGroup.setAttribute("role", "group");
    legendGroup.setAttribute("aria-label", "Data sources");
    controls.appendChild(rangeGroup);
    controls.appendChild(legendGroup);
    card.appendChild(controls);

    var chartWrap = html("div", "tide-chart");
    var chart = svg("svg", { class: "tide-svg" });
    chartWrap.appendChild(chart);
    card.appendChild(chartWrap);

    var statusLine = html("div", "tide-status");
    var notes = html("div", "tide-notes");
    card.appendChild(statusLine);
    card.appendChild(notes);

    // ---- controls ----
    var rangeButtons = RANGES.map(function (r) {
      var b = html("button", "chip", r.label);
      b.type = "button";
      b.setAttribute("aria-pressed", String(r.hours === state.rangeHours));
      b.addEventListener("click", function () {
        state.rangeHours = r.hours;
        rangeButtons.forEach(function (rb, i) {
          rb.setAttribute("aria-pressed", String(RANGES[i].hours === state.rangeHours));
        });
        refresh();
      });
      rangeGroup.appendChild(b);
      return b;
    });

    var legendDefs = [
      { key: "observed", label: "NOAA measured" },
      { key: "predicted", label: "NOAA predicted" },
      { key: "sensor", label: sensorLabel }
    ];
    var legendButtons = {};
    legendDefs.forEach(function (def) {
      var b = html("button", "chip legend-chip");
      b.type = "button";
      b.setAttribute("aria-pressed", "true");
      var swatch = html("span", "swatch" + (def.key === "predicted" ? " dashed" : ""));
      swatch.style.setProperty("--swatch", COLORS[def.key]);
      b.appendChild(swatch);
      b.appendChild(document.createTextNode(def.label));
      b.addEventListener("click", function () {
        state.visible[def.key] = !state.visible[def.key];
        b.setAttribute("aria-pressed", String(state.visible[def.key]));
        draw();
      });
      legendGroup.appendChild(b);
      legendButtons[def.key] = b;
    });

    // ---- data helpers ----
    function seriesList() {
      var d = state.data || {};
      var sensorName = sensorLabel + (d.sensorIsDemo ? " (demo)" : "");
      return [
        { key: "predicted", label: "NOAA predicted", color: COLORS.predicted, points: d.predicted || [], dash: "5 4", width: 1.5, gap: 0 },
        { key: "observed", label: "NOAA measured", color: COLORS.observed, points: d.observed || [], dash: "", width: 2, gap: GAP_MS },
        { key: "sensor", label: sensorName, color: COLORS.sensor, points: sensorHeights(d), dash: "", width: 2, gap: GAP_MS }
      ];
    }

    // Sensor readings that include a height (some carry only a water temperature).
    function sensorHeights(d) {
      return (d.sensor || []).filter(function (p) { return p.v !== null; });
    }

    function latestAtOrBefore(points, t) {
      var best = null;
      for (var i = 0; i < points.length; i++) {
        if (points[i].t <= t) best = points[i]; else break;
      }
      return best;
    }

    function setStat(el, valueText, unit, color) {
      el.textContent = "";
      el.appendChild(document.createTextNode(valueText));
      if (unit) el.appendChild(html("span", "unit", unit));
      el.style.color = color || "";
    }

    function updateStats() {
      var d = state.data;
      if (!d) return;
      var now = Date.now();

      var cur = latestAtOrBefore(sensorHeights(d), now);
      var curColor = COLORS.sensor;
      var curSource = sensorLabel + (d.sensorIsDemo ? " (demo)" : "");
      if (!cur || now - cur.t > 3 * HOUR) {
        cur = latestAtOrBefore(d.observed, now);
        curColor = COLORS.observed;
        curSource = "NOAA";
      }
      if (cur) {
        setStat(primaryValue, cur.v.toFixed(2), "ft", curColor);
        primaryLabel.textContent = "Current height · " + curSource + " " + clock(cur.t);
      } else {
        setStat(primaryValue, "–", "", "");
        primaryLabel.textContent = "Current height unavailable";
      }

      // Water temperature: latest sensor reading that includes one.
      var wt = null;
      for (var j = d.sensor.length - 1; j >= 0; j--) {
        if (d.sensor[j].t <= now && d.sensor[j].temp !== null && d.sensor[j].temp !== undefined) {
          wt = d.sensor[j];
          break;
        }
      }
      var sensorName = sensorLabel + (d.sensorIsDemo ? " (demo)" : "");
      if (wt && now - wt.t <= 3 * HOUR) {
        setStat(waterTempValue, wt.temp.toFixed(1), "°F", COLORS.waterTemp);
        waterTempLabel.textContent = "Water temp · " + sensorName + " " + clock(wt.t);
      } else {
        setStat(waterTempValue, "–", "", "");
        waterTempLabel.textContent = "Water temp · no recent sensor reading";
      }

      var next = null;
      for (var i = 0; i < d.hilo.length; i++) {
        if (d.hilo[i].t > now) { next = d.hilo[i]; break; }
      }
      if (next) {
        var isHigh = next.type === "H";
        setStat(secondaryValue, next.v.toFixed(2), isHigh ? "ft high" : "ft low", "");
        secondaryLabel.textContent = "Next " + (isHigh ? "high" : "low") + " · " + clock(next.t);
      } else {
        setStat(secondaryValue, "–", "", "");
        secondaryLabel.textContent = "Next high or low";
      }
    }

    function updateStatus() {
      var d = state.data;
      statusLine.textContent = "";
      notes.textContent = "";
      var parts = ["NOAA station " + cfg.stationId, "feet above " + cfg.datum];
      if (state.loading && !d) parts.push("loading…");
      else if (d) parts.push("updated " + clock(d.fetchedAt));
      statusLine.textContent = parts.join(" · ");
      if (!d) return;

      var labels = {
        observed: "NOAA measured heights",
        predicted: "NOAA predicted heights",
        hilo: "NOAA high/low times",
        sensor: sensorLabel
      };
      Object.keys(d.errors).forEach(function (k) {
        notes.appendChild(html("div", "tide-note warn", "Couldn't load " + labels[k] + " (" + d.errors[k] + ")."));
      });
      if (d.sensorIsDemo) {
        notes.appendChild(html("div", "tide-note", "The sensor line is demo data. Set sensor.url in js/config.js to use your own sensor."));
      }
    }

    // ---- drawing ----
    function draw() {
      var w = Math.max(chartWrap.clientWidth, 280);
      var h = CHART_HEIGHT;
      var now = Date.now();
      var t0 = now - state.rangeHours * HOUR;
      var t1 = now + FUTURE_HOURS * HOUR;

      while (chart.firstChild) chart.removeChild(chart.firstChild);
      chart.setAttribute("viewBox", "0 0 " + w + " " + h);
      chart.setAttribute("width", "100%");
      chart.setAttribute("height", h);

      var plotW = w - MARGIN.left - MARGIN.right;
      var plotH = h - MARGIN.top - MARGIN.bottom;

      var shown = seriesList().filter(function (s) { return state.visible[s.key]; })
        .map(function (s) {
          return {
            key: s.key, label: s.label, color: s.color, dash: s.dash, width: s.width, gap: s.gap,
            points: s.points.filter(function (p) { return p.t >= t0 && p.t <= t1; })
          };
        });
      var withData = shown.filter(function (s) { return s.points.length; });

      if (!withData.length) {
        var msg = svg("text", { class: "tide-empty", x: w / 2, y: h / 2, "text-anchor": "middle" });
        msg.textContent = state.loading ? "Loading tide data…" : "No tide data to show";
        chart.appendChild(msg);
        return;
      }

      var lo = Infinity, hi = -Infinity;
      withData.forEach(function (s) {
        s.points.forEach(function (p) { if (p.v < lo) lo = p.v; if (p.v > hi) hi = p.v; });
      });
      var pad = (hi - lo || 1) * 0.08;
      var ticks = niceTicks(lo - pad, hi + pad, 4);

      function x(t) { return MARGIN.left + ((t - t0) / (t1 - t0)) * plotW; }
      function y(v) { return MARGIN.top + plotH - ((v - ticks.min) / (ticks.max - ticks.min)) * plotH; }

      // y grid + labels
      ticks.ticks.forEach(function (v) {
        chart.appendChild(svg("line", { class: "grid-line", x1: MARGIN.left, x2: w - MARGIN.right, y1: y(v), y2: y(v) }));
        var lab = svg("text", { class: "axis-text", x: MARGIN.left - 8, y: y(v) + 4, "text-anchor": "end" });
        lab.textContent = v.toFixed(ticks.decimals);
        chart.appendChild(lab);
      });

      // x grid + labels at local clock boundaries
      var spanHours = (t1 - t0) / HOUR;
      var stepHours = spanHours <= 60 ? 6 : spanHours <= 120 ? 12 : 24;
      var d = new Date(t0);
      d.setHours(0, 0, 0, 0);
      while (d.getTime() <= t1) {
        var tt = d.getTime();
        if (tt >= t0) {
          chart.appendChild(svg("line", { class: "grid-line vertical", x1: x(tt), x2: x(tt), y1: MARGIN.top, y2: MARGIN.top + plotH }));
          var text;
          if (d.getHours() === 0) {
            text = d.toLocaleDateString([], stepHours === 24 ? { weekday: "short", day: "numeric" } : { weekday: "short" });
          } else {
            text = d.toLocaleTimeString([], { hour: "numeric" });
          }
          var xl = svg("text", { class: "axis-text", x: x(tt), y: h - 8, "text-anchor": "middle" });
          xl.textContent = text;
          chart.appendChild(xl);
        }
        d = new Date(d.getTime());
        d.setHours(d.getHours() + stepHours);
      }

      // now marker
      chart.appendChild(svg("line", { class: "now-line", x1: x(now), x2: x(now), y1: MARGIN.top, y2: MARGIN.top + plotH }));
      var nowLabel = svg("text", { class: "now-text", x: x(now) + 5, y: MARGIN.top + 11 });
      nowLabel.textContent = "Now";
      chart.appendChild(nowLabel);

      // series
      withData.forEach(function (s) {
        var dAttr = "";
        var prev = null;
        s.points.forEach(function (p) {
          var cmd = (prev === null || (s.gap && p.t - prev > s.gap)) ? "M" : "L";
          dAttr += cmd + x(p.t).toFixed(1) + " " + y(p.v).toFixed(1) + " ";
          prev = p.t;
        });
        var path = svg("path", { d: dAttr, fill: "none", stroke: s.color, "stroke-width": s.width, "stroke-linejoin": "round", "stroke-linecap": "round" });
        if (s.dash) path.setAttribute("stroke-dasharray", s.dash);
        chart.appendChild(path);
      });

      // hover layer
      var guide = svg("line", { class: "hover-guide", y1: MARGIN.top, y2: MARGIN.top + plotH, style: "display:none" });
      var tip = svg("g", { class: "tide-tip", style: "display:none" });
      var tipBg = svg("rect", { rx: 6, ry: 6 });
      tip.appendChild(tipBg);
      var dots = withData.map(function (s) {
        var dot = svg("circle", { class: "hover-dot", r: 4.5, fill: s.color, style: "display:none" });
        return dot;
      });
      chart.appendChild(guide);
      dots.forEach(function (dot) { chart.appendChild(dot); });
      chart.appendChild(tip);

      var overlay = svg("rect", { x: MARGIN.left, y: MARGIN.top, width: plotW, height: plotH, fill: "transparent" });
      chart.appendChild(overlay);

      function nearest(points, t, tolerance) {
        var best = null, bestDist = Infinity;
        for (var i = 0; i < points.length; i++) {
          var dist = Math.abs(points[i].t - t);
          if (dist < bestDist) { bestDist = dist; best = points[i]; }
        }
        return best && bestDist <= tolerance ? best : null;
      }

      function hideHover() {
        guide.style.display = "none";
        tip.style.display = "none";
        dots.forEach(function (dot) { dot.style.display = "none"; });
      }

      function onMove(e) {
        var box = chart.getBoundingClientRect();
        var mx = (e.clientX - box.left) * (w / box.width);
        var t = t0 + ((mx - MARGIN.left) / plotW) * (t1 - t0);
        var found = [];
        withData.forEach(function (s, i) {
          var p = nearest(s.points, t, s.key === "predicted" ? 15 * 60 * 1000 : 30 * 60 * 1000);
          if (p) found.push({ s: s, p: p, i: i });
        });
        if (!found.length) { hideHover(); return; }

        var gx = x(found[0].p.t);
        guide.setAttribute("x1", gx);
        guide.setAttribute("x2", gx);
        guide.style.display = "";
        dots.forEach(function (dot) { dot.style.display = "none"; });
        found.forEach(function (f) {
          dots[f.i].setAttribute("cx", x(f.p.t));
          dots[f.i].setAttribute("cy", y(f.p.v));
          dots[f.i].style.display = "";
        });

        // tooltip
        while (tip.childNodes.length > 1) tip.removeChild(tip.lastChild);
        var header = svg("text", { class: "tip-head", x: 10, y: 18 });
        header.textContent = new Date(found[0].p.t).toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" });
        tip.appendChild(header);
        found.forEach(function (f, k) {
          var line = svg("text", { class: "tip-row", x: 10, y: 38 + k * 18, fill: f.s.color });
          line.textContent = f.s.label + "  " + f.p.v.toFixed(2) + " ft";
          tip.appendChild(line);
        });
        var tipW = 190, tipH = 28 + found.length * 18 + 4;
        tipBg.setAttribute("width", tipW);
        tipBg.setAttribute("height", tipH);
        var tx = gx + 14 + tipW > w - 4 ? gx - 14 - tipW : gx + 14;
        tip.setAttribute("transform", "translate(" + Math.max(4, tx) + " " + (MARGIN.top + 6) + ")");
        tip.style.display = "";
      }

      overlay.addEventListener("pointermove", onMove);
      overlay.addEventListener("pointerdown", onMove);
      overlay.addEventListener("pointerleave", hideHover);
    }

    // ---- loading ----
    function refresh() {
      var token = ++state.token;
      state.loading = true;
      updateStatus();
      draw();
      TideData.load(cfg, state.rangeHours, FUTURE_HOURS).then(function (data) {
        if (token !== state.token) return; // a newer request replaced this one
        state.data = data;
        state.loading = false;
        updateStats();
        updateStatus();
        draw();
      });
    }

    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(function () { if (state.data || state.loading) draw(); }).observe(chartWrap);
    } else {
      window.addEventListener("resize", draw);
    }

    refresh();
    setInterval(refresh, (cfg.refreshMinutes || 6) * 60 * 1000);

    return card;
  }

  window.TideCard = { create: create };
})();
