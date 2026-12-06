"""ML model configuration, canonical class index order, and reliability thresholds."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DiseaseClassSpec:
    """Metadata describing a supported flower/blossom disease class."""

    label: str
    category: str
    default_severity: str
    description: str


IMAGE_TARGET_SIZE: tuple[int, int] = (224, 224)
MIN_IMAGE_DIMENSION: int = 32
MAX_IMAGE_DIMENSION: int = 8192

# Canonical index order (must match trained/registered model output indices exactly).
CLASS_LABELS: tuple[str, ...] = (
    "Healthy Blossom",
    "Botrytis Blight (Gray Mold)",
    "Powdery Mildew",
    "Black Spot",
    "Petal Rust",
    "Bacterial Petal Spot",
)
CLASS_INDEX_TO_LABEL: dict[int, str] = {idx: label for idx, label in enumerate(CLASS_LABELS)}

PREPROCESSING_SPEC: dict[str, object] = {
    "target_size": list(IMAGE_TARGET_SIZE),
    "resampling": "BILINEAR",
    "color_space": "RGB",
    "exif_transpose": True,
    "normalization": "unit_0_1",
}

ABSTAIN_MESSAGE: str = (
    "Unable to identify — please upload a clearer image or consult an agricultural expert."
)

# Image quality, botanical domain, and prediction confidence thresholds.
MIN_SHARPNESS_LAPLACIAN_VAR: float = 60.0
MIN_COLOR_STD: float = 0.04
MIN_BOTANICAL_DOMAIN_RATIO: float = 0.22
MIN_FLORAL_PETAL_RATIO: float = 0.08
MAX_SKY_BLUE_RATIO: float = 0.45
MIN_CONFIDENCE_THRESHOLD: float = 0.50
MIN_PROBABILITY_MARGIN: float = 0.10

DISEASE_CLASSES: dict[str, DiseaseClassSpec] = {
    "Healthy Blossom": DiseaseClassSpec(
        label="Healthy Blossom",
        category="healthy",
        default_severity="none",
        description=(
            "Petals and foliage show vibrant pigmentation with no visible necrotic or fungal lesions."
        ),
    ),
    "Botrytis Blight (Gray Mold)": DiseaseClassSpec(
        label="Botrytis Blight (Gray Mold)",
        category="fungal",
        default_severity="high",
        description=(
            "Water-soaked brown petal spots and fuzzy gray-brown fungal sporulation under cool, humid air."
        ),
    ),
    "Powdery Mildew": DiseaseClassSpec(
        label="Powdery Mildew",
        category="fungal",
        default_severity="moderate",
        description=(
            "Talcum-like white mycelial patches on buds, calyxes, and young petals causing distortion."
        ),
    ),
    "Black Spot": DiseaseClassSpec(
        label="Black Spot",
        category="fungal",
        default_severity="high",
        description=(
            "Circular dark-brown to black lesions with fringed margins surrounded by chlorotic yellowing."
        ),
    ),
    "Petal Rust": DiseaseClassSpec(
        label="Petal Rust",
        category="fungal",
        default_severity="moderate",
        description=(
            "Orange-amber pustules on petal undersides and sepals spreading rapidly during warm mornings."
        ),
    ),
    "Bacterial Petal Spot": DiseaseClassSpec(
        label="Bacterial Petal Spot",
        category="bacterial",
        default_severity="high",
        description=(
            "Dark, water-soaked necrotic flecks with yellow halos that coalesce during rain splash."
        ),
    ),
}
