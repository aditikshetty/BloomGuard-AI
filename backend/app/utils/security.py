"""Security utilities: password hashing, signed tokens, upload filenames, and headers."""

from __future__ import annotations

import hashlib
import os
import uuid
from functools import wraps
from pathlib import Path
from typing import Callable

from flask import Flask, current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from app.utils.error_handlers import AppError


def hash_password(password: str) -> str:
    """Hash a plaintext password using Werkzeug PBKDF2-SHA256."""
    return generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return check_password_hash(password_hash, password)


def generate_auth_token(user_id: int, role: str) -> str:
    """Create a timed HMAC-signed bearer token for API authentication."""
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="bloomguard-auth")
    return serializer.dumps({"user_id": user_id, "role": role})


def verify_auth_token(token: str) -> dict[str, object]:
    """Decode and validate an auth token; raises AppError on failure."""
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="bloomguard-auth")
    max_age = int(current_app.config.get("TOKEN_EXPIRY_SECONDS", 86400))
    try:
        data = serializer.loads(token, max_age=max_age)
    except SignatureExpired as exc:
        raise AppError(
            "Authentication token has expired.", status_code=401, code="TOKEN_EXPIRED"
        ) from exc
    except BadSignature as exc:
        raise AppError(
            "Invalid authentication token.", status_code=401, code="INVALID_TOKEN"
        ) from exc
    if not isinstance(data, dict) or "user_id" not in data:
        raise AppError("Malformed authentication token.", status_code=401, code="INVALID_TOKEN")
    return data


def _extract_bearer_token() -> str | None:
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip() or None
    return None


def optional_auth(fn: Callable) -> Callable:
    """Populate `g.current_user_id` if a valid Bearer token is present; ignore if absent."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.current_user_id = None
        g.current_user_role = None
        token = _extract_bearer_token()
        if token:
            claims = verify_auth_token(token)
            g.current_user_id = int(claims["user_id"])
            g.current_user_role = str(claims.get("role", "farmer"))
        return fn(*args, **kwargs)

    return wrapper


def require_auth(fn: Callable) -> Callable:
    """Require a valid Bearer token on the endpoint."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            raise AppError("Authentication required.", status_code=401, code="UNAUTHORIZED")
        claims = verify_auth_token(token)
        g.current_user_id = int(claims["user_id"])
        g.current_user_role = str(claims.get("role", "farmer"))
        return fn(*args, **kwargs)

    return wrapper


def build_safe_upload_path(
    upload_dir: str, original_filename: str, extension: str
) -> tuple[str, Path]:
    """Generate a non-guessable, path-traversal-safe upload filename and destination path."""
    base_dir = Path(upload_dir).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    safe_stem = secure_filename(Path(original_filename).stem)[:40] or "blossom"
    unique_name = f"{safe_stem}_{uuid.uuid4().hex[:12]}.{extension.lower()}"
    target_path = (base_dir / unique_name).resolve()
    if os.path.commonpath([str(base_dir), str(target_path)]) != str(base_dir):
        raise AppError("Unsafe upload path rejected.", status_code=400, code="INVALID_UPLOAD_PATH")
    return unique_name, target_path


def compute_sha256_bytes(data: bytes) -> str:
    """Return hex SHA-256 digest for deduplication and auditability."""
    return hashlib.sha256(data).hexdigest()


def register_security_headers(app: Flask) -> None:
    """Attach defensive HTTP security headers to all responses."""

    @app.before_request
    def _assign_request_id() -> None:
        g.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]

    @app.after_request
    def _apply_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Request-ID", getattr(g, "request_id", ""))
        return response
