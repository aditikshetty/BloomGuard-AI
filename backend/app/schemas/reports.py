"""Marshmallow schemas for village outbreak reports and status updates."""

from __future__ import annotations

from marshmallow import Schema, fields, validate

from app.utils.validators import ALLOWED_CROPS


class ReportListQuerySchema(Schema):
    """Query filters for village outbreak reports."""

    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    village = fields.Str(load_default=None, allow_none=True)
    disease_name = fields.Str(load_default=None, allow_none=True)
    severity = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.OneOf(["low", "moderate", "high", "critical"]),
    )
    status = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.OneOf(["open", "investigating", "contained", "resolved"]),
    )


class ReportCreateSchema(Schema):
    """Payload for submitting a village outbreak report."""

    village = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    district = fields.Str(load_default="", validate=validate.Length(max=120))
    crop_type = fields.Str(
        load_default="general_flower",
        validate=validate.OneOf(sorted(ALLOWED_CROPS)),
    )
    disease_name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    affected_area_acres = fields.Float(load_default=0.5, validate=validate.Range(min=0, max=10000))
    severity = fields.Str(
        load_default="moderate",
        validate=validate.OneOf(["low", "moderate", "high", "critical"]),
    )
    cases_count = fields.Int(load_default=1, validate=validate.Range(min=1, max=100000))
    latitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-90, max=90)
    )
    longitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-180, max=180)
    )
    notes = fields.Str(load_default="", validate=validate.Length(max=2000))


class ReportStatusUpdateSchema(Schema):
    """Payload for updating outbreak report lifecycle status."""

    status = fields.Str(
        required=True,
        validate=validate.OneOf(["open", "investigating", "contained", "resolved"]),
    )
    verified = fields.Bool(load_default=None, allow_none=True)
