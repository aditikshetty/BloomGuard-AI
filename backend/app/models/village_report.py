"""VillageReport model for community outbreak radar tracking."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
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


class VillageReport(db.Model):
    """Community-submitted or verified village-level blossom disease outbreak report."""

    __tablename__ = "village_reports"
    __table_args__ = (
        CheckConstraint("cases_count >= 1", name="cases_count_positive"),
        CheckConstraint("affected_area_acres >= 0.0", name="affected_area_non_negative"),
        CheckConstraint(
            "severity IN ('low', 'moderate', 'high', 'critical')", name="valid_report_severity"
        ),
        CheckConstraint(
            "status IN ('open', 'investigating', 'contained', 'resolved')",
            name="valid_report_status",
        ),
        Index("ix_village_reports_village_disease", "village", "disease_name"),
        Index("ix_village_reports_status_reported", "status", "reported_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reporter_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    village: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    crop_type: Mapped[str] = mapped_column(String(64), nullable=False, default="general_flower")
    disease_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    affected_area_acres: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="moderate")
    cases_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open")
    reported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    reporter = relationship("User", back_populates="village_reports")

    def to_dict(self) -> dict[str, object]:
        """Serialize village outbreak report."""
        return {
            "id": self.id,
            "reporter_id": self.reporter_id,
            "village": self.village,
            "district": self.district,
            "crop_type": self.crop_type,
            "disease_name": self.disease_name,
            "affected_area_acres": round(float(self.affected_area_acres), 2),
            "severity": self.severity,
            "cases_count": self.cases_count,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "notes": self.notes,
            "verified": self.verified,
            "status": self.status,
            "reported_at": self.reported_at.isoformat() if self.reported_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
