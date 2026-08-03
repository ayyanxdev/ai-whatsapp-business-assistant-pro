from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_login_returns_session_payload_for_valid_credentials() -> None:
    response = client.post(
        "/login",
        json={"username": "admin", "password": "admin123"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["authenticated"] is True
    assert payload["user"]["username"] == "admin"
    assert payload["token"]


def test_login_rejects_invalid_credentials() -> None:
    response = client.post(
        "/login",
        json={"username": "admin", "password": "wrong"},
    )

    assert response.status_code == 401
