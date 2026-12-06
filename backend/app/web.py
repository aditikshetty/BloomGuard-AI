"""Server-rendered frontend views and PWA manifest/service-worker routes."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, make_response, render_template, send_from_directory

web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def index():
    return render_template("index.html", active_page="home")


@web_bp.get("/dashboard")
def dashboard():
    return render_template("dashboard.html", active_page="dashboard")


@web_bp.get("/detection")
def detection():
    return render_template("detection.html", active_page="detection")


@web_bp.get("/early-warning")
def early_warning():
    return render_template("early_warning.html", active_page="early_warning")


@web_bp.get("/voice-assistant")
def voice_assistant():
    return render_template("voice_assistant.html", active_page="voice_assistant")


@web_bp.get("/outbreak-radar")
def outbreak_radar():
    return render_template("outbreak_radar.html", active_page="outbreak_radar")


@web_bp.get("/history")
def history():
    return render_template("history.html", active_page="history")


@web_bp.get("/offline")
def offline():
    return render_template("offline.html", active_page="offline")


@web_bp.get("/manifest.webmanifest")
def manifest():
    static_dir = Path(current_app.static_folder or "")
    response = make_response(
        send_from_directory(
            static_dir, "manifest.webmanifest", mimetype="application/manifest+json"
        )
    )
    response.headers["Cache-Control"] = "public, max-age=3600"
    return response


@web_bp.get("/sw.js")
def service_worker():
    static_dir = Path(current_app.static_folder or "")
    response = make_response(
        send_from_directory(static_dir, "sw.js", mimetype="application/javascript")
    )
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Service-Worker-Allowed"] = "/"
    return response
