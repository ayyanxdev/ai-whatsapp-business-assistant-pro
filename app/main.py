import json
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.whatsapp import router as whatsapp_router
from app.database.database import SessionLocal, init_db, get_db
from app.database.models import (
    Booking,
    Business,
    Conversation,
    Customer,
    Message,
    Order,
)

from app.utils.logger import get_logger
from app.utils.auth import verify_token, create_access_token


logger = get_logger(__name__)


def _format_order_items(raw_items: Any) -> str:
    if not raw_items:
        return "No items"
    if isinstance(raw_items, list):
        return ", ".join(str(x) for x in raw_items if str(x).strip())
    if isinstance(raw_items, str):
        try:
            parsed = json.loads(raw_items)
            if isinstance(parsed, list):
                return ", ".join(str(x) for x in parsed if str(x).strip())
            return str(parsed)
        except Exception:
            return raw_items
    return str(raw_items)



# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="AI WhatsApp Business Assistant Pro",
    description="""
AI-powered WhatsApp automation platform.

Features:

- AI customer conversations
- Order automation
- Booking management
- Customer CRM
- Business dashboard
- WhatsApp Cloud API integration
""",
    version="1.0.0",
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "null",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ROUTERS
# ============================================================

app.include_router(whatsapp_router)


# ============================================================
# AUTHENTICATION
# ============================================================

class LoginRequest(BaseModel):
    username: str
    password: str


def authenticate_user(
    payload: LoginRequest,
) -> Dict[str, Any]:
    """
    Authenticate demo users and return a real JWT.
    """

    username = payload.username.strip().lower()
    password = payload.password.strip()

    users = {
        "admin": {
            "username": "admin",
            "password": "admin123",
            "role": "admin",
            "business_name": "AI Assistant Pro",
        },
        "staff": {
            "username": "staff",
            "password": "staff123",
            "role": "staff",
            "business_name": "AI Assistant Pro",
        },
    }

    user = users.get(username)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    if user["password"] != password:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    token = create_access_token(
        {
            "sub": username,
            "username": username,
            "role": user["role"],
        }
    )

    return {
        "authenticated": True,
        "token": token,
        "user": {
            "username": user["username"],
            "role": user["role"],
            "business_name": user["business_name"],
        },
    }


# ============================================================
# PRIMARY API LOGIN
# ============================================================

@app.post("/api/login")
def api_login(
    payload: LoginRequest,
) -> Dict[str, Any]:

    return authenticate_user(payload)


# ============================================================
# COMPATIBILITY LOGIN
# ============================================================

@app.post("/login")
def legacy_login(
    payload: LoginRequest,
) -> Dict[str, Any]:

    return authenticate_user(payload)


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
def startup_event():

    try:
        init_db()
        db = SessionLocal()
        try:
            from app.services.order_service import repair_zero_total_orders
            repaired = repair_zero_total_orders(db)
            if repaired > 0:
                logger.info(f"Repaired {repaired} historical 0-total orders.")
        finally:
            db.close()

    except Exception as exc:

        logger.exception(
            "Database initialization failed"
        )

        raise RuntimeError(
            "Database initialization failed"
        ) from exc

    logger.info(
        "Application startup complete"
    )


# ============================================================
# ROOT
# ============================================================

