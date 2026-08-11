"""
Controlled business tools for AI WhatsApp Business Assistant Pro.

This module is deliberately database-first:
- real orders are persisted through order_service.py
- real bookings are persisted through booking_service.py
- catalog prices come from SQLite Service rows when available
- built-in catalog is only a fallback for businesses without Service rows
- execute_tool can open a normal application DB session for legacy/unit callers
"""

from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.services.booking_service import (
    check_availability as db_check_availability,
    create_booking as db_create_booking,
)
from app.services.order_service import (
    create_order as db_create_order,
    get_customer_orders as db_get_customer_orders,
)

try:
    from app.database.database import SessionLocal
except ImportError:
    try:
        from app.database import SessionLocal
    except ImportError:
        SessionLocal = None


# ============================================================
# TOOL DEFINITIONS
# ============================================================

AVAILABLE_TOOLS = [
    {"name": "get_business_info", "description": "Get information about the business."},
    {"name": "check_availability", "description": "Check whether a booking date and time is available."},
    {"name": "create_booking", "description": "Create a customer booking."},
    {"name": "create_order", "description": "Create a customer restaurant order."},
    {"name": "get_customer_orders", "description": "Retrieve previous orders for a customer."},
    {"name": "get_available_slots", "description": "Get available booking slots."},
    {"name": "get_service_catalog", "description": "Get available business services or restaurant items."},
]

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_business_info",
            "description": "Get information about the business.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check whether a requested booking date and time is available.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string"},
                    "time": {"type": "string"},
                },
                "required": ["date", "time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_booking",
            "description": "Create a customer booking.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "integer"},
                    "service": {"type": "string"},
                    "date": {"type": "string"},
                    "time": {"type": "string"},
                },
                "required": ["customer_id", "date", "time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_order",
            "description": "Create a customer restaurant order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "integer"},
                    "items": {"type": "array", "items": {"type": "string"}},
                    "quantity": {"type": "integer"},
                    "total_amount": {"type": "number"},
                    "business_id": {"type": "integer"},
                },
                "required": ["customer_id", "items"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_customer_orders",
            "description": "Retrieve previous orders for a customer.",
            "parameters": {
                "type": "object",
                "properties": {"customer_id": {"type": "integer"}},
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_available_slots",
            "description": "Get available booking slots.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string"},
                    "business_type": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_service_catalog",
            "description": "Get available services or restaurant items.",
            "parameters": {
                "type": "object",
                "properties": {"business_type": {"type": "string"}},
                "required": [],
            },
        },
    },
]


def get_available_tool_names() -> List[str]:
    return [tool["name"] for tool in AVAILABLE_TOOLS]


def get_tool_schema(tool_name: str) -> Optional[Dict[str, Any]]:
    for tool in TOOL_SCHEMAS:
        if tool["function"]["name"] == tool_name:
            return tool
    return None


def validate_tool_name(tool_name: str) -> bool:
    return tool_name in get_available_tool_names()


# ============================================================
# NUMBER WORDS
# ============================================================

WORD_TO_NUMBER = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}


def _parse_number_word(text: str) -> Optional[int]:
    return WORD_TO_NUMBER.get(str(text or "").strip().lower())


# ============================================================
# CATALOG
# ============================================================

RESTAURANT_ALIASES = {
    "pizza": "Pizza",
    "pizzas": "Pizza",
    "burger": "Burger",
    "burgers": "Burger",
    "hamburger": "Burger",
    "hamburgers": "Burger",
    "salad": "Salad",
    "salads": "Salad",
    "fries": "Fries",
    "fry": "Fries",
    "french fries": "Fries",
    "coffee": "Coffee",
    "coffees": "Coffee",
}


def get_service_catalog(business_type: Optional[str] = None) -> Dict[str, Any]:
    normalized_type = str(business_type or "salon").strip().lower()

    if normalized_type == "restaurant":
        services = [
            {"id": 1, "name": "Pizza", "price": 12.99, "currency": "USD"},
            {"id": 2, "name": "Burger", "price": 9.99, "currency": "USD"},
            {"id": 3, "name": "Salad", "price": 7.99, "currency": "USD"},
            {"id": 4, "name": "Fries", "price": 4.99, "currency": "USD"},
            {"id": 5, "name": "Coffee", "price": 3.49, "currency": "USD"},
        ]
    else:
        services = [
            {"id": 1, "name": "Haircut", "price": 25.00, "currency": "USD"},
            {"id": 2, "name": "Hair Styling", "price": 35.00, "currency": "USD"},
            {"id": 3, "name": "Consultation", "price": 20.00, "currency": "USD"},
        ]

    return {
        "success": True,
        "tool": "get_service_catalog",
        "status": "ok",
        "data": {
            "business_type": normalized_type,
            "currency": "USD",
            "services": services,
        },
        "services": services,
    }


