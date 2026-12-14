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


def _encode_png(arr: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(buf, format="PNG")
    return buf.getvalue()


def _make_garden_scene(
    petal_rgb: tuple[int, int, int],
    bg_rgb: tuple[int, int, int],
    *,
    radius: int = 82,
    center_rgb: tuple[int, int, int] | None = None,
    inner_rgb: tuple[int, int, int] | None = None,
    petal_fold: bool = False,
    lesions: list[tuple[int, int, int]] | None = None,
) -> bytes:
    """Create a 224x224 garden blossom scene with textured background, folds, or lesions."""
    rng = np.random.default_rng(123)
    yy, xx = np.mgrid[0:224, 0:224]
    dist = np.sqrt((xx - 112) ** 2 + (yy - 112) ** 2)
    tex = 14.0 * np.sin(xx / 5.0) * np.cos(yy / 5.5) + rng.normal(0.0, 7.0, size=(224, 224))

    arr = np.zeros((224, 224, 3), dtype=np.float32)
    arr[:, :] = np.array(bg_rgb, dtype=np.float32) + 0.45 * tex[..., None]
    arr[dist < radius] = np.array(petal_rgb, dtype=np.float32) + tex[dist < radius, None]
    if inner_rgb is not None:
        arr[dist < 50] = np.array(inner_rgb, dtype=np.float32) + tex[dist < 50, None]
    if petal_fold:
        arr[(dist < radius) & ((xx + yy) % 27 < 6)] -= 18.0
    if center_rgb is not None:
        arr[dist < 24] = np.array(center_rgb, dtype=np.float32) + 0.3 * tex[dist < 24, None]
    if lesions:
        for sx, sy, sr in lesions:
            sd = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
            arr[(sd >= sr) & (sd <= sr + 5)] = np.array([225, 200, 42], dtype=np.float32)
            arr[sd < sr] = np.array([28, 20, 17], dtype=np.float32) + rng.normal(
                0.0, 4.0, size=arr[sd < sr].shape
            )
    return _encode_png(arr)


def test_healthy_diverse_flowers_do_not_falsely_predict_black_spot() -> None:
    rose_shaded = _make_garden_scene((220, 62, 98), (34, 62, 28), petal_fold=True)
    marigold = _make_garden_scene((242, 162, 26), (38, 70, 30), radius=85, inner_rgb=(235, 132, 18))
    hibiscus = _make_garden_scene((200, 26, 42), (34, 68, 28), radius=88, center_rgb=(62, 10, 14))
    lotus_pond = _make_garden_scene((232, 128, 168), (18, 34, 26), radius=78)

    for label, img_bytes, crop in (
        ("rose_shaded", rose_shaded, "rose"),
        ("marigold", marigold, "marigold"),
        ("hibiscus", hibiscus, "hibiscus"),
        ("lotus_pond", lotus_pond, "lotus"),
    ):
        validated = validate_image_bytes(img_bytes, f"{label}.png")
        result = predict_blossom_disease(validated, crop_type=crop)
        assert result.is_reliable is True, f"{label} unexpectedly abstained: {result.unreliable_reason}"
        assert result.predicted_disease == "Healthy Blossom", (
            f"{label} misclassified as {result.predicted_disease} "
            f"(dark={result.features['dark_necrotic_ratio']})"
        )
        assert result.class_probabilities["Black Spot"] < 0.25
        assert result.features["dark_necrotic_ratio"] < 0.01
        assert result.features["lesion_halo_ratio"] < 0.01


def test_diseased_rose_with_localized_lesions_retains_black_spot_detection() -> None:
    diseased_outdoor = _make_garden_scene(
        (220, 62, 98),
        (34, 62, 28),
        petal_fold=True,
        lesions=[(80, 88, 15), (134, 98, 17), (100, 140, 15), (140, 142, 13)],
    )
    validated = validate_image_bytes(diseased_outdoor, "diseased_outdoor_rose.png")
    result_rose = predict_blossom_disease(validated, crop_type="rose")
    result_generic = predict_blossom_disease(validated, crop_type="general_flower")

    assert result_rose.is_reliable is True
    assert result_rose.predicted_disease == "Black Spot"
    assert result_rose.features["dark_necrotic_ratio"] >= 0.03
    assert result_rose.features["lesion_halo_ratio"] >= 0.03
    # Crop name must not bias disease classification probabilities.
    assert result_rose.class_probabilities == result_generic.class_probabilities


def test_ambiguous_mixed_feature_image_abstains_conservatively() -> None:
    ambiguous = _make_garden_scene(
        (195, 165, 172),
        (34, 62, 28),
        lesions=None,
    )
    with Image.open(io.BytesIO(ambiguous)) as img:
        arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:224, 0:224]
    for sx, sy, sr in [(95, 100, 7), (128, 124, 7)]:
        sd = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
        arr[sd < sr] = np.array([58, 52, 50], dtype=np.float32)

    validated = validate_image_bytes(_encode_png(arr), "ambiguous_mixed.png")
    result = predict_blossom_disease(validated, crop_type="rose")
    assert result.is_reliable is False
    assert result.predicted_disease == ABSTAIN_MESSAGE
    assert result.severity == "unknown"


