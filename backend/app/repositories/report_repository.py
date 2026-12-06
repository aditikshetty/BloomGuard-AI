"""Repository for WeatherReport, DiseaseAlert, and VillageReport entities."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func

from app.extensions import db
from app.models.alert import DiseaseAlert
from app.models.village_report import VillageReport
from app.models.weather import WeatherReport


class ReportRepository:
    """Data access layer for weather logs, early warning alerts, and village reports."""

    @staticmethod
    def save_weather_report(report: WeatherReport) -> WeatherReport:
        db.session.add(report)
        db.session.commit()
        return report

    @staticmethod
    def get_recent_weather(village: str | None = None, limit: int = 10) -> list[WeatherReport]:
        query = WeatherReport.query
        if village:
            query = query.filter(WeatherReport.village.ilike(f"%{village}%"))
        return (
            query.order_by(WeatherReport.recorded_at.desc(), WeatherReport.id.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_latest_weather_for_village(village: str) -> WeatherReport | None:
        return (
            WeatherReport.query.filter(WeatherReport.village.ilike(village))
            .order_by(WeatherReport.recorded_at.desc(), WeatherReport.id.desc())
            .first()
        )

    @staticmethod
    def create_alert(alert: DiseaseAlert) -> DiseaseAlert:
        db.session.add(alert)
        db.session.commit()
        return alert

    @staticmethod
    def get_alert_by_id(alert_id: int) -> DiseaseAlert | None:
        return db.session.get(DiseaseAlert, alert_id)

    @staticmethod
    def list_alerts(
        status: str | None = None, village: str | None = None, limit: int = 25
    ) -> list[DiseaseAlert]:
        query = DiseaseAlert.query
        if status:
            query = query.filter(DiseaseAlert.status == status)
        if village:
            query = query.filter(DiseaseAlert.village.ilike(f"%{village}%"))
        return (
            query.order_by(DiseaseAlert.created_at.desc(), DiseaseAlert.id.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def acknowledge_alert(alert: DiseaseAlert) -> DiseaseAlert:
        alert.status = "acknowledged"
        alert.acknowledged_at = datetime.now(timezone.utc)
        db.session.commit()
        return alert

    @staticmethod
    def create_village_report(report: VillageReport) -> VillageReport:
        db.session.add(report)
        db.session.commit()
        return report

    @staticmethod
    def get_village_report_by_id(report_id: int) -> VillageReport | None:
        return db.session.get(VillageReport, report_id)

    @staticmethod
    def save_village_report(report: VillageReport) -> VillageReport:
        db.session.add(report)
        db.session.commit()
        return report

    @staticmethod
    def list_village_reports(
        page: int = 1,
        per_page: int = 20,
        village: str | None = None,
        disease_name: str | None = None,
        severity: str | None = None,
        status: str | None = None,
    ) -> tuple[list[VillageReport], int]:
        query = VillageReport.query
        if village:
            query = query.filter(VillageReport.village.ilike(f"%{village}%"))
        if disease_name:
            query = query.filter(VillageReport.disease_name.ilike(f"%{disease_name}%"))
        if severity:
            query = query.filter(VillageReport.severity == severity)
        if status:
            query = query.filter(VillageReport.status == status)

        total = query.count()
        items = (
            query.order_by(VillageReport.reported_at.desc(), VillageReport.id.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return items, total

    @staticmethod
    def aggregate_outbreak_hotspots() -> list[dict[str, object]]:
        rows = (
            db.session.query(
                VillageReport.village,
                VillageReport.disease_name,
                func.sum(VillageReport.cases_count).label("total_cases"),
                func.sum(VillageReport.affected_area_acres).label("total_acres"),
                func.count(VillageReport.id).label("report_count"),
                func.avg(VillageReport.latitude).label("avg_lat"),
                func.avg(VillageReport.longitude).label("avg_lon"),
            )
            .filter(VillageReport.status.in_(["open", "investigating"]))
            .group_by(VillageReport.village, VillageReport.disease_name)
            .order_by(func.sum(VillageReport.cases_count).desc())
            .all()
        )
        return [
            {
                "village": row.village,
                "disease_name": row.disease_name,
                "total_cases": int(row.total_cases or 0),
                "total_acres": round(float(row.total_acres or 0.0), 2),
                "report_count": int(row.report_count or 0),
                "latitude": round(float(row.avg_lat), 4) if row.avg_lat is not None else None,
                "longitude": round(float(row.avg_lon), 4) if row.avg_lon is not None else None,
            }
            for row in rows
        ]
