/**
 * Progressive Web App registration and Android/desktop install controller.
 */
(() => {
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/" })
        .then((registration) => registration.update().catch(() => null))
        .catch(() => {
          // Service worker registration requires HTTPS or localhost on some mobile browsers.
        });
    });
  }

  let deferredPrompt = null;
  const installBtn = document.getElementById("pwa-install-btn");
  const modal = document.getElementById("pwa-install-modal");
  const closeBtn = document.getElementById("pwa-install-close");
  if (!installBtn) return;

  const isStandalone =
    (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
    window.navigator.standalone === true;

  if (isStandalone) {
    installBtn.hidden = true;
    return;
  }

  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    deferredPrompt = event;
    installBtn.hidden = false;
  });

  installBtn.addEventListener("click", async () => {
    if (deferredPrompt) {
      installBtn.disabled = true;
      deferredPrompt.prompt();
      const choice = await deferredPrompt.userChoice.catch(() => null);
      deferredPrompt = null;
      installBtn.disabled = false;
      if (choice && choice.outcome === "accepted") {
        installBtn.hidden = true;
      }
      return;
    }
    if (modal) modal.hidden = false;
  });

  if (closeBtn && modal) {
    closeBtn.addEventListener("click", () => {
      modal.hidden = true;
    });
    modal.addEventListener("click", (ev) => {
      if (ev.target === modal) modal.hidden = true;
    });
  }

  window.addEventListener("appinstalled", () => {
    deferredPrompt = null;
    installBtn.hidden = true;
    if (modal) modal.hidden = true;
  });
})();
