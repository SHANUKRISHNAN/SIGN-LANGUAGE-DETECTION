from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np

# Resolve the repository root:
# backend/app/services/model_service.py -> repository root
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ML_SOURCE = PROJECT_ROOT / "ml" / "src"

# Reuse the canonical feature schema and validator from Stage 7.
if str(ML_SOURCE) not in sys.path:
    sys.path.insert(0, str(ML_SOURCE))

from sign_recognition.data.dataset import (  # noqa: E402
    DatasetError,
    validate_feature_matrix,
)
from sign_recognition.features.normalization import (  # noqa: E402
    FEATURE_COUNT,
    FEATURE_NAMES,
)

SUPPORTED_LANGUAGES = {"asl", "isl"}


class ModelArtifactError(RuntimeError):
    """Raised when a saved model or its metadata is incompatible."""


def artifact_paths(language: str) -> tuple[Path, Path]:
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")

    model_dir = PROJECT_ROOT / "artifacts" / language / "static"
    return (
        model_dir / "model.joblib",
        model_dir / "model_metadata.json",
    )


@lru_cache(maxsize=2)
def _load_model_cached(
    language: str,
    model_path_string: str,
    metadata_path_string: str,
    model_mtime_ns: int,
    metadata_mtime_ns: int,
) -> dict[str, Any]:
    """Load a trusted local artifact once; file modification invalidates cache."""

    model_path = Path(model_path_string)
    metadata_path = Path(metadata_path_string)

    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ModelArtifactError(
            f"Could not read model metadata for {language.upper()}."
        ) from exc

    if metadata.get("language") != language:
        raise ModelArtifactError("Model language does not match the requested language.")

    if metadata.get("task") != "static_isolated_sign_classification":
        raise ModelArtifactError("The model artifact is not a static-sign classifier.")

    if metadata.get("feature_count") != FEATURE_COUNT:
        raise ModelArtifactError(
            f"Expected {FEATURE_COUNT} model features in metadata."
        )

    metadata_feature_names = metadata.get("feature_names")
    if metadata_feature_names != list(FEATURE_NAMES):
        raise ModelArtifactError(
            "Model feature names/order do not match the current 131-feature schema."
        )

    classes = metadata.get("classes")
    if not isinstance(classes, list) or len(classes) < 2:
        raise ModelArtifactError("Model metadata must contain at least two classes.")

    # joblib uses pickle internally. Only load model files produced by your
    # own trusted Stage 7 training process. Never load user-uploaded joblib files.
    try:
        model = joblib.load(model_path)
    except Exception as exc:
        raise ModelArtifactError("Could not load the saved classifier.") from exc

    model_classes = [str(value) for value in getattr(model, "classes_", [])]
    if model_classes and model_classes != [str(value) for value in classes]:
        raise ModelArtifactError(
            "Classifier classes do not match the classes in model_metadata.json."
        )

    return {
        "model": model,
        "metadata": metadata,
        "language": language,
    }


def get_model_bundle(language: str) -> dict[str, Any] | None:
    """Return a model bundle, or None if Stage 7 artifacts do not exist."""

    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")

    model_path, metadata_path = artifact_paths(language)

    # Do not cache a missing model. If you train it while the API is running,
    # the next request can discover it.
    if not model_path.is_file() or not metadata_path.is_file():
        return None

    return _load_model_cached(
        language,
        str(model_path),
        str(metadata_path),
        model_path.stat().st_mtime_ns,
        metadata_path.stat().st_mtime_ns,
    )


def validate_request_features(values: list[float]) -> np.ndarray:
    """Validate the browser vector against the same rules as Stage 7."""

    if len(values) != FEATURE_COUNT:
        raise ValueError(f"Exactly {FEATURE_COUNT} feature values are required.")

    try:
        matrix = np.asarray(values, dtype=np.float64).reshape(1, FEATURE_COUNT)
    except (TypeError, ValueError) as exc:
        raise ValueError("Features must be numeric.") from exc

    if not np.isfinite(matrix).all():
        raise ValueError("Feature values must all be finite numbers.")

    try:
        validate_feature_matrix(matrix)
    except DatasetError as exc:
        raise ValueError(str(exc)) from exc

    return matrix


def predict_sign(language: str, values: list[float]) -> dict[str, Any]:
    bundle = get_model_bundle(language)
    if bundle is None:
        raise FileNotFoundError(
            f"No trained {language.upper()} model is available. "
            "Complete Stage 7 training first."
        )

    matrix = validate_request_features(values)
    model = bundle["model"]
    metadata = bundle["metadata"]

    predicted_label = str(model.predict(matrix)[0])
    confidence = None
    class_probabilities: dict[str, float] = {}

    if hasattr(model, "predict_proba"):
        probability_values = model.predict_proba(matrix)[0]
        model_classes = [str(value) for value in model.classes_]

        class_probabilities = {
            label: float(probability)
            for label, probability in zip(model_classes, probability_values)
        }
        confidence = class_probabilities.get(predicted_label)

    return {
        "language": language,
        "predicted_sign": predicted_label,
        "confidence": confidence,
        "probabilities": class_probabilities,
        "model_name": metadata.get("model_name", "unknown"),
        "feature_count": FEATURE_COUNT,
        "confidence_note": (
            "Classifier probability; it may not be calibrated."
            if confidence is not None
            else "This classifier does not provide class probabilities."
        ),
    }


def get_model_status(language: str) -> dict[str, Any]:
    bundle = get_model_bundle(language)

    if bundle is None:
        return {
            "language": language,
            "model_available": False,
            "model_name": None,
            "classes": [],
            "message": "Train a valid Stage 7 model to enable predictions.",
        }

    metadata = bundle["metadata"]
    return {
        "language": language,
        "model_available": True,
        "model_name": metadata.get("model_name"),
        "classes": metadata.get("classes", []),
        "message": "Model loaded and ready for inference.",
    }