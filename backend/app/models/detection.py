"""DiseaseDetection model storing AI/ML blossom inspection results."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DiseaseDetection(db.Model):
    """Stores a single flower/blossom disease scan, diagnosis, and treatment guidance."""

    __tablename__ = "disease_detections"
    __table_args__ = (
        CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name="confidence_range"),
        CheckConstraint("risk_score >= 0.0 AND risk_score <= 100.0", name="risk_score_range"),
        CheckConstraint(
            "severity IN ('none', 'low', 'moderate', 'high', 'critical', 'unknown')",
            name="valid_detection_severity",
        ),
        Index("ix_disease_detections_user_created", "user_id", "created_at"),
        Index("ix_disease_detections_village_created", "village", "created_at"),
        Index("ix_disease_detections_predicted_disease", "predicted_disease"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    crop_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default="general_flower", index=True
    )
    image_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    image_path: Mapped[str] = mapped_column(String(512), nullable=False)
    image_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    predicted_disease: Mapped[str] = mapped_column(String(120), nullable=False)
    disease_category: Mapped[str] = mapped_column(String(40), nullable=False, default="fungal")
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="low")
    risk_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    recommendation_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    treatment_plan: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    inference_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    village: Mapped[str] = mapped_column(String(120), nullable=False, default="Bengaluru Rural")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, index=True
    )

    user = relationship("User", back_populates="detections")
    alerts = relationship("DiseaseAlert", back_populates="detection", lazy="dynamic")

    def to_dict(self) -> dict[str, object]:
        """Serialize detection record for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "crop_type": self.crop_type,
            "image_filename": self.image_filename,
            "image_url": f"/api/v1/detections/{self.id}/image",
            "predicted_disease": self.predicted_disease,
            "disease_category": self.disease_category,
            "confidence": round(float(self.confidence), 4),
            "severity": self.severity,
            "risk_score": round(float(self.risk_score), 2),
            "recommendation_summary": self.recommendation_summary,
            "treatment_plan": self.treatment_plan or {},
            "inference_metadata": self.inference_metadata or {},
            "village": self.village,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
