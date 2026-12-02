# ml/tests/test_normalization.py

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "ml" / "src"))

from sign_recognition.features.normalization import (  # noqa: E402
    FEATURE_COUNT,
    FEATURE_NAMES,
    build_landmark_feature_vector,
)


def make_test_hand(handedness="Left", offset_x=0.0):
    """Build deterministic 21-point landmarks for feature tests."""
    landmarks = []
    for index in range(21):
        landmarks.append(
            {
                "x": 0.35 + offset_x + (index % 5) * 0.012,
                "y": 0.35 + (index // 5) * 0.018,
                "z": -0.002 * index,
            }
        )

    # Set non-degenerate wrist and palm MCP positions to produce a valid scale.
    landmarks[0] = {"x": 0.45 + offset_x, "y": 0.72, "z": 0.0}
    landmarks[5] = {"x": 0.39 + offset_x, "y": 0.49, "z": -0.01}
    landmarks[9] = {"x": 0.44 + offset_x, "y": 0.46, "z": -0.01}
    landmarks[13] = {"x": 0.49 + offset_x, "y": 0.48, "z": -0.01}
    landmarks[17] = {"x": 0.54 + offset_x, "y": 0.51, "z": -0.01}

    return {
        "landmarks": landmarks,
        "worldLandmarks": [],
        "handedness": handedness,
        "handednessScore": 0.97,
    }


def test_feature_schema_has_131_unique_names():
    assert FEATURE_COUNT == 131
    assert len(FEATURE_NAMES) == 131
    assert len(set(FEATURE_NAMES)) == 131


def test_one_hand_returns_valid_131_vector():
    result = build_landmark_feature_vector(
        [make_test_hand("Left")],
        image_width=640,
        image_height=480,
    )

    assert result["is_valid"] is True
    assert result["feature_count"] == 131
    assert len(result["features"]) == 131
    assert result["hand_count"] == 1
    assert result["features"][126] == 1.0
    assert result["features"][127] == 0.0
    assert result["features"][128] == pytest.approx(0.97)
    assert result["features"][129] == 0.0
    assert result["features"][130] == 0.0
    assert result["features"][63:126] == [0.0] * 63


def test_two_hands_fill_both_slots():
    result = build_landmark_feature_vector(
        [make_test_hand("Left"), make_test_hand("Right", offset_x=0.18)],
        image_width=640,
        image_height=480,
    )

    assert result["is_valid"] is True
    assert result["hand_count"] == 2
    assert result["features"][126:130] == pytest.approx([1.0, 1.0, 0.97, 0.97])
    assert result["features"][130] > 0.0


def test_no_hand_returns_invalid_fixed_length_zero_vector():
    result = build_landmark_feature_vector([], image_width=640, image_height=480)

    assert result["is_valid"] is False
    assert result["feature_count"] == 131
    assert result["features"] == [0.0] * 131


def test_invalid_landmark_count_is_ignored():
    hand = make_test_hand("Left")
    hand["landmarks"] = hand["landmarks"][:20]

    result = build_landmark_feature_vector([hand], image_width=640, image_height=480)

    assert result["is_valid"] is False
    assert result["hand_count"] == 0


def test_mirrored_input_swaps_handedness_slots():
    result = build_landmark_feature_vector(
        [make_test_hand("Left")],
        image_width=640,
        image_height=480,
        input_image_mirrored=True,
    )

    # Actual input was flipped, so MediaPipe's Left label is mapped to Right.
    assert result["features"][126] == 0.0
    assert result["features"][127] == 1.0


def test_invalid_image_dimensions_return_invalid_result():
    result = build_landmark_feature_vector(
        [make_test_hand("Left")], image_width=0, image_height=480
    )
    assert result["is_valid"] is False
    assert len(result["features"]) == 131