"""Tests for BloomGuard AI Progressive Web App manifest, service worker, icons, and offline page."""

from __future__ import annotations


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
