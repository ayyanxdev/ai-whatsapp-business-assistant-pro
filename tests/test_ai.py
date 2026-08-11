from app.ai.intent import detect_intent, keyword_fallback
from app.ai.schemas import AIResponse
from app.ai.tools import execute_tool, extract_booking_details, extract_order_details


def test_booking_intent() -> None:
    result = keyword_fallback("I want to book a haircut tomorrow")
    assert result["intent"] == "booking"


def test_order_intent() -> None:
    result = keyword_fallback("I want to order pizza")
    assert result["intent"] == "order"


def test_ai_response_schema() -> None:
    response = AIResponse(intent="support", action="escalate", message="Please wait")
    assert response.intent == "support"


def test_booking_extraction() -> None:
    result = extract_booking_details("Book haircut tomorrow at 5 PM")
    assert result["service"] == "haircut"
    assert result["date"] == "tomorrow"
    assert result["time"] == "5 pm"


def test_order_extraction() -> None:
    result = extract_order_details("I want 2 pizzas and a salad")
    assert result["quantity"] == 2
    assert "pizza" in result["items"]


def test_tool_dispatch_booking() -> None:
    result = execute_tool("create_booking", {"service": "haircut", "date": "tomorrow", "time": "10 AM"}, customer_id=1)
    assert result["status"] == "created"


def test_tool_dispatch_order() -> None:
    result = execute_tool("create_order", {"items": ["pizza"], "quantity": 2}, customer_id=1)
    assert result["status"] == "created"
