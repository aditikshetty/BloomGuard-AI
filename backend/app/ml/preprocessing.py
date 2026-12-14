"""Image preprocessing, quality metrics, and local-contrast botanical feature extraction."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from app.ml.model_config import IMAGE_TARGET_SIZE


@dataclass(frozen=True)
class PreprocessedSample:
    """Normalized image tensor, botanical lesion features, and image quality metrics."""

    tensor: np.ndarray
    features: dict[str, float]
    quality_metrics: dict[str, float]


def preprocess_image(image: Image.Image) -> PreprocessedSample:
    """Resize RGB blossom image and extract normalized RGB/HSV/local-lesion statistics."""
    oriented = ImageOps.exif_transpose(image).convert("RGB")
    resized = oriented.resize(IMAGE_TARGET_SIZE, Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32) / 255.0

    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    delta = max_c - min_c
    saturation = np.where(max_c > 1e-6, delta / np.maximum(max_c, 1e-6), 0.0)
    brightness = max_c

    # Luminance & 2D Laplacian focus/sharpness metric
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    gray_255 = gray * 255.0
    laplacian = (
        4.0 * gray_255[1:-1, 1:-1]
        - gray_255[:-2, 1:-1]
        - gray_255[2:, 1:-1]
        - gray_255[1:-1, :-2]
        - gray_255[1:-1, 2:]
    )
    laplacian_variance = float(np.var(laplacian))
    color_std = float(np.std(arr))

    # Domain background masks (sky & foliage green) computed first for foreground gating
    foliage_green_mask = (g > r * 1.05) & (g > b * 1.05) & (saturation > 0.18) & (brightness > 0.15)
    sky_blue_mask = (b > r * 1.18) & (b > g * 1.05) & (saturation > 0.18)

    # Local (19x19) and broad foreground (~33-37px) luminance/brightness context
    gray_pil = Image.fromarray(np.clip(gray_255, 0, 255).astype(np.uint8))
    bright_pil = Image.fromarray(np.clip(brightness * 255.0, 0, 255).astype(np.uint8))
    local_mean = np.asarray(gray_pil.filter(ImageFilter.BoxBlur(9)), dtype=np.float32) / 255.0
    broad_mean = np.asarray(gray_pil.filter(ImageFilter.BoxBlur(16)), dtype=np.float32) / 255.0
    local_bright = np.asarray(bright_pil.filter(ImageFilter.BoxBlur(9)), dtype=np.float32) / 255.0
    broad_brightness = np.asarray(bright_pil.filter(ImageFilter.BoxBlur(18)), dtype=np.float32) / 255.0
    local_drop = local_mean - gray
    bright_drop = local_bright - brightness

    # Suppress dark backgrounds/ponds, foliage shadows, and naturally saturated crimson-magenta centers
    bg_dark = (gray < 0.16) & (broad_mean < 0.32)
    fg_botanical_context = ((broad_mean >= 0.38) | (broad_brightness >= 0.50)) & (~bg_dark)
    rich_floral_center = (r > g * 2.2) & (r > b * 1.8) & (b > g) & (saturation > 0.70)

    # Localized necrotic/dark lesion masks strictly on bright foreground botanical tissue
    dark_contrast_spot = (
        (local_drop > 0.13)
        & (gray < 0.44)
        & (saturation < 0.62)
        & fg_botanical_context
        & (~foliage_green_mask)
        & (~rich_floral_center)
    )
    red_petal_lesion = (
        (bright_drop > 0.12)
        & (local_drop > 0.09)
        & (brightness < 0.55)
        & (gray < 0.36)
        & fg_botanical_context
        & (~foliage_green_mask)
        & (~rich_floral_center)
    )
    brown_necrotic_spot = (
        (local_drop > 0.09)
        & (r > g)
        & (g >= b)
        & (gray < 0.48)
        & (saturation > 0.15)
        & (saturation < 0.90)
        & fg_botanical_context
        & (~foliage_green_mask)
        & (~rich_floral_center)
    )
    lesion_rim_mask = dark_contrast_spot | red_petal_lesion | brown_necrotic_spot
    rim_adjacency = (
        np.asarray(
            Image.fromarray((lesion_rim_mask.astype(np.uint8)) * 255).filter(ImageFilter.BoxBlur(10)),
            dtype=np.float32,
        )
        / 255.0
    )
    lesion_core_mask = (
        (gray < 0.30)
        & (rim_adjacency > 0.08)
        & (~foliage_green_mask)
        & (~rich_floral_center)
        & ((saturation < 0.62) | (g >= b))
    )
    dark_necrotic_mask = lesion_rim_mask | lesion_core_mask

    # Chlorotic yellow & halo adjacency around dark spots (guard healthy yellow/orange blooms)
    raw_yellow_mask = (r > 0.55) & (g > 0.48) & (b < 0.34) & ((r - b) > 0.22)
    yellow_orange_petal = (r > 0.55) & (g > 0.28) & (b < 0.30) & ((r - b) > 0.28)
    lesion_uint8 = (dark_necrotic_mask.astype(np.uint8)) * 255
    lesion_dilated = (
        np.asarray(Image.fromarray(lesion_uint8).filter(ImageFilter.BoxBlur(5)), dtype=np.float32)
        / 255.0
    )
    is_yellow_orange_bloom = float(np.mean(yellow_orange_petal & (lesion_dilated <= 0.04))) > 0.12
    chlorotic_yellow_mask = (
        np.zeros_like(raw_yellow_mask) if is_yellow_orange_bloom else raw_yellow_mask
    )
    lesion_halo_mask = chlorotic_yellow_mask & (lesion_dilated > 0.04) & (~dark_necrotic_mask)

    # Powdery white, gray mold, and rust masks (guard naturally orange/yellow blooms from rust bias)
    powdery_white_mask = (brightness > 0.78) & (saturation < 0.16) & (~dark_necrotic_mask)
    gray_mold_mask = (
        (brightness >= 0.26) & (brightness <= 0.62) & (saturation < 0.18) & (~dark_necrotic_mask)
    )
    rust_orange_mask = (
        (r > 0.55)
        & (g > 0.20)
        & (g < 0.56)
        & (b < 0.25)
        & ((r - b) > 0.30)
        & (~dark_necrotic_mask)
        & ((~is_yellow_orange_bloom) | (local_drop > 0.06))
    )

    # Domain masks: distinguish organic floral petals & foliage from non-flower objects/sky/UI
    floral_hue_mask = (
        ((r >= b * 0.85) | (powdery_white_mask & (saturation < 0.16)))
        & (~foliage_green_mask)
        & (~sky_blue_mask)
    )
    floral_petal_mask = (
        (saturation > 0.24) & (brightness > 0.24) & floral_hue_mask & (~dark_necrotic_mask)
    )

    # Clean healthy petal pixels must not sit adjacent to lesions or chlorotic halos
    clean_petal_mask = floral_petal_mask & (lesion_dilated <= 0.04) & (~lesion_halo_mask)
    botanical_domain_mask = floral_petal_mask | foliage_green_mask

    # Spatial gradient magnitude captures speckled/lesion texture variance
    gx = np.abs(np.diff(brightness, axis=1, prepend=brightness[:, :1]))
    gy = np.abs(np.diff(brightness, axis=0, prepend=brightness[:1, :]))
    edge_energy = float(np.mean(gx + gy))

    features = {
        "mean_r": float(np.mean(r)),
        "mean_g": float(np.mean(g)),
        "mean_b": float(np.mean(b)),
        "mean_saturation": float(np.mean(saturation)),
        "mean_brightness": float(np.mean(brightness)),
        "dark_necrotic_ratio": float(np.mean(dark_necrotic_mask)),
        "lesion_halo_ratio": float(np.mean(lesion_halo_mask)),
        "powdery_white_ratio": float(np.mean(powdery_white_mask)),
        "gray_mold_ratio": float(np.mean(gray_mold_mask)),
        "rust_orange_ratio": float(np.mean(rust_orange_mask)),
        "chlorotic_yellow_ratio": float(np.mean(chlorotic_yellow_mask)),
        "clean_petal_ratio": float(np.mean(clean_petal_mask)),
        "edge_energy": edge_energy,
    }
    quality_metrics = {
        "laplacian_variance": round(laplacian_variance, 2),
        "color_std": round(color_std, 4),
        "floral_petal_ratio": round(float(np.mean(floral_petal_mask | powdery_white_mask)), 4),
        "foliage_green_ratio": round(float(np.mean(foliage_green_mask)), 4),
        "botanical_domain_ratio": round(float(np.mean(botanical_domain_mask)), 4),
        "sky_blue_ratio": round(float(np.mean(sky_blue_mask)), 4),
    }
    return PreprocessedSample(tensor=arr, features=features, quality_metrics=quality_metrics)
