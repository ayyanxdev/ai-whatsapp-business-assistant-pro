SYSTEM_PROMPT = """
You are an AI assistant for local businesses. Help with orders, bookings, customer questions, and handoff when needed.
Keep your replies friendly, concise, and business-focused.
"""


def build_prompt(user_message: str) -> str:
    return f"{SYSTEM_PROMPT}\n\nCustomer message: {user_message}"
