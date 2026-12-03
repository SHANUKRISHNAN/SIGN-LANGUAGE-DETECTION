from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from sign_recognition.data.dataset import (  # noqa: E402
    DatasetError,
    load_stage6_csv,
    prepare_language_csvs,
)
from sign_recognition.features.normalization import FEATURE_NAMES  # noqa: E402


def make_features():
    values = np.zeros(131, dtype=float)
    values[:126] = np.linspace(-0.5, 0.5, 126)
    values[126] = 1.0
    values[128] = 0.95
    return values


def make_stage6_frame(language="isl", labels=("hello",), signers=("s1",)):
    rows = []
    for index, (label, signer) in enumerate(
        (label, signer) for label in labels for signer in signers
    ):
        features = make_features()
        row = {
            "sample_id": f"sample-{index}",
            "language": language,
            "label": label,
            "signer_id": signer,
            "session_id": f"session-{signer}",
            "captured_at": "2026-12-03T10:00:00Z",
            "camera_width": 640,
            "camera_height": 480,
        }
        for position, name in enumerate(FEATURE_NAMES[:126]):
            row[name] = features[position]
        for position, name in enumerate(
            [
                "left_present", "right_present",
                "left_handedness_confidence",
                "right_handedness_confidence", "inter_wrist_distance",
            ],
            start=126,
        ):
            row[name] = features[position]
        rows.append(row)
    return pd.DataFrame(rows)


def test_load_canonical_stage6_csv_preserves_feature_order(tmp_path):
    source = tmp_path / "canonical.csv"
    expected = make_features()
    make_stage6_frame().to_csv(source, index=False)

    loaded = load_stage6_csv(source, "isl")
    actual = loaded.loc[0, list(FEATURE_NAMES)].to_numpy(dtype=float)

    np.testing.assert_allclose(actual, expected)
    assert loaded.loc[0, "language"] == "isl"


def test_load_legacy_browser_headers_preserves_physical_feature_order(tmp_path):
    source = tmp_path / "browser.csv"
    frame = make_stage6_frame()
    expected = make_features()

    # Browser exporter headers are axis-grouped, but feature values are
    # physically written in interleaved Stage 5 order. The loader supports it.
    grouped_headers = [
        *[f"{side}_{index}_{axis}"
          for side in ("left", "right")
          for axis in ("x", "y", "z")
          for index in range(21)],
    ]
    metadata = [
        "sample_id", "language", "label", "signer_id", "session_id",
        "captured_at", "camera_width", "camera_height",
        "left_present", "right_present", "left_handedness_confidence",
        "right_handedness_confidence", "inter_wrist_distance",
    ]
    row = frame.iloc[0]
    values = [
        row["sample_id"], row["language"], row["label"], row["signer_id"],
        row["session_id"], row["captured_at"], row["camera_width"],
        row["camera_height"], *expected[126:],
        *expected[:126],
    ]
    pd.DataFrame([values], columns=metadata + grouped_headers).to_csv(
        source, index=False
    )

    loaded = load_stage6_csv(source, "isl")
    actual = loaded.loc[0, list(FEATURE_NAMES)].to_numpy(dtype=float)
    np.testing.assert_allclose(actual, expected)


def test_wrong_language_is_rejected(tmp_path):
    source = tmp_path / "asl.csv"
    make_stage6_frame(language="asl").to_csv(source, index=False)
    with pytest.raises(DatasetError, match="expected only language"):
        load_stage6_csv(source, "isl")


def test_duplicate_sample_ids_across_files_are_rejected(tmp_path):
    first = tmp_path / "first.csv"
    second = tmp_path / "second.csv"
    frame = make_stage6_frame()
    frame.to_csv(first, index=False)
    frame.to_csv(second, index=False)

    with pytest.raises(DatasetError, match="Duplicate sample_id"):
        prepare_language_csvs(tmp_path, tmp_path / "out" / "dataset.csv", "isl")


def test_empty_metadata_is_rejected(tmp_path):
    source = tmp_path / "empty-id.csv"
    frame = make_stage6_frame()
    frame.loc[0, "signer_id"] = " "
    frame.to_csv(source, index=False)

    with pytest.raises(DatasetError, match="empty or missing signer_id"):
        load_stage6_csv(source, "isl")


def test_invalid_feature_range_is_rejected(tmp_path):
    source = tmp_path / "bad-range.csv"
    frame = make_stage6_frame()
    frame.loc[0, FEATURE_NAMES[0]] = 9.0
    frame.to_csv(source, index=False)

    with pytest.raises(DatasetError, match="within"):
        load_stage6_csv(source, "isl")


def test_prepare_creates_parent_and_canonical_output(tmp_path):
    source_dir = tmp_path / "input"
    source_dir.mkdir()
    make_stage6_frame().to_csv(source_dir / "pilot.csv", index=False)
    output = tmp_path / "processed" / "isl" / "dataset.csv"

    prepared = prepare_language_csvs(source_dir, output, "isl")

    assert output.is_file()
    assert len(prepared) == 1
    assert list(pd.read_csv(output).columns[8:8 + 131]) == list(FEATURE_NAMES)


def test_missing_input_directory_reports_clear_error(tmp_path):
    with pytest.raises(DatasetError, match="No CSV files found"):
        prepare_language_csvs(tmp_path / "missing", tmp_path / "out.csv", "isl")
