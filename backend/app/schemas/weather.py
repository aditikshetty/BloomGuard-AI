"""Marshmallow schemas for weather retrieval and disease-risk analysis."""

from __future__ import annotations

from marshmallow import Schema, fields, validate


class WeatherQuerySchema(Schema):
    """Query parameters for fetching current weather and recent stored reports."""

    village = fields.Str(
        load_default=None, allow_none=True, validate=validate.Length(min=1, max=120)
    )
    latitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-90, max=90)
    )
    longitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-180, max=180)
    )
    limit = fields.Int(load_default=10, validate=validate.Range(min=1, max=50))


class WeatherAnalyseSchema(Schema):
    """Payload for running meteorological flower disease risk analysis."""

    village = fields.Str(load_default="Bengaluru Rural", validate=validate.Length(min=1, max=120))
    location_name = fields.Str(
        load_default=None, allow_none=True, validate=validate.Length(min=1, max=120)
    )
    latitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-90, max=90)
    )
    longitude = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-180, max=180)
    )
    temperature_c = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=-20, max=60)
    )
    humidity_pct = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=0, max=100)
    )
    rainfall_mm = fields.Float(load_default=0.0, validate=validate.Range(min=0, max=500))
    wind_speed_kmh = fields.Float(load_default=5.0, validate=validate.Range(min=0, max=250))
    leaf_wetness_hours = fields.Float(
        load_default=None, allow_none=True, validate=validate.Range(min=0, max=24)
    )
    crop_type = fields.Str(load_default="general_flower", validate=validate.Length(min=1, max=64))
