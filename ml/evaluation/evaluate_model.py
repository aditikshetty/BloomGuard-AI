"""Smoke evaluation script verifying model inference across synthetic botanical samples."""

from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.ml.prediction import predict_blossom_disease  # noqa: E402
from app.ml.validation import validate_image_bytes  # noqa: E402


def _make_sample(rgb: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (128, 128), color=rgb).save(buf, format="PNG")
    return buf.getvalue()


def main() -> None:
    registry = str(ROOT_DIR / "ml" / "model_registry" / "blossom_model_v1.json")
    samples = {
        "Healthy Vibrant Petal": (220, 45, 95),
        "Powdery White": (245, 245, 245),
        "Dark Black Spot": (25, 25, 20),
        "Rust Orange": (215, 110, 20),
    }
    for name, color in samples.items():
        validated = validate_image_bytes(_make_sample(color), f"{name}.png")
        res = predict_blossom_disease(validated, crop_type="rose", registry_path=registry)
        print(
            f"{name:22s} -> {res.predicted_disease} ({res.confidence:.2%}, severity={res.severity})"
        )


if __name__ == "__main__":
    main()
