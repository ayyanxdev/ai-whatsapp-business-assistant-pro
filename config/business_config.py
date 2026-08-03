from typing import Any, Dict, List

BUSINESS_TYPES = ["restaurant", "salon", "clinic", "shop", "service"]

DEFAULT_BUSINESS_CONFIG: Dict[str, Dict[str, Any]] = {
    "restaurant": {
        "menu_items": ["pizza", "burger", "pasta", "salad"],
        "delivery_options": ["delivery", "pickup"],
        "pricing": {"pizza": 15, "burger": 10, "pasta": 12, "salad": 8},
        "order_rules": ["orders require a pickup or delivery choice", "delivery minimum is 20"],
    },
    "salon": {
        "services": ["haircut", "beard trim", "nails", "facial"],
        "duration_minutes": {"haircut": 30, "beard trim": 15, "nails": 45, "facial": 60},
        "available_slots": ["9:00", "11:00", "14:00", "17:00"],
        "availability": ["9:00 AM", "11:00 AM", "2:00 PM", "5:00 PM"],
    },
    "clinic": {
        "services": ["consultation", "checkup", "vaccination"],
        "doctors": ["Dr. Smith", "Dr. Lee"],
        "appointment_rules": ["book 24 hours in advance"],
        "appointment_slots": ["9:00", "10:30", "13:00", "15:30"],
    },
    "shop": {
        "products": ["soap", "shampoo", "toothpaste"],
        "pricing": {"soap": 4, "shampoo": 6, "toothpaste": 3},
    },
    "service": {
        "services": ["repair", "installation", "cleaning"],
        "pricing": {"repair": 50, "installation": 70, "cleaning": 40},
        "availability": ["10:00 AM", "2:00 PM"],
    },
}


def get_business_config(business_type: str) -> Dict[str, Any]:
    return DEFAULT_BUSINESS_CONFIG.get(business_type, {})


def get_available_services(business_type: str) -> List[str]:
    config = get_business_config(business_type)
    services = config.get("services", []) or config.get("menu_items", []) or config.get("products", [])
    return [str(item) for item in services]


def get_order_rules(business_type: str) -> List[str]:
    config = get_business_config(business_type)
    return [str(item) for item in config.get("order_rules", [])]


def validate_business_request(business_type: str, request_type: str, value: str) -> bool:
    config = get_business_config(business_type)
    supported_values = config.get("services", []) or config.get("menu_items", []) or config.get("products", [])
    return not supported_values or str(value).lower() in {str(item).lower() for item in supported_values}
