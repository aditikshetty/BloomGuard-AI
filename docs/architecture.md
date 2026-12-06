# BloomGuard AI Architecture

BloomGuard AI uses a layered, modular Flask application factory (`create_app()`) separating HTTP transport, validation, business services, data repositories, and ML inference.

## Layer Responsibilities
- **Routes (`backend/app/api/v1/`, `backend/app/auth/`, `backend/app/web.py`)**: Parse requests, validate inputs with Marshmallow schemas, invoke service methods, and return JSON/HTML responses.
- **Schemas (`backend/app/schemas/`)**: Enforce payload types, numeric bounds, and allowed enums before services run.
- **Services (`backend/app/services/`)**: Implement core domain logic: image detection + risk fusion (`DetectionService`), meteorological fetching/scoring (`WeatherService`, `RiskService`), treatment plans (`RecommendationService`), outbreak radar (`OutbreakService`), and voice intent routing (`VoiceService`).
- **Repositories (`backend/app/repositories/`)**: Encapsulate SQLAlchemy queries, pagination, and aggregations.
- **ML Pipeline (`backend/app/ml/`)**: Handles binary image validation, RGB/HSV lesion feature extraction, thread-safe model loading from `ml/model_registry/`, and probability calibration.
- **Utilities (`backend/app/utils/`)**: Centralized JSON/HTML error handlers, structured JSON logging, input sanitizers, PBKDF2 password hashing, and signed bearer tokens.
