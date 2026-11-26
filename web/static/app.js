const DIRS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];
const compass = (deg) => DIRS[Math.round(deg / 22.5) % 16];
const charts = {};

function setText(id, text) { document.getElementById(id).textContent = text; }

function showLatest(r) {
  if (!r) return;
  setText("temperature", `${r.temperature.toFixed(1)}°`);
  setText("humidity", `${r.humidity}%`);
  setText("wind", `${r.wind_avg_mph.toFixed(1)} mph`);
  setText("gust", `${r.wind_gust_mph.toFixed(1)} mph`);
  setText("direction", `${r.wind_direction_deg}° ${compass(r.wind_direction_deg)}`);
  setText("rain", `${r.rain_in.toFixed(2)} in`);
  setText("light", r.light);
  setText("uv", r.uv);
  document.getElementById("battery").hidden = !r.low_battery;
  setText("updated", `Last reading ${new Date(r.received_at * 1000).toLocaleString()}`);
}

function lineChart(id, label, datasets) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {
    type: "line",
    data: { datasets },
    options: {
      maintainAspectRatio: false,
      animation: false,
      parsing: false,
      plugins: { title: { display: true, text: label } },
      scales: {
        x: { type: "linear", ticks: { callback: (v) => new Date(v).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) } },
      },
      elements: { point: { radius: 0 } },
    },
  });
}

function series(rows, key) {
  return rows.map((r) => ({ x: r.received_at * 1000, y: r[key] }));
}

async function refresh() {
  const hours = document.getElementById("hours").value;
  const [latest, rows] = await Promise.all([
    fetch("/api/latest").then((r) => r.json()),
    fetch(`/api/readings?hours=${hours}`).then((r) => r.json()),
  ]);
  showLatest(latest);
  lineChart("tempChart", "Temperature and humidity", [
    { label: "Temperature", data: series(rows, "temperature"), borderColor: "#e8590c" },
    { label: "Humidity %", data: series(rows, "humidity"), borderColor: "#1c7ed6" },
  ]);
  lineChart("windChart", "Wind (mph)", [
    { label: "Average", data: series(rows, "wind_avg_mph"), borderColor: "#2b8a3e" },
    { label: "Gust", data: series(rows, "wind_gust_mph"), borderColor: "#868e96" },
  ]);
  lineChart("rainChart", "Rain total (in)", [
    { label: "Rain", data: series(rows, "rain_in"), borderColor: "#5f3dc4" },
  ]);
}

document.getElementById("hours").addEventListener("change", refresh);
refresh();
setInterval(refresh, 30000);
