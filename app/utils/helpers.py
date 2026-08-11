"""
General backend helper utilities.

These helpers are independent from FastAPI routes and can be reused
by services, APIs, and dashboard endpoints.
"""

from datetime import datetime, timezone
from typing import Any, Optional


def utc_now() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


def datetime_to_iso(value: Optional[datetime]) -> Optional[str]:
    """Convert a datetime to an ISO-8601 string."""
    if value is None:
        return None

    return value.isoformat()


def safe_int(value: Any, default: int = 0) -> int:
    """Safely convert a value to an integer."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely convert a value to a float."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clean_string(value: Any, default: str = "") -> str:
    """Convert a value to a cleaned string."""
    if value is None:
        return default

    return str(value).strip()


def normalize_pagination(
    page: int = 1,
    page_size: int = 20,
    max_page_size: int = 100,
) -> tuple[int, int, int]:
    """
    Normalize pagination values.

    Returns:
        page
        page_size
        offset
    """
    page = max(1, safe_int(page, 1))

    page_size = safe_int(page_size, 20)

    page_size = max(
        1,
        min(page_size, max_page_size),
    )

    offset = (page - 1) * page_size

    return page, page_size, offset


def success_response(
    data: Any = None,
    message: str = "Success",
) -> dict:
    """Create a standard successful API response."""
    response = {
        "success": True,
        "message": message,
    }

    if data is not None:
        response["data"] = data

    return response


def error_response(
    message: str,
    error_code: Optional[str] = None,
) -> dict:
    """Create a standard API error response."""
    response = {
        "success": False,
        "message": message,
    }

    if error_code:
        response["error_code"] = error_code

    return response


def model_to_dict(
    model: Any,
    exclude: Optional[set[str]] = None,
) -> dict:
    """Convert a SQLAlchemy model into a dictionary."""
    exclude = exclude or set()

    if not hasattr(model, "__table__"):
        return {}

    result = {}

    for column in model.__table__.columns:
        name = column.name

        if name in exclude:
            continue

        value = getattr(model, name, None)

        if isinstance(value, datetime):
            value = value.isoformat()

        result[name] = value

    return result


def models_to_dict(
    models: list[Any],
    exclude: Optional[set[str]] = None,
) -> list[dict]:
    """Convert multiple SQLAlchemy models into dictionaries."""
    return [
        model_to_dict(model, exclude=exclude)
        for model in models
    ]


def parse_webhook_payload(payload: dict) -> dict:
    """
    Extract the useful message information from a WhatsApp-style
    webhook payload.

    Returns:
        {
            "message": "...",
            "phone_number": "..."
        }

    Raises:
        ValueError: if the payload does not contain a message.
    """
    if not isinstance(payload, dict):
        raise ValueError("Webhook payload must be a dictionary.")

    entries = payload.get("entry", [])

    if not isinstance(entries, list) or not entries:
        raise ValueError("Webhook payload contains no entries.")

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        changes = entry.get("changes", [])

        if not isinstance(changes, list):
            continue

        for change in changes:
            if not isinstance(change, dict):
                continue

            value = change.get("value", {})

            if not isinstance(value, dict):
                continue

            messages = value.get("messages", [])

            if not isinstance(messages, list):
                continue

            for message in messages:
                if not isinstance(message, dict):
                    continue

                phone_number = message.get("from")

                text_data = message.get("text", {})

                if isinstance(text_data, dict):
                    message_text = text_data.get("body")
                else:
                    message_text = None

                if message_text:
                    return {
                        "message": str(message_text),
                        "phone_number": str(phone_number or ""),
                    }

    raise ValueError("No customer message found in webhook payload.")