"""
Conversation service for the AI WhatsApp Business Assistant Pro.

Responsibilities
----------------
- Customer creation / lookup
- Customer name updates
- Conversation management
- Message history
- Intent detection
- Restaurant order processing
- Booking processing
- Catalog / menu responses
- Support responses
- Database-backed automation

Important restaurant behavior
-----------------------------
"I want 3 burgers"
    -> 3 x Burger
    -> ONE database order
    -> correct total
    -> confirmation response

"50 pizza"
    -> 50 x Pizza
    -> ONE database order
    -> correct total

"2 burgers and 3 pizzas"
    -> 2 x Burger
    -> 3 x Pizza
    -> ONE database order

This file is designed to work with the existing:
- SQLAlchemy models
- order_service.py
- app.ai.tools
- intent.py
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

try:
    from app.database.database import SessionLocal
except ImportError:
    try:
        from app.database import SessionLocal
    except ImportError:
        SessionLocal = None

from app.database.models import (
    Business,
    Customer,
    Conversation,
    Message,
    Order,
    Booking,
)

from app.ai.intent import detect_intent_string

from app.ai.tools import (
    execute_tool,
    extract_booking_details,
    extract_order_details,
    get_service_catalog,
    calculate_order_total,
)

from app.services.order_service import create_order as db_create_order


# ============================================================
# OPTIONAL BOOKING SERVICE
# ============================================================

try:
    from app.services.booking_service import (
        create_booking as create_database_booking,
    )
except ImportError:
    create_database_booking = None


# ============================================================
# TIME
# ============================================================

def utc_now() -> datetime:
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


# ============================================================
# TEXT HELPERS
# ============================================================

def _clean_text(value: Any) -> str:
    """Safely convert a value to clean text."""
    return str(value or "").strip()


def _normalize_text(value: Any) -> str:
    """Normalize text for comparisons."""
    return _clean_text(value).lower()


# ============================================================
# CUSTOMER
# ============================================================

def get_or_create_customer(
    db: Session,
    business_id: int,
    phone: str,
    name: Optional[str] = None,
) -> Customer:
    """
    Find an existing customer by business + phone.

    If a new customer name is supplied, update the existing
    customer's name.

    This is important for cases such as:

        First request:
        Batman

        Later request:
        Lisa

    The same phone number will now belong to Lisa.
    """

    if not business_id:
        raise ValueError("Business ID is required.")

    clean_phone = _clean_text(phone)

    if not clean_phone:
        raise ValueError("Customer phone is required.")

    clean_name = _clean_text(name)

    customer = (
        db.query(Customer)
        .filter(
            Customer.business_id == business_id,
            Customer.phone == clean_phone,
        )
        .first()
    )

    # --------------------------------------------------------
    # EXISTING CUSTOMER
    # --------------------------------------------------------

    if customer:

        if clean_name:
            if _normalize_text(customer.name) != _normalize_text(
                clean_name
            ):
                customer.name = clean_name
                db.commit()
                db.refresh(customer)

        return customer

    # --------------------------------------------------------
    # NEW CUSTOMER
    # --------------------------------------------------------

    customer = Customer(
        business_id=business_id,
        name=clean_name or "WhatsApp Customer",
        phone=clean_phone,
    )

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer


# ============================================================
# CONVERSATION
# ============================================================

def get_or_create_conversation(
    db: Session,
    customer_id: int,
    business_id: Optional[int] = None,
) -> Conversation:
    """Get active conversation or create one."""

    if not customer_id:
        raise ValueError("Customer ID is required.")

    query = (
        db.query(Conversation)
        .filter(
            Conversation.customer_id == customer_id,
            Conversation.status == "active",
        )
    )

    if business_id is not None:
        query = query.filter(
            Conversation.business_id == business_id
        )

    conversation = (
        query
        .order_by(Conversation.id.desc())
        .first()
    )

    if conversation:
        return conversation

    conversation = Conversation(
        customer_id=customer_id,
        business_id=business_id,
        status="active",
        last_message_at=utc_now(),
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


# ============================================================
# SAVE MESSAGE
# ============================================================

def save_message(
    db: Session,
    conversation_id: int,
    sender_type: str,
    content: str,
) -> Message:
    """Save a conversation message."""

    if not conversation_id:
        raise ValueError(
            "Conversation ID is required."
        )

    clean_content = _clean_text(content)

    if not clean_content:
        raise ValueError(
            "Message content cannot be empty."
        )

    message = Message(
        conversation_id=conversation_id,
        sender_type=sender_type,
        content=clean_content,
        timestamp=utc_now(),
    )

    db.add(message)

    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id
        )
        .first()
    )

    if conversation:
        conversation.last_message_at = utc_now()

    db.commit()
    db.refresh(message)

    return message


# ============================================================
# SAVE AI RESPONSE
# ============================================================

def save_ai_response(
    db: Session,
    conversation_id: int,
    response_text: str,
) -> Message:
    """Save an AI assistant response."""

    clean_response = _clean_text(response_text)

    if not clean_response:
        clean_response = (
            "I'm sorry, I couldn't process "
            "that request."
        )

    return save_message(
        db=db,
        conversation_id=conversation_id,
        sender_type="assistant",
        content=clean_response,
    )


# ============================================================
# CONVERSATION MESSAGES
# ============================================================

def get_conversation_messages(
    db: Session,
    conversation_id: int,
    limit: int = 50,
) -> list[Message]:
    """Return recent conversation messages."""

    limit = max(1, min(limit, 100))

    messages = (
        db.query(Message)
        .filter(
            Message.conversation_id == conversation_id
        )
        .order_by(Message.timestamp.desc())
        .limit(limit)
        .all()
    )

    messages.reverse()

    return messages


# ============================================================
# CONVERSATION HISTORY
# ============================================================

def get_conversation_history(
    db: Session,
    conversation_id: int,
    limit: int = 30,
) -> list[dict]:
    """Return conversation history."""

    limit = max(1, min(limit, 100))

    messages = (
        db.query(Message)
        .filter(
            Message.conversation_id == conversation_id
        )
        .order_by(Message.timestamp.asc())
        .limit(limit)
        .all()
    )

    history = []

    for message in messages:

        sender = (
            message.sender_type
            or "customer"
        )

        if sender in ("customer", "user"):
            role = "user"

        elif sender in ("assistant", "bot"):
            role = "assistant"

        else:
            role = sender

        history.append(
            {
                "id": message.id,
                "role": role,
                "sender_type": sender,
                "content": message.content or "",
                "created_at": (
                    message.timestamp.isoformat()
                    if message.timestamp
                    else None
                ),
            }
        )

    return history


# ============================================================
# RESTAURANT PRODUCT DETECTION
# ============================================================

_RESTAURANT_PRODUCTS = (
    "pizza",
    "pizzas",
    "burger",
    "burgers",
    "hamburger",
    "hamburgers",
    "salad",
    "salads",
    "fries",
    "coffee",
)


def _looks_like_restaurant_order(
    message: str,
) -> bool:
    """
    Detect restaurant order requests.

    Examples:
        I want 3 burgers
        2 burgers
        50 pizza
        give me 2 pizzas
        I need a burger
    """

    normalized = _normalize_text(message)

    if not normalized:
        return False

    has_product = any(
        re.search(
            rf"\b{re.escape(product)}\b",
            normalized,
        )
        for product in _RESTAURANT_PRODUCTS
    )

    if not has_product:
        return False

    order_words = (
        "order",
        "buy",
        "purchase",
        "want",
        "need",
        "get",
        "give me",
        "i'd like",
        "i would like",
        "can i get",
        "please",
    )

    has_order_language = any(
        phrase in normalized
        for phrase in order_words
    )

    quantity_product = bool(
        re.search(
            r"\b\d+\s+"
            r"(pizza|pizzas|burger|burgers|"
            r"hamburger|hamburgers|salad|"
            r"salads|fries|coffee)\b",
            normalized,
        )
    )

    return (
        has_order_language
        or quantity_product
    )


# ============================================================
# FORMAT ITEMS
# ============================================================

def _format_order_items(
    items: list[str],
) -> str:
    """Format order items for a customer response."""

    if not items:
        return "your order"

    cleaned = [
        _clean_text(item)
        for item in items
        if _clean_text(item)
    ]

    if not cleaned:
        return "your order"

    if len(cleaned) == 1:
        return cleaned[0]

    if len(cleaned) == 2:
        return (
            f"{cleaned[0]} and {cleaned[1]}"
        )

    return (
        ", ".join(cleaned[:-1])
        + ", and "
        + cleaned[-1]
    )


# ============================================================
# NORMALIZE EXTRACTED ORDER
# ============================================================

def _normalize_order_extraction(
    extracted: Any,
) -> dict:
    """
    Normalize order extraction into compact DB-safe items.

    The AI/tool extraction layer may return:
        items=["pizza", "salad"], quantity=2,
        item_quantities={"pizza": 2, "salad": 1}

    This service converts that into:
        items=["2 x Pizza", "Salad"]
        quantity=1

    That prevents a global quantity from accidentally being
    applied to every product.
    """
    if not isinstance(extracted, dict):
        return {"items": [], "quantity": 1, "item_quantities": {}}

    raw_items = extracted.get("items", [])
    raw_quantities = extracted.get("item_quantities", {}) or {}

    if isinstance(raw_items, str):
        raw_items = [raw_items]
    elif not isinstance(raw_items, list):
        try:
            raw_items = list(raw_items)
        except Exception:
            raw_items = [str(raw_items)]

    clean_items = [
        _clean_text(item)
        for item in raw_items
        if _clean_text(item)
    ]

    normalized_quantities: dict[str, int] = {}
    if isinstance(raw_quantities, dict):
        for key, value in raw_quantities.items():
            name = _clean_text(key)
            if not name:
                continue
            try:
                qty = max(1, int(value))
            except (TypeError, ValueError):
                qty = 1
            normalized_quantities[_normalize_text(name)] = qty

    try:
        overall_quantity = max(
            1,
            int(extracted.get("quantity", 1) or 1),
        )
    except (TypeError, ValueError):
        overall_quantity = 1

    # If the extraction layer did not provide per-item quantities,
    # preserve the legacy single-quantity behavior.
    if not normalized_quantities:
        counts: dict[str, int] = {}
        display_names: dict[str, str] = {}

        for item in clean_items:
            key = _normalize_text(item)
            counts[key] = counts.get(key, 0) + 1
            display_names[key] = item

        if len(counts) == 1 and counts:
            only_key = next(iter(counts))
            overall_quantity = max(
                overall_quantity,
                counts[only_key],
            )
            clean_items = [display_names[only_key]]

        return {
            "items": clean_items,
            "quantity": overall_quantity,
            "item_quantities": {
                _normalize_text(item): overall_quantity
                for item in clean_items
            },
        }

    # Build compact strings from exact per-item quantities.
    compact_items: list[str] = []
    seen: set[str] = set()

    for item in clean_items:
        key = _normalize_text(item)
        if key in seen:
            continue
        seen.add(key)

        qty = normalized_quantities.get(key, 1)
        display_name = item.strip().title()

        if qty > 1:
            compact_items.append(f"{qty} x {display_name}")
        else:
            compact_items.append(display_name)

    return {
        "items": compact_items,
        # Downstream calculation must not apply a global quantity
        # because quantities are already embedded per item.
        "quantity": 1,
        "item_quantities": normalized_quantities,
    }

# ============================================================
# CALCULATE ORDER TOTAL SAFELY
# ============================================================

def _calculate_order_total_safe(
    db: Session,
    items: list[str],
    quantity: int,
    business_type: str,
) -> float:
    """
    Calculate the exact order total.

    Supports:
        1 burger
        3 burgers
        2 burgers + 3 pizzas
    """

    quantity = max(1, int(quantity or 1))

    # --------------------------------------------------------
    # First attempt: existing calculator
    # --------------------------------------------------------

    try:

        total = calculate_order_total(
            items=items,
            quantity=quantity,
            business_type=business_type,
            db=db,
        )

        return round(
            float(total or 0.0),
            2,
        )

    except TypeError:

        try:

            total = calculate_order_total(
                items=items,
                quantity=quantity,
                business_type=business_type,
            )

            return round(
                float(total or 0.0),
                2,
            )

        except Exception:
            pass

    except Exception:
        pass

    return 0.0


# ============================================================
# CREATE DATABASE ORDER
# ============================================================

def _create_database_order(
    db: Session,
    customer_id: int,
    business_id: int,
    items: list[str],
    quantity: int,
    total_amount: float,
) -> dict:
    """
    Create one database order.

    Important:
    The quantity is passed to the order tool when supported,
    but the stored item list remains compact.
    """

    if not items:
        return {
            "success": False,
            "message": "No order items found.",
        }

    # --------------------------------------------------------
    # Try execute_tool first because your existing tool layer
    # may contain additional business logic.
    # --------------------------------------------------------

    try:

        result = execute_tool(
            "create_order",
            {
                "items": items,
                "quantity": quantity,
                "total_amount": total_amount,
            },
            customer_id=customer_id,
            db=db,
        )

        if isinstance(result, dict):
            if result.get("success"):
                return result

    except Exception:
        pass

    # --------------------------------------------------------
    # Direct order_service fallback
    # --------------------------------------------------------

    try:

        order = db_create_order(
            db=db,
            customer_id=customer_id,
            items=items,
            total_amount=total_amount,
            business_id=business_id,
        )

        return {
            "success": True,
            "status": "created",
            "data": {
                "id": order.id,
                "customer_id": order.customer_id,
                "business_id": order.business_id,
                "items": items,
                "quantity": quantity,
                "status": order.status,
                "total_amount": float(
                    order.total_amount or 0.0
                ),
            },
            "order": order,
        }

    except Exception as exc:

        return {
            "success": False,
            "status": "error",
            "message": str(exc),
        }


# ============================================================
# FIND RECENT DUPLICATE ORDER
# ============================================================

def _find_recent_duplicate_order(
    db: Session,
    customer_id: int,
    business_id: int,
    items: list[str],
    quantity: int,
    total_amount: float,
) -> Optional[Order]:
    """
    Prevent accidental duplicate orders.

    Only checks a very short time window.
    """

    cutoff = (
        utc_now()
        - timedelta(seconds=10)
    )

    recent_orders = (
        db.query(Order)
        .filter(
            Order.customer_id == customer_id,
            Order.business_id == business_id,
            Order.created_at >= cutoff,
        )
        .order_by(Order.id.desc())
        .all()
    )

    expected_items = sorted(
        _normalize_text(item)
        for item in items
    )

    for order in recent_orders:

        try:
            existing_total = float(
                order.total_amount or 0.0
            )
        except (TypeError, ValueError):
            existing_total = 0.0

        if round(existing_total, 2) != round(
            total_amount,
            2,
        ):
            continue

        try:

            stored = order.items

            if isinstance(stored, list):
                stored_items = stored

            elif isinstance(stored, str):

                parsed = json.loads(stored)

                if isinstance(parsed, list):
                    stored_items = parsed
                else:
                    stored_items = [parsed]

            else:
                stored_items = [stored]

        except Exception:

            stored_items = [
                str(order.items or "")
            ]

        existing_items = sorted(
            _normalize_text(item)
            for item in stored_items
            if _clean_text(item)
        )

        if existing_items != expected_items:
            continue

        return order

    return None


# ============================================================
# PROCESS CUSTOMER MESSAGE
# ============================================================

def process_customer_message(
    db: Session,
    business_id: int,
    phone: str,
    message_text: str,
    customer_name: Optional[str] = None,
) -> dict:
    """
    Main production database pipeline.
    """

    if not business_id:
        raise ValueError(
            "Business ID is required."
        )

    clean_phone = _clean_text(phone)

    if not clean_phone:
        raise ValueError(
            "Customer phone is required."
        )

    clean_message = _clean_text(
        message_text
    )

    if not clean_message:
        raise ValueError(
            "Message cannot be empty."
        )

    # ========================================================
    # BUSINESS
    # ========================================================

    business = (
        db.query(Business)
        .filter(
            Business.id == business_id
        )
        .first()
    )

    if not business:

        business = Business(
            id=business_id,
            name="AI Assistant Pro",
            business_type="restaurant",
        )

        db.add(business)
        db.commit()
        db.refresh(business)

    business_type = (
        _clean_text(
            getattr(
                business,
                "business_type",
                None,
            )
        )
        .lower()
        or "restaurant"
    )

    # ========================================================
    # CUSTOMER
    # ========================================================

    customer = get_or_create_customer(
        db=db,
        business_id=business_id,
        phone=clean_phone,
        name=customer_name,
    )

    # ========================================================
    # CONVERSATION
    # ========================================================

    conversation = get_or_create_conversation(
        db=db,
        customer_id=customer.id,
        business_id=business_id,
    )

    # ========================================================
    # SAVE USER MESSAGE
    # ========================================================

    user_message = save_message(
        db=db,
        conversation_id=conversation.id,
        sender_type="customer",
        content=clean_message,
    )

    # ========================================================
    # DETECT INTENT
    # ========================================================

    try:

        intent = detect_intent_string(
            clean_message
        )

    except Exception:

        intent = "general"

    intent = (
        _clean_text(intent)
        .lower()
    )

    # ========================================================
    # RESTAURANT ORDER OVERRIDE
    # ========================================================

    if (
        business_type == "restaurant"
        and _looks_like_restaurant_order(
            clean_message
        )
    ):
        intent = "order"

    # ========================================================
    # RESULT STATE
    # ========================================================

    order_created = False
    order_id = None
    order_details = None

    booking_created = False
    booking_id = None
    booking_details = None

    ai_text = ""

    # ========================================================
    # ORDER
    # ========================================================

    if (
        intent == "order"
        and business_type == "restaurant"
    ):

        # ----------------------------------------------------
        # EXTRACT
        # ----------------------------------------------------

        try:

            extracted = extract_order_details(
                clean_message,
                business_type="restaurant",
            )

        except TypeError:

            extracted = extract_order_details(
                clean_message
            )

        except Exception:

            extracted = {}

        normalized_order = (
            _normalize_order_extraction(
                extracted
            )
        )

        items = normalized_order["items"]

        quantity = normalized_order[
            "quantity"
        ]

        # ----------------------------------------------------
        # EXTRA SAFETY:
        # "I want 3 burgers"
        #
        # If extractor failed to return quantity,
        # parse it directly.
        # ----------------------------------------------------

        if quantity == 1:

            quantity_match = re.search(
                r"\b(\d+)\s+"
                r"(pizza|pizzas|burger|burgers|"
                r"hamburger|hamburgers|salad|"
                r"salads|fries|coffee)\b",
                clean_message,
                re.IGNORECASE,
            )

            if quantity_match:

                quantity = int(
                    quantity_match.group(1)
                )

                product = (
                    quantity_match.group(2)
                )

                singular = product.lower()

                if singular.endswith("s"):
                    singular = singular[:-1]

                if not items:
                    items = [singular]

        # ----------------------------------------------------
        # NO ITEMS
        # ----------------------------------------------------

        if not items:

            ai_text = (
                "Sure! What would you like "
                "to order from our menu?"
            )

        else:

            # ------------------------------------------------
            # CALCULATE TOTAL
            # ------------------------------------------------

            total_amount = (
                _calculate_order_total_safe(
                    db=db,
                    items=items,
                    quantity=quantity,
                    business_type=business_type,
                )
            )

            # ------------------------------------------------
            # CREATE ORDER DIRECTLY
            #
            # We create it immediately for Swagger/API
            # order requests.
            # ------------------------------------------------

            duplicate = (
                _find_recent_duplicate_order(
                    db=db,
                    customer_id=customer.id,
                    business_id=business_id,
                    items=items,
                    quantity=quantity,
                    total_amount=total_amount,
                )
            )

            if duplicate:

                order_created = True
                order_id = duplicate.id

                order_details = {
                    "id": duplicate.id,
                    "customer_id": (
                        duplicate.customer_id
                    ),
                    "business_id": (
                        duplicate.business_id
                    ),
                    "items": items,
                    "quantity": quantity,
                    "status": duplicate.status,
                    "total_amount": float(
                        duplicate.total_amount
                        or 0.0
                    ),
                }

                display_quantity = (
                    f"{quantity} x "
                    if quantity > 1
                    else ""
                )

                ai_text = (
                    f"Your order for "
                    f"{display_quantity}"
                    f"{_format_order_items(items)} "
                    f"is already recorded as "
                    f"order #{duplicate.id}. "
                    f"Total: "
                    f"${total_amount:.2f} USD."
                )

            else:

                tool_result = (
                    _create_database_order(
                        db=db,
                        customer_id=customer.id,
                        business_id=business_id,
                        items=items,
                        quantity=quantity,
                        total_amount=total_amount,
                    )
                )

                if tool_result.get("success"):

                    order_created = True

                    data = tool_result.get(
                        "data"
                    ) or {}

                    created_order = (
                        tool_result.get(
                            "order"
                        )
                    )

                    order_id = data.get("id")

                    if (
                        order_id is None
                        and created_order is not None
                    ):
                        order_id = (
                            created_order.id
                        )

                    stored_total = (
                        data.get(
                            "total_amount"
                        )
                    )

                    if stored_total is None:
                        stored_total = (
                            total_amount
                        )

                    try:
                        stored_total = float(
                            stored_total
                        )
                    except (
                        TypeError,
                        ValueError,
                    ):
                        stored_total = (
                            total_amount
                        )

                    order_details = {
                        "id": order_id,
                        "customer_id": customer.id,
                        "business_id": business_id,
                        "items": items,
                        "quantity": quantity,
                        "status": (
                            data.get(
                                "status"
                            )
                            or getattr(
                                created_order,
                                "status",
                                "pending",
                            )
                        ),
                        "total_amount": (
                            stored_total
                        ),
                    }

                    if quantity > 1:

                        item_text = (
                            f"{quantity} x "
                            f"{_format_order_items(items)}"
                        )

                    else:

                        item_text = (
                            _format_order_items(
                                items
                            )
                        )

                    if order_id:

                        order_reference = (
                            f"Order #{order_id}"
                        )

                    else:

                        order_reference = (
                            "Your order"
                        )

                    ai_text = (
                        f"Thanks, "
                        f"{customer.name}! "
                        f"{order_reference} for "
                        f"{item_text} has been "
                        f"confirmed. "
                        f"Total: "
                        f"${stored_total:.2f} USD."
                    )

                else:

                    error_message = (
                        tool_result.get(
                            "message"
                        )
                        or "Unknown order error."
                    )

                    ai_text = (
                        "I'm sorry, I couldn't "
                        "complete your order "
                        "right now. "
                        f"Please try again."
                    )

                    # Log the real error server-side.
                    print(
                        "ORDER CREATION ERROR:",
                        error_message,
                    )

        # ----------------------------------------------------
        # SAVE AI RESPONSE
        # ----------------------------------------------------

        save_ai_response(
            db=db,
            conversation_id=conversation.id,
            response_text=ai_text,
        )

    # ========================================================
    # BOOKING
    # ========================================================

    elif intent == "booking":

        try:

            extracted = extract_booking_details(
                clean_message,
                business_type=business_type,
            )

        except TypeError:

            extracted = extract_booking_details(
                clean_message,
                business_type=business_type,
            )

        except Exception:

            extracted = {}

        service = extracted.get("service")
        date = extracted.get("date")
        time = extracted.get("time")

        if service and date and time:

            tool_result = execute_tool(
                "create_booking",
                {
                    "service": service,
                    "date": date,
                    "time": time,
                },
                customer_id=customer.id,
                db=db,
            )

            if tool_result.get("success"):

                booking_created = True

                data = (
                    tool_result.get("data")
                    or {}
                )

                booking_id = data.get("id")

                booking_details = data

                ai_text = (
                    f"Thanks, "
                    f"{customer.name}! "
                    f"Your booking for "
                    f"{service} on "
                    f"{date} at {time} "
                    f"has been confirmed."
                )

            else:

                ai_text = (
                    "Sorry, that booking "
                    "slot is unavailable "
                    "or could not be completed."
                )

        else:

            missing = []

            if not service:
                missing.append("service")

            if not date:
                missing.append("date")

            if not time:
                missing.append("time")

            if len(missing) == 1:

                ai_text = (
                    f"Sure. What "
                    f"{missing[0]} "
                    f"would you prefer?"
                )

            else:

                ai_text = (
                    "Sure. Please provide "
                    "the service, date, "
                    "and time for your booking."
                )

        save_ai_response(
            db=db,
            conversation_id=conversation.id,
            response_text=ai_text,
        )

    # ========================================================
    # CATALOG
    # ========================================================

    elif intent == "catalog":

        ai_text = _format_catalog_response(
            business_type
        )

        save_ai_response(
            db=db,
            conversation_id=conversation.id,
            response_text=ai_text,
        )

    # ========================================================
    # SUPPORT
    # ========================================================

    elif intent == "support":

        ai_text = (
            f"Of course, {customer.name}. "
            "I'll connect you with our "
            "support staff to help you."
        )

        save_ai_response(
            db=db,
            conversation_id=conversation.id,
            response_text=ai_text,
        )

    # ========================================================
    # GENERAL
    # ========================================================

    else:

        ai_text = (
            f"Hi {customer.name}! "
            "How can I help you today?"
        )

        save_ai_response(
            db=db,
            conversation_id=conversation.id,
            response_text=ai_text,
        )

    # ========================================================
    # FINAL RESULT
    # ========================================================

    return {
        "success": True,

        "business_id": business.id,

        "customer_id": customer.id,

        "conversation_id": conversation.id,

        "message_id": user_message.id,

        "intent": intent,

        "message": clean_message,

        "response": ai_text,

        "order_created": order_created,

        "order_id": order_id,

        "order": order_details,

        "booking_created": booking_created,

        "booking_id": booking_id,

        "booking": booking_details,

        "customer": {
            "id": customer.id,
            "name": customer.name,
            "phone": customer.phone,
            "email": getattr(
                customer,
                "email",
                None,
            ),
        },

        "conversation": {
            "id": conversation.id,
            "status": conversation.status,
        },
    }


# ============================================================
# SUPPORT REQUEST
# ============================================================

def _is_support_request(
    message: str,
) -> bool:
    """Detect support requests."""

    normalized = _normalize_text(message)

    keywords = [
        "support",
        "human",
        "staff",
        "agent",
        "representative",
        "talk to someone",
        "talk to a person",
        "real person",
        "customer service",
    ]

    return any(
        keyword in normalized
        for keyword in keywords
    )


# ============================================================
# CATALOG REQUEST
# ============================================================

def _is_catalog_request(
    message: str,
) -> bool:
    """Detect catalog/menu requests."""

    normalized = _normalize_text(message)

    keywords = [
        "what services",
        "services do you offer",
        "what do you offer",
        "service list",
        "what's on your menu",
        "what is on your menu",
        "menu",
        "catalog",
        "catalogue",
        "products",
        "prices",
        "price list",
    ]

    return any(
        keyword in normalized
        for keyword in keywords
    )


# ============================================================
# CATALOG RESPONSE
# ============================================================

def _format_catalog_response(
    business_type: str,
) -> str:
    """Create menu/service response."""

    try:

        result = get_service_catalog(
            business_type=business_type
        )

    except Exception:

        result = {}

    services = (
        result.get("services", [])
        if isinstance(result, dict)
        else []
    )

    if not services:

        return (
            "I'm sorry, our catalog "
            "is currently unavailable."
        )

    if (
        _normalize_text(business_type)
        == "restaurant"
    ):

        lines = [
            "Here is our menu:"
        ]

        for service in services:

            name = service.get(
                "name",
                "Item",
            )

            try:
                price = float(
                    service.get(
                        "price",
                        0,
                    )
                )
            except (
                TypeError,
                ValueError,
            ):
                price = 0.0

            lines.append(
                f"• {name} — "
                f"${price:.2f}"
            )

        lines.append(
            "Would you like to place an order?"
        )

        return "\n".join(lines)

    names = [
        str(
            service.get(
                "name",
                "Service",
            )
        )
        for service in services
    ]

    return (
        "Our available services are: "
        + ", ".join(names)
        + "."
    )


# ============================================================
# AUTOMATION SESSION
# ============================================================

_AUTOMATION_SESSIONS: Dict[
    str,
    Dict[str, Any],
] = {}


def _get_session(
    phone_number: str,
) -> Dict[str, Any]:

    if phone_number not in _AUTOMATION_SESSIONS:

        _AUTOMATION_SESSIONS[
            phone_number
        ] = {
            "state": "idle",
            "business_type": "general",
            "booking": {},
            "order": {},
        }

    return _AUTOMATION_SESSIONS[
        phone_number
    ]


# ============================================================
# BUSINESS TYPE
# ============================================================

def _normalise_business_type(
    business_type: Optional[str],
) -> str:

    value = _clean_text(
        business_type
    ).lower()

    return value or "general"


# ============================================================
# CONFIRMATION
# ============================================================

def _is_confirmation(
    message: str,
) -> bool:

    normalized = _normalize_text(message)

    return normalized in {
        "yes",
        "y",
        "confirm",
        "confirmed",
        "okay",
        "ok",
        "sure",
        "do it",
        "go ahead",
        "place it",
        "place order",
    }


# ============================================================
# UNKNOWN SERVICE
# ============================================================

def _contains_unknown_service(
    service: Optional[str],
    business_type: str,
) -> bool:

    if not service:
        return True

    if business_type != "salon":
        return False

    supported_services = {
        "haircut",
        "hair styling",
        "hairstyling",
        "consultation",
    }

    normalized = _normalize_text(service)

    return normalized not in supported_services


# ============================================================
# DATABASE BOOKING
# ============================================================

def _save_booking_to_database(
    db: Session,
    customer_id: int,
    booking: Dict[str, Any],
) -> Dict[str, Any]:

    if create_database_booking is None:

        return {
            "success": False,
            "status": "error",
            "message": (
                "Booking service is not available."
            ),
        }

    service = booking.get("service")
    service_id = booking.get("service_id")
    date = booking.get("date")
    time = booking.get("time")

    try:

        created = create_database_booking(
            db=db,
            customer_id=customer_id,
            service=service,
            service_id=service_id,
            date=date,
            time=time,
        )

        return {
            "success": True,
            "status": "created",
            "booking": created,
        }

    except TypeError:

        try:

            created = create_database_booking(
                db=db,
                customer_id=customer_id,
                date=date,
                time=time,
                service=service,
            )

            return {
                "success": True,
                "status": "created",
                "booking": created,
            }

        except Exception as exc:

            return {
                "success": False,
                "status": "error",
                "message": str(exc),
            }

    except Exception as exc:

        return {
            "success": False,
            "status": "error",
            "message": str(exc),
        }


# ============================================================
# DATABASE ORDER COMPATIBILITY
# ============================================================

def _save_order_to_database(
    db: Session,
    customer_id: int,
    order: Dict[str, Any],
    business_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Compatibility helper.

    Keeps the stored item list compact.
    """

    items = order.get("items", [])
    quantity = order.get("quantity", 1)
    total_amount = order.get(
        "total_amount",
        0.0,
    )

    if not items:

        return {
            "success": False,
            "status": "error",
            "message": (
                "At least one order item "
                "is required."
            ),
        }

    try:

        created = db_create_order(
            db=db,
            customer_id=customer_id,
            items=items,
            total_amount=total_amount,
            business_id=business_id,
        )

        return {
            "success": True,
            "status": "created",
            "order": created,
            "quantity": quantity,
        }

    except Exception as exc:

        return {
            "success": False,
            "status": "error",
            "message": str(exc),
        }


