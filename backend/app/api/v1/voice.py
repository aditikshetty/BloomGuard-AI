"""Voice assistant API endpoints under /api/v1/voice."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.services.voice_service import VoiceService

voice_bp = Blueprint("voice_v1", __name__, url_prefix="/voice")


@voice_bp.post("/query")
def voice_query():
    """Process a spoken or typed farmer query and return voice-friendly guidance."""
    payload = request.get_json(silent=True) or {}
    transcript = str(payload.get("transcript") or payload.get("query") or "")
    language = str(payload.get("language") or "en")
    village = payload.get("village")
    result = VoiceService.process_query(transcript=transcript, language=language, village=village)
    return jsonify({"success": True, "data": result}), 200
