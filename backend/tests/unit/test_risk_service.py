"""Unit tests for weather & combined risk scoring and recommendations."""

from __future__ import annotations

from app.services.recommendation_service import RecommendationService
from app.services.risk_service import RiskService


def test_high_humidity_cool_weather_flags_botrytis_risk() -> None:
    assessment = RiskService.assess_weather_risk(
        temperature_c=20.0,
        humidity_pct=90.0,
        rainfall_mm=6.0,
        wind_speed_kmh=4.0,
    )
    assert assessment.risk_level in {"high", "critical"}
    assert assessment.disease_risk_index >= 60.0
    assert any(
        d["disease"] == "Botrytis Blight (Gray Mold)" for d in assessment.favourable_diseases
    )


def test_dry_moderate_weather_is_low_risk() -> None:
    assessment = RiskService.assess_weather_risk(
        temperature_c=26.0,
        humidity_pct=40.0,
        rainfall_mm=0.0,
        wind_speed_kmh=14.0,
    )
    assert assessment.risk_level == "low"
    assert assessment.disease_risk_index < 35.0


def test_recommendation_blocks_pesticide_or_neem_without_verified_support() -> None:
    unverified_plan = RecommendationService.get_treatment_plan(
        "Black Spot", crop_type="rose", severity="high", is_reliable=True, verified_support=False
    )
    assert unverified_plan["organic_remedies"] == []
    assert unverified_plan["chemical_options"] == []
    assert unverified_plan["treatment_advisory_status"] == "screening_cultural_hygiene_only"

    abstained_plan = RecommendationService.get_treatment_plan(
        "Unable to identify", crop_type="rose", severity="unknown", is_reliable=False
    )
    assert abstained_plan["organic_remedies"] == []
    assert abstained_plan["chemical_options"] == []
    assert abstained_plan["treatment_advisory_status"] == "abstained_no_reliable_match"

    verified_plan = RecommendationService.get_treatment_plan(
        "Powdery Mildew",
        crop_type="jasmine",
        severity="high",
        is_reliable=True,
        verified_support=True,
    )
    assert verified_plan["urgency"] == "urgent"
    assert "jasmine" in str(verified_plan.get("crop_note", "")).lower()
