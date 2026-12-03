# ml/scripts/generate_feature_schema.py

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ML_SOURCE = PROJECT_ROOT / "ml" / "src"
sys.path.insert(0, str(ML_SOURCE))

from sign_recognition.features.normalization import FEATURE_COUNT, FEATURE_NAMES  # noqa: E402


def main() -> None:
    output_path = PROJECT_ROOT / "artifacts" / "shared" / "feature_schema.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    schema = {
        "schema_name": "asl_isl_hand_landmark_features",
        "schema_version": "1.0.0",
        "feature_count": FEATURE_COUNT,
        "coordinate_source": "MediaPipe image landmarks",
        "landmarks_per_hand": 21,
        "maximum_hands": 2,
        "hand_slot_order": ["left", "right"],
        "coordinate_order": ["x", "y", "z"],
        "normalization": {
            "x_pixels": "landmark.x * image_width",
            "y_pixels": "landmark.y * image_height",
            "z_pixels": "landmark.z * image_width",
            "origin": "midpoint of detected wrist positions in x/y",
            "scale": "mean 3D distance from each wrist to MCP landmarks 5, 9, 13, 17 across detected hands",
            "coordinate_formula": "((x_pixels - origin_x) / scale, (y_pixels - origin_y) / scale, z_pixels / scale)",
            "clip_min": -8.0,
            "clip_max": 8.0,
            "rounding": "none",
            "mirrored_input_default": False,
        },
        "metadata_order": [
            "left_hand_present",
            "right_hand_present",
            "left_handedness_score",
            "right_handedness_score",
            "inter_wrist_distance",
        ],
        "missing_hand_policy": "63 zero coordinates, presence=0, handedness_score=0",
        "features": [
            {"index": index, "name": name}
            for index, name in enumerate(FEATURE_NAMES)
        ],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    if len(schema["features"]) != FEATURE_COUNT:
        raise RuntimeError("Feature schema count does not match FEATURE_COUNT")

    output_path.write_text(
        json.dumps(schema, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Created: {output_path}")
    print(f"Feature count: {FEATURE_COUNT}")


if __name__ == "__main__":
    main()