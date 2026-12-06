# AI/ML Model & Inference Pipeline

## Supported Classes
- `Healthy Blossom`
- `Botrytis Blight (Gray Mold)`
- `Powdery Mildew`
- `Black Spot`
- `Petal Rust`
- `Bacterial Petal Spot`

## Pipeline Steps (`backend/app/ml/`)
1. **Validation (`validation.py`)**: Verifies non-empty payload, <= `MAX_CONTENT_LENGTH`, Pillow decode & `.verify()`, format in `{JPEG, PNG, WEBP}`, and dimensions `32x32` to `8192x8192`.
2. **Preprocessing (`preprocessing.py`)**: Resizes to `224x224` RGB, normalizes to `[0, 1]`, and extracts botanical lesion ratios (dark necrotic, powdery white, gray mold, rust orange, chlorotic yellow, vibrant petal) plus spatial edge energy.
3. **Model Loader (`model_loader.py`)**: Thread-safe singleton loading calibrated JSON weights from `ml/model_registry/blossom_model_v1.json` with deterministic built-in fallback.
4. **Prediction (`prediction.py`)**: Computes softmax probabilities, applies crop susceptibility priors, calibrates severity (`none`, `low`, `moderate`, `high`, `critical`), and passes results to `RiskService` for weather-risk fusion.
