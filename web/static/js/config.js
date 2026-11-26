/**
 * config.js — settings you are likely to change.
 */
window.WeatherConfig = {
  tide: {
    // NOAA CO-OPS tide gauge. 8577330 = Solomons Island, MD (Chesapeake Bay).
    stationId: "8577330",
    stationName: "Solomons Island, MD",
    datum: "MLLW",          // heights are feet above Mean Lower Low Water
    refreshMinutes: 6,      // NOAA publishes a new reading every 6 minutes

    // Your dedicated tide sensor. Leave url as null to show demo data instead.
    //
    // The endpoint must return JSON: either an array, or an object with the
    // array under "data", "readings" or "points". Each item needs a time and a
    // height:
    //   [{ "t": "2026-10-11T21:00:00Z", "v": 2.31 }, ...]
    // Accepted time fields: t, time, timestamp  (ISO string, epoch seconds or
    // epoch milliseconds). Accepted height fields: v, height, value, height_ft.
    //
    // Water temperature is optional. If each item also has a water temperature
    // (water_temp, water_temperature, temp or temperature), the card shows the
    // latest one next to the current height:
    //   [{ "t": "2026-10-11T21:00:00Z", "v": 2.31, "water_temp": 61.4 }, ...]
    //
    // When fromParam / toParam are set, the card appends them to the URL as
    // ISO timestamps (e.g. ?from=...&to=...) so your server can return just the
    // window being drawn. Set either to null to skip.
    sensor: {
      url: null,            // e.g. "http://192.168.1.50:8080/api/tide"
      label: "Sensor",
      unit: "ft",           // "ft" or "m" — meters are converted to feet
      tempUnit: "F",        // "F" or "C" — Celsius is converted to Fahrenheit
      offsetFt: 0,          // added to every reading to line up with MLLW
      fromParam: "from",
      toParam: "to"
    }
  }
};
