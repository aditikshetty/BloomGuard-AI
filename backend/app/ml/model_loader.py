"""Thread-safe model loader enforcing class-index mapping and explicit provenance."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

import numpy as np

from app.ml.model_config import CLASS_LABELS, PREPROCESSING_SPEC
from app.utils.error_handlers import AppError

DEFAULT_WEIGHTS: dict[str, Any] = {
    "model_name": "bloomguard-blossom-heuristic-v2",
    "version": "2.0.0",
    "architecture": "LocalContrastBotanicalHeuristic",
    "is_trained_model": False,
    "training_status": "untrained_visual_heuristic_baseline",
    "classes": list(CLASS_LABELS),
    "preprocessing_spec": PREPROCESSING_SPEC,
    "temperature": 1.0,
    "feature_weights": {
        "Healthy Blossom": {
            "bias": 0.55,
            "clean_petal_ratio": 0.90,
            "mean_saturation": 0.35,
            "dark_necrotic_ratio": -26.0,
            "lesion_halo_ratio": -18.0,
            "powdery_white_ratio": -4.0,
            "gray_mold_ratio": -4.0,
            "rust_orange_ratio": -3.2,
        },
        "Botrytis Blight (Gray Mold)": {
            "bias": -0.95,
            "gray_mold_ratio": 4.6,
            "dark_necrotic_ratio": 2.4,
            "edge_energy": 0.8,
            "clean_petal_ratio": -0.35,
        },
        "Powdery Mildew": {
            "bias": -0.95,
            "powdery_white_ratio": 4.9,
            "mean_brightness": 0.5,
            "mean_saturation": -1.2,
            "clean_petal_ratio": -0.35,
        },
        "Black Spot": {
            "bias": -0.25,
            "dark_necrotic_ratio": 40.0,
            "lesion_halo_ratio": 22.0,
            "chlorotic_yellow_ratio": 0.0,
            "edge_energy": 0.85,
            "clean_petal_ratio": -0.15,
        },
        "Petal Rust": {
            "bias": -0.95,
            "rust_orange_ratio": 4.9,
            "chlorotic_yellow_ratio": 0.3,
            "edge_energy": 0.8,
            "clean_petal_ratio": -0.35,
        },
        "Bacterial Petal Spot": {
            "bias": -0.95,
            "dark_necrotic_ratio": 3.0,
            "lesion_halo_ratio": 1.8,
            "chlorotic_yellow_ratio": 0.0,
            "edge_energy": 1.1,
            "mean_g": 0.25,
        },
    },
}


class BlossomClassifierModel:
    """Botanical classifier verifying exact class-index order and preprocessing parity."""

    def __init__(self, spec: dict[str, Any]) -> None:
        self.model_name: str = str(spec.get("model_name", "unknown"))
        self.version: str = str(spec.get("version", "0.0.0"))
        self.architecture: str = str(spec.get("architecture", "unknown"))
        self.is_trained_model: bool = bool(spec.get("is_trained_model", False))
        self.training_status: str = str(
            spec.get("training_status", "untrained_visual_heuristic_baseline")
        )
        self.classes: list[str] = list(spec.get("classes", []))
        if tuple(self.classes) != CLASS_LABELS:
            raise AppError(
                "Model class labels do not match expected CLASS_LABELS index order.",
                status_code=503,
                code="MODEL_CLASS_MAPPING_ERROR",
            )
        self.preprocessing_spec: dict[str, Any] = dict(spec.get("preprocessing_spec", {}))
        if self.preprocessing_spec and (
            self.preprocessing_spec.get("target_size") != PREPROCESSING_SPEC["target_size"]
            or self.preprocessing_spec.get("color_space") != PREPROCESSING_SPEC["color_space"]
        ):
            raise AppError(
                "Model preprocessing specification does not match inference preprocessing.",
                status_code=503,
                code="MODEL_PREPROCESSING_MISMATCH",
            )
        self.temperature: float = max(0.1, float(spec.get("temperature", 1.0)))
        self.feature_weights: dict[str, dict[str, float]] = dict(spec.get("feature_weights", {}))
        self.class_index_mapping: dict[str, str] = {
            str(idx): label for idx, label in enumerate(self.classes)
        }

    def predict_proba(self, features: dict[str, float]) -> dict[str, float]:
        """Compute uncalibrated heuristic softmax scores ordered strictly by canonical class index."""
        logits: list[float] = []
        for cls_name in self.classes:
            weights = self.feature_weights.get(cls_name, {})
            score = float(weights.get("bias", 0.0))
            for feat_name, weight in weights.items():
                if feat_name == "bias":
                    continue
                score += float(weight) * float(features.get(feat_name, 0.0))
            logits.append(score / self.temperature)

        arr = np.array(logits, dtype=np.float64)
        arr -= np.max(arr)
        exp_scores = np.exp(arr)
        probs = exp_scores / np.sum(exp_scores)
        return {cls_name: float(prob) for cls_name, prob in zip(self.classes, probs, strict=True)}


class ModelRegistryLoader:
    """Singleton thread-safe model loader; fails explicitly rather than defaulting to healthy."""

    _lock = threading.Lock()
    _cached_path: str | None = None
    _cached_model: BlossomClassifierModel | None = None

    @classmethod
    def get_model(cls, registry_path: str | None = None) -> BlossomClassifierModel:
        resolved_key = str(Path(registry_path).resolve()) if registry_path else "default"
        with cls._lock:
            if cls._cached_model is not None and cls._cached_path == resolved_key:
                return cls._cached_model

            if registry_path:
                candidate = Path(registry_path)
                if not candidate.is_file():
                    raise AppError(
                        f"Configured model artifact not found at '{candidate}'.",
                        status_code=503,
                        code="MODEL_UNAVAILABLE",
                    )
                try:
                    with candidate.open("r", encoding="utf-8") as fh:
                        spec = json.load(fh)
                except (OSError, json.JSONDecodeError) as exc:
                    raise AppError(
                        "Failed to load model artifact JSON.",
                        status_code=503,
                        code="MODEL_LOAD_FAILED",
                    ) from exc
                if (
                    not isinstance(spec, dict)
                    or "classes" not in spec
                    or "feature_weights" not in spec
                ):
                    raise AppError(
                        "Model artifact schema is invalid.",
                        status_code=503,
                        code="MODEL_SCHEMA_INVALID",
                    )
            else:
                spec = DEFAULT_WEIGHTS

            cls._cached_model = BlossomClassifierModel(spec)
            cls._cached_path = resolved_key
            return cls._cached_model

    @classmethod
    def reset_cache(cls) -> None:
        with cls._lock:
            cls._cached_model = None
            cls._cached_path = None
