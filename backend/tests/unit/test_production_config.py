"""Unit tests for production configuration, proxy handling, and database URL normalization."""

from __future__ import annotations

from pathlib import Path

import pytest
from app import create_app
from app.config import DEV_INSECURE_SECRET_KEY, ProductionConfig, _normalize_database_url


def test_normalize_database_url_converts_render_postgres_scheme() -> None:
    for scheme in ("postgres://", "postgresql://"):
        normalized = _normalize_database_url(
            f"{scheme}user:pass@dpg-example.render.com/bloomguard",
            Path("instance/bloomguard.db"),
        )
        assert normalized == "postgresql+psycopg2://user:pass@dpg-example.render.com/bloomguard"


def test_production_rejects_default_insecure_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", DEV_INSECURE_SECRET_KEY)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")


def test_production_config_enables_secure_cookies_and_proxy_fix(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "prod-test-strong-random-secret")
    monkeypatch.setattr(
        ProductionConfig,
        "SQLALCHEMY_DATABASE_URI",
        f"sqlite:///{(tmp_path / 'prod_check.db').as_posix()}",
    )
    monkeypatch.setattr(ProductionConfig, "UPLOAD_FOLDER", str(tmp_path / "uploads"))

    app = create_app("production")
    assert app.config["DEBUG"] is False
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.config["PREFERRED_URL_SCHEME"] == "https"

    # Verify ProxyFix respects Render's X-Forwarded-Proto header
    with app.test_request_context("/api/v1/health", headers={"X-Forwarded-Proto": "https"}):
        from flask import request

        assert request.is_secure is True