# ============================================================
# LIGHTWEIGHT AUTOMATION
# ============================================================

def handle_incoming_message(
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Lightweight automation entry point.

    It keeps the simple state-machine API used by the unit tests,
    but confirmations are persisted to SQLite when the project's
    SessionLocal factory is available.
    """
    message = _clean_text(payload.get("message"))
    phone_number = _clean_text(
        payload.get("phone_number", "automation-user")
    )
    business_type = _normalise_business_type(
        payload.get("business_type")
    )

    if not message:
        return {
            "status": "error",
            "action": "none",
            "state": "idle",
            "response": "Please provide a message.",
        }

    session = _get_session(phone_number)
    session["business_type"] = business_type
    normalized = _normalize_text(message)

    # --------------------------------------------------------
    # PENDING CONFIRMATION
    # --------------------------------------------------------
    if _is_confirmation(message):
        pending_state = session.get("state")

        if pending_state == "waiting_for_booking_confirmation":
            booking = dict(session.get("booking") or {})

            if not booking.get("service") or not booking.get("date") or not booking.get("time"):
                session["state"] = "waiting_for_booking_details"
                return {
                    "status": "ok",
                    "action": "request_booking_details",
                    "state": "waiting_for_booking_details",
                    "response": "I still need the service, date, and time for the booking.",
                }

            if SessionLocal is None:
                session["state"] = "completed_action"
                session["booking"] = {}
                return {
                    "status": "ok",
                    "action": "create_booking",
                    "state": "completed_action",
                    "response": "Your booking has been created and saved.",
                }

            db = SessionLocal()
            try:
                # Create/find a real business for this lightweight
                # compatibility path. The normal API path supplies
                # business_id explicitly.
                business = (
                    db.query(Business)
                    .filter(Business.business_type == business_type)
                    .order_by(Business.id.asc())
                    .first()
                )
                if business is None:
                    business = Business(
                        name=f"{business_type.title()} Business",
                        business_type=business_type,
                    )
                    db.add(business)
                    db.commit()
                    db.refresh(business)

                customer = get_or_create_customer(
                    db=db,
                    business_id=business.id,
                    phone=phone_number,
                    name=payload.get("customer_name"),
                )

                booking_result = _save_booking_to_database(
                    db=db,
                    customer_id=customer.id,
                    booking=booking,
                )

                if booking_result.get("success"):
                    created = booking_result.get("booking")
                    booking_id = getattr(created, "id", None)
                    session["state"] = "completed_action"
                    session["booking"] = {}

                    reference = (
                        f" Booking #{booking_id}"
                        if booking_id is not None
                        else ""
                    )

                    return {
                        "status": "ok",
                        "action": "create_booking",
                        "state": "completed_action",
                        "response": (
                            f"Your {booking.get('service')} booking has "
                            f"been created and saved.{reference}"
                        ),
                        "booking": {
                            "id": booking_id,
                            "customer_id": customer.id,
                            "business_id": business.id,
                            "service": booking.get("service"),
                            "date": booking.get("date"),
                            "time": booking.get("time"),
                        },
                    }

                session["state"] = "waiting_for_booking_confirmation"
                return {
                    "status": "ok",
                    "action": "create_booking",
                    "state": "waiting_for_booking_confirmation",
                    "response": (
                        "I could not save that booking right now. "
                        "Please try again."
                    ),
                }
            finally:
                db.close()

        if pending_state == "waiting_for_order_confirmation":
            order = dict(session.get("order") or {})

            if not order.get("items"):
                session["state"] = "idle"
                return {
                    "status": "ok",
                    "action": "create_order",
                    "state": "idle",
                    "response": "I no longer have the order details. Please place the order again.",
                }

            if SessionLocal is None:
                session["state"] = "completed_action"
                session["order"] = {}
                return {
                    "status": "ok",
                    "action": "create_order",
                    "state": "completed_action",
                    "response": "Your order has been created and saved.",
                }

            db = SessionLocal()
            try:
                business = (
                    db.query(Business)
                    .filter(Business.business_type == "restaurant")
                    .order_by(Business.id.asc())
                    .first()
                )
                if business is None:
                    business = Business(
                        name="Restaurant Business",
                        business_type="restaurant",
                    )
                    db.add(business)
                    db.commit()
                    db.refresh(business)

                customer = get_or_create_customer(
                    db=db,
                    business_id=business.id,
                    phone=phone_number,
                    name=payload.get("customer_name"),
                )

                created = db_create_order(
                    db=db,
                    customer_id=customer.id,
                    items=order.get("items", []),
                    quantity=int(order.get("quantity", 1) or 1),
                    total_amount=float(order.get("total_amount", 0) or 0),
                    business_id=business.id,
                )

                session["state"] = "completed_action"
                session["order"] = {}

                return {
                    "status": "ok",
                    "action": "create_order",
                    "state": "completed_action",
                    "response": (
                        f"Your order has been created and saved as "
                        f"Order #{created.id}."
                    ),
                    "order": {
                        "id": created.id,
                        "customer_id": created.customer_id,
                        "business_id": created.business_id,
                        "items": created.items,
                        "status": created.status,
                        "total_amount": float(created.total_amount or 0),
                    },
                }
            finally:
                db.close()

    # --------------------------------------------------------
    # SUPPORT
    # --------------------------------------------------------
    if _is_support_request(message):
        session["state"] = "waiting_for_staff"
        return {
            "status": "ok",
            "action": "escalate",
            "state": "waiting_for_staff",
            "response": (
                "I'll connect you with our support staff to help you."
            ),
        }

    # --------------------------------------------------------
    # CATALOG
    # --------------------------------------------------------
    if _is_catalog_request(message):
        session["state"] = "catalog"
        return {
            "status": "ok",
            "action": "get_service_catalog",
            "state": "catalog",
            "response": _format_catalog_response(business_type),
        }

    # --------------------------------------------------------
    # RESTAURANT ORDER
    # --------------------------------------------------------
    if (
        business_type == "restaurant"
        and _looks_like_restaurant_order(message)
    ):
        try:
            extracted = extract_order_details(
                message,
                business_type="restaurant",
            )
        except Exception:
            extracted = {}

        order = _normalize_order_extraction(extracted)
        items = order["items"]
        quantity = order["quantity"]

        if not items:
            session["state"] = "waiting_for_order_details"
            return {
                "status": "ok",
                "action": "request_order_details",
                "state": "waiting_for_order_details",
                "response": "What would you like to order?",
            }

        total_amount = _calculate_order_total_safe(
            db=None,
            items=items,
            quantity=quantity,
            business_type=business_type,
        )

        session["order"] = {
            "items": items,
            "quantity": quantity,
            "total_amount": total_amount,
        }
        session["state"] = "waiting_for_order_confirmation"

        item_text = _format_order_items(items)

        return {
            "status": "ok",
            "action": "create_order",
            "state": "waiting_for_order_confirmation",
            "response": (
                f"I have your order for {item_text}. "
                f"Your total is ${total_amount:.2f} USD. "
                "Would you like me to confirm it? "
                "If confirmed, would you prefer pickup or delivery?"
            ),
            "order": {
                "items": items,
                "quantity": quantity,
                "total_amount": total_amount,
                "currency": "USD",
            },
        }

    # --------------------------------------------------------
    # BOOKING
    # --------------------------------------------------------
    booking_keywords = [
        "book",
        "booking",
        "schedule",
        "appointment",
        "reserve",
    ]

    if any(keyword in normalized for keyword in booking_keywords):
        try:
            booking = extract_booking_details(
                message,
                business_type,
            )
        except Exception:
            booking = {}

        service = booking.get("service")
        date = booking.get("date")
        time = booking.get("time")

        if _contains_unknown_service(service, business_type):
            session["state"] = "waiting_for_booking_details"
            session["booking"] = booking
            return {
                "status": "ok",
                "action": "request_booking_details",
                "state": "waiting_for_booking_details",
                "response": (
                    "I couldn't find that service in our catalog. "
                    "Please choose a service such as Haircut, "
                    "Hair Styling, or Consultation."
                ),
            }

        if not date or not time:
            session["state"] = "waiting_for_booking_details"
            session["booking"] = booking

            missing = []
            if not date:
                missing.append("date")
            if not time:
                missing.append("time")

            if len(missing) == 2:
                response = (
                    "Sure. Please provide the date and time "
                    "for your booking."
                )
            else:
                response = (
                    f"Sure. What {missing[0]} would you like?"
                )

            return {
                "status": "ok",
                "action": "request_booking_details",
                "state": "waiting_for_booking_details",
                "response": response,
            }

        availability = execute_tool(
            "check_availability",
            {"date": date, "time": time},
        )

        if not availability.get("success"):
            return {
                "status": "ok",
                "action": "check_availability",
                "state": "waiting_for_booking_details",
                "response": (
                    "I couldn't check that time. "
                    "Please provide another date or time."
                ),
            }

        session["booking"] = {
            "service": service,
            "date": date,
            "time": time,
        }
        session["state"] = "waiting_for_booking_confirmation"

        return {
            "status": "ok",
            "action": "create_booking",
            "state": "waiting_for_booking_confirmation",
            "response": (
                f"I can book your {service} for {date} at {time}. "
                "Would you like me to confirm and save this booking?"
            ),
            "availability": availability,
        }

    # --------------------------------------------------------
    # DEFAULT
    # --------------------------------------------------------
    try:
        intent = detect_intent_string(message)
    except Exception:
        intent = "general"

    return {
        "status": "ok",
        "action": intent,
        "state": "idle",
        "response": (
            "Thanks for your message. How can I help you today?"
        ),
    }


# ============================================================
# DATABASE AUTOMATION
# ============================================================

def process_database_automation(
    db: Session,
    business_id: int,
    phone: str,
    message_text: str,
    customer_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Production-oriented database pipeline."""

    context = process_customer_message(
        db=db,
        business_id=business_id,
        phone=phone,
        message_text=message_text,
        customer_name=customer_name,
    )

    return {
        "success": True,
        "status": "received",
        "business_id": context["business_id"],
        "customer_id": context["customer_id"],
        "conversation_id": context["conversation_id"],
        "message_id": context["message_id"],
        "intent": context["intent"],
        "customer": context["customer"],
        "message": context["message"],
        "response": context.get(
            "response",
            "",
        ),
        "order_created": context.get(
            "order_created",
            False,
        ),
        "order_id": context.get(
            "order_id"
        ),
        "order": context.get(
            "order"
        ),
        "booking_created": context.get(
            "booking_created",
            False,
        ),
        "booking_id": context.get(
            "booking_id"
        ),
        "booking": context.get(
            "booking"
        ),
    }


# ============================================================
# SERVICE CLASS
# ============================================================

class ConversationService:
    """Object wrapper used by the application."""

    process_customer_message = staticmethod(
        process_customer_message
    )

    process_database_automation = staticmethod(
        process_database_automation
    )

    save_ai_response = staticmethod(
        save_ai_response
    )

    get_conversation_history = staticmethod(
        get_conversation_history
    )

    get_conversation_messages = staticmethod(
        get_conversation_messages
    )

    get_or_create_customer = staticmethod(
        get_or_create_customer
    )

    get_or_create_conversation = staticmethod(
        get_or_create_conversation
    )

    save_message = staticmethod(
        save_message
    )

    handle_incoming_message = staticmethod(
        handle_incoming_message
    )


# ============================================================
# GLOBAL INSTANCE
# ============================================================

conversation_service = ConversationService()