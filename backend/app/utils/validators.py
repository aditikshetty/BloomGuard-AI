"""Input validation and sanitization helpers."""

from __future__ import annotations

import re

from app.utils.error_handlers import AppError

ALLOWED_CROPS: frozenset[str] = frozenset(
    {
        "rose",
        "marigold",
        "jasmine",
        "chrysanthemum",
        "hibiscus",
        "lotus",
        "gerbera",
        "orchid",
        "general_flower",
    }
)
ALLOWED_SEVERITIES: frozenset[str] = frozenset(
    {"none", "low", "moderate", "high", "critical", "unknown"}
)
_TEXT_CLEAN_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(value: str | None, max_length: int = 255) -> str:
    """Strip control characters and trim whitespace safely."""
    if not value:
        return ""
    cleaned = _TEXT_CLEAN_RE.sub("", str(value)).strip()
    return cleaned[:max_length]


def validate_crop_type(crop_type: str | None) -> str:
    """Normalize and validate flower/blossom crop type."""
    if not crop_type:
        return "general_flower"
    normalized = sanitize_text(crop_type, 64).lower().replace(" ", "_")
    if normalized not in ALLOWED_CROPS:
        raise AppError(
            f"Unsupported crop_type '{crop_type}'. Allowed values: {sorted(ALLOWED_CROPS)}",
            status_code=422,
            code="INVALID_CROP_TYPE",
        )
    return normalized


def validate_coordinates(
    latitude: float | None, longitude: float | None
) -> tuple[float | None, float | None]:
    """Validate optional WGS84 latitude and longitude pairs."""
    if latitude is None and longitude is None:
        return None, None
    if latitude is None or longitude is None:
        raise AppError(
            "Both latitude and longitude must be provided together.",
            status_code=422,
            code="INCOMPLETE_COORDINATES",
        )
    if not (-90.0 <= latitude <= 90.0):
        raise AppError(
            "Latitude must be between -90 and 90.", status_code=422, code="INVALID_LATITUDE"
        )
    if not (-180.0 <= longitude <= 180.0):
        raise AppError(
            "Longitude must be between -180 and 180.", status_code=422, code="INVALID_LONGITUDE"
        )
    return float(latitude), float(longitude)


def validate_pagination(
    page: int | None, per_page: int | None, max_per_page: int = 100
) -> tuple[int, int]:
    """Clamp pagination parameters within safe bounds."""
    resolved_page = max(1, int(page or 1))
    resolved_per_page = min(max_per_page, max(1, int(per_page or 20)))
    return resolved_page, resolved_per_page
