(() => {
  const api = window.BloomGuardAPI;
  const mainEl = document.getElementById("w-main");
  const riskEl = document.getElementById("w-risk");
  const form = document.getElementById("weather-form");
  const liveBtn = document.getElementById("fetch-live-btn");

  function renderWeather(current, advisoryOverride = null) {
    const riskWord = api.formatRiskLevel(current.risk_level);
    const explanation = advisoryOverride || current.advisory || "";
    mainEl.innerHTML = api.wxCard(current);
    riskEl.innerHTML = `
      <h3>Predicted blossom infection risk</h3>
      <div class="risk ${api.esc(riskWord)}">${api.esc(riskWord)} (${api.esc(current.disease_risk_index)}/100)</div>
      <p style="margin-top:6px">${api.esc(explanation)}</p>
      <div class="tip" style="margin-top:12px">Predicted from weather only. It does not mean disease has been found on your flowers.</div>
    `;
  }

  async function loadLive() {
    try {
      const village = document.getElementById("ew-village")?.value.trim() || "";
      const url = village ? `${api.endpoints.weather}?village=${encodeURIComponent(village)}` : api.endpoints.weather;
      const data = await api.request(url);
      renderWeather(data.current);
    } catch (e) {
      mainEl.innerHTML = api.errBox(e.message);
      riskEl.innerHTML = "";
    }
  }

  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = {
        village: document.getElementById("ew-village").value.trim() || "Bengaluru Rural",
        temperature_c: parseFloat(document.getElementById("ew-temp").value),
        humidity_pct: parseFloat(document.getElementById("ew-humidity").value),
        rainfall_mm: parseFloat(document.getElementById("ew-rain").value || "0"),
      };
      try {
        const res = await api.request(api.endpoints.weatherAnalyse, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        renderWeather(res.report, res.advisory);
      } catch (err) {
        mainEl.innerHTML = api.errBox(err.message);
      }
    });
  }

  if (liveBtn) liveBtn.addEventListener("click", loadLive);
  loadLive();
})();
