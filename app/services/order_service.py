
"""
Order service for the AI WhatsApp Business Assistant Pro.

Responsibilities:
- Create orders in SQLite
- Preserve customer information through customer_id
- Store compact order items
- Support quantities without duplicating items
- Calculate totals from the catalog
- Read and update orders
- Repair historical zero-total orders

Storage examples:

    1 pizza
        -> ["Pizza"]

    2 burgers
        -> ["2 x Burger"]

    50 pizzas
        -> ["50 x Pizza"]

    2 burgers + 3 pizzas
        -> ["2 x Burger", "3 x Pizza"]
"""

import json
import re
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.database.models import (
    Order,
    Customer,
    Service,
)


# ============================================================
# FALLBACK RESTAURANT CATALOG
# ============================================================

DEFAULT_RESTAURANT_PRICES = {
    "pizza": 12.99,
    "burger": 9.99,
    "salad": 7.99,
    "fries": 4.99,
    "coffee": 3.49,
}


# ============================================================
# INTERNAL HELPERS
# ============================================================

def _clean_item_name(
    item: Any,
) -> str:
    """Convert an item into a clean readable string."""

    if item is None:
        return ""

    return str(item).strip()


def _parse_quantity_from_item(
    item: str,
) -> tuple[int, str]:
    """
    Parse compact quantity formats.

    Supported:

        "50 x Pizza"
        "50 × Pizza"
        "50 pizza"
        "2 burgers"

    Returns:

        (quantity, item_name)
    """

    text = _clean_item_name(
        item
    )

    if not text:
        return 1, ""

    # --------------------------------------------------------
    # Compact quantity:
    #
    # 50 x Pizza
    # 2 × Burger
    # --------------------------------------------------------

    match = re.match(
        r"^\s*(\d+)\s*[x×]\s*(.+?)\s*$",
        text,
        flags=re.IGNORECASE,
    )

    if match:
        quantity = max(
            1,
            int(match.group(1)),
        )

        return (
            quantity,
            match.group(2).strip(),
        )

    # --------------------------------------------------------
    # Natural quantity:
    #
    # 50 pizza
    # 2 burgers
    # --------------------------------------------------------

    match = re.match(
        r"^\s*(\d+)\s+(.+?)\s*$",
        text,
        flags=re.IGNORECASE,
    )

    if match:
        quantity = max(
            1,
            int(match.group(1)),
        )

        return (
            quantity,
            match.group(2).strip(),
        )

    return 1, text


