from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from sign_recognition.data.dataset import DatasetError, validate_feature_matrix
from sign_recognition.features.normalization import FEATURE_COUNT, FEATURE_NAMES


def valid_matrix(rows=3):
    X = np.zeros((rows, FEATURE_COUNT), dtype=float)
    X[:, 0:3] = 0.1
    X[:, 126] = 1.0
    X[:, 128] = 0.9
    return X


def test_feature_schema_has_131_unique_names():
    assert FEATURE_COUNT == 131
    assert len(FEATURE_NAMES) == 131
    assert len(set(FEATURE_NAMES)) == 131


def test_valid_feature_matrix_passes():
    validate_feature_matrix(valid_matrix())


def test_wrong_feature_count_fails():
    with pytest.raises(DatasetError):
        validate_feature_matrix(np.zeros((2, 130)))


def test_nan_fails():
    X = valid_matrix()
    X[0, 5] = np.nan
    with pytest.raises(DatasetError):
        validate_feature_matrix(X)


def test_no_hands_fails():
    X = valid_matrix()
    X[0, 126:128] = 0
    with pytest.raises(DatasetError):
        validate_feature_matrix(X)


def test_presence_must_be_binary():
    X = valid_matrix()
    X[0, 126] = 0.5
    with pytest.raises(DatasetError):
        validate_feature_matrix(X)


def test_confidence_must_be_between_zero_and_one():
    X = valid_matrix()
    X[0, 128] = 1.5
    with pytest.raises(DatasetError):
        validate_feature_matrix(X)