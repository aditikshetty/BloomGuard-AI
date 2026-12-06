(() => {
  const api = window.BloomGuardAPI;
  const qEl = document.getElementById("h-q");
  const sEl = document.getElementById("h-s");
  const listEl = document.getElementById("h-list");
  const summaryEl = document.getElementById("h-summary");
  const clearBtn = document.getElementById("h-clear-btn");
  const errEl = document.getElementById("h-err");
  const fallbackIcon = "/static/icons/icon-192.png";

  let hist = [];
  let confirmClearPending = false;

  function statusPill(h) {
    const meta = h.inference_metadata || {};
    if (meta.is_reliable === false || h.severity === "unknown") {
      return '<span class="pill b-unsure" style="font-size:.75rem;padding:3px 10px">Unable to Identify</span>';
    }
    if (h.predicted_disease === "Healthy Blossom") {
      return '<span class="pill b-healthy" style="font-size:.75rem;padding:3px 10px">Healthy</span>';
    }
    return '<span class="pill b-disease" style="font-size:.75rem;padding:3px 10px">Disease Detected</span>';
  }

  function drawHist() {
    const q = qEl.value.toLowerCase();
    const s = sEl.value;
    const rows = hist.filter((h) => {
      const matchesStatus = !s || h.predicted_disease === s;
      const haystack = `${h.predicted_disease} ${h.crop_type} ${h.village}`.toLowerCase();
      const matchesQuery = !q || haystack.includes(q);
      return matchesStatus && matchesQuery;
    });

    if (clearBtn) {
      clearBtn.hidden = hist.length === 0;
    }
    if (summaryEl) {
      summaryEl.textContent = hist.length
        ? `${rows.length} of ${hist.length} scan(s) shown`
        : "Your flower scan history is clear.";
    }

    if (!rows.length) {
      listEl.innerHTML = api.emptyBox(
        hist.length ? "No scans match" : "No scans yet",
        hist.length ? "Try a different search." : "Your first scan will appear here."
      );
      return;
    }

    listEl.innerHTML = rows
      .map((h) => {
        const cropLabel = String(h.crop_type || "flower").replace(/_/g, " ");
        const confText =
          typeof h.confidence === "number" ? `${(h.confidence * 100).toFixed(1)}% confidence` : "n/a";
        const imgSrc =
          h.image_filename === "demo_rose_sample.jpg" ? fallbackIcon : h.image_url || fallbackIcon;
        return `
          <div class="item" style="justify-content:space-between">
            <div style="display:flex;gap:12px;align-items:center;min-width:0">
              <img src="${api.esc(imgSrc)}" onerror="this.onerror=null;this.src='${fallbackIcon}'" alt="${api.esc(cropLabel)}">
              <div style="min-width:0">
                <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:4px">
                  <b>${api.esc(h.predicted_disease)}</b>
                  ${statusPill(h)}
                </div>
                <small>
                  ${api.esc(cropLabel)} · ${api.esc(h.village)} · ${confText}<br>
                  ${api.esc(api.formatDate(h.created_at))}
                </small>
              </div>
            </div>
            <button type="button" class="btn alt del-scan-btn" data-id="${h.id}" style="min-height:36px;padding:6px 14px;font-size:.8rem;flex-shrink:0">Remove</button>
          </div>`;
      })
      .join("");

    listEl.querySelectorAll(".del-scan-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        errEl.innerHTML = "";
        try {
          await api.request(api.endpoints.deleteDetection(btn.dataset.id), { method: "DELETE" });
          await initHistory();
        } catch (e) {
          errEl.innerHTML = api.errBox(e.message);
        }
      });
    });
  }

  async function initHistory() {
    errEl.innerHTML = "";
    try {
      const data = await api.request(api.endpoints.history);
      hist = data.detections?.items || [];
      const labels = [...new Set(hist.map((h) => h.predicted_disease))];
      sEl.innerHTML =
        '<option value="">All results</option>' +
        labels.map((d) => `<option>${api.esc(d)}</option>`).join("");
      drawHist();
    } catch (e) {
      listEl.innerHTML = api.errBox(e.message);
    }
  }

  if (clearBtn) {
    clearBtn.addEventListener("click", async () => {
      errEl.innerHTML = "";
      if (!confirmClearPending) {
        confirmClearPending = true;
        clearBtn.textContent = "Confirm Clear All";
        setTimeout(() => {
          confirmClearPending = false;
          clearBtn.textContent = "Clear History";
        }, 4000);
        return;
      }
      confirmClearPending = false;
      clearBtn.textContent = "Clear History";
      clearBtn.disabled = true;
      try {
        await api.request(api.endpoints.history, { method: "DELETE" });
        await initHistory();
      } catch (e) {
        errEl.innerHTML = api.errBox(e.message);
      } finally {
        clearBtn.disabled = false;
      }
    });
  }

  qEl.addEventListener("input", drawHist);
  sEl.addEventListener("change", drawHist);
  initHistory();
})();
