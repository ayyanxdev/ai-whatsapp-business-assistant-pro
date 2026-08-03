from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import func

from app.api.whatsapp import router as whatsapp_router
from app.database.database import SessionLocal, init_db
from app.database.models import Booking, Business, Conversation, Customer, Message, Order
from app.utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(title="AI WhatsApp Business Assistant Pro", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(whatsapp_router)


class LoginRequest(BaseModel):
    username: str
    password: str


@app.on_event("startup")
def startup_event() -> None:
    try:
        init_db()
    except Exception as exc:
        logger.exception("Database initialization failed during startup")
        raise RuntimeError("Database initialization failed") from exc
    logger.info("Application startup complete")


@app.get("/")
def read_root() -> dict:
    return {"message": "AI WhatsApp Business Assistant Pro is running"}


@app.post("/login")
def login(payload: LoginRequest) -> dict:
    username = payload.username.strip().lower()
    password = payload.password.strip()

    valid_users = {
        "admin": {"username": "admin", "role": "admin", "business_name": "AI Assistant Pro", "password": "admin123"},
        "staff": {"username": "staff", "role": "staff", "business_name": "AI Assistant Pro", "password": "staff123"},
    }

    user = valid_users.get(username)
    if not user or user["password"] != password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return {
        "authenticated": True,
        "token": f"token-{username}",
        "user": {
            "username": user["username"],
            "role": user["role"],
            "business_name": user["business_name"],
        },
    }


@app.get("/api/dashboard/summary")
def get_dashboard_summary() -> Dict[str, Any]:
    db = SessionLocal()
    try:
        business_name = db.query(Business).order_by(Business.id).first()
        messages_total = db.query(func.count(Message.id)).scalar() or 0
        ai_responses = db.query(func.count(Message.id)).filter(Message.sender_type == "assistant").scalar() or 0
        customers_total = db.query(func.count(Customer.id)).scalar() or 0
        orders_total = db.query(func.count(Order.id)).scalar() or 0
        bookings_total = db.query(func.count(Booking.id)).scalar() or 0
        conversations_total = db.query(func.count(Conversation.id)).scalar() or 0

        return {
            "business_name": business_name.name if business_name else "AI Assistant Pro",
            "messages": int(messages_total),
            "responses": int(ai_responses),
            "orders": int(orders_total),
            "bookings": int(bookings_total),
            "customers": int(customers_total),
            "conversations": int(conversations_total),
        }
    finally:
        db.close()


@app.get("/api/conversations")
def get_conversations() -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        conversations = db.query(Conversation).join(Customer).order_by(Conversation.last_message_at.desc()).all()
        payload = []
        for conversation in conversations:
            payload.append(
                {
                    "id": conversation.id,
                    "customer_name": conversation.customer.name or "Unknown customer",
                    "customer_phone": conversation.customer.phone,
                    "status": conversation.status,
                    "last_message_at": conversation.last_message_at.isoformat() if conversation.last_message_at else None,
                    "message_count": len(conversation.messages),
                }
            )
        return payload
    finally:
        db.close()


@app.get("/api/orders")
def get_orders() -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        orders = db.query(Order).join(Customer).order_by(Order.created_at.desc()).all()
        payload = []
        for order in orders:
            payload.append(
                {
                    "id": order.id,
                    "customer_name": order.customer.name or "Unknown customer",
                    "status": order.status,
                    "created_at": order.created_at.isoformat() if order.created_at else None,
                    "items": order.items or "No items recorded",
                }
            )
        return payload
    finally:
        db.close()


@app.get("/api/bookings")
def get_bookings() -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        bookings = db.query(Booking).join(Customer).order_by(Booking.created_at.desc()).all()
        payload = []
        for booking in bookings:
            payload.append(
                {
                    "id": booking.id,
                    "customer_name": booking.customer.name or "Unknown customer",
                    "service": booking.service,
                    "date": booking.date,
                    "time": booking.time,
                    "status": booking.status,
                }
            )
        return payload
    finally:
        db.close()


@app.get("/api/analytics")
def get_analytics() -> Dict[str, Any]:
    return {
        "aiPerformance": {
            "accuracy": 94,
            "responseTime": "1.7s",
            "automationRate": 88,
        },
        "customerGrowth": [12, 18, 26, 34, 42, 51],
        "weeklyActivity": [24, 36, 31, 44, 42, 57],
        "summary": {
            "resolvedConversations": 128,
            "automationWins": 87,
            "salesClosed": 31,
        },
    }
