from app.services.conversation_service import handle_incoming_message


def run_demo_simulation(business_type: str = "salon") -> None:
    sample_messages = [
        "I want to book a haircut tomorrow at 5 PM",
        "I want to order a pizza and a salad",
        "Can you help me with support?",
        "What services do you offer?",
    ]

    print(f"Demo business type: {business_type}")
    for message in sample_messages:
        print(f"Customer: {message}")
        result = handle_incoming_message({"message": message, "business_type": business_type})
        print(f"AI: {result['response']}")
        print()


if __name__ == "__main__":
    import sys

    selected_business_type = sys.argv[1] if len(sys.argv) > 1 else "salon"
    run_demo_simulation(selected_business_type)
