"""Weather and meteorological risk API endpoints under /api/v1/weather."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.schemas.weather import WeatherAnalyseSchema, WeatherQuerySchema
from app.services.weather_service import WeatherService
from app.utils.security import optional_auth

weather_bp = Blueprint("weather_v1", __name__, url_prefix="/weather")

_query_schema = WeatherQuerySchema()
_analyse_schema = WeatherAnalyseSchema()


@weather_bp.get("")
def get_weather():
    """Retrieve live/baseline weather conditions, disease risk index, and recent logs."""
    params = _query_schema.load(request.args.to_dict())
    overview = WeatherService.get_weather_overview(
        village=params.get("village"),
        latitude=params.get("latitude"),
        longitude=params.get("longitude"),
        limit=params["limit"],
    )
    return jsonify({"success": True, "data": overview}), 200


@weather_bp.post("/analyse")
@optional_auth
def analyse_weather():
    """Analyse weather telemetry for blossom disease pressure and trigger alerts if elevated."""
    payload = _analyse_schema.load(request.get_json(silent=True) or {})
    result = WeatherService.analyse_and_record(
        payload,
        user_id=getattr(g, "current_user_id", None),
    )
    return jsonify({"success": True, "data": result}), 201
