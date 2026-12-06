"""User model for BloomGuard AI authentication and grower profiles."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    """Registered farmer, agronomist, or administrator account."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('farmer', 'agronomist', 'admin')", name="valid_user_role"),
        Index("ix_users_village", "village"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(24), nullable=False, default="farmer")
    village: Mapped[str] = mapped_column(String(120), nullable=False, default="Bengaluru Rural")
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    preferred_language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    detections = relationship("DiseaseDetection", back_populates="user", lazy="dynamic")
    alerts = relationship("DiseaseAlert", back_populates="user", lazy="dynamic")
    village_reports = relationship("VillageReport", back_populates="reporter", lazy="dynamic")

    def to_dict(self) -> dict[str, object]:
        """Serialize non-sensitive user fields."""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "village": self.village,
            "district": self.district,
            "preferred_language": self.preferred_language,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
