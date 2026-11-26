/**
 * windy-map.js — embeds Windy.com's public map in an iframe.
 * Exposes: WindyMap.create({ lat, lon, zoom, overlay }) -> HTMLElement
 *
 * Needs an internet connection; the map itself is served by Windy.
 */
(function () {
  "use strict";

  function embedUrl(o) {
    var params = {
      lat: o.lat,
      lon: o.lon,
      detailLat: o.lat,
      detailLon: o.lon,
      width: 650,
      height: 450,
      zoom: o.zoom,
      level: "surface",
      overlay: o.overlay || "wind",
      product: "ecmwf",
      menu: "",
      message: "true",
      marker: "",
      calendar: "now",
      pressure: "true",
      type: "map",
      location: "coordinates",
      detail: "",
      metricWind: "mph",
      metricTemp: "%C2%B0F",
      radarRange: "-1"
    };
    var query = Object.keys(params).map(function (k) {
      // metricTemp is pre-encoded; leave it alone to avoid double-encoding.
      return k + "=" + (k === "metricTemp" ? params[k] : encodeURIComponent(params[k]));
    }).join("&");
    return "https://embed.windy.com/embed2.html?" + query;
  }

  function create(opts) {
    var panel = document.createElement("section");
    panel.className = "map-panel";

    var frame = document.createElement("iframe");
    frame.className = "map-frame";
    frame.title = "Windy wind map";
    frame.src = embedUrl(opts);
    frame.loading = "lazy";
    frame.setAttribute("allowfullscreen", "");
    frame.setAttribute("referrerpolicy", "no-referrer-when-downgrade");

    panel.appendChild(frame);
    return panel;
  }

  window.WindyMap = { create: create };
})();