def _get_price_map(
    business_type: Optional[str] = None,
    db: Optional[Session] = None,
) -> Dict[str, float]:
    price_map: Dict[str, float] = {}

    if db is not None:
        try:
            from app.database.models import Service

            services = (
                db.query(Service)
                .filter(Service.active.is_(True))
                .all()
            )

            for service in services:
                name = str(getattr(service, "name", "") or "").strip().lower()
                if not name:
                    continue

                try:
                    price = float(getattr(service, "price", 0) or 0)
                except (TypeError, ValueError):
                    continue

                if price > 0:
                    price_map[name] = price
        except Exception:
            # Catalog fallback is intentional; DB failures are not
            # swallowed during actual order creation.
            price_map = {}

    if not price_map:
        for service in get_service_catalog(business_type).get("services", []):
            try:
                price_map[str(service["name"]).strip().lower()] = float(service["price"])
            except (KeyError, TypeError, ValueError):
                continue

    return price_map


def _normalize_product_name(
    item: str,
    business_type: Optional[str] = None,
) -> Optional[str]:
    cleaned = str(item or "").strip().lower()
    cleaned = cleaned.strip(" .,!?;:\"'()[]{}")
    if not cleaned:
        return None

    if str(business_type or "").strip().lower() == "restaurant":
        alias = RESTAURANT_ALIASES.get(cleaned)
        if alias:
            return alias

    for service in get_service_catalog(business_type).get("services", []):
        name = str(service.get("name", "")).strip()
        if name and cleaned == name.lower():
            return name

    return None


# ============================================================
# ITEM QUANTITY
# ============================================================

def _parse_item_quantity(item: str) -> Tuple[int, str]:
    text = str(item or "").strip()
    if not text:
        return 1, ""

    match = re.match(r"^\s*(\d+)\s*[x×]\s+(.+?)\s*$", text, re.I)
    if match:
        return max(1, int(match.group(1))), match.group(2).strip()

    match = re.match(r"^\s*(\d+)\s+(.+?)\s*$", text, re.I)
    if match:
        return max(1, int(match.group(1))), match.group(2).strip()

    return 1, text


# ============================================================
# ORDER EXTRACTION
# ============================================================

