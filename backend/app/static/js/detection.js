(() => {
  const api = window.BloomGuardAPI;
  const drop = document.getElementById("drop");
  const inp = document.getElementById("file");
  const cameraInp = document.getElementById("camera-file");
  const prev = document.getElementById("prev");
  const pv = document.getElementById("pv");
  const pimg = document.getElementById("pimg");
  const cameraBtn = document.getElementById("camera-btn");
  const pickBtn = document.getElementById("pick");
  const clearBtn = document.getElementById("clear");
  const goBtn = document.getElementById("go");
  const errEl = document.getElementById("scan-err");
  const resultEl = document.getElementById("result");
  const cropEl = document.getElementById("crop-type");
  const villageEl = document.getElementById("village-input");

  let selectedFile = null;
  let previewObjectUrl = null;

  function isImageFile(file) {
    if (!file) return false;
    if (file.type && file.type.startsWith("image/")) return true;
    return /\.(jpe?g|png|webp|heic|bmp|gif)$/i.test(file.name || "");
  }

  function revokePreviewUrl() {
    if (previewObjectUrl) {
      URL.revokeObjectURL(previewObjectUrl);
      previewObjectUrl = null;
    }
  }

  function setFile(file) {
    if (!file) return;
    if (!isImageFile(file)) {
      errEl.innerHTML = `<div class="err">Please choose an image file (JPG, PNG, or WEBP).</div>`;
      return;
    }
    revokePreviewUrl();
    selectedFile = file;
    errEl.innerHTML = "";
    previewObjectUrl = URL.createObjectURL(file);
    pimg.src = previewObjectUrl;
    prev.hidden = false;
    drop.hidden = true;
    clearBtn.hidden = false;
    pickBtn.hidden = true;
    if (cameraBtn) cameraBtn.hidden = true;
    goBtn.disabled = false;
  }

  function resetScanner() {
    revokePreviewUrl();
    selectedFile = null;
    inp.value = "";
    if (cameraInp) cameraInp.value = "";
    prev.hidden = true;
    drop.hidden = false;
    clearBtn.hidden = true;
    pickBtn.hidden = false;
    if (cameraBtn) cameraBtn.hidden = false;
    goBtn.disabled = true;
    resultEl.hidden = true;
    errEl.innerHTML = "";
  }

  drop.onclick = pickBtn.onclick = () => inp.click();
  if (cameraBtn && cameraInp) {
    cameraBtn.onclick = () => cameraInp.click();
    cameraInp.onchange = () => setFile(cameraInp.files[0]);
  }
  drop.onkeydown = (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      inp.click();
    }
  };
  inp.onchange = () => setFile(inp.files[0]);

  ["dragover", "dragenter"].forEach((ev) =>
    drop.addEventListener(ev, (e) => {
      e.preventDefault();
      drop.classList.add("over");
    })
  );
  ["dragleave", "drop"].forEach((ev) =>
    drop.addEventListener(ev, (e) => {
      e.preventDefault();
      drop.classList.remove("over");
    })
  );
  drop.addEventListener("drop", (e) => setFile(e.dataTransfer.files[0]));
  clearBtn.onclick = resetScanner;

  goBtn.onclick = async () => {
    if (!selectedFile) return;
    const fd = new FormData();
    fd.append("image", selectedFile);
    fd.append("crop_type", cropEl ? cropEl.value : "rose");
    fd.append("village", villageEl ? villageEl.value.trim() || "Bengaluru Rural" : "Bengaluru Rural");

    goBtn.disabled = true;
    goBtn.textContent = "Scanning...";
    pv.classList.add("busy");
    errEl.innerHTML = "";

    try {
      const data = await api.request(api.endpoints.predict, { method: "POST", body: fd });
      showResult(data.detection);
    } catch (e) {
      errEl.innerHTML = api.errBox(e.message);
    } finally {
      goBtn.disabled = false;
      goBtn.textContent = "Scan Flower";
      pv.classList.remove("busy");
    }
  };

  function showResult(det) {
    const meta = det.inference_metadata || {};
    const plan = det.treatment_plan || {};
    const conf = typeof det.confidence === "number" ? det.confidence : null;
    const unsure =
      meta.is_reliable === false ||
      conf === null ||
      conf < 0.5 ||
      !det.predicted_disease ||
      det.severity === "unknown";

    const kind = unsure ? "unsure" : det.predicted_disease === "Healthy Blossom" ? "healthy" : "disease";
    const statusText = {
      healthy: "Healthy",
      disease: "Disease Detected",
      unsure: "Unable to Identify",
    }[kind];

    const ul = (title, items) =>
      items && items.length
        ? `<h3 style="margin-top:14px">${api.esc(title)}</h3><ul class="clean">${items
            .map((x) => `<li>${api.esc(x)}</li>`)
            .join("")}</ul>`
        : "";

    const probRows = Object.entries(meta.class_probabilities || {});
    const devProbsHtml =
      meta.development_mode && probRows.length
        ? `<div style="margin-top:14px">
            <h3>Raw model probabilities (dev)</h3>
            ${probRows
              .map(([label, p]) => {
                const pct = (p * 100).toFixed(1);
                return `<div class="prob-row"><div class="prob-head"><span>${api.esc(label)}</span><span>${pct}%</span></div><div class="prob-track"><i style="width:${pct}%"></i></div></div>`;
              })
              .join("")}
          </div>`
        : "";

    const unverifiedTip =
      !unsure && meta.is_verified_diagnosis === false
        ? `<div class="tip" style="margin-top:10px">Preliminary visual screening (${api.esc(meta.model_name || "baseline")}). Confirm with an agricultural expert before applying neem oil or fungicides.</div>`
        : "";

    resultEl.hidden = false;
    resultEl.innerHTML = `
      <img src="${api.esc(det.image_url || pimg.src)}" onerror="this.src='${pimg.src}'" alt="Scanned flower" style="width:100%;max-height:240px;object-fit:cover;border-radius:24px;margin-bottom:14px">
      <span class="pill b-${kind}">${statusText}</span>
      <h2 style="margin-top:10px">${unsure ? "We could not classify this photo reliably" : api.esc(det.predicted_disease)}</h2>
      <div class="stats">
        <div>Model result</div>
        <div>
          <div><b>${statusText}</b>Status</div>
          <div><b>${conf === null ? "n/a" : `${(conf * 100).toFixed(1)}%`}</b>Confidence</div>
        </div>
      </div>
      ${conf !== null ? `<div class="conf"><i style="width:${Math.min(100, conf * 100)}%"></i></div>` : ""}
      ${unsure ? `<div class="tip" style="margin-top:10px">${api.esc(meta.unreliable_reason || "Try a sharper, closer photo of one flower in daylight. If this keeps happening, ask a local agriculture officer.")}</div>` : ""}
      ${unverifiedTip}
      ${ul("Recommended actions", plan.immediate_actions)}
      ${ul("Verified remedies", plan.organic_remedies)}
      ${ul("Prevention", plan.prevention_tips)}
      ${devProbsHtml}
      <button type="button" class="btn" id="scan-another" style="margin-top:18px">Analyze Another Flower</button>
    `;

    document.getElementById("scan-another").onclick = () => {
      resetScanner();
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    resultEl.scrollIntoView({ behavior: "smooth" });
  }
})();
