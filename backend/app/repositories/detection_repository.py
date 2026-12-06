"""Repository for DiseaseDetection records and analytics queries."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from app.extensions import db
from app.models.detection import DiseaseDetection


class DetectionRepository:
    """Encapsulates database CRUD and analytical queries for blossom detections."""

    @staticmethod
    def create(detection: DiseaseDetection) -> DiseaseDetection:
        db.session.add(detection)
        db.session.commit()
        return detection

    @staticmethod
    def get_by_id(detection_id: int) -> DiseaseDetection | None:
        return db.session.get(DiseaseDetection, detection_id)

    @staticmethod
    def delete_by_id(detection_id: int) -> DiseaseDetection | None:
        record = db.session.get(DiseaseDetection, detection_id)
        if not record:
            return None
        db.session.delete(record)
        db.session.commit()
        return record

    @staticmethod
    def delete_all() -> list[str]:
        rows = DiseaseDetection.query.all()
        filenames = [row.image_filename for row in rows if row.image_filename]
        for row in rows:
            db.session.delete(row)
        db.session.commit()
        return filenames

    @staticmethod
    def list_paginated(
        page: int = 1,
        per_page: int = 20,
        crop_type: str | None = None,
        disease: str | None = None,
        severity: str | None = None,
        village: str | None = None,
        user_id: int | None = None,
    ) -> tuple[list[DiseaseDetection], int]:
        query = DiseaseDetection.query
        if crop_type:
            query = query.filter(DiseaseDetection.crop_type == crop_type)
        if disease:
            query = query.filter(DiseaseDetection.predicted_disease.ilike(f"%{disease}%"))
        if severity:
            query = query.filter(DiseaseDetection.severity == severity)
        if village:
            query = query.filter(DiseaseDetection.village.ilike(f"%{village}%"))
        if user_id is not None:
            query = query.filter(DiseaseDetection.user_id == user_id)

        total = query.count()
        items = (
            query.order_by(DiseaseDetection.created_at.desc(), DiseaseDetection.id.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return items, total

    @staticmethod
    def count_recent_by_village(village: str, days: int = 7) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        return DiseaseDetection.query.filter(
            DiseaseDetection.village.ilike(village),
            DiseaseDetection.created_at >= cutoff,
            DiseaseDetection.predicted_disease != "Healthy Blossom",
        ).count()

    @staticmethod
    def summary_stats() -> dict[str, object]:
        total = DiseaseDetection.query.count()
        diseased = DiseaseDetection.query.filter(
            DiseaseDetection.predicted_disease != "Healthy Blossom"
        ).count()
        avg_conf = db.session.query(func.avg(DiseaseDetection.confidence)).scalar() or 0.0
        by_disease_rows = (
            db.session.query(
                DiseaseDetection.predicted_disease,
                func.count(DiseaseDetection.id),
            )
            .group_by(DiseaseDetection.predicted_disease)
            .order_by(func.count(DiseaseDetection.id).desc())
            .all()
        )
        by_severity_rows = (
            db.session.query(DiseaseDetection.severity, func.count(DiseaseDetection.id))
            .group_by(DiseaseDetection.severity)
            .all()
        )
        return {
            "total_scans": total,
            "diseased_scans": diseased,
            "healthy_scans": total - diseased,
            "average_confidence": round(float(avg_conf), 4),
            "disease_breakdown": [
                {"disease": name, "count": count} for name, count in by_disease_rows
            ],
            "severity_breakdown": {sev: count for sev, count in by_severity_rows},
        }
