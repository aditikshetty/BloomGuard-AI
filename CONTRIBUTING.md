# Contributing to BloomGuard AI

1. Fork or branch from `main` using descriptive branch names (e.g., `feat/weather-alerts`).
2. Keep route handlers thin—place business logic in `backend/app/services/` and database queries in `backend/app/repositories/`.
3. Add unit, integration, or API tests under `backend/tests/` for every new feature or bug fix.
4. Run formatting/linting and tests before opening a pull request:
   ```bash
   ruff check backend scripts ml
   pytest
   ```
5. Never commit `.env` files, personal user data, or local SQLite database files.
