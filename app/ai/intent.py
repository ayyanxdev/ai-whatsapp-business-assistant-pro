from typing import Any, Dict

from app.ai.groq_client import GroqClient
from app.ai.schemas import AIResponse

client = GroqClient()


def detect_intent(message: str) -> Dict[str, Any]:
    response = client.generate(
        "Classify this business message into one of: booking, order, support, general. "
        "Return JSON with intent, action, data, and message. Message: " + message
    )

    if isinstance(response, AIResponse):
        return {
            "intent": response.intent,
            "action": response.action,
            "data": response.data,
            "message": response.message,
        }

    return {"intent": "general", "action": "reply", "data": {}, "message": ""}


def keyword_fallback(message: str) -> Dict[str, Any]:
    lower = message.lower()
    if any(word in lower for word in ["book", "appointment", "schedule", "reserve"]):
        return {"intent": "booking", "action": "create_booking", "data": {}, "message": ""}
    if any(word in lower for word in ["order", "buy", "purchase", "menu", "item"]):
        return {"intent": "order", "action": "create_order", "data": {}, "message": ""}
    if any(word in lower for word in ["help", "support", "human", "agent"]):
        return {"intent": "support", "action": "escalate", "data": {}, "message": ""}
    return {"intent": "general", "action": "reply", "data": {}, "message": ""}
