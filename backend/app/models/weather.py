"""WeatherReport model storing meteorological observations and disease risk scores."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, CheckConstraint, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WeatherReport(db.Model):
    """Stores weather telemetry and computed flower disease susceptibility indices."""

    __tablename__ = "weather_reports"
    __table_args__ = (
        CheckConstraint("humidity_pct >= 0.0 AND humidity_pct <= 100.0", name="humidity_range"),
        CheckConstraint("rainfall_mm >= 0.0", name="rainfall_non_negative"),
        CheckConstraint(
            "disease_risk_index >= 0.0 AND disease_risk_index <= 100.0", name="weather_risk_range"
        ),
        CheckConstraint(
            "risk_level IN ('low', 'moderate', 'high', 'critical')", name="valid_weather_risk_level"
        ),
        Index("ix_weather_reports_village_recorded", "village", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    location_name: Mapped[str] = mapped_column(String(120), nullable=False)
    village: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    humidity_pct: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_mm: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    wind_speed_kmh: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    leaf_wetness_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    condition_summary: Mapped[str] = mapped_column(
        String(120), nullable=False, default="Partly Cloudy"
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="open-meteo")
    disease_risk_index: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    risk_level: Mapped[str] = mapped_column(String(24), nullable=False, default="low")
    favourable_diseases: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    alerts = relationship("DiseaseAlert", back_populates="weather_report", lazy="dynamic")

    def to_dict(self) -> dict[str, object]:
        """Serialize weather report and disease risk breakdown."""
        return {
            "id": self.id,
            "location_name": self.location_name,
            "village": self.village,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "temperature_c": round(float(self.temperature_c), 2),
            "humidity_pct": round(float(self.humidity_pct), 2),
            "rainfall_mm": round(float(self.rainfall_mm), 2),
            "wind_speed_kmh": round(float(self.wind_speed_kmh), 2),
            "leaf_wetness_hours": round(float(self.leaf_wetness_hours), 2),
            "condition_summary": self.condition_summary,
            "source": self.source,
            "disease_risk_index": round(float(self.disease_risk_index), 2),
            "risk_level": self.risk_level,
            "favourable_diseases": self.favourable_diseases or [],
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
