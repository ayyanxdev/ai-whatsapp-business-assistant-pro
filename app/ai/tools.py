import re
from typing import Any, Dict

from app.ai.schemas import BookingRequest, OrderRequest
from app.services.booking_service import create_booking
from app.services.order_service import create_order
from config.business_config import get_available_services, get_business_config


def _normalize_business_type(business_type: str | None) -> str:
    return (business_type or "service").strip().lower() if business_type else "service"


def extract_booking_details(message: str, business_type: str | None = None) -> Dict[str, Any]:
    lowered = message.lower()
    business_type = _normalize_business_type(business_type)
    service = ""
    date = ""
    time = ""

    available_services = get_available_services(business_type)
    for candidate in available_services:
        if candidate.lower() in lowered:
            service = candidate.lower()
            break

    if not service:
        service_match = re.search(r"\b(haircut|beard trim|nails|facial|consultation|checkup|vaccination|repair|installation|cleaning|pizza|burger|pasta|salad|soap|shampoo|toothpaste)\b", lowered)
        if service_match:
            service = service_match.group(1)

    if "tomorrow" in lowered:
        date = "tomorrow"
    elif re.search(r"\b(today|next week|next month)\b", lowered):
        date = re.search(r"\b(today|next week|next month)\b", lowered).group(1)

    time_match = re.search(r"\b(\d{1,2}\s?(am|pm))\b", lowered)
    if time_match:
        time = time_match.group(1)

    payload = BookingRequest(service=service, date=date, time=time)
    return payload.model_dump()


def extract_order_details(message: str, business_type: str | None = None) -> Dict[str, Any]:
    lowered = message.lower()
    business_type = _normalize_business_type(business_type)
    items = []
    available_items = get_available_services(business_type)
    for item in available_items:
        if item.lower() in lowered:
            items.append(item.lower())

    if not items:
        for word in ["pizza", "burger", "pasta", "salad", "soap", "shampoo", "toothpaste"]:
            if word in lowered:
                items.append(word)

    qty = 1
    quantity_match = re.search(r"(\d+)", lowered)
    if quantity_match:
        qty = int(quantity_match.group(1))

    payload = OrderRequest(items=items, quantity=qty)
    return payload.model_dump()


def get_available_slots(business_type: str = "service") -> Dict[str, Any]:
    business_type = _normalize_business_type(business_type)
    config = get_business_config(business_type)
    slots = config.get("availability", [])
    if not slots:
        return {"status": "ok", "business_type": business_type, "available_slots": ["10:00 AM", "2:00 PM"]}
    return {"status": "ok", "business_type": business_type, "available_slots": slots}


def get_service_catalog(business_type: str = "service") -> Dict[str, Any]:
    business_type = _normalize_business_type(business_type)
    config = get_business_config(business_type)
    services = config.get("services", []) or config.get("menu_items", []) or config.get("products", [])
    if not services:
        return {"status": "ok", "business_type": business_type, "services": ["consultation", "maintenance"]}
    return {"status": "ok", "business_type": business_type, "services": services}


def execute_tool(tool_name: str, data: Dict[str, Any], customer_id: int | None = None) -> Dict[str, Any]:
    business_type = _normalize_business_type(data.get("business_type"))

    if tool_name == "create_booking":
        return create_booking(
            customer_id=customer_id or 1,
            service=data.get("service", ""),
            date=data.get("date", ""),
            time=data.get("time", ""),
        )

    if tool_name == "create_order":
        return create_order(
            customer_id=customer_id or 1,
            items=", ".join(data.get("items", [])),
        )

    if tool_name == "get_business_info":
        config = get_business_config(business_type)
        return {"status": "ok", "business_type": business_type, "config": config}

    if tool_name == "get_available_slots":
        return get_available_slots(business_type)

    if tool_name == "get_service_catalog":
        return get_service_catalog(business_type)

    return {"status": "error", "message": "Unknown tool"}
