# Database Architecture

BloomGuard AI uses SQLAlchemy 2.x + Flask-Migrate (Alembic) with SQLite for local development and PostgreSQL readiness for production (`DATABASE_URL`).

## Entities
1. **`users`**: Grower, agronomist, and admin profiles (`role` check constraint, indexed `username`, `email`, `village`).
2. **`disease_detections`**: Blossom image diagnosis, `confidence` (`0.0–1.0`), `risk_score` (`0–100`), `severity`, `treatment_plan` JSON, and optional `user_id` FK.
3. **`weather_reports`**: Temperature, humidity, rainfall, wind speed, estimated `leaf_wetness_hours`, `disease_risk_index`, and `favourable_diseases` JSON.
4. **`disease_alerts`**: Early warning alerts linked optionally to `users`, `disease_detections`, or `weather_reports`, with `active`/`acknowledged`/`resolved` lifecycle.
5. **`village_reports`**: Community outbreak reports with `cases_count >= 1`, `affected_area_acres >= 0`, `verified` flag, and outbreak status tracking.

## Migrations
```bash
cd backend
flask --app run.py db upgrade
```
