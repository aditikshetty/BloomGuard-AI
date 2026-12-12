"""Tests for BloomGuard AI Progressive Web App manifest, service worker, icons, and offline page."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest


def test_pwa_manifest_valid_and_installable(client) -> None:
    resp = client.get("/manifest.webmanifest")
    assert resp.status_code == 200
    assert "manifest+json" in resp.content_type

    data = resp.get_json()
    assert data["short_name"] == "BloomGuard AI"
    assert data["start_url"] == "/"
    assert data["display"] == "standalone"
    assert data["theme_color"] == "#1f6b3a"
    assert data["background_color"] == "#a9dcfb"

    sizes = {icon["sizes"] for icon in data["icons"]}
    assert "192x192" in sizes
    assert "512x512" in sizes
    assert any(icon.get("purpose") == "maskable" for icon in data["icons"])


def test_service_worker_and_offline_page(client) -> None:
    sw_resp = client.get("/sw.js")
    assert sw_resp.status_code == 200
    assert sw_resp.headers.get("Service-Worker-Allowed") == "/"
    assert "no-cache" in sw_resp.headers.get("Cache-Control", "")
    sw_body = sw_resp.get_data(as_text=True)
    assert "bloomguard-shell-v2" in sw_body or "CACHE_VERSION" in sw_body
    assert "/api/" in sw_body
    assert "/offline" in sw_body

    offline_resp = client.get("/offline")
    assert offline_resp.status_code == 200
    html = offline_resp.get_data(as_text=True)
    assert "currently offline" in html.lower()
    assert "internet connection is required" in html.lower()


def test_pwa_icons_and_html_meta_links(client) -> None:
    for icon_path in (
        "/static/icons/icon-192.png",
        "/static/icons/icon-512.png",
        "/static/icons/icon-maskable-512.png",
        "/static/icons/apple-touch-icon.png",
    ):
        r = client.get(icon_path)
        assert r.status_code == 200
        assert r.data[:4] == b"\x89PNG"

    home = client.get("/").get_data(as_text=True)
    assert 'rel="manifest" href="/manifest.webmanifest"' in home
    assert 'name="theme-color" content="#1f6b3a"' in home
    assert "/static/js/pwa.js" in home


def test_service_worker_caching_rules_and_api_bypass(client) -> None:
    node_bin = shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js not available for SW runtime evaluation")

    sw_path = Path(__file__).resolve().parents[2] / "app" / "static" / "sw.js"
    script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const swCode = fs.readFileSync(process.argv[1], 'utf8');
const listeners = {};
const store = new Map([
  ['bloomguard-shell-v1', new Map([['/static/css/main.css', { body: 'old-v1', ok: true }]])],
]);

let fetchMode = 'online';
const fetchCalls = [];

const cachesMock = {
  async open(name) {
    if (!store.has(name)) store.set(name, new Map());
    const map = store.get(name);
    return {
      async addAll(urls) {
        urls.forEach(u => map.set(u, { body: 'precached:' + u, ok: true }));
      },
      async put(req, res) {
        const key = typeof req === 'string' ? req : new URL(req.url).pathname;
        map.set(key, res);
      },
      async match(req) {
        const key = typeof req === 'string' ? req : new URL(req.url).pathname;
        return map.get(key) || null;
      },
    };
  },
  async keys() { return Array.from(store.keys()); },
  async delete(k) { return store.delete(k); },
};

const fetchMock = async (req) => {
  const url = typeof req === 'string' ? req : req.url;
  fetchCalls.push(url);
  if (fetchMode === 'offline') throw new Error('Network offline');
  return {
    ok: true,
    type: 'basic',
    body: 'fresh:' + url,
    clone() { return { ...this }; },
  };
};

class FakeHeaders {
  constructor(init = {}) { this.map = new Map(Object.entries(init)); }
  has(k) { return this.map.has(k); }
}

const sandbox = {
  URL,
  caches: cachesMock,
  fetch: fetchMock,
  Response: { error: () => ({ ok: false, status: 0, type: 'error' }) },
  self: {
    location: { origin: 'https://bloomguard.local' },
    skipWaiting: async () => {},
    clients: { claim: async () => {} },
    addEventListener(type, fn) { listeners[type] = fn; },
  },
};

vm.runInNewContext(swCode, sandbox);

(async () => {
  // 1. Install caches shell v2 and activate deletes v1
  let p;
  listeners.install({ waitUntil: (pr) => { p = pr; } });
  await p;
  assert(store.has('bloomguard-shell-v2'));

  listeners.activate({ waitUntil: (pr) => { p = pr; } });
  await p;
  assert(!store.has('bloomguard-shell-v1'), 'Old cache version v1 should be deleted');

  // 2. API and non-GET requests are explicitly bypassed
  for (const [method, url, headers] of [
    ['GET', 'https://bloomguard.local/api/v1/detections', {}],
    ['GET', 'https://bloomguard.local/api/v1/auth/me', { Authorization: 'Bearer tok' }],
    ['POST', 'https://bloomguard.local/api/v1/detections', {}],
    ['PUT', 'https://bloomguard.local/static/css/main.css', {}],
    ['PATCH', 'https://bloomguard.local/api/v1/reports/1/status', {}],
    ['DELETE', 'https://bloomguard.local/api/v1/history', {}],
  ]) {
    let responded = false;
    listeners.fetch({
      request: { method, url, mode: 'cors', headers: new FakeHeaders(headers) },
      respondWith: () => { responded = true; },
    });
    assert.strictEqual(responded, false, `Expected bypass for ${method} ${url}`);
  }
  const v2Keys = Array.from(store.get('bloomguard-shell-v2').keys());
  assert(!v2Keys.some(k => k.includes('/api/')), 'API routes must never be cached');

  // 3. Static shell uses network-first when online, and cached fallback when offline
  fetchMode = 'online';
  let resPromise;
  listeners.fetch({
    request: { method: 'GET', url: 'https://bloomguard.local/static/css/main.css', mode: 'no-cors', headers: new FakeHeaders() },
    respondWith: (pr) => { resPromise = pr; },
  });
  const onlineRes = await resPromise;
  assert.strictEqual(onlineRes.body, 'fresh:https://bloomguard.local/static/css/main.css');

  fetchMode = 'offline';
  listeners.fetch({
    request: { method: 'GET', url: 'https://bloomguard.local/static/css/main.css', mode: 'no-cors', headers: new FakeHeaders() },
    respondWith: (pr) => { resPromise = pr; },
  });
  const offlineAsset = await resPromise;
  assert.strictEqual(offlineAsset.body, 'fresh:https://bloomguard.local/static/css/main.css');

  // 4. Failed navigation falls back to /offline
  listeners.fetch({
    request: { method: 'GET', url: 'https://bloomguard.local/detection', mode: 'navigate', headers: new FakeHeaders() },
    respondWith: (pr) => { resPromise = pr; },
  });
  const offlineNav = await resPromise;
  assert.strictEqual(offlineNav.body, 'precached:/offline');

  console.log(JSON.stringify({ ok: true, cachedCount: v2Keys.length }));
})();
"""
    completed = subprocess.run(
        [node_bin, "-e", script, str(sw_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(completed.stdout.strip())
    assert out["ok"] is True
    assert out["cachedCount"] >= 10
