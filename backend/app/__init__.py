"""Flask application factory for BloomGuard AI."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from app.api.v1 import api_v1_bp
from app.auth import auth_bp
from app.config import DEV_INSECURE_SECRET_KEY, get_config
from app.extensions import db, migrate
from app.utils.error_handlers import register_error_handlers
from app.utils.logger import configure_logging
from app.utils.security import register_security_headers
from app.web import web_bp


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the BloomGuard AI Flask application instance."""
    load_dotenv()

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
        instance_relative_config=True,
    )

    config_cls = get_config(config_name)
    app.config.from_object(config_cls)

    if not app.config.get("DEBUG") and not app.config.get("TESTING"):
        secret = app.config.get("SECRET_KEY", "")
        if not secret or secret == DEV_INSECURE_SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY environment variable must be set to a strong secret in production."
            )

    proxy_count = int(app.config.get("TRUST_PROXY_COUNT", 0))
    if proxy_count > 0:
        app.wsgi_app = ProxyFix(  # type: ignore[method-assign]
            app.wsgi_app,
            x_for=proxy_count,
            x_proto=proxy_count,
            x_host=proxy_count,
            x_prefix=proxy_count,
        )

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    configure_logging(app)

    # Initialize extensions
    db.init_app(app)
    migrations_dir = Path(__file__).resolve().parents[1] / "migrations"
    migrate.init_app(app, db, directory=str(migrations_dir))

    # Import models so SQLAlchemy & Alembic discover all tables
    with app.app_context():
        from app import models  # noqa: F401

    # Register blueprints
    app.register_blueprint(web_bp)
    app.register_blueprint(api_v1_bp)
    app.register_blueprint(auth_bp)

    # Register global middleware & error handlers
    register_security_headers(app)
    register_error_handlers(app)

    @app.context_processor
    def inject_brand_metadata() -> dict[str, str]:
        return {
            "project_name": app.config["PROJECT_NAME"],
            "project_title": app.config["PROJECT_TITLE"],
            "tagline": app.config["TAGLINE"],
        }

    return app