@app.get("/")
def read_root():

    return {
        "message": "AI WhatsApp Business Assistant Pro is running",
        "status": "online",
        "api": "/api",
        "docs": "/docs",
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health_check() -> Dict[str, Any]:

    db = None

    try:

        db = SessionLocal()

        db.execute(func.count())

        database_status = "connected"

    except Exception:

        database_status = "error"

    finally:

        if db:
            db.close()

    return {
        "status": "running",
        "service": "AI WhatsApp Business Assistant Pro",
        "version": "1.0.0",
        "database": database_status,
    }


# ============================================================
# DASHBOARD SUMMARY
# ============================================================

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:

    try:

        business = (
            db.query(Business)
            .order_by(Business.id)
            .first()
        )

        total_messages = (
            db.query(func.count(Message.id)).scalar()
            or 0
        )

        ai_responses = (
            db.query(func.count(Message.id))
            .filter(
                Message.sender_type == "assistant"
            )
            .scalar()
            or 0
        )

        customers = (
            db.query(func.count(Customer.id)).scalar()
            or 0
        )

        orders = (
            db.query(func.count(Order.id)).scalar()
            or 0
        )

        bookings = (
            db.query(func.count(Booking.id)).scalar()
            or 0
        )

        conversations = (
            db.query(func.count(Conversation.id)).scalar()
            or 0
        )

        return {
            "business_name": (
                business.name
                if business
                else "AI Assistant Pro"
            ),
            "messages": int(total_messages),
            "responses": int(ai_responses),
            "customers": int(customers),
            "orders": int(orders),
            "bookings": int(bookings),
            "conversations": int(conversations),
        }

    finally:
        pass


# ============================================================
# CONVERSATIONS
# ============================================================

@app.get("/api/conversations")
def get_conversations(
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:

    try:

        conversations = (
            db.query(Conversation)
            .join(Customer)
            .order_by(
                Conversation.last_message_at.desc()
            )
            .all()
        )

        result = []

        for conversation in conversations:

            # ------------------------------------------------
            # REAL MESSAGE HISTORY
            # ------------------------------------------------

            messages = []

            sorted_messages = sorted(
                conversation.messages,
                key=lambda message: (
                    message.timestamp
                    if message.timestamp
                    else conversation.created_at
                ),
            )

            for message in sorted_messages:

                messages.append(
                    {
                        "id": message.id,

                        "sender": (
                            message.sender_type
                            or "customer"
                        ),

                        "sender_type": (
                            message.sender_type
                            or "customer"
                        ),

                        "content": (
                            message.content
                            or ""
                        ),

                        "message": (
                            message.content
                            or ""
                        ),

                        "timestamp": (
                            message.timestamp.isoformat()
                            if message.timestamp
                            else None
                        ),

                        "created_at": (
                            message.timestamp.isoformat()
                            if message.timestamp
                            else None
                        ),
                    }
                )

            # ------------------------------------------------
            # LAST MESSAGE
            # ------------------------------------------------

            last_message = None

            if messages:

                last_message = messages[-1]["content"]

            # ------------------------------------------------
            # CONVERSATION RESPONSE
            # ------------------------------------------------

            result.append(
                {
                    "id": conversation.id,

                    "conversation_id":
                        conversation.id,

                    "customer_id":
                        conversation.customer_id,

                    "customer_name": (
                        conversation.customer.name
                        if conversation.customer
                        and conversation.customer.name
                        else "Unknown Customer"
                    ),

                    "customer_phone": (
                        conversation.customer.phone
                        if conversation.customer
                        else None
                    ),

                    "status":
                        conversation.status,

                    "channel":
                        "WhatsApp",

                    "source":
                        "WhatsApp",

                    "message_count":
                        len(messages),

                    "last_message":
                        last_message,

                    "lastMessage":
                        last_message,

                    "last_message_at": (
                        conversation.last_message_at.isoformat()
                        if conversation.last_message_at
                        else None
                    ),

                    "created_at": (
                        conversation.created_at.isoformat()
                        if conversation.created_at
                        else None
                    ),

                    # IMPORTANT:
                    # Frontend needs this.
                    "messages":
                        messages,

                    "message_history":
                        messages,

                    "history":
                        messages,
                }
            )

        return result

    finally:

        db.close()


# ============================================================
# ORDERS
# ============================================================

@app.get("/api/orders")
def get_orders(
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:

    from app.services.order_service import (
        get_order_quantity,
        update_order_payment_status,
        update_order_status,
    )

    try:

        orders = (
            db.query(Order)
            .join(Customer)
            .order_by(
                Order.created_at.desc()
            )
            .all()
        )

        result = []

        for order in orders:

            result.append(
                {
                    "id":
                        order.id,

                    "customer_name": (
                        order.customer.name
                        if order.customer
                        and order.customer.name
                        else "Unknown Customer"
                    ),

                    "customer_phone": (
                        order.customer.phone
                        if order.customer
                        else None
                    ),

                    "items":
                        _format_order_items(order.items),

                    "quantity":
                        get_order_quantity(order),

                    "total_amount":
                        order.total_amount,

                    "payment_status":
                        getattr(order, "payment_status", "unpaid") or "unpaid",

                    "status":
                        order.status,

                    "created_at": (
                        order.created_at.isoformat()
                        if order.created_at
                        else None
                    ),
                }
            )

        return result

    finally:

        db.close()


class OrderStatusUpdateRequest(BaseModel):
    status: Optional[str] = None
    payment_status: Optional[str] = None


@app.put("/api/orders/{order_id}/pay")
def mark_order_as_paid(
    order_id: int,
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
):
    from app.services.order_service import update_order_payment_status

    try:
        updated = update_order_payment_status(db=db, order_id=order_id, payment_status="paid")
        return {
            "success": True,
            "id": updated.id,
            "payment_status": updated.payment_status,
            "status": updated.status,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.put("/api/orders/{order_id}/status")
def update_order_status_endpoint(
    order_id: int,
    payload: OrderStatusUpdateRequest,
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
):
    from app.services.order_service import update_order_payment_status, update_order_status

    try:
        updated = None
        if payload.payment_status:
            updated = update_order_payment_status(db=db, order_id=order_id, payment_status=payload.payment_status)
        if payload.status:
            updated = update_order_status(db=db, order_id=order_id, status=payload.status)

        if not updated:
            order = db.query(Order).filter(Order.id == order_id).first()
            if not order:
                raise HTTPException(status_code=404, detail="Order not found")
            updated = order

        return {
            "success": True,
            "id": updated.id,
            "payment_status": getattr(updated, "payment_status", "unpaid") or "unpaid",
            "status": updated.status,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ============================================================
# BOOKINGS
# ============================================================

@app.get("/api/bookings")
def get_bookings(
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:

    try:

        bookings = (
            db.query(Booking)
            .join(Customer)
            .order_by(
                Booking.created_at.desc()
            )
            .all()
        )

        result = []

        for booking in bookings:

            result.append(
                {
                    "id":
                        booking.id,

                    "customer_name": (
                        booking.customer.name
                        if booking.customer
                        and booking.customer.name
                        else "Unknown Customer"
                    ),

                    "customer_phone": (
                        booking.customer.phone
                        if booking.customer
                        else None
                    ),

                    "service":
                        booking.service,

                    "date":
                        booking.date,

                    "time":
                        booking.time,

                    "status":
                        booking.status,

                    "created_at": (
                        booking.created_at.isoformat()
                        if booking.created_at
                        else None
                    ),
                }
            )

        return result

    finally:

        db.close()


# ============================================================
# ANALYTICS
# ============================================================

@app.get("/api/analytics")
def get_analytics(
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:

    try:
        total_customers = (
            db.query(func.count(Customer.id)).scalar() or 0
        )

        total_conversations = (
            db.query(func.count(Conversation.id)).scalar() or 0
        )

        total_messages = (
            db.query(func.count(Message.id)).scalar() or 0
        )

        ai_messages = (
            db.query(func.count(Message.id))
            .filter(Message.sender_type == "assistant")
            .scalar()
            or 0
        )

        total_orders = (
            db.query(func.count(Order.id)).scalar() or 0
        )

        total_bookings = (
            db.query(func.count(Booking.id)).scalar() or 0
        )

        automation_rate = 0
        if total_messages > 0:
            automation_rate = round((ai_messages / total_messages) * 100)

        orders = db.query(Order).all()
        total_revenue = 0.0
        completed_orders = 0
        pending_orders = 0

        for order in orders:
            if str(order.status).lower() == "completed":
                completed_orders += 1
            else:
                pending_orders += 1

            try:
                if order.total_amount:
                    total_revenue += float(order.total_amount)
            except (ValueError, TypeError):
                pass

        average_order_value = (
            round(total_revenue / total_orders, 2)
            if total_orders > 0
            else 0.0
        )

        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        today = datetime.utcnow().date()
        weekly_conversations = []
        for i in range(6, -1, -1):
            day_date = today - timedelta(days=i)
            day_name = days[day_date.weekday()]
            day_str = day_date.strftime("%Y-%m-%d")

            conv_count = (
                db.query(func.count(Conversation.id))
                .filter(
                    (func.strftime("%Y-%m-%d", Conversation.created_at) == day_str) |
                    (Conversation.created_at.like(f"{day_str}%"))
                )
                .scalar()
                or 0
            )

            msg_count = (
                db.query(func.count(Message.id))
                .filter(
                    (func.strftime("%Y-%m-%d", Message.timestamp) == day_str) |
                    (Message.timestamp.like(f"{day_str}%"))
                )
                .scalar()
                or 0
            )

            count = max(int(conv_count), int(msg_count))

            weekly_conversations.append({
                "day": day_name,
                "date": day_str,
                "count": count,
            })


        return {
            "success": True,
            "total_messages": int(total_messages),
            "messages": int(total_messages),
            "ai_messages": int(ai_messages),
            "automation_rate": int(automation_rate),
            "automation": int(automation_rate),
            "customer_satisfaction": "94%",
            "satisfaction": "94%",
            "revenue_impact": round(total_revenue, 2),
            "revenue": round(total_revenue, 2),
            "weekly_conversations": weekly_conversations,
            "traffic_sources": [
                {"name": "WhatsApp Cloud API", "percentage": 100}
            ],
            "aiPerformance": {
                "accuracy": 94,
                "responseTime": "1.7s",
                "automationRate": automation_rate,
            },
            "summary": {
                "automation_rate": int(automation_rate),
                "average_order_value": average_order_value,
                "completed_orders": completed_orders,
                "pending_orders": pending_orders,
                "total_orders": int(total_orders),
                "total_bookings": int(total_bookings),
                "total_customers": int(total_customers),
                "total_conversations": int(total_conversations),
                "total_messages": int(total_messages),
                "total_revenue": round(total_revenue, 2),
                "resolvedConversations": int(total_conversations),
                "automationWins": int(ai_messages),
                "salesClosed": int(total_orders),
                "bookingsCreated": int(total_bookings),
            },
            "totals": {
                "customers": int(total_customers),
                "conversations": int(total_conversations),
                "messages": int(total_messages),
                "aiResponses": int(ai_messages),
                "orders": int(total_orders),
                "bookings": int(total_bookings),
                "revenue": round(total_revenue, 2),
            },
        }

    finally:

        db.close()


# ============================================================
# CUSTOMERS CRM
# ============================================================

@app.get("/api/customers")
def get_customers(
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:

    try:

        customers = (
            db.query(Customer)
            .order_by(
                Customer.created_at.desc()
            )
            .all()
        )

        result = []

        for customer in customers:

            result.append(
                {
                    "id":
                        customer.id,

                    "name": (
                        customer.name
                        or "Unknown Customer"
                    ),

                    "phone":
                        customer.phone,

                    "email":
                        customer.email,

                    "orders":
                        len(customer.orders),

                    "bookings":
                        len(customer.bookings),

                    "conversations":
                        len(customer.conversations),

                    "created_at": (
                        customer.created_at.isoformat()
                        if customer.created_at
                        else None
                    ),
                }
            )

        return result

    finally:

        db.close()


# ============================================================
# CUSTOMER DETAIL CRM
# ============================================================

@app.get("/api/customers/{customer_id}")
def get_customer_detail(
    customer_id: int,
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:

    try:

        customer = (
            db.query(Customer)
            .filter(
                Customer.id == customer_id
            )
            .first()
        )

        if not customer:

            raise HTTPException(
                status_code=404,
                detail="Customer not found",
            )

        conversations = []

        for conversation in customer.conversations:

            messages = []

            sorted_messages = sorted(
                conversation.messages,
                key=lambda message: (
                    message.timestamp
                    if message.timestamp
                    else conversation.created_at
                ),
            )

            for message in sorted_messages:

                messages.append(
                    {
                        "id":
                            message.id,

                        "sender":
                            message.sender_type,

                        "sender_type":
                            message.sender_type,

                        "content":
                            message.content,

                        "message":
                            message.content,

                        "time": (
                            message.timestamp.isoformat()
                            if message.timestamp
                            else None
                        ),

                        "timestamp": (
                            message.timestamp.isoformat()
                            if message.timestamp
                            else None
                        ),

                        "created_at": (
                            message.timestamp.isoformat()
                            if message.timestamp
                            else None
                        ),
                    }
                )

            conversations.append(
                {
                    "id":
                        conversation.id,

                    "status":
                        conversation.status,

                    "customer_id":
                        conversation.customer_id,

                    "channel":
                        "WhatsApp",

                    "messages":
                        messages,

                    "message_count":
                        len(messages),

                    "last_message": (
                        messages[-1]["content"]
                        if messages
                        else None
                    ),
                }
            )

        orders = []

        for order in customer.orders:

            orders.append(
                {
                    "id":
                        order.id,

                    "items":
                        order.items,

                    "status":
                        order.status,

                    "created_at": (
                        order.created_at.isoformat()
                        if order.created_at
                        else None
                    ),
                }
            )

        bookings = []

        for booking in customer.bookings:

            bookings.append(
                {
                    "id":
                        booking.id,

                    "service":
                        booking.service,

                    "date":
                        booking.date,

                    "time":
                        booking.time,

                    "status":
                        booking.status,

                    "created_at": (
                        booking.created_at.isoformat()
                        if booking.created_at
                        else None
                    ),
                }
            )

        return {
            "customer": {
                "id":
                    customer.id,

                "name":
                    customer.name,

                "phone":
                    customer.phone,

                "email":
                    customer.email,
            },

            "orders":
                orders,

            "bookings":
                bookings,

            "conversations":
                conversations,
        }

    finally:

        db.close()


# ============================================================
# SETTINGS API
# ============================================================

class SettingsUpdateRequest(BaseModel):
    name: Optional[str] = None
    business_type: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    whatsapp_number: Optional[str] = None


@app.get("/api/settings")
def get_settings(
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    try:
        business = db.query(Business).order_by(Business.id).first()

        if not business:
            business = Business(name="AI Assistant Pro", business_type="restaurant")
            db.add(business)
            db.commit()
            db.refresh(business)

        return {
            "id": business.id,
            "name": business.name,
            "business_type": business.business_type,
            "phone": business.phone,
            "email": business.email,
            "whatsapp_number": business.whatsapp_number,
        }

    finally:

        db.close()


@app.post("/api/settings")
@app.put("/api/settings")
def update_settings(
    payload: SettingsUpdateRequest,
    token: dict = Depends(verify_token),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    try:
        business = db.query(Business).order_by(Business.id).first()

        if not business:
            business = Business(name="AI Assistant Pro", business_type="restaurant")
            db.add(business)

        if payload.name is not None and payload.name.strip():
            business.name = payload.name.strip()

        if payload.business_type is not None and payload.business_type.strip():
            business.business_type = payload.business_type.strip()

        if payload.phone is not None:
            business.phone = payload.phone.strip()

        if payload.email is not None:
            business.email = payload.email.strip()

        if payload.whatsapp_number is not None:
            business.whatsapp_number = payload.whatsapp_number.strip()

        db.commit()
        db.refresh(business)

        return {
            "success": True,
            "message": "Settings updated successfully.",
            "settings": {
                "id": business.id,
                "name": business.name,
                "business_type": business.business_type,
                "phone": business.phone,
                "email": business.email,
                "whatsapp_number": business.whatsapp_number,
            },
        }

    finally:

        db.close()


# ============================================================
# FRONTEND STATIC FILES
# ============================================================

frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
