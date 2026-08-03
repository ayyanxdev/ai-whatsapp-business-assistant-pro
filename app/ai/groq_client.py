import os
from typing import Any, Dict

from groq import Groq

from app.ai.schemas import AIResponse
from config.settings import GROQ_API_KEY


class GroqClient:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")
        self.client = Groq(api_key=self.api_key) if self.api_key else None

    def generate(self, prompt: str) -> AIResponse:
        if not self.client:
            lowered = prompt.lower()
            if any(word in lowered for word in ["book", "appointment", "schedule", "reserve"]):
                return AIResponse(
                    intent="booking",
                    action="create_booking",
                    message="I can help with bookings. Please share the service, date, and time you want.",
                )
            if any(word in lowered for word in ["order", "buy", "purchase", "menu", "item"]):
                return AIResponse(
                    intent="order",
                    action="create_order",
                    message="I can help with orders. Please tell me what you would like to order.",
                )
            if any(word in lowered for word in ["help", "support", "human", "agent"]):
                return AIResponse(
                    intent="support",
                    action="escalate",
                    message="I can connect you with a staff member for support.",
                )
            return AIResponse(
                intent="general",
                action="reply",
                message="I can help with orders, bookings, or general questions.",
            )

        try:
            response = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are a helpful AI assistant for local businesses."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            parsed = self._parse_response(content)
            return parsed
        except Exception:
            return AIResponse(
                intent="general",
                action="reply",
                message="AI service is unavailable right now. Please try again shortly.",
            )

    def _parse_response(self, content: str) -> AIResponse:
        import json

        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            payload = {"intent": "general", "action": "reply", "message": content}

        payload.setdefault("intent", "general")
        payload.setdefault("action", "reply")
        payload.setdefault("data", {})
        payload.setdefault("message", "")

        return AIResponse(**payload)
