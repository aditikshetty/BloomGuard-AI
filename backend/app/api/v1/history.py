"""Scan & alert history API endpoints under /api/v1/history."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.repositories.report_repository import ReportRepository
from app.schemas.detection import DetectionListQuerySchema
from app.services.detection_service import DetectionService

history_bp = Blueprint("history_v1", __name__, url_prefix="/history")

_list_schema = DetectionListQuerySchema()


@history_bp.get("")
def get_history():
    """Fetch combined chronological detection history and recent alerts."""
    filters = _list_schema.load(request.args.to_dict())
    detections = DetectionService.list_detections(filters)
    alerts = ReportRepository.list_alerts(village=filters.get("village"), limit=15)
    return (
        jsonify(
            {
                "success": True,
                "data": {
                    "detections": detections,
                    "recent_alerts": [alert.to_dict() for alert in alerts],
                },
            }
        ),
        200,
    )


@history_bp.delete("")
def clear_history():
    """Clear all recorded flower scan history entries."""
    result = DetectionService.clear_history()
    return jsonify({"success": True, "data": result}), 200
