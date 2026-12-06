# Deployment Guide

## Local Development
```bash
python -m venv .venv
# Activate .venv, then:
pip install -r backend/requirements-dev.txt
python scripts/init_db.py
python scripts/seed_demo_data.py
python backend/run.py
```

## Production (Docker / PostgreSQL)
1. Copy `.env.example` to `.env` and set a strong `SECRET_KEY` plus PostgreSQL `DATABASE_URL`.
2. Run database migrations:
   ```bash
   flask --app backend/run.py db upgrade
   ```
3. Build and run with Docker Compose:
   ```bash
   docker compose up --build -d
   ```
