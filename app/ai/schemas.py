"""
Pydantic schemas used by the AI and API layers.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# AI Response
# ---------------------------------------------------------------------------

class AIResponse(BaseModel):
    """
    Standard response returned by the AI layer.
    """

    success: bool = True

    message: str = ""

    intent: Optional[str] = None

    conversation_id: Optional[int] = None

    customer_id: Optional[int] = None

    data: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    role: str = Field(
        ...,
        description="Message role: user, assistant or system",
    )

    content: str = Field(
        ...,
        min_length=1,
        description="Message content",
    )


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=5000,
    )

    customer_id: Optional[int] = None

    business_id: Optional[int] = None

    conversation_id: Optional[int] = None


class ChatResponse(BaseModel):
    success: bool = True

    message: str

    intent: Optional[str] = None

    conversation_id: Optional[int] = None

    customer_id: Optional[int] = None

    data: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# AI Tool Calls
# ---------------------------------------------------------------------------

class ToolCall(BaseModel):
    name: str

    arguments: Dict[str, Any] = Field(
        default_factory=dict
    )


class ToolResult(BaseModel):
    success: bool

    tool: str

    message: str

    data: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------

class OrderItem(BaseModel):
    product_name: str

    quantity: int = Field(
        default=1,
        ge=1,
    )

    price: Optional[float] = None


class OrderCreate(BaseModel):
    customer_id: int

    items: List[OrderItem]

    total_amount: Optional[float] = None

    notes: Optional[str] = None

    delivery_address: Optional[str] = None


class OrderResponse(BaseModel):
    success: bool

    order_id: Optional[int] = None

    message: str

    total_amount: Optional[float] = None


# ---------------------------------------------------------------------------
# Bookings
# ---------------------------------------------------------------------------

class BookingCreate(BaseModel):
    customer_id: int

    service_id: Optional[int] = None

    date: str

    time: str

    notes: Optional[str] = None


class BookingResponse(BaseModel):
    success: bool

    booking_id: Optional[int] = None

    message: str

    date: Optional[str] = None

    time: Optional[str] = None


# ---------------------------------------------------------------------------
# Customer
# ---------------------------------------------------------------------------

class CustomerCreate(BaseModel):
    business_id: int

    name: str

    phone: Optional[str] = None

    email: Optional[str] = None


class CustomerResponse(BaseModel):
    success: bool

    customer_id: Optional[int] = None

    message: str


# ---------------------------------------------------------------------------
# Business
# ---------------------------------------------------------------------------

class BusinessResponse(BaseModel):
    id: int

    name: str

    description: Optional[str] = None

    phone: Optional[str] = None

    email: Optional[str] = None


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardStats(BaseModel):
    customers: int = 0

    conversations: int = 0

    messages: int = 0

    orders: int = 0

    bookings: int = 0

    services: int = 0


class ActivityItem(BaseModel):
    id: Optional[int] = None

    type: str

    title: str

    description: Optional[str] = None

    status: Optional[str] = None

    created_at: Optional[str] = None


class DashboardResponse(BaseModel):
    success: bool = True

    stats: DashboardStats

    activities: List[ActivityItem] = Field(
        default_factory=list
    )

    business: Optional[BusinessResponse] = None