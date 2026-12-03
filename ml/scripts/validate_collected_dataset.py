from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

METADATA_COLUMNS = [
    "sample_id", "language", "label", "signer_id", "session_id",
    "captured_at", "camera_width", "camera_height",
]

COORDINATE_COLUMNS = [
    *[f"left_{i}_x" for i in range(21)],
    *[f"left_{i}_y" for i in range(21)],
    *[f"left_{i}_z" for i in range(21)],
    *[f"right_{i}_x" for i in range(21)],
    *[f"right_{i}_y" for i in range(21)],
    *[f"right_{i}_z" for i in range(21)],
]

EXTRA_COLUMNS = [
    "left_present", "right_present",
    "left_handedness_confidence",
    "right_handedness_confidence",
    "inter_wrist_distance",
]

REQUIRED_COLUMNS = METADATA_COLUMNS + EXTRA_COLUMNS + COORDINATE_COLUMNS


def validate_file(path: Path) -> bool:
    print(f"Checking: {path}")

    try:
        df = pd.read_csv(path)
    except Exception as exc:
        print(f"ERROR: Cannot read CSV: {exc}")
        return False

    missing = sorted(set(REQUIRED_COLUMNS) - set(df.columns))
    if missing:
        print("ERROR: Missing columns:", ", ".join(missing))
        return False

    if df.empty:
        print("ERROR: CSV has no samples.")
        return False

    if df["sample_id"].duplicated().any():
        print("ERROR: Duplicate sample_id values found.")
        return False

    if df[METADATA_COLUMNS].isna().any().any():
        print("ERROR: Required metadata is missing.")
        return False

    if not df["language"].isin(["asl", "isl"]).all():
        print("ERROR: language must be asl or isl.")
        return False

    numeric_columns = COORDINATE_COLUMNS + EXTRA_COLUMNS
    numeric = df[numeric_columns].apply(pd.to_numeric, errors="coerce")

    if numeric.isna().any().any():
        print("ERROR: Missing or non-numeric feature values.")
        return False

    values = numeric.to_numpy(dtype=np.float64)
    if not np.isfinite(values).all():
        print("ERROR: NaN or infinite values found.")
        return False

    for col in ["left_present", "right_present"]:
        if not numeric[col].isin([0, 1]).all():
            print(f"ERROR: {col} must be 0 or 1.")
            return False

    for col in [
        "left_handedness_confidence",
        "right_handedness_confidence",
    ]:
        if not numeric[col].between(0, 1).all():
            print(f"ERROR: {col} must be between 0 and 1.")
            return False

    if (numeric["inter_wrist_distance"] < 0).any():
        print("ERROR: Negative inter-wrist distance.")
        return False

    no_hands = (
        (numeric["left_present"] == 0)
        & (numeric["right_present"] == 0)
    )
    if no_hands.any():
        print(f"ERROR: {int(no_hands.sum())} rows have no detected hands.")
        return False

    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    print("\\nSamples by language and label:")
    print(df.groupby(["language", "label"]).size().to_string())
    print("\\nSamples by signer:")
    print(df.groupby("signer_id").size().to_string())
    print("\\nPASS: Dataset structure and values are valid.")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Stage 6 sign-language CSV data."
    )
    parser.add_argument("csv_path", type=Path)
    args = parser.parse_args()

    if not args.csv_path.exists():
        print(f"ERROR: File not found: {args.csv_path}")
        return 2

    return 0 if validate_file(args.csv_path) else 1


if __name__ == "__main__":
    sys.exit(main())