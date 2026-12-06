"""Community outbreak radar, village reporting, and alert orchestration service."""

from __future__ import annotations

from typing import Any

from app.models.alert import DiseaseAlert
from app.models.village_report import VillageReport
from app.repositories.detection_repository import DetectionRepository
from app.repositories.report_repository import ReportRepository
from app.utils.error_handlers import AppError
from app.utils.validators import sanitize_text, validate_coordinates


class OutbreakService:
    """Manages village outbreak reports, cluster scoring, and dashboard radar summaries."""

    @staticmethod
    def submit_report(payload: dict[str, Any], reporter_id: int | None = None) -> dict[str, Any]:
        lat, lon = validate_coordinates(payload.get("latitude"), payload.get("longitude"))
        village = sanitize_text(payload["village"], 120)
        disease_name = sanitize_text(payload["disease_name"], 120)

        report = VillageReport(
            reporter_id=reporter_id,
            village=village,
            district=sanitize_text(payload.get("district", ""), 120),
            crop_type=payload.get("crop_type", "general_flower"),
            disease_name=disease_name,
            affected_area_acres=float(payload.get("affected_area_acres", 0.5)),
            severity=payload.get("severity", "moderate"),
            cases_count=int(payload.get("cases_count", 1)),
            latitude=lat,
            longitude=lon,
            notes=sanitize_text(payload.get("notes", ""), 2000),
            verified=False,
            status="open",
        )
        saved = ReportRepository.create_village_report(report)

        alert_payload = None
        if saved.severity in {"high", "critical"} or saved.cases_count >= 5:
            risk_score = 88.0 if saved.severity == "critical" else 74.0
            alert = DiseaseAlert(
                user_id=reporter_id,
                village=saved.village,
                disease_name=saved.disease_name,
                severity="critical" if saved.severity == "critical" else "high",
                risk_score=risk_score,
                title=f"Community Outbreak Radar: {saved.disease_name} in {saved.village}",
                message=(
                    f"{saved.cases_count} cases reported across {saved.affected_area_acres:.1f} acres "
                    f"of {saved.crop_type}."
                ),
                recommended_action=(
                    f"Inspect nearby {saved.crop_type} plots in {saved.village} and isolate symptomatic blooms."
                ),
                status="active",
            )
            alert_payload = ReportRepository.create_alert(alert).to_dict()

        return {"report": saved.to_dict(), "alert_triggered": alert_payload}

    @staticmethod
    def list_reports(filters: dict[str, Any]) -> dict[str, Any]:
        items, total = ReportRepository.list_village_reports(
            page=int(filters.get("page", 1)),
            per_page=int(filters.get("per_page", 20)),
            village=filters.get("village"),
            disease_name=filters.get("disease_name"),
            severity=filters.get("severity"),
            status=filters.get("status"),
        )
        hotspots = ReportRepository.aggregate_outbreak_hotspots()
        return {
            "items": [item.to_dict() for item in items],
            "total": total,
            "page": int(filters.get("page", 1)),
            "per_page": int(filters.get("per_page", 20)),
            "hotspots": hotspots,
        }

    @staticmethod
    def update_report_status(
        report_id: int, status: str, verified: bool | None = None
    ) -> dict[str, Any]:
        report = ReportRepository.get_village_report_by_id(report_id)
        if not report:
            raise AppError(
                f"Village report #{report_id} not found.", status_code=404, code="REPORT_NOT_FOUND"
            )
        report.status = status
        if verified is not None:
            report.verified = verified
        updated = ReportRepository.save_village_report(report)
        return updated.to_dict()

    @staticmethod
    def acknowledge_alert(alert_id: int) -> dict[str, Any]:
        alert = ReportRepository.get_alert_by_id(alert_id)
        if not alert:
            raise AppError(f"Alert #{alert_id} not found.", status_code=404, code="ALERT_NOT_FOUND")
        updated = ReportRepository.acknowledge_alert(alert)
        return updated.to_dict()

    @staticmethod
    def get_dashboard_overview() -> dict[str, Any]:
        detection_stats = DetectionRepository.summary_stats()
        recent_detections, _ = DetectionRepository.list_paginated(page=1, per_page=6)
        active_alerts = ReportRepository.list_alerts(status="active", limit=10)
        recent_weather = ReportRepository.get_recent_weather(limit=5)
        hotspots = ReportRepository.aggregate_outbreak_hotspots()
        return {
            "metrics": {
                **detection_stats,
                "active_alerts_count": len(active_alerts),
                "active_outbreak_hotspots": len(hotspots),
            },
            "recent_detections": [d.to_dict() for d in recent_detections],
            "active_alerts": [a.to_dict() for a in active_alerts],
            "recent_weather": [w.to_dict() for w in recent_weather],
            "outbreak_hotspots": hotspots,
        }