def _normalize_product_name(
    item_name: str,
) -> str:
    """
    Normalize common restaurant aliases.
    """

    name = (
        str(item_name or "")
        .strip()
        .lower()
    )

    aliases = {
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

    if name in aliases:
        return aliases[name]

    return (
        str(item_name or "")
        .strip()
    )


def _normalize_items(
    items: Any,
    quantity: int = 1,
) -> list[str]:
    """
    Normalize order items into compact strings.

    Examples:

        ["pizza"], quantity=50
            -> ["50 x Pizza"]

        ["2 x Burger", "3 x Pizza"]
            -> ["2 x Burger", "3 x Pizza"]

        ["pizza", "pizza"]
            -> ["2 x Pizza"]
    """

    if items is None:
        return []

    if isinstance(
        items,
        str,
    ):
        raw_items = [items]

    elif isinstance(
        items,
        list,
    ):
        raw_items = items

    elif isinstance(
        items,
        tuple,
    ):
        raw_items = list(items)

    else:
        raw_items = [items]

    try:
        default_quantity = max(
            1,
            int(quantity or 1),
        )
    except (
        TypeError,
        ValueError,
    ):
        default_quantity = 1

    combined: dict[str, int] = {}

    for raw_item in raw_items:

        item_text = _clean_item_name(
            raw_item
        )

        if not item_text:
            continue

        item_quantity, item_name = (
            _parse_quantity_from_item(
                item_text
            )
        )

        if not item_name:
            continue

        # Apply function-level quantity only
        # when the item itself has no explicit
        # quantity.
        if item_quantity == 1:
            item_quantity = (
                default_quantity
            )

        normalized_name = (
            _normalize_product_name(
                item_name
            )
        )

        if not normalized_name:
            continue

        key = normalized_name.lower()

        combined[key] = (
            combined.get(key, 0)
            + item_quantity
        )

    normalized_items: list[str] = []

    for key, item_quantity in combined.items():

        display_name = (
            key.title()
        )

        if item_quantity > 1:
            normalized_items.append(
                f"{item_quantity} x "
                f"{display_name}"
            )
        else:
            normalized_items.append(
                display_name
            )

    return normalized_items


def _safe_float(
    value: Any,
) -> float:
    """Safely convert a database value to float."""

    try:
        return float(
            value or 0.0
        )
    except (
        TypeError,
        ValueError,
    ):
        return 0.0


# ============================================================
# PRICE LOOKUP
# ============================================================

def _get_price_map(
    db: Optional[Session] = None,
    business_id: Optional[int] = None,
) -> dict[str, float]:
    """
    Get active product/service prices.

    Database services are preferred.

    Static restaurant prices are used as a safe
    fallback when no usable database catalog exists.
    """

    price_map: dict[str, float] = {}

    if db is not None:
        try:
            query = (
                db.query(Service)
                .filter(
                    Service.active.is_(True)
                )
            )

            db_services = query.all()

            for service in db_services:

                if not service.name:
                    continue

                price = _safe_float(
                    service.price
                )

                if price <= 0:
                    continue

                name = (
                    str(service.name)
                    .strip()
                    .lower()
                )

                price_map[name] = price

        except Exception:
            price_map = {}

    if price_map:
        return price_map

    return dict(
        DEFAULT_RESTAURANT_PRICES
    )


def calculate_order_total(
    db: Session,
    items: list[str],
    quantity: int = 1,
    business_id: Optional[int] = None,
) -> float:
    """
    Calculate an authoritative order total.

    Explicit item quantities have priority.

    Examples:

        ["Pizza"], quantity=2
            -> 25.98

        ["2 x Burger", "3 x Pizza"]
            -> 2*9.99 + 3*12.99
    """

    if not items:
        return 0.0

    price_map = _get_price_map(
        db=db,
        business_id=business_id,
    )

    try:
        default_quantity = max(
            1,
            int(quantity or 1),
        )
    except (
        TypeError,
        ValueError,
    ):
        default_quantity = 1

    total = 0.0

    for raw_item in items:

        item_quantity, item_name = (
            _parse_quantity_from_item(
                str(raw_item)
            )
        )

        if item_quantity == 1:
            item_quantity = (
                default_quantity
            )

        normalized_name = (
            _normalize_product_name(
                item_name
            )
        )

        key = (
            normalized_name
            .strip()
            .lower()
        )

        price = price_map.get(
            key
        )

        if price is None:
            continue

        total += (
            float(price)
            * item_quantity
        )

    return round(
        total,
        2,
    )


# ============================================================
# CREATE ORDER
# ============================================================

def create_order(
    db: Session,
    customer_id: int,
    items: list,
    quantity: int = 1,
    total_amount: Optional[float] = None,
    business_id: Optional[int] = None,
) -> Order:
    """
    Create a real order in SQLite.

    The supplied total_amount is intentionally NOT trusted.

    The service calculates the final total from the
    database/static catalog so the AI cannot accidentally
    create an incorrect price.
    """

    if not customer_id:
        raise ValueError(
            "Customer ID is required."
        )

    if not items:
        raise ValueError(
            "At least one order item is required."
        )

    # --------------------------------------------------------
    # FIND CUSTOMER
    # --------------------------------------------------------

    customer = (
        db.query(Customer)
        .filter(
            Customer.id
            == customer_id
        )
        .first()
    )

    if not customer:
        raise ValueError(
            f"Customer with ID "
            f"{customer_id} does not exist."
        )

    # --------------------------------------------------------
    # DETERMINE BUSINESS
    # --------------------------------------------------------

    if business_id is None:
        business_id = getattr(
            customer,
            "business_id",
            None,
        )

    # --------------------------------------------------------
    # NORMALIZE ITEMS
    # --------------------------------------------------------

    normalized_items = (
        _normalize_items(
            items=items,
            quantity=quantity,
        )
    )

    if not normalized_items:
        raise ValueError(
            "At least one valid order item "
            "is required."
        )

    # --------------------------------------------------------
    # CALCULATE AUTHORITATIVE TOTAL
    # --------------------------------------------------------

    calculated_total = (
        calculate_order_total(
            db=db,
            items=normalized_items,
            quantity=1,
            business_id=business_id,
        )
    )

    if calculated_total <= 0:
        raise ValueError(
            "Could not calculate a valid "
            "order total from the catalog."
        )

    # --------------------------------------------------------
    # CREATE DATABASE ORDER
    # --------------------------------------------------------

    order = Order(
        business_id=business_id,
        customer_id=customer_id,
        items=json.dumps(
            normalized_items
        ),
        status="pending",
        payment_status="unpaid",
        total_amount=str(
            calculated_total
        ),
    )

    try:
        db.add(order)
        db.commit()
        db.refresh(order)

    except Exception:
        db.rollback()
        raise

    return order


# ============================================================
# GET ORDER
# ============================================================

def get_order(
    db: Session,
    order_id: int,
) -> Optional[Order]:
    """Get an order by ID."""

    return (
        db.query(Order)
        .filter(
            Order.id == order_id
        )
        .first()
    )


# ============================================================
# PARSE ORDER ITEMS
# ============================================================

def get_order_items(
    order: Order,
) -> list[str]:
    """
    Convert stored JSON/text items into a Python list.
    """

    if not order.items:
        return []

    if isinstance(
        order.items,
        list,
    ):
        return [
            str(item)
            for item in order.items
            if str(item).strip()
        ]

    try:
        parsed = json.loads(
            order.items
        )

        if isinstance(
            parsed,
            list,
        ):
            return [
                str(item)
                for item in parsed
                if str(item).strip()
            ]

        if parsed:
            return [
                str(parsed)
            ]

        return []

    except (
        json.JSONDecodeError,
        TypeError,
    ):
        return [
            str(order.items)
        ]


# ============================================================
# FORMAT ORDER ITEMS
# ============================================================

def format_order_items(
    order: Order,
) -> str:
    """
    Return human-readable order items.

    Example:

        ["50 x Pizza"]

    becomes:

        "50 x Pizza"
    """

    items = get_order_items(
        order
    )

    if not items:
        return "No items"

    return ", ".join(
        items
    )


# ============================================================
# CUSTOMER ORDERS
# ============================================================

def get_customer_orders(
    db: Session,
    customer_id: int,
) -> list[Order]:
    """Return all orders belonging to a customer."""

    return (
        db.query(Order)
        .filter(
            Order.customer_id
            == customer_id
        )
        .order_by(
            Order.id.desc()
        )
        .all()
    )


# ============================================================
# BUSINESS ORDERS
# ============================================================

def get_business_orders(
    db: Session,
    business_id: int,
) -> list[Order]:
    """Return all orders belonging to a business."""

    return (
        db.query(Order)
        .filter(
            Order.business_id
            == business_id
        )
        .order_by(
            Order.id.desc()
        )
        .all()
    )


# ============================================================
# UPDATE ORDER STATUS
# ============================================================

def update_order_status(
    db: Session,
    order_id: int,
    status: str,
) -> Order:
    """Update an existing order status."""

    allowed_statuses = {
        "pending",
        "confirmed",
        "processing",
        "completed",
        "cancelled",
        "refunded",
    }

    normalized_status = (
        str(status)
        .strip()
        .lower()
    )

    if (
        normalized_status
        not in allowed_statuses
    ):
        raise ValueError(
            f"Invalid order status: "
            f"{status}"
        )

    order = get_order(
        db=db,
        order_id=order_id,
    )

    if not order:
        raise ValueError(
            f"Order with ID "
            f"{order_id} does not exist."
        )

    order.status = (
        normalized_status
    )

    try:
        db.commit()
        db.refresh(order)

    except Exception:
        db.rollback()
        raise

    return order


# ============================================================
# CONFIRM ORDER
# ============================================================

def confirm_order(
    db: Session,
    order_id: int,
) -> Order:
    """Mark an order as confirmed."""

    return update_order_status(
        db=db,
        order_id=order_id,
        status="confirmed",
    )


# ============================================================
# CANCEL ORDER
# ============================================================

def cancel_order(
    db: Session,
    order_id: int,
) -> Order:
    """Cancel an existing order."""

    return update_order_status(
        db=db,
        order_id=order_id,
        status="cancelled",
    )


# ============================================================
# ORDER COUNT
# ============================================================

def get_order_count(
    db: Session,
    business_id: Optional[int] = None,
) -> int:
    """Count orders."""

    query = db.query(
        Order
    )

    if business_id is not None:
        query = query.filter(
            Order.business_id
            == business_id
        )

    return query.count()


# ============================================================
# ORDER TOTAL
# ============================================================

def get_order_total(
    order: Order,
) -> float:
    """Return an order's total as a float."""

    return _safe_float(
        order.total_amount
    )


# ============================================================
# REPAIR ZERO-TOTAL HISTORICAL ORDERS
# ============================================================

def repair_zero_total_orders(
    db: Session,
) -> int:
    """
    Repair historical orders that have
    zero or missing total_amount.
    """

    orders = (
        db.query(Order)
        .all()
    )

    repaired_count = 0

    for order in orders:

        current_total = (
            _safe_float(
                order.total_amount
            )
        )

        if (
            current_total > 0.0
            or not order.items
        ):
            continue

        try:
            items_list = (
                get_order_items(
                    order
                )
            )

            if not items_list:
                continue

            new_total = (
                calculate_order_total(
                    db=db,
                    items=items_list,
                    quantity=1,
                    business_id=getattr(
                        order,
                        "business_id",
                        None,
                    ),
                )
            )

            if new_total > 0.0:
                order.total_amount = (
                    str(new_total)
                )

                repaired_count += 1

        except Exception:
            continue

    if repaired_count > 0:
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

    return repaired_count


# ============================================================
# ORDER QUANTITY HELPER
# ============================================================

def get_order_quantity(
    order: Order,
) -> int:
    """Calculate total quantity of items in an order."""

    items = get_order_items(order)

    if not items:
        return 0

    total_qty = 0

    for item in items:
        qty, _ = _parse_quantity_from_item(item)
        total_qty += qty

    return max(1, total_qty)


# ============================================================
# UPDATE PAYMENT STATUS
# ============================================================

def update_order_payment_status(
    db: Session,
    order_id: int,
    payment_status: str,
) -> Order:
    """
    Update an order's payment status.

    Allowed: unpaid, paid, failed, refunded

    When confirmed as paid:
        Payment Status = paid
        Order Status = completed
    """

    allowed = {
        "unpaid",
        "paid",
        "failed",
        "refunded",
    }

    norm = str(payment_status or "").strip().lower()

    if norm not in allowed:
        raise ValueError(f"Invalid payment status: {payment_status}")

    order = get_order(db=db, order_id=order_id)

    if not order:
        raise ValueError(f"Order with ID {order_id} does not exist.")

    order.payment_status = norm

    if norm == "paid":
        order.status = "completed"

    try:
        db.commit()
        db.refresh(order)
    except Exception:
        db.rollback()
        raise

    return order

