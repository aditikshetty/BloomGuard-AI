"""Weather integration and early-warning meteorological analysis service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from flask import current_app

from app.models.alert import DiseaseAlert
from app.models.weather import WeatherReport
from app.repositories.detection_repository import DetectionRepository
from app.repositories.report_repository import ReportRepository
from app.services.risk_service import RiskService
from app.utils.error_handlers import AppError

_WMO_WEATHER_CODES: dict[int, str] = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing Rime Fog",
    51: "Light Drizzle",
    53: "Moderate Drizzle",
    55: "Dense Drizzle",
    61: "Slight Rain",
    63: "Moderate Rain",
    65: "Heavy Rain",
    80: "Rain Showers",
    95: "Thunderstorm",
}


class WeatherService:
    """Retrieves meteorological telemetry and generates early-warning alerts."""

    _cache: dict[str, tuple[datetime, dict[str, Any]]] = {}
    _cache_ttl = timedelta(minutes=5)

    @staticmethod
    def _fetch_open_meteo(latitude: float, longitude: float, timeout: int) -> dict[str, Any]:
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,rain,wind_speed_10m,weather_code",
            "timezone": "auto",
        }
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        current = data.get("current", {})
        weather_code = int(current.get("weather_code", 2))
        return {
            "temperature_c": float(current.get("temperature_2m", 24.5)),
            "humidity_pct": float(current.get("relative_humidity_2m", 74.0)),
            "rainfall_mm": float(current.get("rain", 0.0)),
            "wind_speed_kmh": float(current.get("wind_speed_10m", 8.5)),
            "condition_summary": _WMO_WEATHER_CODES.get(weather_code, "Partly Cloudy"),
            "source": "open-meteo",
        }

    @staticmethod
    def _offline_telemetry(village: str) -> dict[str, Any]:
        """Deterministic regional baseline used in tests or when offline."""
        seed = sum(ord(ch) for ch in village) % 10
        return {
            "temperature_c": round(21.5 + seed * 0.6, 1),
            "humidity_pct": round(72.0 + seed * 1.8, 1),
            "rainfall_mm": round(1.5 if seed % 3 == 0 else 0.2, 1),
            "wind_speed_kmh": round(6.0 + seed * 0.7, 1),
            "condition_summary": "Humid Morning Breeze",
            "source": "offline-baseline",
        }

    @classmethod
    def fetch_current_conditions(
        cls,
        village: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
    ) -> dict[str, Any]:
        resolved_village = village or str(
            current_app.config.get("DEFAULT_VILLAGE", "Bengaluru Rural")
        )
        lat = float(
            latitude
            if latitude is not None
            else current_app.config.get("DEFAULT_LATITUDE", 13.1986)
        )
        lon = float(
            longitude
            if longitude is not None
            else current_app.config.get("DEFAULT_LONGITUDE", 77.7066)
        )

        provider = str(current_app.config.get("WEATHER_PROVIDER", "open-meteo")).lower()
        timeout = int(current_app.config.get("WEATHER_TIMEOUT_SECONDS", 3))
        allow_fallback = bool(current_app.config.get("WEATHER_ALLOW_FALLBACK", True))

        cache_key = f"{provider}:{resolved_village.lower()}:{lat:.2f}:{lon:.2f}"
        cached = cls._cache.get(cache_key)
        now = datetime.now(timezone.utc)
        if cached and (now - cached[0]) < cls._cache_ttl:
            telemetry = cached[1]
        elif provider == "offline":
            telemetry = cls._offline_telemetry(resolved_village)
        else:
            try:
                telemetry = cls._fetch_open_meteo(lat, lon, timeout)
                cls._cache[cache_key] = (now, telemetry)
            except requests.RequestException as exc:
                if not allow_fallback:
                    raise AppError(
                        "Unable to reach upstream weather provider.",
                        status_code=503,
                        code="WEATHER_PROVIDER_UNAVAILABLE",
                    ) from exc
                current_app.logger.warning("Weather provider unreachable, using baseline: %s", exc)
                telemetry = cls._offline_telemetry(resolved_village)
                cls._cache[cache_key] = (now, telemetry)

        recent_cases = DetectionRepository.count_recent_by_village(resolved_village, days=7)
        assessment = RiskService.assess_weather_risk(
            temperature_c=telemetry["temperature_c"],
            humidity_pct=telemetry["humidity_pct"],
            rainfall_mm=telemetry["rainfall_mm"],
            wind_speed_kmh=telemetry["wind_speed_kmh"],
            recent_village_cases=recent_cases,
        )

        return {
            "village": resolved_village,
            "location_name": resolved_village,
            "latitude": lat,
            "longitude": lon,
            **telemetry,
            "leaf_wetness_hours": assessment.leaf_wetness_hours,
            "disease_risk_index": assessment.disease_risk_index,
            "risk_level": assessment.risk_level,
            "favourable_diseases": assessment.favourable_diseases,
            "advisory": assessment.advisory,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def get_weather_overview(
        cls,
        village: str | None = None,
        latitude: float | None = None,
        longitude: float | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        current = cls.fetch_current_conditions(
            village=village, latitude=latitude, longitude=longitude
        )
        recent_reports = ReportRepository.get_recent_weather(village=village, limit=limit)
        return {
            "current": current,
            "history": [report.to_dict() for report in recent_reports],
        }

    @classmethod
    def analyse_and_record(
        cls, payload: dict[str, Any], user_id: int | None = None
    ) -> dict[str, Any]:
        village = str(
            payload.get("village") or current_app.config.get("DEFAULT_VILLAGE", "Bengaluru Rural")
        )
        location_name = str(payload.get("location_name") or village)
        lat = float(
            payload.get("latitude")
            if payload.get("latitude") is not None
            else current_app.config.get("DEFAULT_LATITUDE", 13.1986)
        )
        lon = float(
            payload.get("longitude")
            if payload.get("longitude") is not None
            else current_app.config.get("DEFAULT_LONGITUDE", 77.7066)
        )

        if payload.get("temperature_c") is None or payload.get("humidity_pct") is None:
            live = cls.fetch_current_conditions(village=village, latitude=lat, longitude=lon)
            temp_c = float(
                payload.get("temperature_c")
                if payload.get("temperature_c") is not None
                else live["temperature_c"]
            )
            humidity = float(
                payload.get("humidity_pct")
                if payload.get("humidity_pct") is not None
                else live["humidity_pct"]
            )
            rainfall = float(
                payload.get("rainfall_mm")
                if payload.get("rainfall_mm") is not None
                else live["rainfall_mm"]
            )
            wind = float(
                payload.get("wind_speed_kmh")
                if payload.get("wind_speed_kmh") is not None
                else live["wind_speed_kmh"]
            )
            source = str(live["source"])
            condition = str(live["condition_summary"])
        else:
            temp_c = float(payload["temperature_c"])
            humidity = float(payload["humidity_pct"])
            rainfall = float(payload.get("rainfall_mm", 0.0))
            wind = float(payload.get("wind_speed_kmh", 5.0))
            source = "manual"
            condition = (
                "Rainy & Humid" if rainfall > 2.0 else ("Humid" if humidity >= 75 else "Moderate")
            )

        recent_cases = DetectionRepository.count_recent_by_village(village, days=7)
        assessment = RiskService.assess_weather_risk(
            temperature_c=temp_c,
            humidity_pct=humidity,
            rainfall_mm=rainfall,
            wind_speed_kmh=wind,
            leaf_wetness_hours=payload.get("leaf_wetness_hours"),
            recent_village_cases=recent_cases,
        )

        report = WeatherReport(
            location_name=location_name,
            village=village,
            latitude=lat,
            longitude=lon,
            temperature_c=temp_c,
            humidity_pct=humidity,
            rainfall_mm=rainfall,
            wind_speed_kmh=wind,
            leaf_wetness_hours=assessment.leaf_wetness_hours,
            condition_summary=condition,
            source=source,
            disease_risk_index=assessment.disease_risk_index,
            risk_level=assessment.risk_level,
            favourable_diseases=assessment.favourable_diseases,
        )
        saved_report = ReportRepository.save_weather_report(report)

        created_alert = None
        if assessment.risk_level in {"high", "critical"}:
            top_disease = (
                assessment.favourable_diseases[0]["disease"]
                if assessment.favourable_diseases
                else "Fungal Blossom Blight"
            )
            alert = DiseaseAlert(
                user_id=user_id,
                weather_report_id=saved_report.id,
                village=village,
                disease_name=str(top_disease),
                severity=assessment.risk_level,
                risk_score=assessment.disease_risk_index,
                title=f"{assessment.risk_level.title()} Early Warning: {top_disease} risk in {village}",
                message=(
                    f"Weather conditions ({temp_c:.1f}°C, {humidity:.0f}% RH, {rainfall:.1f}mm rain) "
                    f"raised disease risk index to {assessment.disease_risk_index:.1f}/100."
                ),
                recommended_action=assessment.advisory,
                status="active",
            )
            created_alert = ReportRepository.create_alert(alert).to_dict()

        return {
            "report": saved_report.to_dict(),
            "advisory": assessment.advisory,
            "alert_triggered": created_alert,
        }
