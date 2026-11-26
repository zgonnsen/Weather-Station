/**
 * status-card.js — slim station status bar: clock, last sensor update, battery.
 *
 * Exposes: StatusCard.create(options) -> HTMLElement
 *
 * options:
 *   getStatus:     function returning { lastUpdate: ms, batteryPct: 0-100 | null }
 *                  (or a Promise of that). Called every refreshSeconds.
 *   lowBatteryPct: at or below this the battery is flagged (default 20)
 *   staleMinutes:  sensors older than this are flagged (default 30)
 *   refreshSeconds: how often to call getStatus (default 30)
 */
(function () {
  "use strict";

  var SVG_NS = "http://www.w3.org/2000/svg";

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

  function item(extraClass) {
    var box = html("div", "status-item" + (extraClass ? " " + extraClass : ""));
    var value = html("div", "status-value", "–");
    var label = html("div", "status-label", "");
    box.appendChild(value);
    box.appendChild(label);
    return { box: box, value: value, label: label };
  }

  function ago(ms) {
    var sec = Math.max(0, Math.round(ms / 1000));
    if (sec < 60) return "just now";
    var min = Math.floor(sec / 60);
    if (min < 60) return min + " min ago";
    var hr = Math.floor(min / 60);
    if (hr < 24) return hr + " hr " + (min % 60) + " min ago";
    var days = Math.floor(hr / 24);
    return days + (days === 1 ? " day ago" : " days ago");
  }

  function batteryIcon() {
    var icon = svg("svg", { viewBox: "0 0 30 14", width: 30, height: 14, "aria-hidden": "true" });
    icon.appendChild(svg("rect", { class: "battery-shell", x: 0.75, y: 0.75, width: 25, height: 12.5, rx: 3 }));
    icon.appendChild(svg("rect", { class: "battery-nub", x: 27, y: 4.5, width: 2.5, height: 5, rx: 1 }));
    var fill = svg("rect", { class: "battery-fill", x: 2.5, y: 2.5, width: 0, height: 9, rx: 1.5 });
    icon.appendChild(fill);
    return { icon: icon, fill: fill };
  }

  function create(opts) {
    var lowPct = opts.lowBatteryPct !== undefined ? opts.lowBatteryPct : 20;
    var staleMs = (opts.staleMinutes !== undefined ? opts.staleMinutes : 30) * 60 * 1000;
    var refreshMs = (opts.refreshSeconds || 30) * 1000;
    var status = null;      // latest object from getStatus
    var failed = false;     // true if the last getStatus call failed

    var card = html("section", "card status-card");
    card.setAttribute("aria-label", "Station status");

    var clock = item("");
    clock.box.classList.add("status-clock");
    var updated = item("");
    var battery = item("");
    card.appendChild(clock.box);
    card.appendChild(updated.box);
    card.appendChild(battery.box);

    // Battery: icon + percentage + optional "Low battery" pill.
    var bat = batteryIcon();
    var batRow = html("div", "battery");
    var batText = html("span", "", "–");
    var lowPill = html("span", "low-pill", "Low battery");
    lowPill.hidden = true;
    batRow.appendChild(bat.icon);
    batRow.appendChild(batText);
    batRow.appendChild(lowPill);
    battery.box.removeChild(battery.value);
    battery.box.insertBefore(batRow, battery.label);
    batRow.className = "battery status-value";

    function render() {
      var now = new Date();

      // clock
      clock.value.textContent = now.toLocaleTimeString([], { hour: "numeric", minute: "2-digit", second: "2-digit" });
      clock.label.textContent = now.toLocaleDateString([], { weekday: "long", month: "long", day: "numeric", year: "numeric" });

      // last sensor update
      var isStale = false;
      if (status && isFinite(status.lastUpdate)) {
        var age = now.getTime() - status.lastUpdate;
        isStale = age > staleMs;
        updated.value.textContent = ago(age);
        updated.label.textContent = (isStale ? "Sensors stale · last update " : "Sensors updated · ") +
          new Date(status.lastUpdate).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
      } else {
        updated.value.textContent = "–";
        updated.label.textContent = failed ? "Couldn't load sensor status" : "Sensors updated";
      }
      updated.box.classList.toggle("warn", isStale || (failed && !status));

      // battery
      var pct = status && status.batteryPct !== null && status.batteryPct !== undefined ? Number(status.batteryPct) : NaN;
      var low = isFinite(pct) && pct <= lowPct;
      if (isFinite(pct)) {
        var clamped = Math.max(0, Math.min(100, pct));
        bat.fill.setAttribute("width", String((clamped / 100) * 22));
        batText.textContent = Math.round(clamped) + "%";
        battery.label.textContent = low ? "Station battery · charge soon" : "Station battery";
      } else {
        bat.fill.setAttribute("width", "0");
        batText.textContent = "–";
        battery.label.textContent = "Station battery · unknown";
      }
      lowPill.hidden = !low;
      battery.box.classList.toggle("low", low);
    }

    function pull() {
      var result;
      try { result = Promise.resolve(opts.getStatus()); }
      catch (e) { result = Promise.reject(e); }
      result.then(function (s) {
        status = s || null;
        failed = false;
        render();
      }, function () {
        failed = true;   // keep showing the last good status, but flag if there is none
        render();
      });
    }

    render();
    pull();
    setInterval(render, 1000);
    setInterval(pull, refreshMs);

    return card;
  }

  window.StatusCard = { create: create };
})();
