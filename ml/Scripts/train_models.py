from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml" / "src"))

from sign_recognition.features.normalization import (  # noqa: E402
    FEATURE_COUNT,
    FEATURE_NAMES,
)
from sign_recognition.data.dataset import validate_feature_matrix  # noqa: E402
from sign_recognition.training.evaluation import evaluate_classifier  # noqa: E402


def group_split(frame: pd.DataFrame, test_size: float, random_state: int):
    """Split by signer ID; ensure all labels occur in both resulting partitions."""
    splitter = GroupShuffleSplit(
        n_splits=80, test_size=test_size, random_state=random_state
    )
    X_dummy = np.zeros((len(frame), 1))
    y = frame["label"].astype(str).to_numpy()
    groups = frame["signer_id"].astype(str).to_numpy()
    all_labels = set(y)

    for train_idx, test_idx in splitter.split(X_dummy, y, groups):
        if set(y[train_idx]) == all_labels and set(y[test_idx]) == all_labels:
            return train_idx, test_idx

    raise ValueError(
        "Could not create a signer-independent split containing every class "
        "in both partitions. Collect more signers per class, simplify the "
        "vocabulary for the pilot, or use a separate held-out signer test set."
    )


def make_model(model_name: str):
    if model_name == "logistic_regression":
        return Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(
                max_iter=3000, class_weight="balanced", random_state=42
            )),
        ])
    if model_name == "svm":
        return Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", SVC(
                kernel="rbf", C=3.0, gamma="scale",
                class_weight="balanced", probability=True, random_state=42
            )),
        ])
    if model_name == "random_forest":
        return Pipeline([
            ("classifier", RandomForestClassifier(
                n_estimators=400, class_weight="balanced_subsample",
                min_samples_leaf=2, random_state=42, n_jobs=-1
            )),
        ])
    raise ValueError(f"Unknown model: {model_name}")


