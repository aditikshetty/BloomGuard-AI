"""Marshmallow schemas for detection requests and serialization."""

from __future__ import annotations

from marshmallow import Schema, fields, validate

from app.utils.validators import ALLOWED_CROPS


class DetectionUploadQuerySchema(Schema):
    """Form metadata accepted alongside an uploaded blossom image."""

    crop_type = fields.Str(
        load_default="general_flower",
        validate=validate.OneOf(sorted(ALLOWED_CROPS)),
    )
    village = fields.Str(load_default="Bengaluru Rural", validate=validate.Length(min=1, max=120))
    latitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-90, max=90)
    )
    longitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-180, max=180)
    )


class DetectionListQuerySchema(Schema):
    """Query parameters for filtering detection history."""

    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    crop_type = fields.Str(load_default=None, allow_none=True)
    disease = fields.Str(load_default=None, allow_none=True)
    severity = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.OneOf(["none", "low", "moderate", "high", "critical", "unknown"]),
    )
    village = fields.Str(load_default=None, allow_none=True)
