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
    "left_present",
    "right_present",
    "left_handedness_confidence",
    "right_handedness_confidence",
    "inter_wrist_distance",
]

# Stage 5 canonical names, in exact order:
# left landmark 00 x/y/z ... left landmark 20 x/y/z,
# then right landmark 00 x/y/z ... right landmark 20 x/y/z.
COORDINATE_FEATURE_NAMES = list(FEATURE_NAMES[:126])

REQUIRED_STAGE6_COLUMNS = set(METADATA_COLUMNS + EXTRA_COLUMNS)


class DatasetError(ValueError):
    """Raised when an input dataset cannot safely be used."""


def _find_coordinate_columns(columns: Iterable[str]) -> list[str]:
    """Return coordinate columns in the physical order stored in the CSV."""
    found = [
        str(column)
        for column in columns
        if str(column).startswith("left_") or str(column).startswith("right_")
    ]
    # Extra feature columns also begin with left_/right_; exclude them.
    found = [c for c in found if c not in EXTRA_COLUMNS]
    if len(found) != 126:
        raise DatasetError(
            f"Expected 126 coordinate columns, found {len(found)}. "
            "Check the Stage 6 CSV schema."
        )
    return found


def validate_feature_matrix(X: np.ndarray) -> None:
    if X.ndim != 2:
        raise DatasetError(f"Feature matrix must be 2D; got shape {X.shape}.")
    if X.shape[1] != FEATURE_COUNT:
        raise DatasetError(
            f"Expected {FEATURE_COUNT} features per row; got {X.shape[1]}."
        )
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


def load_stage6_csv(path: str | Path, expected_language: str) -> pd.DataFrame:
    """Load one Stage 6 CSV and reconstruct canonical 131-feature columns."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)

    if expected_language not in {"asl", "isl"}:
        raise DatasetError("expected_language must be 'asl' or 'isl'.")

    frame = pd.read_csv(path)

    missing = REQUIRED_STAGE6_COLUMNS - set(frame.columns)
    if missing:
        raise DatasetError(f"{path.name}: missing metadata/extra columns: {sorted(missing)}")

    coordinate_columns = _find_coordinate_columns(frame.columns)
    if frame.empty:
        raise DatasetError(f"{path.name}: CSV has no samples.")

    if not frame["language"].astype(str).str.lower().eq(expected_language).all():
        raise DatasetError(
            f"{path.name}: language column does not consistently equal {expected_language!r}."
        )

    # The Stage 6 exporter writes values in Stage 5's interleaved order.
    # Preserve their physical column order; only rename them canonically.
    coordinates = frame[coordinate_columns].apply(pd.to_numeric, errors="coerce")
    extras = frame[EXTRA_COLUMNS].apply(pd.to_numeric, errors="coerce")

    if coordinates.isna().any().any() or extras.isna().any().any():
        raise DatasetError(f"{path.name}: non-numeric or missing feature values.")

    X = np.column_stack(
        [
            coordinates.to_numpy(dtype=np.float64),
            extras.to_numpy(dtype=np.float64),
        ]
    )
    validate_feature_matrix(X)

    metadata = frame[METADATA_COLUMNS].copy()
    metadata["language"] = expected_language
    metadata["label"] = metadata["label"].astype(str).str.strip()
    metadata["signer_id"] = metadata["signer_id"].astype(str).str.strip()
    metadata["session_id"] = metadata["session_id"].astype(str).str.strip()

    if metadata[["label", "signer_id", "session_id"]].eq("").any().any():
        raise DatasetError(f"{path.name}: empty label, signer_id, or session_id.")
    if metadata["sample_id"].duplicated().any():
        raise DatasetError(f"{path.name}: duplicate sample_id values.")

    features = pd.DataFrame(X, columns=FEATURE_NAMES)
    result = pd.concat([metadata.reset_index(drop=True), features], axis=1)
    result["source_file"] = path.name
    return result


def discover_csv_files(root: str | Path) -> list[Path]:
    root = Path(root)
    if not root.exists():
        return []
    return sorted(p for p in root.rglob("*.csv") if p.is_file())


def prepare_language_csvs(
    input_root: str | Path,
    output_path: str | Path,
    language: str,
) -> pd.DataFrame:
    files = discover_csv_files(input_root)
    if not files:
        raise DatasetError(f"No CSV files found under {input_root}")

    frames = [load_stage6_csv(path, language) for path in files]
    combined = pd.concat(frames, ignore_index=True)

    # Avoid silently training on duplicate samples.
    duplicate_ids = combined["sample_id"].duplicated(keep=False)
    if duplicate_ids.any():
        duplicates = combined.loc[duplicate_ids, "sample_id"].astype(str).tolist()[:10]
        raise DatasetError(
            "Duplicate sample_id values across input CSVs. "
            f"Examples: {duplicates}. Give each exported sample a globally unique ID."
        )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(output_path, index=False)
    return combined