/**
 * Shared REST API v1 client, endpoint map, and UI component renderers for BloomGuard AI.
 */
window.BloomGuardAPI = {
  endpoints: {
    predict: "/api/v1/detections",
    weather: "/api/v1/weather",
    weatherAnalyse: "/api/v1/weather/analyse",
    dashboard: "/api/v1/dashboard",
    ackAlert: (id) => `/api/v1/dashboard/alerts/${id}/acknowledge`,
    chat: "/api/v1/voice/query",
    reports: "/api/v1/reports",
    history: "/api/v1/history",
    deleteDetection: (id) => `/api/v1/detections/${id}`,
  },

  esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[c]));
  },

  async request(url, options = {}) {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || payload.success === false) {
      const msg = payload?.error?.message || `${response.status} ${response.statusText}`;
      throw new Error(msg);
    }
    return payload.data;
  },

  errBox(msg) {
    return `<div class="err"><b>Could not load.</b> ${this.esc(msg)}.</div>`;
  },

  emptyBox(title, sub = "") {
    return `<div class="empty"><svg viewBox="-30 -40 60 90"><use href="#fl"/></svg><p><b>${this.esc(title)}</b></p><p>${this.esc(sub)}</p></div>`;
  },

  formatRiskLevel(raw) {
    const s = String(raw || "low").toLowerCase();
    if (s === "critical" || s === "high") return "High";
    if (s === "moderate") return "Moderate";
    return "Low";
  },

  wxCard(w) {
    const temp = w.temperature_c != null ? Math.round(Number(w.temperature_c)) : "--";
    const cond = w.condition_summary || "Clear";
    const hum = w.humidity_pct != null ? Math.round(Number(w.humidity_pct)) : "--";
    const rain = w.rainfall_mm != null ? `${Number(w.rainfall_mm).toFixed(1)} mm` : "n/a";
    const risk = this.formatRiskLevel(w.risk_level);
    return `
      <div class="wx">
        <div>
          <b class="deg">${this.esc(temp)}°C</b>
          <span>${this.esc(cond)}${w.village ? ` · ${this.esc(w.village)}` : ""}</span>
        </div>
        <svg viewBox="60 20 120 60"><use href="#sunc"/></svg>
        <div class="pills">
          <div>Humidity<b>${this.esc(hum)}%</b></div>
          <div>Rainfall<b>${this.esc(rain)}</b></div>
          <div>Blossom risk<b>${this.esc(risk)}</b></div>
        </div>
      </div>`;
  },

  formatDate(iso) {
    if (!iso) return "";
    return new Date(iso).toLocaleString();
  },
};
