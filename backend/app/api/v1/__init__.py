"""Versioned API v1 blueprint aggregator and health check."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from app.api.v1.dashboard import dashboard_bp
from app.api.v1.detection import detection_bp
from app.api.v1.history import history_bp
from app.api.v1.reports import reports_bp
from app.api.v1.voice import voice_bp
from app.api.v1.weather import weather_bp
from app.extensions import db
from app.ml.model_loader import ModelRegistryLoader

api_v1_bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")

api_v1_bp.register_blueprint(detection_bp)
api_v1_bp.register_blueprint(weather_bp)
api_v1_bp.register_blueprint(reports_bp)
api_v1_bp.register_blueprint(history_bp)
api_v1_bp.register_blueprint(dashboard_bp)
api_v1_bp.register_blueprint(voice_bp)


@api_v1_bp.get("/health")
def health_check():
    """Verify application, database connectivity, and ML model readiness."""
    db_ok = True
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    model = ModelRegistryLoader.get_model(current_app.config.get("MODEL_REGISTRY_PATH"))
    status_code = 200 if db_ok else 503
    return (
        jsonify(
            {
                "success": db_ok,
                "data": {
                    "service": current_app.config["PROJECT_NAME"],
                    "status": "healthy" if db_ok else "degraded",
                    "database": "connected" if db_ok else "unreachable",
                    "model": f"{model.model_name}@{model.version}",
                },
            }
        ),
        status_code,
    )
