# REST API v1 Reference

All API endpoints are versioned under `/api/v1/` and return a consistent envelope:
- Success: `{ "success": true, "data": ... }`
- Error: `{ "success": false, "error": { "code": "...", "message": "...", "details": ... } }`

## Endpoints
- **Health**: `GET /api/v1/health`
- **Auth**:
  - `POST /api/v1/auth/register`
  - `POST /api/v1/auth/login`
  - `GET /api/v1/auth/me` (Bearer token required)
- **Detections**:
  - `POST /api/v1/detections` (`multipart/form-data`: `image`, `crop_type`, `village`, optional `latitude`/`longitude`)
  - `GET /api/v1/detections` (query: `page`, `per_page`, `crop_type`, `disease`, `severity`, `village`)
  - `GET /api/v1/detections/<id>`
- **Weather**:
  - `GET /api/v1/weather` (query: `village`, `latitude`, `longitude`, `limit`)
  - `POST /api/v1/weather/analyse` (JSON telemetry or live coordinates)
- **Reports (Outbreak Radar)**:
  - `GET /api/v1/reports`
  - `POST /api/v1/reports`
  - `PATCH /api/v1/reports/<id>/status`
- **History & Dashboard**:
  - `GET /api/v1/history`
  - `GET /api/v1/dashboard`
  - `GET /api/v1/dashboard/alerts`
  - `PATCH /api/v1/dashboard/alerts/<id>/acknowledge`
- **Voice Assistant**:
  - `POST /api/v1/voice/query` (`{ "transcript": "...", "language": "en", "village": "..." }`)
