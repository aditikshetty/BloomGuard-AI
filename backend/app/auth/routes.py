"""Authentication blueprint routes under /api/v1/auth."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.auth.service import AuthService
from app.utils.security import require_auth

auth_bp = Blueprint("auth_v1", __name__, url_prefix="/api/v1/auth")


@auth_bp.post("/register")
def register():
    payload = request.get_json(silent=True) or {}
    result = AuthService.register_user(payload)
    return jsonify({"success": True, "data": result}), 201


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True) or {}
    identifier = str(
        payload.get("identifier") or payload.get("username") or payload.get("email") or ""
    )
    password = str(payload.get("password") or "")
    result = AuthService.login_user(identifier, password)
    return jsonify({"success": True, "data": result}), 200


@auth_bp.get("/me")
@require_auth
def me():
    profile = AuthService.get_profile(g.current_user_id)
    return jsonify({"success": True, "data": profile}), 200
