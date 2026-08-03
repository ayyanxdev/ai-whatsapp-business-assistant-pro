from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_webhook_rejects_invalid_json_payload() -> None:
    response = client.post(
        "/api/whatsapp/webhook",
        content="not valid json",
        headers={"content-type": "application/json"},
    )

    assert response.status_code == 400
    assert "Invalid JSON" in response.json()["detail"]
