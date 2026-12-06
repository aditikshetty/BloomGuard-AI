(() => {
  const api = window.BloomGuardAPI;
  const disEl = document.getElementById("f-dis");
  const vilEl = document.getElementById("f-vil");
  const noteEl = document.getElementById("r-note");
  const mapEl = document.getElementById("map");
  const form = document.getElementById("report-form");

  let map = null;
  let layer = null;
  let reports = [];

  if (typeof window.L !== "undefined" && mapEl) {
    map = window.L.map("map").setView([13.2, 77.7], 9);
    window.L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap",
    }).addTo(map);
    layer = window.L.layerGroup().addTo(map);
    setTimeout(() => map.invalidateSize(), 60);
  } else if (mapEl) {
    mapEl.innerHTML = `<div class="err">Map library could not be loaded offline.</div>`;
  }

  function drawReports() {
    if (layer) layer.clearLayers();
    const d = disEl.value;
    const v = vilEl.value.toLowerCase();
    const rows = reports.filter(
      (r) => (!d || r.disease_name === d) && (!v || String(r.village).toLowerCase().includes(v))
    );

    const coords = [];
    if (layer && typeof window.L !== "undefined") {
      rows.forEach((r) => {
        if (r.latitude != null && r.longitude != null) {
          window.L.marker([r.latitude, r.longitude])
            .addTo(layer)
            .bindPopup(
              `<b>${api.esc(r.village)}</b><br>${api.esc(r.disease_name)} (${r.cases_count} cases)<br>${api.esc(api.formatDate(r.reported_at))}<br>${api.esc(r.notes || "")}`
            );
          coords.push([r.latitude, r.longitude]);
        }
      });
      if (coords.length && map) {
        map.fitBounds(coords, { maxZoom: 12, padding: [30, 30] });
      }
    }

    noteEl.innerHTML = rows.length
      ? `<div class="tip">${rows.length} reported case(s) shown${coords.length < rows.length ? ` (${coords.length} pinned with GPS coordinates)` : ""}.</div>`
      : api.emptyBox("No reports match", "Try clearing the filters.");
  }

  async function loadReports() {
    try {
      const data = await api.request(api.endpoints.reports);
      reports = data.items || [];
      const diseases = [...new Set(reports.map((r) => r.disease_name))];
      disEl.innerHTML =
        '<option value="">All diseases</option>' +
        diseases.map((d) => `<option>${api.esc(d)}</option>`).join("");
      drawReports();
    } catch (e) {
      noteEl.innerHTML = api.errBox(e.message);
    }
  }

  disEl.addEventListener("change", drawReports);
  vilEl.addEventListener("input", drawReports);

  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const latRaw = document.getElementById("rep-lat").value;
      const lonRaw = document.getElementById("rep-lon").value;
      const payload = {
        village: document.getElementById("rep-village").value.trim(),
        district: document.getElementById("rep-district").value.trim(),
        crop_type: document.getElementById("rep-crop").value,
        disease_name: document.getElementById("rep-disease").value.trim(),
        cases_count: parseInt(document.getElementById("rep-cases").value, 10),
        severity: document.getElementById("rep-severity").value,
        latitude: latRaw ? parseFloat(latRaw) : null,
        longitude: lonRaw ? parseFloat(lonRaw) : null,
        notes: document.getElementById("rep-notes").value.trim(),
      };
      try {
        await api.request(api.endpoints.reports, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        form.reset();
        loadReports();
      } catch (err) {
        noteEl.innerHTML = api.errBox(err.message);
      }
    });
  }

  loadReports();
})();
