"""End-to-end blossom disease inference runner with reliability & OOD gates."""

from __future__ import annotations

from dataclasses import dataclass

from app.ml.model_config import (
    ABSTAIN_MESSAGE,
    DISEASE_CLASSES,
    MAX_SKY_BLUE_RATIO,
    MIN_BOTANICAL_DOMAIN_RATIO,
    MIN_COLOR_STD,
    MIN_CONFIDENCE_THRESHOLD,
    MIN_FLORAL_PETAL_RATIO,
    MIN_PROBABILITY_MARGIN,
    MIN_SHARPNESS_LAPLACIAN_VAR,
    PREPROCESSING_SPEC,
)
from app.ml.model_loader import ModelRegistryLoader
from app.ml.preprocessing import preprocess_image
from app.ml.validation import ValidatedImage


@dataclass(frozen=True)
class PredictionResult:
    """Structured inference output with raw probabilities and reliability metadata."""

    predicted_disease: str
    top_candidate_class: str
    disease_category: str
    confidence: float
    severity: str
    is_reliable: bool
    is_trained_model: bool
    is_verified_diagnosis: bool
    unreliable_reason: str | None
    training_status: str
    class_probabilities: dict[str, float]
    class_index_mapping: dict[str, str]
    preprocessing_spec: dict[str, object]
    features: dict[str, float]
    quality_metrics: dict[str, float]
    model_name: str
    model_version: str
    image_dimensions: tuple[int, int]


def _has_minimum_disease_evidence(
    top_candidate: str,
    features: dict[str, float],
) -> bool:
    """Verify measurable disease lesion evidence exists before returning a disease class."""
    if top_candidate == "Healthy Blossom":
        return True
    lesion_total = features.get("dark_necrotic_ratio", 0.0) + features.get(
        "lesion_halo_ratio", 0.0
    )
    if top_candidate in {"Black Spot", "Bacterial Petal Spot"}:
        return lesion_total >= 0.025
    if top_candidate == "Botrytis Blight (Gray Mold)":
        return (
            features.get("gray_mold_ratio", 0.0) >= 0.06
            or features.get("dark_necrotic_ratio", 0.0) >= 0.03
        )
    if top_candidate == "Powdery Mildew":
        return features.get("powdery_white_ratio", 0.0) >= 0.08
    if top_candidate == "Petal Rust":
        return features.get("rust_orange_ratio", 0.0) >= 0.05
    return False


def _evaluate_reliability(
    quality_metrics: dict[str, float],
    confidence: float,
    margin: float,
    top_candidate: str = "Healthy Blossom",
    features: dict[str, float] | None = None,
) -> tuple[bool, str | None]:
    """Check focus sharpness, botanical domain membership, symptom support, and separation."""
    if quality_metrics.get("color_std", 0.0) < MIN_COLOR_STD:
        return False, "Image appears uniform or blank and lacks botanical detail."
    if quality_metrics.get("laplacian_variance", 0.0) < MIN_SHARPNESS_LAPLACIAN_VAR:
        return False, "Image is too blurry for reliable petal/lesion analysis."
    if (
        quality_metrics.get("sky_blue_ratio", 0.0) > MAX_SKY_BLUE_RATIO
        or quality_metrics.get("botanical_domain_ratio", 0.0) < MIN_BOTANICAL_DOMAIN_RATIO
        or quality_metrics.get("floral_petal_ratio", 0.0) < MIN_FLORAL_PETAL_RATIO
    ):
        return False, "Image appears unrelated to supported flower/blossom subjects."
    if features is not None and not _has_minimum_disease_evidence(top_candidate, features):
        return (
            False,
            "Observed visual evidence is insufficient for a reliable disease classification.",
        )
    if confidence < MIN_CONFIDENCE_THRESHOLD:
        return (
            False,
            f"Uncalibrated heuristic confidence ({confidence:.1%}) is below reliability threshold.",
        )
    if margin < MIN_PROBABILITY_MARGIN:
        return False, "Top predicted classes are too close to distinguish reliably."
    return True, None


def _derive_severity(
    disease: str,
    confidence: float,
    features: dict[str, float],
    is_reliable: bool,
) -> str:
    """Compute severity grade; never label unidentified samples as 'none'/healthy."""
    if not is_reliable:
        return "unknown"
    if disease == "Healthy Blossom":
        return "none"
    lesion_intensity = (
        features.get("dark_necrotic_ratio", 0.0)
        + features.get("lesion_halo_ratio", 0.0)
        + features.get("powdery_white_ratio", 0.0)
        + features.get("gray_mold_ratio", 0.0)
        + features.get("rust_orange_ratio", 0.0)
    )
    if confidence >= 0.75 and lesion_intensity >= 0.16:
        return "critical"
    if confidence >= 0.58 or lesion_intensity >= 0.10:
        return "high"
    if confidence >= 0.45:
        return "moderate"
    return "low"


def predict_blossom_disease(
    validated_image: ValidatedImage,
    crop_type: str = "general_flower",
    registry_path: str | None = None,
) -> PredictionResult:
    """Run preprocessing, heuristic scoring (uncalibrated), and conservative reliability gates."""
    del crop_type  # Crop label is preserved in API/DB context but never biases lesion scoring.
    sample = preprocess_image(validated_image.image)
    model = ModelRegistryLoader.get_model(registry_path)
    probabilities = model.predict_proba(sample.features)

    total_p = sum(probabilities.values()) or 1.0
    normalized_probs = {cls: round(probabilities[cls] / total_p, 4) for cls in model.classes}

    sorted_probs = sorted(normalized_probs.items(), key=lambda item: item[1], reverse=True)
    top_candidate, top_conf = sorted_probs[0]
    second_conf = sorted_probs[1][1] if len(sorted_probs) > 1 else 0.0
    margin = float(top_conf - second_conf)

    is_reliable, unreliable_reason = _evaluate_reliability(
        sample.quality_metrics,
        float(top_conf),
        margin,
        top_candidate=top_candidate,
        features=sample.features,
    )

    if is_reliable:
        predicted_disease = top_candidate
        spec = DISEASE_CLASSES.get(predicted_disease)
        category = spec.category if spec else "fungal"
    else:
        predicted_disease = ABSTAIN_MESSAGE
        category = "unidentified"

    severity = _derive_severity(predicted_disease, float(top_conf), sample.features, is_reliable)
    is_verified_diagnosis = bool(model.is_trained_model and is_reliable)

    return PredictionResult(
        predicted_disease=predicted_disease,
        top_candidate_class=top_candidate,
        disease_category=category,
        confidence=float(top_conf),
        severity=severity,
        is_reliable=is_reliable,
        is_trained_model=model.is_trained_model,
        is_verified_diagnosis=is_verified_diagnosis,
        unreliable_reason=unreliable_reason,
        training_status=model.training_status,
        class_probabilities=normalized_probs,
        class_index_mapping=model.class_index_mapping,
        preprocessing_spec=PREPROCESSING_SPEC,
        features={k: round(v, 4) for k, v in sample.features.items()},
        quality_metrics=sample.quality_metrics,
        model_name=model.model_name,
        model_version=model.version,
        image_dimensions=(validated_image.width, validated_image.height),
    )
