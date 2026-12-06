"""Multilingual agricultural voice assistant intent parser and response generator."""

from __future__ import annotations

from typing import Any

from app.repositories.detection_repository import DetectionRepository
from app.repositories.report_repository import ReportRepository
from app.services.recommendation_service import RecommendationService
from app.services.weather_service import WeatherService
from app.utils.error_handlers import AppError
from app.utils.validators import sanitize_text

_LANGUAGE_MAP: dict[str, str] = {
    "en": "en-IN",
    "hi": "hi-IN",
    "kn": "kn-IN",
    "mr": "mr-IN",
    "ta": "ta-IN",
}

_DISEASE_KEYWORDS: dict[str, list[str]] = {
    "Botrytis Blight (Gray Mold)": ["botrytis", "gray mold", "grey mold", "fuzzy", "damp petal"],
    "Powdery Mildew": ["powdery", "mildew", "white powder", "white coat", "safed"],
    "Black Spot": ["black spot", "dark spot", "kala dhabba", "yellow halo"],
    "Petal Rust": ["rust", "orange spot", "amber pustule"],
    "Bacterial Petal Spot": ["bacterial", "water soaked", "ooze"],
}


class VoiceService:
    """Interprets spoken or typed farmer questions and generates voice-ready answers."""

    @classmethod
    def process_query(
        cls,
        transcript: str,
        language: str = "en",
        village: str | None = None,
    ) -> dict[str, Any]:
        cleaned = sanitize_text(transcript, 500)
        if not cleaned:
            raise AppError(
                "Voice query transcript cannot be empty.", status_code=400, code="EMPTY_VOICE_QUERY"
            )

        lang_code = language.lower().split("-")[0] if language else "en"
        speech_locale = _LANGUAGE_MAP.get(lang_code, "en-IN")
        lowered = cleaned.lower()

        # 1. Check disease treatment intent
        for disease_name, keywords in _DISEASE_KEYWORDS.items():
            if any(kw in lowered for kw in keywords):
                plan = RecommendationService.get_treatment_plan(
                    disease_name, is_reliable=True, verified_support=False
                )
                actions = " ".join(plan.get("immediate_actions", [])[:2])
                if lang_code == "kn":
                    spoken = (
                        f"{disease_name} ಲಕ್ಷಣಗಳಿಗೆ: ಸೋಂಕಿತ ಹೂವು ಮತ್ತು ಎಲೆಗಳನ್ನು ತಕ್ಷಣ ತೆಗೆದುಹಾಕಿ. "
                        f"ಹೆಚ್ಚಿನ ತೇವಾಂಶ ತಪ್ಪಿಸಿ ಮತ್ತು ರಾಸಾಯನಿಕ/ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಿಸುವ ಮೊದಲು ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ."
                    )
                else:
                    spoken = (
                        f"For {disease_name} screening guidance: {plan['summary']} "
                        f"Safe cultural step: {actions}"
                    )
                return {
                    "intent": "disease_treatment",
                    "matched_disease": disease_name,
                    "language": lang_code,
                    "speech_locale": speech_locale,
                    "response_text": spoken,
                    "details": plan,
                }

        # 2. Check weather / early warning intent
        if any(
            word in lowered
            for word in (
                "weather",
                "rain",
                "humidity",
                "forecast",
                "risk",
                "alert",
                "mausam",
                "ಹವಾಮಾನ",
                "ಮಳೆ",
            )
        ):
            conditions = WeatherService.fetch_current_conditions(village=village)
            if lang_code == "kn":
                spoken = (
                    f"{conditions['village']} ಗ್ರಾಮದಲ್ಲಿ ತಾಪಮಾನ {conditions['temperature_c']} ಡಿಗ್ರಿ ಸೆಲ್ಸಿಯಸ್, "
                    f"ತೇವಾಂಶ ಶೇಕಡಾ {conditions['humidity_pct']}, ಮತ್ತು ಹೂವಿನ ರೋಗದ ಅಪಾಯ ಸೂಚ್ಯಂಕ "
                    f"{conditions['disease_risk_index']}/100 ({conditions['risk_level']}) ಆಗಿದೆ."
                )
            else:
                spoken = (
                    f"In {conditions['village']}, temperature is {conditions['temperature_c']} degrees Celsius, "
                    f"humidity is {conditions['humidity_pct']} percent, and predicted disease risk index is "
                    f"{conditions['disease_risk_index']} out of 100 ({conditions['risk_level']}). "
                    f"{conditions['advisory']}"
                )
            return {
                "intent": "weather_early_warning",
                "language": lang_code,
                "speech_locale": speech_locale,
                "response_text": spoken,
                "details": conditions,
            }

        # 3. Check outbreak / alerts / recent scan history intent
        if any(
            word in lowered
            for word in ("outbreak", "village", "radar", "history", "scan", "last", "ಸ್ಕ್ಯಾನ್")
        ):
            recent, _ = DetectionRepository.list_paginated(page=1, per_page=1, village=village)
            alerts = ReportRepository.list_alerts(status="active", village=village, limit=3)
            if recent:
                latest = recent[0]
                if lang_code == "kn":
                    spoken = (
                        f"ನಿಮ್ಮ ಕೊನೆಯ ಹೂವಿನ ಸ್ಕ್ಯಾನ್ ಫಲಿತಾಂಶ: {latest.predicted_disease}. "
                        f"ಪ್ರಸ್ತುತ {len(alerts)} ಸಕ್ರಿಯ ಎಚ್ಚರಿಕೆಗಳಿವೆ."
                    )
                else:
                    spoken = (
                        f"Your latest scan was {latest.crop_type.replace('_', ' ')} with result: "
                        f"{latest.predicted_disease} ({latest.confidence * 100:.0f} percent score). "
                        f"There are currently {len(alerts)} active alerts."
                    )
            else:
                spoken = (
                    f"No flower scans have been recorded yet for {village or 'your area'}. "
                    f"There are {len(alerts)} active early warning alerts."
                )
            return {
                "intent": "scan_and_alert_summary",
                "language": lang_code,
                "speech_locale": speech_locale,
                "response_text": spoken,
                "details": {"active_alerts_count": len(alerts)},
            }

        # 4. General guidance fallback
        if lang_code == "kn":
            spoken = (
                "ಬ್ಲೂಮ್‌ಗಾರ್ಡ್ ಎಐಗೆ ಸ್ವಾಗತ. ಹೂವಿನ ರೋಗ ಲಕ್ಷಣಗಳು, ಇಂದಿನ ಹವಾಮಾನ ಅಪಾಯ, "
                "ಅಥವಾ ನಿಮ್ಮ ಹಿಂದಿನ ಸ್ಕ್ಯಾನ್ ವಿವರಗಳನ್ನು ಕೇಳಿ."
            )
        else:
            spoken = (
                "Welcome to BloomGuard AI. You can ask me about blossom symptoms like gray mold, "
                "powdery mildew, or black spot, today's weather risk, or your recent flower scans."
            )
        return {
            "intent": "general_help",
            "language": lang_code,
            "speech_locale": speech_locale,
            "response_text": spoken,
            "details": {
                "supported_intents": [
                    "disease_treatment",
                    "weather_early_warning",
                    "scan_and_alert_summary",
                ]
            },
        }
