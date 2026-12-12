"""Environment-based configuration classes for BloomGuard AI."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
INSTANCE_DIR = BASE_DIR / "instance"

# Load .env before BaseConfig evaluates environment variables at import time.
load_dotenv(BASE_DIR / ".env")

DEV_INSECURE_SECRET_KEY = "dev-insecure-bloomguard-key-change-in-prod"


def _normalize_database_url(raw_url: str | None, fallback_path: Path) -> str:
    """Normalize PostgreSQL URLs and resolve relative SQLite paths cleanly."""
    if not raw_url:
        return f"sqlite:///{fallback_path.as_posix()}"
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    if raw_url.startswith("sqlite:///") and not raw_url.startswith("sqlite:////"):
        rel = raw_url.removeprefix("sqlite:///")
        target = Path(rel)
        if not target.is_absolute():
            target = BASE_DIR / target
        return f"sqlite:///{target.as_posix()}"
    return raw_url


class BaseConfig:
    """Base configuration shared across all environments."""

    PROJECT_NAME: str = "BloomGuard AI"
    PROJECT_TITLE: str = "AI-Powered Flower and Blossom Disease Detection and Early Warning System"
    TAGLINE: str = "Detect Early. Protect Blooms. Grow Better."
    API_VERSION: str = "v1"

    SECRET_KEY: str = os.getenv("SECRET_KEY", DEV_INSECURE_SECRET_KEY)
    TOKEN_EXPIRY_SECONDS: int = int(os.getenv("TOKEN_EXPIRY_SECONDS", "86400"))

    SQLALCHEMY_DATABASE_URI: str = _normalize_database_url(
        os.getenv("DATABASE_URL"),
        INSTANCE_DIR / "bloomguard.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict[str, object] = {
        "pool_pre_ping": True,
    }

    MAX_CONTENT_LENGTH: int = int(os.getenv("MAX_CONTENT_LENGTH_MB", "10")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS: frozenset[str] = frozenset({"jpg", "jpeg", "png", "webp"})

    UPLOAD_FOLDER: str = str(
        (BASE_DIR / os.getenv("UPLOAD_FOLDER", "instance/uploads")).resolve()
        if not Path(os.getenv("UPLOAD_FOLDER", "instance/uploads")).is_absolute()
        else Path(os.getenv("UPLOAD_FOLDER", "instance/uploads"))
    )
    MODEL_REGISTRY_PATH: str = str(
        (
            BASE_DIR / os.getenv("MODEL_REGISTRY_PATH", "ml/model_registry/blossom_model_v1.json")
        ).resolve()
        if not Path(
            os.getenv("MODEL_REGISTRY_PATH", "ml/model_registry/blossom_model_v1.json")
        ).is_absolute()
        else Path(os.getenv("MODEL_REGISTRY_PATH", "ml/model_registry/blossom_model_v1.json"))
    )

    WEATHER_PROVIDER: str = os.getenv("WEATHER_PROVIDER", "open-meteo")
    OPENWEATHER_API_KEY: str = os.getenv("OPENWEATHER_API_KEY", "")
    WEATHER_TIMEOUT_SECONDS: int = int(os.getenv("WEATHER_TIMEOUT_SECONDS", "3"))
    WEATHER_ALLOW_FALLBACK: bool = os.getenv("WEATHER_ALLOW_FALLBACK", "true").lower() == "true"

    DEFAULT_VILLAGE: str = os.getenv("DEFAULT_VILLAGE", "Bengaluru Rural")
    DEFAULT_LATITUDE: float = float(os.getenv("DEFAULT_LATITUDE", "13.1986"))
    DEFAULT_LONGITUDE: float = float(os.getenv("DEFAULT_LONGITUDE", "77.7066"))

    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "json")
    JSON_SORT_KEYS: bool = False


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG: bool = True
    TESTING: bool = False


class TestingConfig(BaseConfig):
    """Isolated automated testing configuration."""

    DEBUG: bool = False
    TESTING: bool = True
    SECRET_KEY: str = "test-secret-key-bloomguard"
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"
    WEATHER_PROVIDER: str = "offline"
    WEATHER_ALLOW_FALLBACK: bool = True
    LOG_LEVEL: str = "WARNING"


class ProductionConfig(BaseConfig):
    """Production deployment configuration."""

    DEBUG: bool = False
    TESTING: bool = False
    SESSION_COOKIE_SECURE: bool = True
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    REMEMBER_COOKIE_SECURE: bool = True
    REMEMBER_COOKIE_HTTPONLY: bool = True
    PREFERRED_URL_SCHEME: str = "https"
    TRUST_PROXY_COUNT: int = int(os.getenv("TRUST_PROXY_COUNT", "1"))
    SQLALCHEMY_ENGINE_OPTIONS: dict[str, object] = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }


CONFIG_MAP: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}


def get_config(config_name: str | None = None) -> type[BaseConfig]:
    """Resolve configuration class from explicit name or environment variables."""
    resolved = (
        config_name or os.getenv("FLASK_ENV") or os.getenv("APP_ENV") or "development"
    ).lower()
    return CONFIG_MAP.get(resolved, DevelopmentConfig)