def test_diseased_bicolor_rose_with_brown_petal_lesions_detects_black_spot() -> None:
    bicolor_diseased = _make_garden_scene(
        (225, 58, 92),
        (46, 86, 36),
        inner_rgb=(215, 148, 52),
        petal_fold=True,
        lesions=[(80, 92, 13), (132, 95, 14), (105, 136, 13)],
    )
    with Image.open(io.BytesIO(bicolor_diseased)) as img:
        arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:224, 0:224]
    # Add brown necrotic lesions (moderate red dominance) that must not be masked as crimson center
    for sx, sy, sr in [(74, 122, 12), (142, 128, 12)]:
        sd = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
        arr[sd < sr] = np.array([86, 48, 32], dtype=np.float32)

    validated = validate_image_bytes(_encode_png(arr), "bicolor_diseased_rose.png")
    result = predict_blossom_disease(validated, crop_type="rose")
    assert result.is_reliable is True
    assert result.predicted_disease == "Black Spot"
    assert result.features["dark_necrotic_ratio"] >= 0.03


def test_diseased_crimson_rose_with_dark_brown_spots_detects_black_spot() -> None:
    crimson_diseased = _make_garden_scene(
        (212, 18, 28),
        (42, 82, 30),
        petal_fold=True,
        lesions=[(82, 92, 12), (132, 96, 13), (105, 134, 12)],
    )
    with Image.open(io.BytesIO(crimson_diseased)) as img:
        arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:224, 0:224]
    for sx, sy, sr in [(74, 124, 11), (144, 126, 11)]:
        sd = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
        arr[sd < sr] = np.array([78, 18, 12], dtype=np.float32)

    validated = validate_image_bytes(_encode_png(arr), "crimson_diseased_rose.png")
    result = predict_blossom_disease(validated, crop_type="rose")
    assert result.is_reliable is True
    assert result.predicted_disease == "Black Spot"
    assert result.features["dark_necrotic_ratio"] >= 0.025


def test_diseased_marigold_with_dark_brown_spots_detects_black_spot() -> None:
    marigold_diseased = _make_garden_scene(
        (242, 162, 26),
        (42, 82, 30),
        radius=85,
        inner_rgb=(235, 132, 18),
        petal_fold=True,
    )
    with Image.open(io.BytesIO(marigold_diseased)) as img:
        arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:224, 0:224]
    for sx, sy, sr in [(76, 86, 12), (134, 92, 13), (96, 138, 12), (142, 132, 11)]:
        sd = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
        arr[sd < sr] = np.array([82, 44, 12], dtype=np.float32)

    validated = validate_image_bytes(_encode_png(arr), "marigold_diseased.png")
    result = predict_blossom_disease(validated, crop_type="marigold")
    assert result.is_reliable is True
    assert result.predicted_disease == "Black Spot"
    assert result.features["dark_necrotic_ratio"] >= 0.03
