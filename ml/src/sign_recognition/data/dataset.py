from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from sign_recognition.features.normalization import FEATURE_COUNT, FEATURE_NAMES

METADATA_COLUMNS = [
    "sample_id", "language", "label", "signer_id", "session_id",
    "captured_at", "camera_width", "camera_height",
]
EXTRA_COLUMNS = [
    "left_present", "right_present",
    "left_handedness_confidence", "right_handedness_confidence",
    "inter_wrist_distance",
]
COORDINATE_FEATURE_NAMES = list(FEATURE_NAMES[:126])
REQUIRED_STAGE6_COLUMNS = set(METADATA_COLUMNS + EXTRA_COLUMNS)


class DatasetError(ValueError):
    """Raised when an input dataset cannot safely be used."""


def _find_coordinate_columns(columns: Iterable[str]) -> list[str]:
    """Return the 126 coordinate columns in their stored CSV order.

    Stage 6 exports the feature values in interleaved landmark order. The
    browser collector's legacy header labels are axis-grouped, but its row
    values are still interleaved. Therefore, physical CSV order is deliberate:
    do not sort or reorder these columns by their header text.
    """
    found = [
        str(column) for column in columns
        if (str(column).startswith("left_") or str(column).startswith("right_"))
        and str(column) not in EXTRA_COLUMNS
    ]
    if len(found) != 126:
        raise DatasetError(
            f"Expected 126 coordinate columns, found {len(found)}. "
            "Check the Stage 6 CSV schema and do not include unrelated left_/right_ columns."
        )

    canonical = set(COORDINATE_FEATURE_NAMES)
    legacy_browser = {
        f"{side}_{index}_{axis}"
        for side in ("left", "right")
        for axis in ("x", "y", "z")
        for index in range(21)
    }
    actual = set(found)
    if actual != canonical and actual != legacy_browser:
        missing = sorted(canonical - actual)
        raise DatasetError(
            "Coordinate headers do not match the supported Stage 6 schema. "
            f"Examples of missing canonical headers: {missing[:6]}"
        )
    return found


def validate_feature_matrix(X: np.ndarray) -> None:
    if X.ndim != 2:
        raise DatasetError(f"Feature matrix must be 2D; got shape {X.shape}.")
    if X.shape[1] != FEATURE_COUNT:
        raise DatasetError(
            f"Expected {FEATURE_COUNT} features per row; got {X.shape[1]}."
        )
    if X.shape[0] == 0:
        raise DatasetError("Feature matrix has zero samples.")
    if not np.isfinite(X).all():
        raise DatasetError("Feature matrix contains NaN or infinite values.")
    if not np.isin(X[:, 126:128], [0.0, 1.0]).all():
        raise DatasetError("Hand-presence features must be 0 or 1.")
    if ((X[:, 128:130] < 0) | (X[:, 128:130] > 1)).any():
        raise DatasetError("Handedness confidence must be in [0, 1].")
    if (X[:, 130] < 0).any():
        raise DatasetError("Inter-wrist distance cannot be negative.")
    if (X[:, 126:128].sum(axis=1) == 0).any():
        raise DatasetError("At least one hand must be present in every sample.")
    # The normalizer clips all landmark coordinates and inter-wrist distance
    # to this range. Reject incompatible or corrupted feature exports.
    if (np.abs(X[:, :126]) > 8.0).any() or (X[:, 130] > 8.0).any():
        raise DatasetError("Landmark coordinates and inter-wrist distance must be within [-8, 8].")


def load_stage6_csv(path: str | Path, expected_language: str) -> pd.DataFrame:
    """Load one Stage 6 CSV and reconstruct the canonical 131-feature schema."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    if expected_language not in {"asl", "isl"}:
        raise DatasetError("expected_language must be 'asl' or 'isl'.")

    try:
        frame = pd.read_csv(path)
    except Exception as exc:
        raise DatasetError(f"{path.name}: unable to read CSV: {exc}") from exc

    missing = REQUIRED_STAGE6_COLUMNS - set(frame.columns)
    if missing:
        raise DatasetError(
            f"{path.name}: missing metadata/extra columns: {sorted(missing)}"
        )
    if frame.empty:
        raise DatasetError(f"{path.name}: CSV has no samples.")

    coordinate_columns = _find_coordinate_columns(frame.columns)
    language_values = frame["language"].astype("string").str.strip().str.lower()
    if language_values.isna().any() or not language_values.eq(expected_language).all():
        found = sorted(language_values.dropna().unique().tolist())
        raise DatasetError(
            f"{path.name}: expected only language={expected_language!r}; found {found}."
        )

    coordinates = frame[coordinate_columns].apply(pd.to_numeric, errors="coerce")
    extras = frame[EXTRA_COLUMNS].apply(pd.to_numeric, errors="coerce")
    if coordinates.isna().any().any() or extras.isna().any().any():
        raise DatasetError(f"{path.name}: non-numeric or missing feature values.")

    X = np.column_stack([
        coordinates.to_numpy(dtype=np.float64),
        extras.to_numpy(dtype=np.float64),
    ])
    validate_feature_matrix(X)

    metadata = frame[METADATA_COLUMNS].copy()
    metadata["language"] = expected_language
    for column in ("sample_id", "label", "signer_id", "session_id"):
        metadata[column] = metadata[column].astype("string").str.strip()
        if metadata[column].isna().any() or metadata[column].eq("").any():
            raise DatasetError(f"{path.name}: empty or missing {column} values.")
    if metadata["sample_id"].duplicated().any():
        examples = metadata.loc[
            metadata["sample_id"].duplicated(keep=False), "sample_id"
        ].astype(str).tolist()[:5]
        raise DatasetError(f"{path.name}: duplicate sample_id values: {examples}")

    result = pd.concat(
        [metadata.reset_index(drop=True), pd.DataFrame(X, columns=FEATURE_NAMES)],
        axis=1,
    )
    result["source_file"] = path.name
    return result


def discover_csv_files(root: str | Path) -> list[Path]:
    root = Path(root)
    if not root.exists():
        return []
    if not root.is_dir():
        raise DatasetError(f"Input path is not a directory: {root}")
    return sorted(path for path in root.rglob("*.csv") if path.is_file())


def prepare_language_csvs(
    input_root: str | Path,
    output_path: str | Path,
    language: str,
) -> pd.DataFrame:
    if language not in {"asl", "isl"}:
        raise DatasetError("language must be 'asl' or 'isl'.")
    files = discover_csv_files(input_root)
    if not files:
        raise DatasetError(
            f"No CSV files found under {input_root}. "
            "Check the selected language folder and copy Stage 6 exports into it."
        )

    output = Path(output_path).resolve()
    files = [path for path in files if path.resolve() != output]
    if not files:
        raise DatasetError("The input folder contains no source CSV files (only the output file).")

    frames = [load_stage6_csv(path, language) for path in files]
    combined = pd.concat(frames, ignore_index=True)

    duplicate_ids = combined["sample_id"].duplicated(keep=False)
    if duplicate_ids.any():
        examples = combined.loc[duplicate_ids, "sample_id"].astype(str).tolist()[:10]
        raise DatasetError(
            "Duplicate sample_id values across input CSVs. "
            f"Examples: {examples}. Give every captured sample a globally unique ID."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    try:
        combined.to_csv(temporary, index=False)
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()
    return combined
