from app.api.whatsapp import health_check, verify_webhook
from app.utils.helpers import parse_webhook_payload


def test_health_check() -> None:
    assert health_check() == {"status": "ok"}


def test_verify_webhook() -> None:
    result = verify_webhook(mode="subscribe", token="test-token", challenge="challenge")
    assert result == {"hub.challenge": "challenge"}


def test_parse_webhook_payload() -> None:
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [{"from": "15551234567", "text": {"body": "Hello"}}],
                            "contacts": [{"profile": {"phone_number": "15551234567"}}],
                        }
                    }
                ]
            }
        ]
    }
    parsed = parse_webhook_payload(payload)
    assert parsed["message"] == "Hello"
    assert parsed["phone_number"] == "15551234567"
