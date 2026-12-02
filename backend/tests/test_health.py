from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    body = response.json()
    assert "Sign Language Recognition API is running" in body["message"]


def test_health_endpoint():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "sign-recognition-api",
    }


def test_languages_endpoint():
    response = client.get("/api/v1/languages")

    assert response.status_code == 200
    body = response.json()
    codes = {language["code"] for language in body["languages"]}

    assert codes == {"asl", "isl"}