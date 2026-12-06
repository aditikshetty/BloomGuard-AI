"""Shared pytest fixtures for unit, integration, and API tests."""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest
from app import create_app
from app.extensions import db
from PIL import Image


def _build_textured_blossom(
    base_rgb: tuple[int, int, int],
    spots: list[tuple[int, int, int, tuple[int, int, int]]] | None = None,
    halo_rgb: tuple[int, int, int] | None = None,
) -> bytes:
    """Build a sharp 160x160 synthetic blossom image with realistic petal texture and optional lesions."""
    rng = np.random.default_rng(42)
    yy, xx = np.mgrid[0:160, 0:160]
    # Natural petal shading waves + micro-texture so Laplacian sharpness is realistic
    wave = 18.0 * np.sin(xx / 6.5) * np.cos(yy / 7.0) + rng.normal(0.0, 9.0, size=(160, 160))
    arr = np.zeros((160, 160, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = np.clip(base_rgb[c] + wave, 0, 255)

    # Add foliage corner for organic botanical context
    foliage_mask = (xx + yy) > 235
    arr[foliage_mask] = np.clip(
        np.array([65, 130, 52], dtype=np.float32) + wave[foliage_mask, None] * 0.8, 0, 255
    )

    if spots:
        for cx, cy, radius, spot_rgb in spots:
            dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            if halo_rgb is not None:
                halo = (dist >= radius) & (dist <= radius + 6)
                arr[halo] = np.array(halo_rgb, dtype=np.float32)
            core = dist < radius
            arr[core] = np.clip(
                np.array(spot_rgb, dtype=np.float32) + rng.normal(0.0, 5.0, size=arr[core].shape),
                0,
                255,
            )

    buf = io.BytesIO()
    Image.fromarray(arr.astype(np.uint8)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def app(tmp_path: Path):
    """Create a fresh Flask test application with isolated in-memory DB and upload folder."""
    application = create_app("testing")
    application.config.update(
        UPLOAD_FOLDER=str(tmp_path / "uploads"),
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
    )
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Return Flask test client."""
    return app.test_client()


@pytest.fixture()
def sample_image_bytes() -> bytes:
    """Create a sharp, textured healthy rose blossom PNG."""
    return _build_textured_blossom((220, 52, 95))


@pytest.fixture()
def diseased_image_bytes() -> bytes:
    """Create a sharp rose blossom with dark necrotic spots and yellow chlorotic halos."""
    spots = [
        (55, 60, 14, (32, 22, 18)),
        (100, 75, 16, (28, 20, 16)),
        (78, 112, 13, (35, 24, 20)),
        (125, 120, 11, (30, 22, 18)),
    ]
    return _build_textured_blossom((215, 58, 92), spots=spots, halo_rgb=(220, 198, 45))
