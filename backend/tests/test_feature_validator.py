# backend/tests/test_feature_validator.py

import math

import pytest

from app.ml.feature_validator import (
    FEATURE_COUNT,
    FeatureValidationError,
    validate_feature_vector,
)


def valid_vector():
    values = [0.0] * FEATURE_COUNT
    values[126] = 1.0  # left hand present
    values[128] = 0.95  # left handedness score
    return values


def test_accepts_valid_131_feature_vector():
    result = validate_feature_vector(valid_vector())
    assert len(result) == FEATURE_COUNT
    assert result[126] == 1.0


def test_rejects_wrong_feature_count():
    with pytest.raises(FeatureValidationError, match="Expected 131"):
        validate_feature_vector([0.0] * 130)


def test_rejects_nan_and_infinity():
    values = valid_vector()
    values[0] = math.nan
    with pytest.raises(FeatureValidationError, match="finite"):
        validate_feature_vector(values)


def test_rejects_non_numeric_value():
    values = valid_vector()
    values[10] = "not-a-number"
    with pytest.raises(FeatureValidationError, match="numeric"):
        validate_feature_vector(values)


def test_rejects_invalid_presence_flag():
    values = valid_vector()
    values[126] = 0.5
    with pytest.raises(FeatureValidationError, match="must be 0 or 1"):
        validate_feature_vector(values)


def test_rejects_missing_hand_with_nonzero_score():
    values = [0.0] * FEATURE_COUNT
    values[128] = 0.7
    with pytest.raises(FeatureValidationError, match="must be zero"):
        validate_feature_vector(values)


def test_rejects_out_of_range_coordinate():
    values = valid_vector()
    values[4] = 9.0
    with pytest.raises(FeatureValidationError, match="outside"):
        validate_feature_vector(values)