/**
 * chart-card.js — reusable stat + line chart card in plain JavaScript.
 *
 * Exposes one global: WeatherCard.create(options) -> HTMLElement
 *
 * options:
 *   title, primaryValue, primaryUnit, primaryLabel,
 *   middleValue, middleUnit, middleLabel            (optional, centered)
 *   secondaryValue, secondaryUnit, secondaryLabel   (secondary is optional)
 *   series:   [{ data: number[], color: string,
 *               axis: "right" (optional, plots on a second y-axis),
 *               decimals, suffix (optional, for tooltips) }]
 *   rightAxis: { yMin: "auto", decimals: 0, suffix: "%" }  (used when a series has axis:"right")
 *   xLabels:  string[]
 *   yTickCount (default 5)
 *   yMin:     number | "auto"   (default 0; "auto" fits the data range)
 *   decimals: tick/tooltip decimal places (default 0 for ticks, 1 for tooltip)
 */
(function () {
  "use strict";

  var SVG_NS = "http://www.w3.org/2000/svg";
  var W = 640, H = 200;
  var PAD = { top: 24, right: 4, bottom: 4, left: 44 };
  var DEFAULT_COLOR = "#4fa8e0";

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

  function statBlock(kind, value, unit, label, color) {
    var block = html("div", "stat-" + kind);
    var v = html("div", "value", String(value));
    if (color) v.style.color = color;
    var u = html("span", "unit", unit);
    if (color) u.style.color = color;
    v.appendChild(u);
    block.appendChild(v);
    if (label) block.appendChild(html("div", "stat-label", label));
    return block;
  }

  function formatTip(v, decimals, suffix) {
    return v.toFixed(decimals) + (suffix || "");
  }

  // Fit a y-range to a group of series.
  function axisRange(group, yMinOpt) {
    var all = [];
    group.forEach(function (s) { all = all.concat(s.data); });
    var dMax = Math.max.apply(null, all);
    var dMin = Math.min.apply(null, all);
    if (yMinOpt === "auto") {
      var span = (dMax - dMin) || 1;
      return { min: dMin - span * 0.08, max: dMax + span * 0.1 };
    }
    return { min: yMinOpt || 0, max: (dMax * 1.15) || 1 };
  }

  function buildChart(opts) {
    var series = (opts.series || []).filter(function (s) { return s.data && s.data.length; });
    var tickCount = opts.yTickCount || 5;
    var tickDecimals = opts.decimals || 0;
    var tipDecimals = Math.max(opts.decimals || 0, 1);

    // Series flagged axis:"right" get their own scale on the right-hand side.
    var leftGroup = series.filter(function (s) { return s.axis !== "right"; });
    var rightGroup = series.filter(function (s) { return s.axis === "right"; });
    var dual = leftGroup.length > 0 && rightGroup.length > 0;
    if (!dual) { leftGroup = series; rightGroup = []; }
    var rightOpts = opts.rightAxis || {};

    var pad = { top: PAD.top, right: dual ? 50 : PAD.right, bottom: PAD.bottom, left: PAD.left };
    var plotW = W - pad.left - pad.right;
    var plotH = H - pad.top - pad.bottom;

    var root = svg("svg", { viewBox: "0 0 " + W + " " + H, preserveAspectRatio: "none" });
    if (!series.length) return root;

    var L = axisRange(leftGroup, opts.yMin);
    var R = dual ? axisRange(rightGroup, rightOpts.yMin === undefined ? "auto" : rightOpts.yMin) : null;
    var count = series[0].data.length;

    function x(i) { return pad.left + (i / Math.max(count - 1, 1)) * plotW; }
    function yLeft(v) { return pad.top + plotH - ((v - L.min) / (L.max - L.min)) * plotH; }
    function yRight(v) { return pad.top + plotH - ((v - R.min) / (R.max - R.min)) * plotH; }
    function yFor(s) { return dual && s.axis === "right" ? yRight : yLeft; }

    var leftColor = dual ? (leftGroup[0].color || DEFAULT_COLOR) : null;
    var rightColor = dual ? (rightGroup[0].color || DEFAULT_COLOR) : null;
    var rightDecimals = rightOpts.decimals || 0;

    // grid + y ticks (the right axis shares the same grid lines)
    for (var t = 0; t < tickCount; t++) {
      var frac = t / (tickCount - 1);
      var val = L.min + (L.max - L.min) * frac;
      root.appendChild(svg("line", {
        class: "grid-line", x1: pad.left, x2: W - pad.right, y1: yLeft(val), y2: yLeft(val)
      }));
      var label = svg("text", { class: "y-tick", x: 0, y: yLeft(val) + 5 });
      label.textContent = val.toFixed(tickDecimals);
      if (dual) label.style.fill = leftColor;
      root.appendChild(label);

      if (dual) {
        var rVal = R.min + (R.max - R.min) * frac;
        var rLabel = svg("text", { class: "y-tick", x: W, y: yLeft(val) + 5, "text-anchor": "end" });
        rLabel.textContent = rVal.toFixed(rightDecimals) + (rightOpts.suffix || "");
        rLabel.style.fill = rightColor;
        root.appendChild(rLabel);
      }
    }

    // lines (+ soft fill under the first line only)
    series.forEach(function (s, si) {
      var color = s.color || DEFAULT_COLOR;
      var yOf = yFor(s);
      var d = s.data.map(function (v, i) { return (i ? "L" : "M") + x(i) + " " + yOf(v); }).join(" ");
      if (si === 0) {
        var area = d + " L " + x(s.data.length - 1) + " " + (pad.top + plotH) +
                   " L " + x(0) + " " + (pad.top + plotH) + " Z";
        root.appendChild(svg("path", { d: area, fill: color, "fill-opacity": 0.13 }));
      }
      var path = svg("path", { class: "line-path", d: d });
      path.style.stroke = color;
      root.appendChild(path);
    });

    // hover layer
    var guide = svg("line", { class: "hover-guide", y1: pad.top, y2: pad.top + plotH });
    var hoverNodes = [guide];
    root.appendChild(guide);

    var markers = series.map(function (s) {
      var dot = svg("circle", { class: "hover-dot", r: 5 });
      dot.style.fill = s.color || DEFAULT_COLOR;
      var tip = svg("g", { class: "tooltip-bubble" });
      var rect = svg("rect", { width: 54, height: 28, rx: 6, ry: 6 });
      rect.style.fill = s.color || DEFAULT_COLOR;
      var text = svg("text", { "text-anchor": "middle" });
      tip.appendChild(rect);
      tip.appendChild(text);
      root.appendChild(dot);
      root.appendChild(tip);
      hoverNodes.push(dot, tip);
      return { dot: dot, rect: rect, text: text };
    });

    function setVisible(show) {
      hoverNodes.forEach(function (n) { n.style.display = show ? "" : "none"; });
    }
    setVisible(false);

    root.addEventListener("mousemove", function (e) {
      var box = root.getBoundingClientRect();
      var mx = (e.clientX - box.left) * (W / box.width);
      var idx = Math.round(((mx - pad.left) / plotW) * (count - 1));
      idx = Math.max(0, Math.min(count - 1, idx));
      var px = x(idx);

      guide.setAttribute("x1", px);
      guide.setAttribute("x2", px);
      series.forEach(function (s, si) {
        var v = s.data[idx];
        if (v === undefined) return;
        var py = yFor(s)(v);
        var m = markers[si];
        m.dot.setAttribute("cx", px);
        m.dot.setAttribute("cy", py);
        // Offset bubbles per series so two lines don't stack on top of each other.
        var by = si === 0 ? py - 40 : py + 12;
        m.rect.setAttribute("x", px - 27);
        m.rect.setAttribute("y", by);
        m.text.setAttribute("x", px);
        m.text.setAttribute("y", by + 19);
        m.text.textContent = formatTip(v, s.decimals !== undefined ? s.decimals : tipDecimals, s.suffix);
      });
      setVisible(true);
    });
    root.addEventListener("mouseleave", function () { setVisible(false); });

    return root;
  }

  function create(opts) {
    var firstColor = (opts.series && opts.series[0] && opts.series[0].color) || DEFAULT_COLOR;
    var card = html("section", "card");
    card.appendChild(html("h2", "card-title", opts.title));

    var row = html("div", "stats-row");
    row.appendChild(statBlock("primary", opts.primaryValue, opts.primaryUnit || "", opts.primaryLabel, firstColor));
    if (opts.middleValue !== undefined && opts.middleValue !== null) {
      row.appendChild(statBlock("middle", opts.middleValue, opts.middleUnit || "", opts.middleLabel));
    }
    if (opts.secondaryValue !== undefined && opts.secondaryValue !== null) {
      row.appendChild(statBlock("secondary", opts.secondaryValue, opts.secondaryUnit || "", opts.secondaryLabel));
    }
    card.appendChild(row);

    var wrap = html("div", "chart-wrap");
    wrap.appendChild(buildChart(opts));
    card.appendChild(wrap);

    if (opts.xLabels && opts.xLabels.length) {
      var xl = html("div", "x-labels");
      opts.xLabels.forEach(function (s) { xl.appendChild(html("span", "", s)); });
      card.appendChild(xl);
    }
    return card;
  }

  window.WeatherCard = { create: create };
})();
