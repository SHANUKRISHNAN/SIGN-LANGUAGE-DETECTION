from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.services.model_service import (
    ModelArtifactError,
    get_model_status,
    predict_sign,
    validate_request_features,
)

router = APIRouter()


class PredictionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
    )

    features: list[float] = Field(
        ...,
        min_length=131,
        max_length=131,
        description="The canonical 131-feature vector from the frontend.",
    )


class PredictionResponse(BaseModel):
    language: Literal["asl", "isl"]
    predicted_sign: str
    confidence: float | None
    probabilities: dict[str, float]
    model_name: str
    feature_count: int
    confidence_note: str


@router.get(
    "/models/{language}",
    summary="Check whether a language model is available",
)
def model_status(language: Literal["asl", "isl"]):
    try:
        return get_model_status(language)
    except ModelArtifactError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post(
    "/predict/{language}",
    response_model=PredictionResponse,
    summary="Predict one isolated sign from 131 hand features",
)
def predict(language: Literal["asl", "isl"], payload: PredictionRequest):
    # Validate before attempting to load/run the model. This also gives a
    # readable error for invalid vectors.
    try:
        validate_request_features(payload.features)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        return predict_sign(language, payload.features)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ModelArtifactError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc