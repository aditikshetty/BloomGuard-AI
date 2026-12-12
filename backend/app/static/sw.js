/**
 * BloomGuard AI Service Worker
 * - Static app shell: network-first with cached fallback.
 * - Navigations: network-first with /offline fallback.
 * - API, auth, uploads, and non-GET requests: explicitly bypassed (never cached).
 */
const CACHE_VERSION = "v2";
const SHELL_CACHE = `bloomguard-shell-${CACHE_VERSION}`;
const OFFLINE_URL = "/offline";

const SHELL_ASSETS = [
  OFFLINE_URL,
  "/manifest.webmanifest",
  "/static/css/main.css",
  "/static/js/api.js",
  "/static/js/pwa.js",
  "/static/js/home.js",
  "/static/js/dashboard.js",
  "/static/js/detection.js",
  "/static/js/early_warning.js",
  "/static/js/voice.js",
  "/static/js/outbreak.js",
  "/static/js/history.js",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
  "/static/icons/icon-maskable-512.png",
  "/static/icons/apple-touch-icon.png",
  "/static/icons/bloomguard-logo.svg",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL_CACHE)
      .then((cache) => cache.addAll(SHELL_ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((key) => key !== SHELL_CACHE).map((key) => caches.delete(key)))
      )
      .then(() => self.clients.claim())
  );
});

function isSafeStaticAsset(pathname) {
  return (
    pathname === "/manifest.webmanifest" ||
    pathname.startsWith("/static/css/") ||
    pathname.startsWith("/static/js/") ||
    pathname.startsWith("/static/icons/")
  );
}

function shouldBypassRequest(request, url) {
  if (request.method !== "GET") return true;
  if (url.origin !== self.location.origin) return true;
  if (url.pathname === "/sw.js") return true;
  if (url.pathname.startsWith("/api/")) return true;
  if (url.pathname.startsWith("/static/uploads/")) return true;
  if (request.headers && request.headers.has("Authorization")) return true;
  return false;
}

async function networkFirstWithCacheFallback(request) {
  const cache = await caches.open(SHELL_CACHE);
  try {
    const networkResponse = await fetch(request);
    if (networkResponse && networkResponse.ok && networkResponse.type !== "opaque") {
      await cache.put(request, networkResponse.clone());
    }
    return networkResponse;
  } catch {
    const cached = await cache.match(request);
    return cached || Response.error();
  }
}

async function navigationWithOfflineFallback(request) {
  try {
    return await fetch(request);
  } catch {
    const cache = await caches.open(SHELL_CACHE);
    const offlinePage = await cache.match(OFFLINE_URL);
    return offlinePage || Response.error();
  }
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const url = new URL(request.url);

  if (shouldBypassRequest(request, url)) {
    return;
  }

  if (request.mode === "navigate") {
    event.respondWith(navigationWithOfflineFallback(request));
    return;
  }

  if (isSafeStaticAsset(url.pathname)) {
    event.respondWith(networkFirstWithCacheFallback(request));
  }
});
