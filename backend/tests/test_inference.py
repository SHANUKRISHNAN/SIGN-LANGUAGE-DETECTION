from fastapi.testclient import TestClient

from app.main import app
import json
client = TestClient(app)


def valid_feature_vector():
    # A structurally valid one-hand vector:
    # 126 coordinate values, 2 hand-presence flags,
    # 2 handedness scores and 1 inter-wrist distance.
    values = [0.0] * 131
    values[126] = 1.0  # left hand present
    values[127] = 0.0  # right hand absent
    values[128] = 0.95
    values[129] = 0.0
    values[130] = 0.0
    return values


def test_model_status_accepts_supported_language():
    response = client.get("/api/v1/models/isl")

    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "isl"
    assert "model_available" in body


def test_model_status_rejects_unsupported_language():
    response = client.get("/api/v1/models/fr")

    assert response.status_code == 422


def test_predict_rejects_wrong_feature_count():
    response = client.post(
        "/api/v1/predict/isl",
        json={"features": [0.0] * 130},
    )

    assert response.status_code == 422


def test_predict_rejects_extra_request_fields():
    response = client.post(
        "/api/v1/predict/isl",
        json={
            "features": valid_feature_vector(),
            "label": "A",
        },
    )

    assert response.status_code == 422


def test_predict_rejects_nan_or_infinite_values():
    values = valid_feature_vector()
    values[0] = float("nan")

    # Python's json.dumps allows NaN by default.
    # FastAPI should reject this non-standard JSON value.
    payload = json.dumps({"features": values})

    response = client.post(
        "/api/v1/predict/isl",
        content=payload,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422

def test_predict_without_trained_model_returns_503_when_missing():
    # This test is intended for the current setup where the ISL pilot has not
    # produced a valid Stage 7 model. If a valid model is later present, the
    # test should be changed to use a mocked model service.
    from app.services.model_service import artifact_paths

    model_path, metadata_path = artifact_paths("isl")
    if model_path.exists() and metadata_path.exists():
        return

    response = client.post(
        "/api/v1/predict/isl",
        json={"features": valid_feature_vector()},
    )

    assert response.status_code == 503
    assert "Stage 7 training first" in response.json()["detail"]