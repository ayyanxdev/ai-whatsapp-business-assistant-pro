"""
Intent detection for the AI WhatsApp Business Assistant.
"""

from typing import Optional


def detect_intent_string(
    message: str,
    business_type: Optional[str] = None,
) -> str:
    """
    Detect customer intent from natural language input.

    Supported intents:
    - support: Handoff to human staff / support requests
    - booking: Appointment booking or service scheduling
    - order: Restaurant / product purchase orders
    - catalog: Product / service catalog inquiries
    - general: General conversation or greetings
    """

    if not message:
        return "general"

    text = message.strip().lower()

    # ========================================================
    # 1. SUPPORT / HUMAN HANDOFF
    # ========================================================

    support_keywords = [
        "support",
        "human",
        "staff",
        "agent",
        "representative",
        "talk to someone",
        "help me",
        "connect me",
        "speak to staff",
        "customer care",
        "person",
    ]

    if any(keyword in text for keyword in support_keywords):
        return "support"

    # ========================================================
    # 2. BOOKING / APPOINTMENT
    # ========================================================

    booking_keywords = [
        "book",
        "booking",
        "appointment",
        "schedule",
        "reserve",
        "reservation",
        "haircut",
        "hair styling",
        "styling",
        "hair",
        "facial",
        "massage",
        "manicure",
        "pedicure",
        "salon",
        "slot",
    ]

    if any(keyword in text for keyword in booking_keywords):
        return "booking"

    # ========================================================
    # 3. CATALOG / MENU / SERVICES
    # ========================================================

    catalog_keywords = [
        "menu",
        "catalog",
        "catalogue",
        "services",
        "what do you offer",
        "what can i order",
        "what do you have",
        "what services",
        "what is available",
        "what's available",
        "show me",
        "service list",
        "price list",
        "options",
    ]

    if any(keyword in text for keyword in catalog_keywords):
        return "catalog"

    # ========================================================
    # 4. ORDER / PURCHASE
    # ========================================================

    order_keywords = [
        "order",
        "buy",
        "purchase",
        "i want",
        "i'd like",
        "can i get",
        "give me",
        "get me",
        "pizza",
        "pizzas",
        "burger",
        "burgers",
        "salad",
        "salads",
        "food",
        "drink",
        "coffee",
        "fries",
        "nuggets",
        "meal",
        "combo",
    ]

    if any(keyword in text for keyword in order_keywords):
        return "order"

    # ========================================================
    # 5. GENERAL CHAT
    # ========================================================

    return "general"



# ============================================================
# ALIASES FOR BACKWARD COMPATIBILITY AND TESTS
# ============================================================

def detect_intent(
    message: str,
    business_type: Optional[str] = None,
) -> str:
    """Detect intent and return intent string."""
    return detect_intent_string(message, business_type=business_type)


def keyword_fallback(
    message: str,
    business_type: Optional[str] = None,
) -> dict:
    """Fallback dict output containing intent."""
    intent = detect_intent_string(message, business_type=business_type)
    return {"intent": intent}
