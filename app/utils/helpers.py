from typing import Any, Dict


def extract_message_text(payload: Dict[str, Any]) -> str:
    if not isinstance(payload, dict):
        return ""

    entry = payload.get("entry", [{}])[0] if payload.get("entry") else {}
    changes = entry.get("changes", [{}])[0] if entry.get("changes") else {}
    value = changes.get("value", {}) if changes else {}
    messages = value.get("messages", [])

    if not messages:
        return ""

    first_message = messages[0]
    text_content = first_message.get("text", {})
    if isinstance(text_content, dict):
        return text_content.get("body", "")
    return str(text_content)


def extract_phone_number(payload: Dict[str, Any]) -> str:
    if not isinstance(payload, dict):
        return ""

    entry = payload.get("entry", [{}])[0] if payload.get("entry") else {}
    changes = entry.get("changes", [{}])[0] if entry.get("changes") else {}
    value = changes.get("value", {}) if changes else {}
    contacts = value.get("contacts", [])

    if contacts:
        profile = contacts[0].get("profile", {})
        return profile.get("phone_number", "")

    messages = value.get("messages", [])
    if messages:
        from_number = messages[0].get("from", "")
        return from_number

    return ""


def parse_webhook_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "message": extract_message_text(payload),
        "phone_number": extract_phone_number(payload),
    }
