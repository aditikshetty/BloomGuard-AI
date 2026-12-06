(() => {
  const api = window.BloomGuardAPI;
  const wxEl = document.getElementById("d-weather");
  const cropsEl = document.getElementById("d-crops");
  const tasksEl = document.getElementById("d-tasks");
  const alertsEl = document.getElementById("d-alerts");

  function renderTasks(dash) {
    const alertsCount = dash?.metrics?.active_alerts_count || 0;
    const tasks = [
      { title: "Morning root-zone watering before 9 AM", due: "Today" },
      { title: "Inspect rose & marigold petals for spots", due: "Today" },
      {
        title: alertsCount > 0 ? "Review active early-warning alerts" : "Clear fallen petals around stems",
        due: alertsCount > 0 ? "Priority" : "Today",
      },
    ];
    tasksEl.innerHTML = tasks
      .map(
        (t) =>
          `<div class="item"><div><b>${api.esc(t.title)}</b><br><small>${api.esc(t.due)}</small></div></div>`
      )
      .join("");
  }

  function renderCrops(detections) {
    if (!detections || !detections.length) {
      cropsEl.innerHTML = api.emptyBox("No flowers added yet", "Scan a flower to start tracking it.");
      return;
    }
    const seen = new Map();
    detections.forEach((d) => {
      if (!seen.has(d.crop_type)) seen.set(d.crop_type, d);
    });
    const rows = Array.from(seen.values()).slice(0, 4);
    cropsEl.innerHTML = rows
      .map((c) => {
        const cropLabel = c.crop_type.replace(/_/g, " ").replace(/\b\w/g, (ch) => ch.toUpperCase());
        const status =
          c.inference_metadata?.is_reliable === false
            ? "Needs clearer scan"
            : `${c.predicted_disease} (${(c.confidence * 100).toFixed(0)}%)`;
        const thumbSrc =
          c.image_filename === "demo_rose_sample.jpg"
            ? "/static/icons/icon-192.png"
            : c.image_url || "/static/icons/icon-192.png";
        return `
          <div class="item">
            <img src="${api.esc(thumbSrc)}" onerror="this.onerror=null;this.src='/static/icons/icon-192.png'" alt="${api.esc(cropLabel)}">
            <div><b>${api.esc(cropLabel)}</b><br><small>${api.esc(status)} · ${api.esc(c.village)}</small></div>
          </div>`;
      })
      .join("");
  }

  function renderAlerts(alerts) {
    if (!alerts || !alerts.length) {
      alertsEl.innerHTML = api.emptyBox("No recent alerts", "Nothing to worry about right now.");
      return;
    }
    alertsEl.innerHTML = alerts
      .map(
        (a) => `
        <div class="item" style="justify-content:space-between">
          <div>
            <b>${api.esc(a.title)}</b><br>
            <small>${api.esc(a.message || api.formatDate(a.created_at))}</small>
          </div>
          <button type="button" class="btn alt ack-btn" data-id="${a.id}" style="min-height:38px;padding:8px 16px;font-size:.85rem">Acknowledge</button>
        </div>`
      )
      .join("");

    alertsEl.querySelectorAll(".ack-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await api.request(api.endpoints.ackAlert(btn.dataset.id), { method: "PATCH" });
        loadDashboard();
      });
    });
  }

  async function loadDashboard() {
    api
      .request(api.endpoints.weather)
      .then((w) => {
        wxEl.innerHTML = api.wxCard(w.current);
      })
      .catch((e) => {
        wxEl.innerHTML = api.errBox(e.message);
      });

    try {
      const dash = await api.request(api.endpoints.dashboard);
      renderCrops(dash.recent_detections);
      renderTasks(dash);
      renderAlerts(dash.active_alerts);
    } catch (e) {
      cropsEl.innerHTML = api.errBox(e.message);
      alertsEl.innerHTML = api.errBox(e.message);
      renderTasks(null);
    }
  }

  loadDashboard();
})();
