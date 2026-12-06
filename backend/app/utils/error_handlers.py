"""Centralized HTTP and application exception handling."""

from __future__ import annotations

from typing import Any

from flask import Flask, jsonify, render_template, request
from marshmallow import ValidationError as MarshmallowValidationError
from werkzeug.exceptions import HTTPException


class AppError(Exception):
    """Base structured domain error raised by services and validators."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        code: str = "BAD_REQUEST",
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


def _wants_json_response() -> bool:
    """Return True for API endpoints or clients explicitly requesting JSON."""
    if request.path.startswith("/api/"):
        return True
    accept = request.accept_mimetypes
    return accept.accept_json and not accept.accept_html


def error_response(
    message: str,
    status_code: int,
    code: str,
    details: Any = None,
):
    """Build a standardized JSON error envelope."""
    payload: dict[str, Any] = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
        },
    }
    if details is not None:
        payload["error"]["details"] = details
    return jsonify(payload), status_code


def register_error_handlers(app: Flask) -> None:
    """Register global error handlers for domain, validation, HTTP, and unexpected errors."""

    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError):
        app.logger.warning(
            "Domain error: %s",
            exc.message,
            extra={"extra_fields": {"code": exc.code, "status": exc.status_code}},
        )
        return error_response(exc.message, exc.status_code, exc.code, exc.details)

    @app.errorhandler(MarshmallowValidationError)
    def handle_validation_error(exc: MarshmallowValidationError):
        return error_response(
            "Input validation failed.",
            422,
            "VALIDATION_ERROR",
            exc.messages,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        status = exc.code or 500
        code = (exc.name or "HTTP_ERROR").upper().replace(" ", "_")
        if _wants_json_response():
            return error_response(exc.description or exc.name, status, code)
        return render_template(
            "index.html",
            error_status=status,
            error_message=exc.description or exc.name,
        ), status

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        app.logger.exception("Unhandled server exception: %s", exc)
        if _wants_json_response():
            return error_response(
                "An unexpected internal error occurred.",
                500,
                "INTERNAL_SERVER_ERROR",
            )
        return render_template(
            "index.html",
            error_status=500,
            error_message="An unexpected error occurred.",
        ), 500
