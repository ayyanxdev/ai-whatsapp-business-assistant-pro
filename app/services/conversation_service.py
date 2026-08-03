from typing import Any, Dict

from app.ai.groq_client import GroqClient
from app.ai.prompts import build_prompt
from app.ai.schemas import AIResponse
from app.ai.tools import execute_tool, extract_booking_details, extract_order_details
from app.services.memory_service import save_message, ensure_customer_context, get_customer_context
from app.utils.logger import get_logger
from config.business_config import get_available_services, validate_business_request

logger = get_logger(__name__)
client = GroqClient()

PENDING_STATES: Dict[str, Dict[str, Any]] = {}


def _get_pending_state(phone_number: str) -> Dict[str, Any]:
    return PENDING_STATES.get(phone_number, {})


def _save_pending_state(phone_number: str, state: str, payload: Dict[str, Any] | None = None) -> None:
    PENDING_STATES[phone_number] = {"state": state, "payload": payload or {}}


def _clear_pending_state(phone_number: str) -> None:
    PENDING_STATES.pop(phone_number, None)


def _looks_like_support_request(message_text: str) -> bool:
    lowered = message_text.lower()
    support_markers = ["support", "help", "human", "staff", "agent", "representative", "issue", "problem", "complaint"]
    return any(marker in lowered for marker in support_markers)


def _looks_like_catalog_request(message_text: str, business_type: str) -> bool:
    lowered = message_text.lower()
    if "services" in lowered and ("offer" in lowered or "available" in lowered or "what" in lowered):
        return True
    if "products" in lowered and ("offer" in lowered or "available" in lowered or "what" in lowered):
        return True
    if "menu" in lowered and ("what" in lowered or "show" in lowered or "list" in lowered or "available" in lowered):
        return True
    if business_type == "restaurant" and "menu" in lowered:
        return True
    return False


def _looks_like_order_request(message_text: str, business_type: str) -> bool:
    lowered = message_text.lower()
    order_markers = ["order", "buy", "purchase", "item", "items", "food", "drink", "takeout", "delivery", "pickup"]
    if any(marker in lowered for marker in order_markers):
        return True
    if business_type == "restaurant" and any(item in lowered for item in get_available_services(business_type)):
        return True
    return False


def _build_contextual_response(message_text: str, business_type: str) -> AIResponse | None:
    lowered = message_text.lower()
    if _looks_like_support_request(message_text):
        return AIResponse(intent="support", action="escalate", message="I can connect you with a staff member for support.")

    if _looks_like_catalog_request(message_text, business_type):
        items = get_available_services(business_type)
        item_list = ", ".join(items) if items else "our available options"
        if business_type == "restaurant":
            return AIResponse(intent="general", action="reply", message=f"Our menu includes: {item_list}.")
        if business_type == "shop":
            return AIResponse(intent="general", action="reply", message=f"Our products include: {item_list}.")
        return AIResponse(intent="general", action="reply", message=f"We offer: {item_list}.")

    if _looks_like_order_request(message_text, business_type):
        return AIResponse(intent="order", action="create_order", message="I can help with your order. Please tell me what you'd like, and we can arrange pickup or delivery.")

    if any(marker in lowered for marker in ["book", "appointment", "schedule", "reserve"]):
        return AIResponse(intent="booking", action="create_booking", message="I can help with bookings. Please share the service, date, and time you want.")

    return None


def handle_incoming_message(payload: dict) -> dict:
    message_text = payload.get("message", "")
    phone_number = payload.get("phone_number") or "demo_customer"
    business_type = payload.get("business_type", "service")
    logger.info("Received message from %s: %s", phone_number, message_text)

    customer_context = ensure_customer_context(phone_number)
    save_message(customer_context["conversation_id"], "user", message_text)

    memory = get_customer_context(phone_number)
    context_hint = ""
    if memory.get("conversation", {}).get("messages"):
        context_hint = " Recent conversation: " + " | ".join(memory["conversation"]["messages"][-3:])

    prompt = build_prompt(message_text + context_hint)
    contextual_response = _build_contextual_response(message_text, business_type)
    ai_response = contextual_response or client.generate(prompt)
    action = ai_response.action
    message = ai_response.message or ""
    state = "completed_action"
    pending = _get_pending_state(phone_number)
    pending_payload = pending.get("payload", {})

    if pending.get("state") == "waiting_for_booking_confirmation" and message_text.strip().lower() in {"yes", "confirm", "confirmed", "ok"}:
        tool_result = execute_tool("create_booking", pending_payload, customer_id=customer_context["customer_id"])
        if tool_result.get("status") == "created":
            message = "Your booking has been saved."
        else:
            message = tool_result.get("message", "I could not save that booking yet.")
        state = "completed_action"
        _clear_pending_state(phone_number)
    elif pending.get("state") == "waiting_for_order_confirmation" and message_text.strip().lower() in {"yes", "confirm", "confirmed", "ok"}:
        tool_result = execute_tool("create_order", pending_payload, customer_id=customer_context["customer_id"])
        if tool_result.get("status") == "created":
            message = "Your order has been saved."
        else:
            message = tool_result.get("message", "I could not save that order yet.")
        state = "completed_action"
        _clear_pending_state(phone_number)
    elif action == "create_booking":
        booking_data = extract_booking_details(message_text, business_type=business_type)
        services = get_available_services(business_type)
        if not booking_data.get("service"):
            state = "waiting_for_booking_details"
            message = f"I can help with that. Which service would you like? Available options: {', '.join(services) if services else 'please tell me your service.'}"
        elif not booking_data.get("date") or not booking_data.get("time"):
            state = "waiting_for_booking_details"
            message = "What date and time would you like?"
        else:
            if not validate_business_request(business_type, "booking", booking_data.get("service", "")):
                state = "waiting_for_booking_details"
                message = f"I don't recognize that service for this business. Available services: {', '.join(services)}"
            else:
                state = "waiting_for_booking_confirmation"
                _save_pending_state(phone_number, state, booking_data)
                message = (
                    f"I found this booking request: {booking_data.get('service', 'your service')} on "
                    f"{booking_data.get('date', 'your selected date')} at {booking_data.get('time', 'your preferred time')}. "
                    "Please reply with 'yes' to confirm."
                )
    elif action == "create_order":
        order_data = extract_order_details(message_text, business_type=business_type)
        if not order_data.get("items"):
            state = "waiting_for_order_confirmation"
            message = "Please tell me what you would like to order so I can help you proceed."
        else:
            state = "waiting_for_order_confirmation"
            _save_pending_state(phone_number, state, order_data)
            item_summary = ", ".join(order_data.get('items', [])) if order_data.get('items') else "your selection"
            message = f"I found this order request: {item_summary}. Please reply with 'yes' to confirm. We can arrange pickup or delivery."
    elif action == "reply":
        message = message or "I can help with orders, bookings, or general questions."
        state = "completed_action"
        _clear_pending_state(phone_number)
    elif action == "escalate":
        message = "I am handing this to a staff member for support."
        state = "completed_action"
        _clear_pending_state(phone_number)

    save_message(customer_context["conversation_id"], "assistant", message)
    return {"status": "ok", "response": message, "intent": ai_response.intent, "action": action, "state": state}
