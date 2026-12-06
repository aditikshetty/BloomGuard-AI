"""Calibration / export helper keeping registry weights and preprocessing spec in sync."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.ml.model_loader import DEFAULT_WEIGHTS  # noqa: E402


def export_baseline_registry(output_path: Path) -> None:
    """Write calibrated baseline screening artifact to the model registry."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        json.dump(DEFAULT_WEIGHTS, fh, indent=2)
    print(f"Exported screening baseline artifact to {output_path}")


if __name__ == "__main__":
    target = ROOT_DIR / "ml" / "model_registry" / "blossom_model_v1.json"
    export_baseline_registry(target)
