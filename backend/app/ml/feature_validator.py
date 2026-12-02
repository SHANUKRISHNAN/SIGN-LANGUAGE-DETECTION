# backend/app/ml/feature_validator.py

from __future__ import annotations

import math
from numbers import Real
from typing import Sequence

FEATURE_COUNT = 131
MAX_ABS_FEATURE = 8.0


class FeatureValidationError(ValueError):
    """Raised when an incoming feature vector does not match the model schema."""


def validate_feature_vector(features: Sequence[Real]) -> list[float]:
    """Validate and return a safe list of 131 floats.

    Expected order:
      0..62    left-hand 21 x/y/z landmarks
      63..125  right-hand 21 x/y/z landmarks
      126      left_hand_present (0 or 1)
      127      right_hand_present (0 or 1)
      128      left_handedness_score (0..1)
      129      right_handedness_score (0..1)
      130      inter_wrist_distance (0..8)
    """

    if not isinstance(features, (list, tuple)):
        raise FeatureValidationError("Features must be a list or tuple of numbers.")

    if len(features) != FEATURE_COUNT:
        raise FeatureValidationError(
            f"Expected {FEATURE_COUNT} features, received {len(features)}."
        )

    values: list[float] = []
    for index, value in enumerate(features):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise FeatureValidationError(
                f"Feature at index {index} must be a numeric value."
            )

        converted = float(value)
        if not math.isfinite(converted):
            raise FeatureValidationError(
                f"Feature at index {index} must be finite; NaN and infinity are not allowed."
            )
        if abs(converted) > MAX_ABS_FEATURE:
            raise FeatureValidationError(
                f"Feature at index {index} is outside [-{MAX_ABS_FEATURE}, {MAX_ABS_FEATURE}]."
            )
        values.append(converted)

    for index, name in ((126, "left_hand_present"), (127, "right_hand_present")):
        if values[index] not in (0.0, 1.0):
            raise FeatureValidationError(f"{name} at index {index} must be 0 or 1.")

    for index, name in ((128, "left_handedness_score"), (129, "right_handedness_score")):
        if not 0.0 <= values[index] <= 1.0:
            raise FeatureValidationError(f"{name} at index {index} must be between 0 and 1.")

    if not 0.0 <= values[130] <= MAX_ABS_FEATURE:
        raise FeatureValidationError(
            "inter_wrist_distance at index 130 must be between 0 and 8."
        )

    # A missing slot must not carry a handedness score.
    if values[126] == 0.0 and values[128] != 0.0:
        raise FeatureValidationError(
            "Left handedness score must be zero when the left hand is absent."
        )
    if values[127] == 0.0 and values[129] != 0.0:
        raise FeatureValidationError(
            "Right handedness score must be zero when the right hand is absent."
        )

    return values