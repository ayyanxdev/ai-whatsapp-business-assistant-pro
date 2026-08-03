from app.ai.tools import execute_tool, extract_booking_details, extract_order_details, get_available_slots, get_service_catalog
from app.services.conversation_service import handle_incoming_message


def test_business_tools_support_availability_and_catalog() -> None:
    slots = get_available_slots("service")
    catalog = get_service_catalog("service")
    assert slots["status"] == "ok"
    assert catalog["status"] == "ok"


def test_conversation_flow_handles_incomplete_booking_request() -> None:
    result = handle_incoming_message({"message": "Book me a slot", "phone_number": "automation-test"})
    assert result["status"] == "ok"
    assert "service" in result["response"].lower() or "help" in result["response"].lower()


def test_tool_dispatch_supports_availability_queries() -> None:
    result = execute_tool("get_available_slots", {"business_type": "service"}, customer_id=1)
    assert result["status"] == "ok"


def test_booking_extraction_uses_selected_business_configuration() -> None:
    result = extract_booking_details("Book haircut tomorrow at 5 PM", business_type="salon")
    assert result["service"] == "haircut"


def test_order_extraction_uses_selected_business_configuration() -> None:
    result = extract_order_details("I want 2 pizzas and a salad", business_type="restaurant")
    assert "pizza" in result["items"]


def test_restaurant_orders_follow_order_workflow() -> None:
    result = handle_incoming_message({"message": "Order a pizza", "phone_number": "restaurant-order", "business_type": "restaurant"})
    assert result["status"] == "ok"
    assert result["action"] == "create_order"
    assert result["state"] == "waiting_for_order_confirmation"
    assert "pickup" in result["response"].lower() or "delivery" in result["response"].lower()


def test_support_requests_trigger_handoff_flow() -> None:
    result = handle_incoming_message({"message": "I need support", "phone_number": "support-flow", "business_type": "salon"})
    assert result["status"] == "ok"
    assert result["action"] == "escalate"
    assert "support" in result["response"].lower() or "staff" in result["response"].lower()


def test_catalog_questions_list_business_items() -> None:
    salon_result = handle_incoming_message({"message": "What services do you offer?", "phone_number": "catalog-salon", "business_type": "salon"})
    restaurant_result = handle_incoming_message({"message": "What's on your menu?", "phone_number": "catalog-restaurant", "business_type": "restaurant"})
    assert salon_result["status"] == "ok"
    assert "haircut" in salon_result["response"].lower()
    assert restaurant_result["status"] == "ok"
    assert "pizza" in restaurant_result["response"].lower()


def test_incomplete_booking_requests_clarification() -> None:
    result = handle_incoming_message({"message": "Book haircut", "phone_number": "clarify-test", "business_type": "salon"})
    assert result["status"] == "ok"
    assert result["state"] == "waiting_for_booking_details"
    assert "date" in result["response"].lower() or "time" in result["response"].lower()


def test_confirmation_flow_requires_customer_confirmation() -> None:
    first = handle_incoming_message({"message": "Book haircut tomorrow at 5 PM", "phone_number": "confirm-test", "business_type": "salon"})
    assert first["status"] == "ok"
    assert first["state"] == "waiting_for_booking_confirmation"
    assert "confirm" in first["response"].lower()

    second = handle_incoming_message({"message": "yes", "phone_number": "confirm-test", "business_type": "salon"})
    assert second["status"] == "ok"
    assert second["state"] == "completed_action"
    assert "saved" in second["response"].lower() or "created" in second["response"].lower()


def test_wrong_information_handling() -> None:
    result = handle_incoming_message({"message": "Book massage tomorrow at 5 PM", "phone_number": "wrong-info", "business_type": "salon"})
    assert result["status"] == "ok"
    assert result["state"] == "waiting_for_booking_details"
    assert "available" in result["response"].lower() or "service" in result["response"].lower()
