# BloomGuard AI

**AI-Powered Flower and Blossom Disease Detection and Early Warning System**  
*Detect Early. Protect Blooms. Grow Better.*

## Project Overview
BloomGuard AI is a mobile-first Progressive Web App (PWA) and modular Python Flask application built to help flower growers and agronomists inspect blossom health, monitor humidity-driven disease windows, ask questions via an English/Kannada voice assistant, and share village-level outbreak reports.

## Key Features
- **Flower & Blossom Image Screening (`/detection`, `POST /api/v1/detections`):** Validates uploaded JPG/PNG/WEBP images, checks sharpness and botanical domain cues, runs local-contrast lesion feature scoring across 6 blossom classes (`Healthy Blossom`, `Botrytis Blight (Gray Mold)`, `Powdery Mildew`, `Black Spot`, `Petal Rust`, `Bacterial Petal Spot`), and safely abstains (`"Unable to identify — please upload a clearer image or consult an agricultural expert."`) on blurry or out-of-domain photos.
- **Farmer Dashboard (`/dashboard`, `GET /api/v1/dashboard`):** Displays live weather conditions, tracked flower crops, daily garden tasks, and active alerts with acknowledgment support.
- **Weather-Based Early Warning (`/early-warning`, `GET /api/v1/weather`, `POST /api/v1/weather/analyse`):** Integrates Open-Meteo (with automatic offline baseline fallback) to compute leaf wetness duration and predicted infection risk (`Low`, `Moderate`, `High`), clearly separated from confirmed field disease diagnoses.
- **Voice Farming Assistant (`/voice-assistant`, `POST /api/v1/voice/query`):** Supports English (`en-IN`) and Kannada (`kn-IN`) browser Speech-to-Text (`SpeechRecognition`) and Text-to-Speech (`speechSynthesis`) plus quick-question chips.
- **Community Outbreak Radar (`/outbreak-radar`, `GET/POST /api/v1/reports`):** Interactive Leaflet map with disease/village filters and community outbreak reporting.
- **Scan History (`/history`, `GET /api/v1/history`):** Searchable and filterable history of previous blossom scans with thumbnails and confidence scores.
- **Installable PWA:** Includes `/manifest.webmanifest`, custom `192x192` / `512x512` PNG + maskable icons, `/sw.js` (caching only the static app shell—never `/api/*` or private diagnosis data), and a friendly `/offline` fallback page.

## Tech Stack
- **Backend:** Python 3.11+, Flask 3.1, Flask-SQLAlchemy, Flask-Migrate (Alembic), Marshmallow, Werkzeug, itsdangerous, Requests
- **Database:** SQLite (`instance/bloomguard.db` for local dev), PostgreSQL-ready via `DATABASE_URL`
- **Image Processing & ML Pipeline:** Pillow, NumPy, JSON model registry (`ml/model_registry/blossom_model_v1.json`)
- **Frontend:** Jinja2 templates, Vanilla CSS (`Outfit` font), Vanilla ES6 JavaScript, inline SVG landscape & icon sprite, Leaflet 1.9.4, Web Speech API, Service Worker + Web App Manifest
- **Testing & Tooling:** `pytest`, `pytest-cov`, `ruff`, Docker & Docker Compose

## Setup & Running Locally
```powershell
# 1. Create and activate virtual environment (Python 3.11+)
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows PowerShell

# 2. Install dependencies
pip install -r backend/requirements-dev.txt

# 3. Initialize database & seed sample data
python scripts/init_db.py
python scripts/seed_demo_data.py

# 4. Run the server (use FLASK_HOST=0.0.0.0 for LAN mobile testing)
python backend/run.py
```

Open `http://127.0.0.1:5000` in your browser.

### Running Tests & Linter
```powershell
ruff check backend scripts ml
pytest
```

## Screenshots
Add screenshots of your local run under `docs/screenshots/` and link them here before publishing:
- Home & Hero Garden Scene (`/`)
- Farmer Dashboard (`/dashboard`)
- Blossom Scanner & Diagnostic Result (`/detection`)
- Early Warning Weather Risk (`/early-warning`)
- Outbreak Radar Map (`/outbreak-radar`)

## Known Limitations
- **Screening Baseline (Not a Dataset-Trained CNN):** The bundled artifact `bloomguard-blossom-heuristic-v2` (`is_trained_model: false`) uses deterministic local-contrast RGB/HSV botanical heuristics rather than a neural network trained on a large labeled floriculture dataset. Results are preliminary visual screening only and do not dispense automatic chemical/neem-oil prescriptions; confirm findings with an agricultural expert.
- **Online Requirement for Core Features:** While the PWA caches the static app shell and serves `/offline` when disconnected, AI flower scanning, live weather analysis, voice queries, and outbreak map data require a live backend connection.
- **PWA Installation & Microphone on Mobile LAN HTTP:** Browsers such as Android Chrome allow full PWA installation (`beforeinstallprompt`) and Web Speech API microphone access only on **HTTPS** or `localhost` origins. Over plain HTTP LAN IPs (e.g., `http://192.168.x.x:5000`), use a local HTTPS reverse proxy or ADB port forwarding (`adb reverse tcp:5000 tcp:5000`) for installable PWA & mic testing.
live link: https://bloomguard-ai.onrender.com/
## Documentation
- [Architecture](docs/architecture.md)
- [Database](docs/database.md)
- [API Reference](docs/api.md)
- [AI/ML Pipeline](docs/ai-model.md)
- [Security](docs/security.md)
- [Deployment](docs/deployment.md)
