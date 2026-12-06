"""Horticultural meteorological & combined disease risk scoring service."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WeatherRiskAssessment:
    """Computed weather-driven blossom disease risk index and driver list."""

    disease_risk_index: float
    risk_level: str
    leaf_wetness_hours: float
    favourable_diseases: list[dict[str, object]]
    advisory: str


class RiskService:
    """Calculates scientific weather and multi-signal blossom disease risk scores."""

    @staticmethod
    def estimate_leaf_wetness_hours(humidity_pct: float, rainfall_mm: float) -> float:
        """Estimate daily petal/leaf wetness duration from RH and rainfall."""
        base_hours = max(0.0, (humidity_pct - 65.0) * 0.28)
        rain_hours = min(10.0, rainfall_mm * 0.65)
        return round(min(24.0, base_hours + rain_hours), 2)

    @classmethod
    def assess_weather_risk(
        cls,
        temperature_c: float,
        humidity_pct: float,
        rainfall_mm: float = 0.0,
        wind_speed_kmh: float = 5.0,
        leaf_wetness_hours: float | None = None,
        recent_village_cases: int = 0,
    ) -> WeatherRiskAssessment:
        """Score meteorological favorability for major flower & blossom pathogens."""
        wetness = (
            float(leaf_wetness_hours)
            if leaf_wetness_hours is not None
            else cls.estimate_leaf_wetness_hours(humidity_pct, rainfall_mm)
        )

        # Individual disease favorability sub-scores (0-100)
        botrytis_score = 0.0
        if 12.0 <= temperature_c <= 25.0 and humidity_pct >= 75.0:
            botrytis_score = min(
                100.0, (humidity_pct - 60.0) * 1.6 + wetness * 3.2 + rainfall_mm * 1.4
            )
        elif humidity_pct >= 70.0:
            botrytis_score = min(65.0, (humidity_pct - 55.0) * 1.1 + wetness * 2.0)

        mildew_score = 0.0
        if 18.0 <= temperature_c <= 30.0 and 45.0 <= humidity_pct <= 82.0:
            # Powdery mildew thrives in warm days + moderate-high night RH without heavy rain wash-off
            rain_penalty = min(25.0, rainfall_mm * 1.5)
            mildew_score = max(0.0, min(100.0, 48.0 + (humidity_pct - 45.0) * 0.9 - rain_penalty))

        black_spot_score = 0.0
        if 17.0 <= temperature_c <= 28.0 and (wetness >= 4.0 or rainfall_mm >= 1.0):
            black_spot_score = min(
                100.0, wetness * 5.2 + rainfall_mm * 3.0 + max(0.0, humidity_pct - 60.0) * 0.6
            )

        rust_score = 0.0
        if 16.0 <= temperature_c <= 27.0 and humidity_pct >= 65.0:
            rust_score = min(100.0, (humidity_pct - 55.0) * 1.2 + wetness * 2.4)

        bacterial_score = 0.0
        if temperature_c >= 22.0 and rainfall_mm >= 2.0 and wind_speed_kmh >= 12.0:
            bacterial_score = min(100.0, rainfall_mm * 4.5 + wind_speed_kmh * 1.3 + wetness * 2.2)

        disease_scores = [
            {"disease": "Botrytis Blight (Gray Mold)", "risk_score": round(botrytis_score, 1)},
            {"disease": "Black Spot", "risk_score": round(black_spot_score, 1)},
            {"disease": "Powdery Mildew", "risk_score": round(mildew_score, 1)},
            {"disease": "Petal Rust", "risk_score": round(rust_score, 1)},
            {"disease": "Bacterial Petal Spot", "risk_score": round(bacterial_score, 1)},
        ]
        favourable = sorted(
            [item for item in disease_scores if item["risk_score"] >= 30.0],
            key=lambda x: x["risk_score"],
            reverse=True,
        )

        peak_pathogen = max(item["risk_score"] for item in disease_scores)
        wind_mitigation = (
            min(10.0, max(0.0, (wind_speed_kmh - 8.0) * 0.5)) if rainfall_mm < 1.0 else 0.0
        )
        local_pressure_boost = min(15.0, recent_village_cases * 3.0)

        overall_index = round(
            max(0.0, min(100.0, peak_pathogen * 0.88 + local_pressure_boost - wind_mitigation)),
            2,
        )

        if overall_index >= 80.0:
            level = "critical"
            advisory = "Critical pathogen pressure: pause overhead watering, harvest mature buds, and apply preventive bio-fungicide today."
        elif overall_index >= 60.0:
            level = "high"
            advisory = "High disease risk: increase flower-bed airflow, inspect lower petals, and schedule protective morning care."
        elif overall_index >= 35.0:
            level = "moderate"
            advisory = "Moderate risk: scout sensitive rose and marigold buds for early spots."
        else:
            level = "low"
            advisory = "Low weather-driven disease pressure. Maintain routine morning irrigation."

        return WeatherRiskAssessment(
            disease_risk_index=overall_index,
            risk_level=level,
            leaf_wetness_hours=wetness,
            favourable_diseases=favourable,
            advisory=advisory,
        )

    @staticmethod
    def combine_detection_and_weather_risk(
        predicted_disease: str,
        confidence: float,
        severity: str,
        weather_risk_index: float | None = None,
        is_reliable: bool = True,
    ) -> float:
        """Fuse ML visual confidence/severity with ambient meteorological risk (0-100)."""
        if not is_reliable or severity == "unknown":
            return 0.0
        if predicted_disease == "Healthy Blossom":
            ambient = (weather_risk_index or 20.0) * 0.25
            return round(min(40.0, ambient), 2)

        severity_weights = {"low": 35.0, "moderate": 55.0, "high": 78.0, "critical": 92.0}
        visual_score = severity_weights.get(severity, 50.0) * 0.7 + (confidence * 100.0) * 0.3
        if weather_risk_index is None:
            return round(min(100.0, visual_score), 2)
        fused = visual_score * 0.72 + float(weather_risk_index) * 0.28
        return round(min(100.0, fused), 2)
