from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from sign_recognition.features.normalization import FEATURE_NAMES  # noqa: E402
from sign_recognition.data.dataset import validate_feature_matrix  # noqa: E402


def audit(path: Path, report_path: Path) -> int:
    frame = pd.read_csv(path)
    required = {"language", "label", "signer_id", "session_id", *FEATURE_NAMES}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Dataset has zero rows.")

    X = frame[FEATURE_NAMES].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    validate_feature_matrix(X)

    duplicate_feature_rows = int(frame.duplicated(subset=FEATURE_NAMES).sum())
    duplicate_metadata_ids = (
        int(frame["sample_id"].duplicated().sum())
        if "sample_id" in frame.columns else None
    )

    class_counts = frame["label"].value_counts().sort_index()
    signer_counts = frame.groupby("label")["signer_id"].nunique().sort_index()
    session_counts = frame.groupby("label")["session_id"].nunique().sort_index()

    report = {
        "input_file": str(path),
        "language": str(frame["language"].iloc[0]),
        "rows": int(len(frame)),
        "feature_count": int(X.shape[1]),
        "class_count": int(frame["label"].nunique()),
        "signer_count": int(frame["signer_id"].nunique()),
        "duplicate_feature_rows": duplicate_feature_rows,
        "duplicate_sample_ids": duplicate_metadata_ids,
        "class_counts": {str(k): int(v) for k, v in class_counts.items()},
        "unique_signers_per_class": {str(k): int(v) for k, v in signer_counts.items()},
        "unique_sessions_per_class": {str(k): int(v) for k, v in session_counts.items()},
        "small_classes_below_20": {
            str(k): int(v) for k, v in class_counts.items() if v < 20
        },
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report, indent=2))
    print(f"\nAudit report saved to: {report_path}")

    if duplicate_feature_rows:
        print(
            "\nWARNING: exact duplicate feature rows exist. Inspect them before "
            "training; do not automatically delete legitimate repeated captures."
        )
    if any(value < 2 for value in signer_counts):
        print(
            "\nWARNING: at least one class has fewer than two signer IDs. "
            "A signer-independent split may not be possible."
        )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a canonical Stage 7 dataset.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    if not args.input.is_file():
        print(f"Dataset not found: {args.input}")
        return 2
    try:
        return audit(args.input, args.report)
    except Exception as exc:
        print(f"AUDIT FAILED: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from sign_recognition.features.normalization import FEATURE_NAMES  # noqa: E402
from sign_recognition.data.dataset import validate_feature_matrix  # noqa: E402


def audit(path: Path, report_path: Path) -> int:
    frame = pd.read_csv(path)
    required = {"language", "label", "signer_id", "session_id", *FEATURE_NAMES}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Dataset has zero rows.")

    X = frame[FEATURE_NAMES].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    validate_feature_matrix(X)

    duplicate_feature_rows = int(frame.duplicated(subset=FEATURE_NAMES).sum())
    duplicate_metadata_ids = (
        int(frame["sample_id"].duplicated().sum())
        if "sample_id" in frame.columns else None
    )

    class_counts = frame["label"].value_counts().sort_index()
    signer_counts = frame.groupby("label")["signer_id"].nunique().sort_index()
    session_counts = frame.groupby("label")["session_id"].nunique().sort_index()

    report = {
        "input_file": str(path),
        "language": str(frame["language"].iloc[0]),
        "rows": int(len(frame)),
        "feature_count": int(X.shape[1]),
        "class_count": int(frame["label"].nunique()),
        "signer_count": int(frame["signer_id"].nunique()),
        "duplicate_feature_rows": duplicate_feature_rows,
        "duplicate_sample_ids": duplicate_metadata_ids,
        "class_counts": {str(k): int(v) for k, v in class_counts.items()},
        "unique_signers_per_class": {str(k): int(v) for k, v in signer_counts.items()},
        "unique_sessions_per_class": {str(k): int(v) for k, v in session_counts.items()},
        "small_classes_below_20": {
            str(k): int(v) for k, v in class_counts.items() if v < 20
        },
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report, indent=2))
    print(f"\nAudit report saved to: {report_path}")

    if duplicate_feature_rows:
        print(
            "\nWARNING: exact duplicate feature rows exist. Inspect them before "
            "training; do not automatically delete legitimate repeated captures."
        )
    if any(value < 2 for value in signer_counts):
        print(
            "\nWARNING: at least one class has fewer than two signer IDs. "
            "A signer-independent split may not be possible."
        )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a canonical Stage 7 dataset.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    if not args.input.is_file():
        print(f"Dataset not found: {args.input}")
        return 2
    try:
        return audit(args.input, args.report)
    except Exception as exc:
        print(f"AUDIT FAILED: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())