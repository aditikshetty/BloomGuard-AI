"""Model registry exports for SQLAlchemy and Alembic discovery."""

from app.models.alert import DiseaseAlert
from app.models.detection import DiseaseDetection
from app.models.user import User
from app.models.village_report import VillageReport
from app.models.weather import WeatherReport

__all__ = [
    "User",
    "DiseaseDetection",
    "WeatherReport",
    "DiseaseAlert",
    "VillageReport",
]
