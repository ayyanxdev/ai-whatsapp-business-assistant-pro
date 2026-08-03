from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field, model_validator

IntentType = Literal["booking", "order", "support", "general"]
ActionType = Literal["create_booking", "create_order", "reply", "escalate"]


class CustomerData(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    business_type: Optional[str] = None


class BookingRequest(BaseModel):
    service: str = Field(default="")
    date: str = Field(default="")
    time: str = Field(default="")
    customer: CustomerData = Field(default_factory=CustomerData)

    @model_validator(mode="before")
    @classmethod
    def normalize(cls, values: Any) -> Any:
        if isinstance(values, dict):
            normalized = dict(values)
            normalized["service"] = normalized.get("service") or ""
            normalized["date"] = normalized.get("date") or ""
            normalized["time"] = normalized.get("time") or ""
            if "customer" not in normalized:
                normalized["customer"] = {}
            return normalized
        return values


class OrderRequest(BaseModel):
    items: list[str] = Field(default_factory=list)
    quantity: int = Field(default=1)
    customer: CustomerData = Field(default_factory=CustomerData)


class AIResponse(BaseModel):
    intent: IntentType = "general"
    action: ActionType = "reply"
    data: Dict[str, Any] = Field(default_factory=dict)
    message: str = ""
