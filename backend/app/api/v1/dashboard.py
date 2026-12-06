"""Dashboard & early-warning alerts API endpoints under /api/v1/dashboard."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.repositories.report_repository import ReportRepository
from app.services.outbreak_service import OutbreakService

dashboard_bp = Blueprint("dashboard_v1", __name__, url_prefix="/dashboard")


@dashboard_bp.get("")
def get_dashboard():
    """Return aggregated metrics, alerts, weather risk, and outbreak hotspots."""
    overview = OutbreakService.get_dashboard_overview()
    return jsonify({"success": True, "data": overview}), 200


@dashboard_bp.get("/alerts")
def list_alerts():
    """List active or historical early warning alerts."""
    status = request.args.get("status")
    village = request.args.get("village")
    alerts = ReportRepository.list_alerts(status=status, village=village, limit=30)
    return jsonify({"success": True, "data": [alert.to_dict() for alert in alerts]}), 200


@dashboard_bp.patch("/alerts/<int:alert_id>/acknowledge")
def acknowledge_alert(alert_id: int):
    """Mark an active early-warning alert as acknowledged."""
    updated = OutbreakService.acknowledge_alert(alert_id)
    return jsonify({"success": True, "data": updated}), 200
