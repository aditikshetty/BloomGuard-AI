"""Village outbreak reports API endpoints under /api/v1/reports."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.schemas.reports import (
    ReportCreateSchema,
    ReportListQuerySchema,
    ReportStatusUpdateSchema,
)
from app.services.outbreak_service import OutbreakService
from app.utils.security import optional_auth

reports_bp = Blueprint("reports_v1", __name__, url_prefix="/reports")

_list_schema = ReportListQuerySchema()
_create_schema = ReportCreateSchema()
_status_schema = ReportStatusUpdateSchema()


@reports_bp.get("")
def list_reports():
    """List community village outbreak reports and aggregated hotspots."""
    filters = _list_schema.load(request.args.to_dict())
    result = OutbreakService.list_reports(filters)
    return jsonify({"success": True, "data": result}), 200


@reports_bp.post("")
@optional_auth
def create_report():
    """Submit a new village-level flower disease outbreak report."""
    payload = _create_schema.load(request.get_json(silent=True) or {})
    result = OutbreakService.submit_report(
        payload,
        reporter_id=getattr(g, "current_user_id", None),
    )
    return jsonify({"success": True, "data": result}), 201


@reports_bp.patch("/<int:report_id>/status")
@optional_auth
def update_report_status(report_id: int):
    """Update outbreak report lifecycle status or verification flag."""
    payload = _status_schema.load(request.get_json(silent=True) or {})
    updated = OutbreakService.update_report_status(
        report_id=report_id,
        status=payload["status"],
        verified=payload.get("verified"),
    )
    return jsonify({"success": True, "data": updated}), 200
