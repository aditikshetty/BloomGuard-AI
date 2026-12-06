"""Image upload validation for ML blossom inference."""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

from app.ml.model_config import MAX_IMAGE_DIMENSION, MIN_IMAGE_DIMENSION
from app.utils.error_handlers import AppError

ALLOWED_PIL_FORMATS: frozenset[str] = frozenset({"JPEG", "PNG", "WEBP"})


@dataclass(frozen=True)
class ValidatedImage:
    """Validated image payload ready for preprocessing and storage."""

    image: Image.Image
    raw_bytes: bytes
    detected_format: str
    extension: str
    width: int
    height: int


def validate_image_bytes(
    raw_bytes: bytes,
    filename: str = "upload.jpg",
    max_bytes: int = 10 * 1024 * 1024,
) -> ValidatedImage:
    """Verify binary image integrity, format, size, and dimensions before inference."""
    if not raw_bytes:
        raise AppError("Uploaded image file is empty.", status_code=400, code="EMPTY_IMAGE")
    if len(raw_bytes) > max_bytes:
        raise AppError(
            f"Image exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
            status_code=413,
            code="IMAGE_TOO_LARGE",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            detected_format = (probe.format or "").upper()
            probe.verify()
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise AppError(
            "Uploaded file is not a valid or readable image.",
            status_code=422,
            code="CORRUPT_OR_INVALID_IMAGE",
        ) from exc

    if detected_format not in ALLOWED_PIL_FORMATS:
        raise AppError(
            f"Unsupported image format '{detected_format or 'unknown'}'. Use JPEG, PNG, or WEBP.",
            status_code=415,
            code="UNSUPPORTED_MEDIA_TYPE",
        )

    with Image.open(io.BytesIO(raw_bytes)) as opened:
        # Apply EXIF orientation consistently so camera rotation matches training/evaluation.
        rgb_image = ImageOps.exif_transpose(opened).convert("RGB")
        width, height = rgb_image.size

    if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
        raise AppError(
            f"Image resolution ({width}x{height}) is too small. Minimum is {MIN_IMAGE_DIMENSION}x{MIN_IMAGE_DIMENSION}.",
            status_code=422,
            code="IMAGE_TOO_SMALL",
        )
    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        raise AppError(
            f"Image resolution ({width}x{height}) exceeds {MAX_IMAGE_DIMENSION}px limit.",
            status_code=422,
            code="IMAGE_DIMENSIONS_TOO_LARGE",
        )

    ext = "jpg" if detected_format == "JPEG" else detected_format.lower()
    return ValidatedImage(
        image=rgb_image,
        raw_bytes=raw_bytes,
        detected_format=detected_format,
        extension=ext,
        width=width,
        height=height,
    )
