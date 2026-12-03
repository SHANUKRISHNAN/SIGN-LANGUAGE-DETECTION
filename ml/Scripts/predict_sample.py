from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser(description="Predict one row from a processed dataset.")
    parser.add_argument("--language", choices=["asl", "isl"], required=True)
    parser.add_argument("--input", type=Path, required=True,
                        help="Canonical processed CSV.")
    parser.add_argument("--row", type=int, default=0)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    artifact_dir = root / "artifacts" / args.language / "static"
    model_path = artifact_dir / "model.joblib"
    metadata_path = artifact_dir / "model_metadata.json"

    if not model_path.is_file() or not metadata_path.is_file():
        print("Model artifact not found. Train the model first.")
        return 2

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    frame = pd.read_csv(args.input)
    if args.row < 0 or args.row >= len(frame):
        print(f"Row index must be between 0 and {len(frame) - 1}.")
        return 2

    feature_names = metadata["feature_names"]
    X = frame.loc[[args.row], feature_names].apply(
        pd.to_numeric, errors="coerce"
    ).to_numpy(dtype=np.float64)

    if X.shape != (1, metadata["feature_count"]) or not np.isfinite(X).all():
        print("Selected row does not contain a valid feature vector.")
        return 1

    model = joblib.load(model_path)
    prediction = str(model.predict(X)[0])

    confidence = None
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(X)[0]
        confidence = float(np.max(probabilities))

    print("Language:", args.language.upper())
    print("Predicted sign:", prediction)
    if confidence is not None:
        print(f"Model probability for predicted class: {confidence:.4f}")
        print("Note: probability is not necessarily calibrated.")
    if "label" in frame.columns:
        print("Actual label:", frame.loc[args.row, "label"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())