"""Unit tests for ML validation, preprocessing, class mapping, and reliability abstention."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from app.ml.model_config import ABSTAIN_MESSAGE, CLASS_LABELS
from app.ml.model_loader import ModelRegistryLoader
from app.ml.prediction import predict_blossom_disease
from app.ml.validation import validate_image_bytes
from app.utils.error_handlers import AppError
from PIL import Image, ImageFilter


def test_validate_image_rejects_empty_bytes() -> None:
    with pytest.raises(AppError) as exc_info:
        validate_image_bytes(b"", "empty.jpg")
    assert exc_info.value.code == "EMPTY_IMAGE"


def test_validate_image_rejects_corrupt_payload() -> None:
    with pytest.raises(AppError) as exc_info:
        validate_image_bytes(b"not-an-image-at-all", "fake.jpg")
    assert exc_info.value.code == "CORRUPT_OR_INVALID_IMAGE"


def test_validate_image_rejects_tiny_dimensions() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (12, 12), color=(255, 0, 0)).save(buf, format="PNG")
    with pytest.raises(AppError) as exc_info:
        validate_image_bytes(buf.getvalue(), "tiny.png")
    assert exc_info.value.code == "IMAGE_TOO_SMALL"


def test_model_loader_fails_explicitly_on_missing_or_mismatched_registry(tmp_path: Path) -> None:
    ModelRegistryLoader.reset_cache()
    with pytest.raises(AppError) as missing_exc:
        ModelRegistryLoader.get_model(str(tmp_path / "does_not_exist.json"))
    assert missing_exc.value.code == "MODEL_UNAVAILABLE"

    bad_file = tmp_path / "bad_classes.json"
    bad_file.write_text('{"classes": ["Wrong Order"], "feature_weights": {}}', encoding="utf-8")
    with pytest.raises(AppError) as bad_exc:
        ModelRegistryLoader.get_model(str(bad_file))
    assert bad_exc.value.code == "MODEL_CLASS_MAPPING_ERROR"
    ModelRegistryLoader.reset_cache()


def test_predict_healthy_rose_returns_calibrated_probabilities(sample_image_bytes: bytes) -> None:
    validated = validate_image_bytes(sample_image_bytes, "healthy_rose.png")
    result = predict_blossom_disease(validated, crop_type="rose")
    assert result.is_reliable is True
    assert result.is_trained_model is False
    assert result.is_verified_diagnosis is False
    assert result.predicted_disease == "Healthy Blossom"
    assert tuple(result.class_probabilities.keys()) == CLASS_LABELS
    assert abs(sum(result.class_probabilities.values()) - 1.0) < 0.02


def test_predict_diseased_rose_detects_lesions_and_not_healthy(diseased_image_bytes: bytes) -> None:
    validated = validate_image_bytes(diseased_image_bytes, "diseased_rose.png")
    result = predict_blossom_disease(validated, crop_type="rose")
    assert result.is_reliable is True
    assert result.predicted_disease == "Black Spot"
    assert result.severity in {"high", "critical"}
    assert result.class_probabilities["Black Spot"] > result.class_probabilities["Healthy Blossom"]


def test_predict_blurry_image_abstains_safely(sample_image_bytes: bytes) -> None:
    with Image.open(io.BytesIO(sample_image_bytes)) as img:
        blurred = img.filter(ImageFilter.GaussianBlur(radius=7))
        buf = io.BytesIO()
        blurred.save(buf, format="PNG")
    validated = validate_image_bytes(buf.getvalue(), "blurry_rose.png")
    result = predict_blossom_disease(validated, crop_type="rose")
    assert result.is_reliable is False
    assert result.predicted_disease == ABSTAIN_MESSAGE
    assert result.severity == "unknown"


def test_predict_unrelated_non_flower_image_abstains_safely() -> None:
    # Sharp blue-gray non-botanical grid (unrelated to flowers)
    rng = np.random.default_rng(7)
    arr = np.zeros((160, 160, 3), dtype=np.uint8)
    arr[:, :, 0] = 75
    arr[:, :, 1] = 115
    arr[:, :, 2] = 195
    arr = np.clip(arr.astype(np.int16) + rng.integers(-18, 18, size=arr.shape), 0, 255).astype(
        np.uint8
    )
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    validated = validate_image_bytes(buf.getvalue(), "sky_unrelated.png")
    result = predict_blossom_disease(validated, crop_type="rose")
    assert result.is_reliable is False
    assert result.predicted_disease == ABSTAIN_MESSAGE
    assert result.severity == "unknown"