def load_dataset(path: Path, language: str):
    frame = pd.read_csv(path)
    if frame.empty:
        raise ValueError("Dataset is empty.")

    required = {"language", "label", "signer_id", "session_id", *FEATURE_NAMES}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if not frame["language"].astype(str).str.lower().eq(language).all():
        raise ValueError(f"Dataset language must be {language!r} only.")

    frame = frame.copy()
    frame["label"] = frame["label"].astype(str).str.strip()
    frame["signer_id"] = frame["signer_id"].astype(str).str.strip()

    if frame[["label", "signer_id"]].eq("").any().any():
        raise ValueError("Empty label or signer ID found.")
    if frame["label"].nunique() < 2:
        raise ValueError("At least two classes are required.")

    X = frame[FEATURE_NAMES].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    validate_feature_matrix(X)

    # Every class must have at least 3 different signers for a 3-way group split.
    signer_per_class = frame.groupby("label")["signer_id"].nunique()
    insufficient = signer_per_class[signer_per_class < 3]
    if not insufficient.empty:
        raise ValueError(
            "Signer-independent train/validation/test evaluation requires "
            "at least 3 distinct real signers per class. Insufficient classes: "
            f"{insufficient.to_dict()}. Do not use pseudo-signer IDs as real signers."
        )
    return frame.reset_index(drop=True), X, frame["label"].to_numpy(str)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Train separate static sign classifiers for ASL or ISL."
    )
    parser.add_argument("--language", choices=["asl", "isl"], required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--models", nargs="+",
                        choices=["logistic_regression", "svm", "random_forest"],
                        default=["logistic_regression", "svm", "random_forest"])
    parser.add_argument("--random-state", type=int, default=42)
    args = parser.parse_args()

    if not args.input.is_file():
        print(f"Dataset not found: {args.input}")
        return 2

    try:
        frame, X, y = load_dataset(args.input, args.language)

        # First reserve 15% of signers as a final test group.
        remaining_idx, test_idx = group_split(
            frame, test_size=0.15, random_state=args.random_state
        )
        remaining = frame.iloc[remaining_idx].reset_index(drop=True)
        X_remaining = X[remaining_idx]
        y_remaining = y[remaining_idx]

        # Then reserve 15% of the total dataset (about 17.6% of remaining)
        # for validation. Test groups are never used for model selection.
        train_local, val_local = group_split(
            remaining, test_size=0.1765, random_state=args.random_state + 1
        )
        train_idx = remaining_idx[train_local]
        val_idx = remaining_idx[val_local]

        X_train, y_train = X[train_idx], y[train_idx]
        X_val, y_val = X[val_idx], y[val_idx]
        X_test, y_test = X[test_idx], y[test_idx]

        labels = sorted(np.unique(y).tolist())
        print(f"Language: {args.language.upper()}")
        print(f"Samples: {len(frame)} | Classes: {len(labels)}")
        print(
            f"Train: {len(train_idx)} | Validation: {len(val_idx)} | "
            f"Test: {len(test_idx)}"
        )
        print(
            "Signer groups — train:",
            frame.iloc[train_idx]["signer_id"].nunique(),
            "validation:",
            frame.iloc[val_idx]["signer_id"].nunique(),
            "test:",
            frame.iloc[test_idx]["signer_id"].nunique(),
        )

        artifact_dir = ROOT / "artifacts" / args.language / "static"
        report_dir = ROOT / "reports" / args.language
        artifact_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)

        comparison = {}
        fitted_models = {}

        for model_name in args.models:
            print(f"\nTraining {model_name} ...")
            model = make_model(model_name)
            model.fit(X_train, y_train)

            val_predictions = model.predict(X_val)
            validation_f1 = float(
                f1_score(y_val, val_predictions, average="macro", zero_division=0)
            )
            comparison[model_name] = {"validation_f1_macro": validation_f1}
            fitted_models[model_name] = model
            print(f"Validation macro-F1: {validation_f1:.4f}")

        best_name = max(
            comparison, key=lambda name: comparison[name]["validation_f1_macro"]
        )
        best_model = fitted_models[best_name]

        # The validation set selects the model. The held-out test set is used
        # once for the final unbiased estimate; do not tune on its results.
        metrics, class_report = evaluate_classifier(
            best_model, X_test, y_test, labels, report_dir, best_name
        )

        model_path = artifact_dir / "model.joblib"
        joblib.dump(best_model, model_path)

        metadata = {
            "language": args.language,
            "task": "static_isolated_sign_classification",
            "model_name": best_name,
            "feature_count": FEATURE_COUNT,
            "feature_names": list(FEATURE_NAMES),
            "classes": labels,
            "metrics": metrics,
            "validation_comparison": comparison,
            "split_method": "GroupShuffleSplit by signer_id",
            "split_sizes": {
                "train": int(len(train_idx)),
                "validation": int(len(val_idx)),
                "test": int(len(test_idx)),
            },
            "signer_counts": {
                "train": int(frame.iloc[train_idx]["signer_id"].nunique()),
                "validation": int(frame.iloc[val_idx]["signer_id"].nunique()),
                "test": int(frame.iloc[test_idx]["signer_id"].nunique()),
            },
            "trained_at_utc": datetime.now(timezone.utc).isoformat(),
            "input_dataset": str(args.input),
        }

        (artifact_dir / "model_metadata.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
        (report_dir / "model_comparison.json").write_text(
            json.dumps(comparison, indent=2), encoding="utf-8"
        )
        (report_dir / "test_metrics.json").write_text(
            json.dumps(metrics, indent=2), encoding="utf-8"
        )

        print("\nBest model:", best_name)
        print("Final held-out test metrics:")
        print(json.dumps(metrics, indent=2))
        print(f"\nModel saved: {model_path}")
        print(f"Metadata saved: {artifact_dir / 'model_metadata.json'}")
        print(f"Reports saved: {report_dir}")
        return 0

    except Exception as exc:
        print(f"TRAINING FAILED: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())