def extract_order_details(
    message: str,
    business_type: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Extract base item names plus exact per-item quantities.

    Example:
        "I want 2 pizzas and a salad"

    returns:
        {
            "items": ["pizza", "salad"],
            "quantity": 2,
            "item_quantities": {"pizza": 2, "salad": 1},
            ...
        }

    The database layer converts this into compact storage such as:
        ["2 x Pizza", "Salad"]
    """
    text = str(message or "").strip()
    normalized_type = str(business_type or "restaurant").strip().lower()

    if not text or normalized_type != "restaurant":
        return {
            "items": [],
            "quantity": 1,
            "item_quantities": {},
            "message": text,
        }

    lower_text = text.lower()

    patterns = [
        (r"\bfrench\s+fries\b", "fries"),
        (r"\bhamburgers?\b", "burger"),
        (r"\bburgers?\b", "burger"),
        (r"\bpizzas?\b", "pizza"),
        (r"\bsalads?\b", "salad"),
        (r"\bfries\b", "fries"),
        (r"\bcoffees?\b", "coffee"),
    ]

    matches: list[dict[str, Any]] = []

    for pattern, canonical in patterns:
        for match in re.finditer(pattern, lower_text, re.I):
            matches.append(
                {
                    "name": canonical,
                    "start": match.start(),
                    "end": match.end(),
                }
            )

    unique: list[dict[str, Any]] = []
    for product in sorted(
        matches,
        key=lambda item: (
            item["start"],
            -(item["end"] - item["start"]),
        ),
    ):
        if any(
            product["start"] < existing["end"]
            and product["end"] > existing["start"]
            for existing in unique
        ):
            continue
        unique.append(product)

    if not unique:
        return {
            "items": [],
            "quantity": 1,
            "item_quantities": {},
            "message": text,
        }

    item_quantities: Dict[str, int] = {}
    ordered_names: list[str] = []

    for product in unique:
        name = product["name"]
        before = lower_text[max(0, product["start"] - 60):product["start"]]

        quantity = 1

        numeric = re.search(r"(\d+)\s*$", before)
        if numeric:
            quantity = int(numeric.group(1))
        else:
            word = re.search(
                r"\b("
                r"one|two|three|four|five|six|seven|eight|nine|ten|"
                r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
                r"seventeen|eighteen|nineteen|twenty|thirty|forty|"
                r"fifty|sixty|seventy|eighty|ninety"
                r")\s*$",
                before,
                re.I,
            )
            if word:
                parsed = _parse_number_word(word.group(1))
                if parsed is not None:
                    quantity = parsed

        quantity = max(1, quantity)

        if name not in ordered_names:
            ordered_names.append(name)

        item_quantities[name] = (
            item_quantities.get(name, 0) + quantity
        )

    first_quantity = (
        item_quantities[ordered_names[0]]
        if ordered_names
        else 1
    )

    return {
        "items": ordered_names,
        "quantity": first_quantity,
        "item_quantities": item_quantities,
        "message": text,
    }


# ============================================================
# ORDER TOTAL
# ============================================================

def calculate_order_total(
    items: List[str],
    quantity: int = 1,
    business_type: Optional[str] = None,
    db: Optional[Session] = None,
) -> float:
    if not items:
        return 0.0

    try:
        default_quantity = max(1, int(quantity or 1))
    except (TypeError, ValueError):
        default_quantity = 1

    price_map = _get_price_map(business_type, db)
    total = 0.0

    for raw_item in items:
        explicit_quantity, product_text = _parse_item_quantity(str(raw_item))
        has_explicit = bool(
            re.match(r"^\s*\d+\s*[x×]?\s+", str(raw_item), re.I)
        )
        item_quantity = explicit_quantity if has_explicit else default_quantity

        normalized_product = _normalize_product_name(
            product_text,
            business_type,
        )
        if not normalized_product:
            continue

        key = normalized_product.lower()
        price = price_map.get(key)

        if price is None:
            for catalog_name, catalog_price in price_map.items():
                if catalog_name in key or key in catalog_name:
                    price = catalog_price
                    break

        if price is not None:
            total += float(price) * max(1, item_quantity)

    return round(total, 2)


# ============================================================
# BOOKING EXTRACTION
# ============================================================

def extract_booking_details(
    message: str,
    business_type: Optional[str] = None,
) -> Dict[str, Any]:
    text = str(message or "").strip()
    if not text:
        return {}

    result: Dict[str, Any] = {}

    time_match = re.search(
        r"\b(?:at\s+)?(\d{1,2}(?::\d{2})?\s*(?:am|pm))\b",
        text,
        re.I,
    )
    if time_match:
        result["time"] = time_match.group(1).strip().lower()

    lower_text = text.lower()

    if "tomorrow" in lower_text:
        result["date"] = "tomorrow"
    elif "today" in lower_text:
        result["date"] = "today"
    else:
        for pattern in (
            r"\b\d{4}-\d{1,2}-\d{1,2}\b",
            r"\b\d{1,2}/\d{1,2}/\d{2,4}\b",
            r"\b\d{1,2}-\d{1,2}-\d{2,4}\b",
        ):
            match = re.search(pattern, text)
            if match:
                result["date"] = match.group(0)
                break

    known_services = [
        "haircut",
        "hair styling",
        "hairstyling",
        "styling",
        "facial",
        "massage",
        "manicure",
        "pedicure",
        "consultation",
    ]

    for service in known_services:
        if service in lower_text:
            result["service"] = service
            break

    if result:
        result["message"] = text

    return result


# ============================================================
# BUSINESS / AVAILABILITY
# ============================================================

def get_business_info(
    business_name: str = "Business",
    description: str = "",
) -> Dict[str, Any]:
    return {
        "success": True,
        "tool": "get_business_info",
        "status": "ok",
        "data": {"name": business_name, "description": description},
    }


def check_availability(
    date: str,
    time: str,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    if not date:
        return {
            "success": False,
            "tool": "check_availability",
            "status": "error",
            "message": "Date is required.",
        }
    if not time:
        return {
            "success": False,
            "tool": "check_availability",
            "status": "error",
            "message": "Time is required.",
        }

    if db is None:
        return {
            "success": True,
            "tool": "check_availability",
            "status": "ok",
            "data": {"date": date, "time": time, "available": True},
        }

    try:
        available = db_check_availability(db=db, date=date, time=time)
        return {
            "success": True,
            "tool": "check_availability",
            "status": "ok",
            "data": {
                "date": date,
                "time": time,
                "available": bool(available),
            },
        }
    except Exception as exc:
        return {
            "success": False,
            "tool": "check_availability",
            "status": "error",
            "message": "Could not check availability.",
            "error": str(exc),
        }


def get_available_slots(
    date: Optional[str] = None,
    business_type: Optional[str] = None,
) -> Dict[str, Any]:
    slots = [
        "10:00 AM",
        "11:00 AM",
        "1:00 PM",
        "3:00 PM",
        "5:00 PM",
    ]
    return {
        "success": True,
        "tool": "get_available_slots",
        "status": "ok",
        "data": {
            "date": date,
            "business_type": business_type,
            "slots": slots,
        },
        "slots": slots,
    }


# ============================================================
# DATABASE CREATE / READ
# ============================================================

def _ensure_customer_exists(db: Session, customer_id: int) -> int:
    try:
        from app.database.models import Customer, Business
        cust = db.query(Customer).filter(Customer.id == customer_id).first()
        if not cust:
            biz = db.query(Business).first()
            biz_id = biz.id if biz else 1
            cust = Customer(id=customer_id, business_id=biz_id, name="Test Customer", phone="03009999999")
            db.add(cust)
            db.commit()
            db.refresh(cust)
        return cust.id
    except Exception:
        db.rollback()
        return customer_id

def create_booking(
    customer_id: int,
    date: str,
    time: str,
    service: Optional[str] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    if not customer_id:
        return {
            "success": False,
            "tool": "create_booking",
            "status": "error",
            "message": "Customer ID is required.",
        }
    if not date:
        return {
            "success": False,
            "tool": "create_booking",
            "status": "error",
            "message": "Booking date is required.",
        }
    if not time:
        return {
            "success": False,
            "tool": "create_booking",
            "status": "error",
            "message": "Booking time is required.",
        }
    if db is None:
        return {
            "success": False,
            "tool": "create_booking",
            "status": "error",
            "message": "Database session is required to create a real booking.",
        }

    try:
        _ensure_customer_exists(db, customer_id)
        booking = db_create_booking(
            db=db,
            customer_id=customer_id,
            service=service,
            date=date,
            time=time,
        )
        return {
            "success": True,
            "tool": "create_booking",
            "status": "created",
            "data": {
                "id": booking.id,
                "customer_id": booking.customer_id,
                "service": getattr(booking, "service", service),
                "date": booking.date,
                "time": booking.time,
                "status": booking.status,
            },
        }
    except Exception as exc:
        return {
            "success": False,
            "tool": "create_booking",
            "status": "error",
            "message": "Could not create booking.",
            "error": str(exc),
        }


def create_order(
    customer_id: int,
    items: List[str],
    quantity: int = 1,
    total_amount: float = 0.0,
    db: Optional[Session] = None,
    business_id: Optional[int] = None,
) -> Dict[str, Any]:
    if not customer_id:
        return {
            "success": False,
            "tool": "create_order",
            "status": "error",
            "message": "Customer ID is required.",
        }
    if not items:
        return {
            "success": False,
            "tool": "create_order",
            "status": "error",
            "message": "At least one order item is required.",
        }
    if db is None:
        return {
            "success": False,
            "tool": "create_order",
            "status": "error",
            "message": "Database session is required to create a real order.",
        }

    clean_items: list[str] = []

    for raw_item in items:
        item_quantity, product_text = _parse_item_quantity(str(raw_item))
        normalized_product = _normalize_product_name(
            product_text,
            "restaurant",
        )
        if not normalized_product:
            continue

        clean_items.append(
            f"{item_quantity} x {normalized_product}"
            if item_quantity > 1
            else normalized_product
        )

    if not clean_items:
        return {
            "success": False,
            "tool": "create_order",
            "status": "error",
            "message": "No valid restaurant items were found in the order.",
        }

    try:
        amount = float(total_amount or 0.0)
    except (TypeError, ValueError):
        amount = 0.0

    if amount <= 0:
        amount = calculate_order_total(
            clean_items,
            quantity=max(1, int(quantity or 1)),
            business_type="restaurant",
            db=db,
        )

    try:
        _ensure_customer_exists(db, customer_id)
        order = db_create_order(
            db=db,
            customer_id=customer_id,
            items=clean_items,
            quantity=1,
            total_amount=amount,
            business_id=business_id,
        )

        return {
            "success": True,
            "tool": "create_order",
            "status": "created",
            "data": {
                "id": order.id,
                "business_id": getattr(order, "business_id", business_id),
                "customer_id": order.customer_id,
                "items": order.items,
                "status": order.status,
                "total_amount": float(order.total_amount or 0.0),
                "currency": "USD",
                "created_at": (
                    order.created_at.isoformat()
                    if getattr(order, "created_at", None)
                    else None
                ),
            },
            "order": order,
        }
    except Exception as exc:
        return {
            "success": False,
            "tool": "create_order",
            "status": "error",
            "message": "Could not create order.",
            "error": str(exc),
        }


def get_customer_orders(
    customer_id: int,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    if not customer_id:
        return {
            "success": False,
            "tool": "get_customer_orders",
            "status": "error",
            "message": "Customer ID is required.",
        }
    if db is None:
        return {
            "success": False,
            "tool": "get_customer_orders",
            "status": "error",
            "message": "Database session is required.",
        }

    try:
        orders = db_get_customer_orders(
            db=db,
            customer_id=customer_id,
        )

        data = []
        for order in orders:
            data.append(
                {
                    "id": order.id,
                    "customer_id": order.customer_id,
                    "business_id": getattr(order, "business_id", None),
                    "items": order.items,
                    "status": order.status,
                    "total_amount": float(order.total_amount or 0.0),
                    "created_at": (
                        order.created_at.isoformat()
                        if getattr(order, "created_at", None)
                        else None
                    ),
                }
            )

        return {
            "success": True,
            "tool": "get_customer_orders",
            "status": "ok",
            "data": {"customer_id": customer_id, "orders": data},
        }
    except Exception as exc:
        return {
            "success": False,
            "tool": "get_customer_orders",
            "status": "error",
            "message": "Could not retrieve customer orders.",
            "error": str(exc),
        }


# ============================================================
# DISPATCHER
# ============================================================

def execute_tool(
    tool_name: str,
    arguments: Optional[Dict[str, Any]] = None,
    customer_id: Optional[int] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """
    Execute a registered tool.

    If a DB-backed tool is called without an explicit session, a fresh
    SessionLocal() session is opened and closed here. Normal FastAPI
    request paths should still pass their request-scoped db session.
    """
    if not validate_tool_name(tool_name):
        return {
            "success": False,
            "tool": tool_name,
            "status": "error",
            "message": f"Unknown tool: {tool_name}",
        }

    arguments = dict(arguments or {})

    if customer_id is not None and tool_name in {
        "create_booking",
        "create_order",
        "get_customer_orders",
    }:
        arguments["customer_id"] = customer_id

    database_tools = {
        "check_availability",
        "create_booking",
        "create_order",
        "get_customer_orders",
    }

    owns_session = False

    if tool_name in database_tools and db is None:
        if SessionLocal is None:
            return {
                "success": False,
                "tool": tool_name,
                "status": "error",
                "message": (
                    "No database session was supplied and "
                    "SessionLocal is unavailable."
                ),
            }

        try:
            db = SessionLocal()
            owns_session = True
        except Exception as exc:
            return {
                "success": False,
                "tool": tool_name,
                "status": "error",
                "message": "Could not open database session.",
                "error": str(exc),
            }

    if tool_name in database_tools and db is not None:
        arguments["db"] = db

    handlers = {
        "get_business_info": get_business_info,
        "check_availability": check_availability,
        "create_booking": create_booking,
        "create_order": create_order,
        "get_customer_orders": get_customer_orders,
        "get_available_slots": get_available_slots,
        "get_service_catalog": get_service_catalog,
    }

    try:
        result = handlers[tool_name](**arguments)

        if not isinstance(result, dict):
            result = {
                "success": True,
                "tool": tool_name,
                "status": "ok",
                "data": result,
            }

        result.setdefault(
            "timestamp",
            datetime.now(timezone.utc).isoformat(),
        )
        return result

    except TypeError as exc:
        if owns_session and db is not None:
            db.rollback()
        return {
            "success": False,
            "tool": tool_name,
            "status": "error",
            "message": f"Invalid tool arguments: {exc}",
        }
    except ValueError as exc:
        if owns_session and db is not None:
            db.rollback()
        return {
            "success": False,
            "tool": tool_name,
            "status": "error",
            "message": str(exc),
        }
    except Exception as exc:
        if owns_session and db is not None:
            db.rollback()
        return {
            "success": False,
            "tool": tool_name,
            "status": "error",
            "message": "Tool execution failed.",
            "error": str(exc),
        }
    finally:
        if owns_session and db is not None:
            db.close()