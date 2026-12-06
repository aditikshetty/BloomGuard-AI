"""Integration tests across services, repositories, and SQLAlchemy models."""

from __future__ import annotations

import io

from app.models import DiseaseAlert, DiseaseDetection, VillageReport, WeatherReport
from app.services.detection_service import DetectionService
from app.services.outbreak_service import OutbreakService
from app.services.weather_service import WeatherService
from werkzeug.datastructures import FileStorage


def test_weather_analyse_persists_report_and_triggers_alert(app) -> None:
    with app.app_context():
        result = WeatherService.analyse_and_record(
            {
                "village": "Chikkaballapur",
                "temperature_c": 21.0,
                "humidity_pct": 91.0,
                "rainfall_mm": 8.0,
                "wind_speed_kmh": 3.0,
            }
        )
        assert WeatherReport.query.count() == 1
        assert result["alert_triggered"] is not None
        assert DiseaseAlert.query.count() == 1


def test_detection_service_persists_record_and_fuses_weather(
    app, diseased_image_bytes: bytes
) -> None:
    with app.app_context():
        WeatherService.analyse_and_record(
            {
                "village": "Devanahalli",
                "temperature_c": 20.5,
                "humidity_pct": 88.0,
                "rainfall_mm": 5.0,
            }
        )
        upload = FileStorage(
            stream=io.BytesIO(diseased_image_bytes),
            filename="rose_lesion.png",
            content_type="image/png",
        )
        res = DetectionService.run_detection(upload, crop_type="rose", village="Devanahalli")
        assert DiseaseDetection.query.count() == 1
        assert res["detection"]["predicted_disease"] == "Black Spot"
        assert res["detection"]["inference_metadata"]["weather_risk_used"] is not None


def test_outbreak_service_creates_report_and_aggregates_hotspots(app) -> None:
    with app.app_context():
        OutbreakService.submit_report(
            {
                "village": "Hosur",
                "district": "Krishnagiri",
                "crop_type": "marigold",
                "disease_name": "Botrytis Blight (Gray Mold)",
                "cases_count": 7,
                "severity": "high",
            }
        )
        assert VillageReport.query.count() == 1
        listing = OutbreakService.list_reports({"page": 1, "per_page": 10})
        assert listing["total"] == 1
        assert len(listing["hotspots"]) == 1
        assert listing["hotspots"][0]["total_cases"] == 7
