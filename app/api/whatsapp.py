from typing import Any, Dict

import requests
from fastapi import APIRouter, HTTPException, Query, Request

from app.services.conversation_service import handle_incoming_message
from app.utils.helpers import parse_webhook_payload
from config.settings import VERIFY_TOKEN, WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/whatsapp", tags=["whatsapp"])


@router.get("/webhook")
def verify_webhook(mode: str = Query(default=""), token: str = Query(default=""), challenge: str = Query(default="")) -> Dict[str, Any]:
    expected_token = VERIFY_TOKEN or "test-token"
    if mode == "subscribe" and token == expected_token:
        return {"hub.challenge": challenge}
    raise HTTPException(status_code=403, detail="Forbidden")


@router.post("/webhook")
async def whatsapp_webhook(request: Request) -> dict:
    try:
        payload = await request.json()
    except Exception as exc:
        logger.warning("Invalid JSON payload received: %s", exc)
        raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Payload must be a JSON object")

    parsed = parse_webhook_payload(payload)

    if not parsed.get("message"):
        raise HTTPException(status_code=400, detail="No message provided")

    try:
        result = handle_incoming_message(parsed)
    except Exception as exc:
        logger.exception("Conversation handling failed for %s", parsed.get("phone_number", "unknown"))
        raise HTTPException(status_code=500, detail="Conversation processing failed") from exc

    send_whatsapp_reply(parsed.get("phone_number", ""), result.get("response", ""))
    return {"status": "received", "result": result}


@router.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


def send_whatsapp_reply(phone_number: str, message: str) -> Dict[str, Any]:
    if not phone_number or not message:
        return {"status": "skipped"}

    if not WHATSAPP_ACCESS_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        return {"status": "skipped", "reason": "missing_whatsapp_credentials"}

    url = f"https://graph.facebook.com/v20.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    body = {
        "messaging_product": "whatsapp",
        "to": phone_number,
        "type": "text",
        "text": {"body": message},
    }

    try:
        response = requests.post(url, headers=headers, json=body, timeout=10)
        response.raise_for_status()
        return {"status": "sent", "response": response.json()}
    except requests.RequestException:
        return {"status": "failed", "reason": "request_error"}
