"""
Comprehensive End-to-End Integration Tests for AI WhatsApp Business Assistant Pro.

Tests:
1. WhatsApp Message -> Intent -> Tool Execution -> SQLite Persistence
2. Order creation ("I want a pizza", "I want to order a burger")
3. Booking creation ("Book haircut tomorrow at 5 pm")
4. General chat message
5. Customer resolution (business_id + phone reuse)
6. GET /api/orders
7. GET /api/bookings
8. GET /api/customers
9. GET /api/conversations
10. GET /api/dashboard/summary
11. GET /api/analytics
12. GET & POST /api/settings
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.database import Base, get_db
from app.utils.auth import create_access_token


from sqlalchemy.pool import StaticPool

# Setup in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    # Seed initial business
    from app.database.models import Business
    business = Business(id=1, name="AI Assistant Pro Test", business_type="restaurant")
    db.add(business)
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def auth_headers():
    token = create_access_token({"sub": "admin", "username": "admin", "role": "admin"})
    return {"Authorization": f"Bearer {token}"}


def test_end_to_end_pipeline(auth_headers):
    # ----------------------------------------------------
    # TEST 1 — Send Order 1 (Pizza)
    # ----------------------------------------------------
    res1 = client.post(
        "/api/whatsapp/message",
        json={
            "business_id": 1,
            "phone": "03009999999",
            "message": "I want a pizza",
            "customer_name": "zineera",
        },
    )
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["success"] is True
    assert data1["intent"] == "order"
    assert data1["order_created"] is True
    assert data1["order_id"] is not None

    # ----------------------------------------------------
    # TEST 2 — Send Order 2 (Burger)
    # ----------------------------------------------------
    res2 = client.post(
        "/api/whatsapp/message",
        json={
            "business_id": 1,
            "phone": "03009999999",
            "message": "I want to order a burger",
            "customer_name": "zineera",
        },
    )
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["success"] is True

    # ----------------------------------------------------
    # TEST 3 — General Greeting Message
    # ----------------------------------------------------
    res3 = client.post(
        "/api/whatsapp/message",
        json={
            "business_id": 1,
            "phone": "03009999999",
            "message": "Hi",
            "customer_name": "zineera",
        },
    )
    assert res3.status_code == 200
    data3 = res3.json()
    assert data3["intent"] == "general"
    assert data3["order_created"] is False
    assert data3["booking_created"] is False

    # ----------------------------------------------------
    # TEST 4 — Booking Creation
    # ----------------------------------------------------
    res4 = client.post(
        "/api/whatsapp/message",
        json={
            "business_id": 1,
            "phone": "03009999999",
            "message": "Book haircut tomorrow at 5 pm",
            "customer_name": "zineera",
        },
    )
    assert res4.status_code == 200
    data4 = res4.json()
    assert data4["intent"] == "booking"
    assert data4["booking_created"] is True

    # ----------------------------------------------------
    # TEST 5 — Customer Reuse Verification
    # Customer ID should be identical across calls for 03009999999
    # ----------------------------------------------------
    assert data1["customer_id"] == data2["customer_id"] == data3["customer_id"] == data4["customer_id"]

    # ----------------------------------------------------
    # TEST 6 — GET /api/orders
    # ----------------------------------------------------
    orders_res = client.get("/api/orders", headers=auth_headers)
    assert orders_res.status_code == 200
    orders = orders_res.json()
    assert len(orders) >= 2
    items_str = " ".join([o["items"] for o in orders]).lower()
    assert "pizza" in items_str
    assert "burger" in items_str

    # ----------------------------------------------------
    # TEST 7 — GET /api/bookings
    # ----------------------------------------------------
    bookings_res = client.get("/api/bookings", headers=auth_headers)
    assert bookings_res.status_code == 200
    bookings = bookings_res.json()
    assert len(bookings) >= 1
    assert "haircut" in bookings[0]["service"].lower()

    # ----------------------------------------------------
    # TEST 8 — GET /api/customers
    # ----------------------------------------------------
    cust_res = client.get("/api/customers", headers=auth_headers)
    assert cust_res.status_code == 200
    customers = cust_res.json()
    assert len(customers) == 1
    assert customers[0]["name"] == "zineera"
    assert customers[0]["phone"] == "03009999999"

    # ----------------------------------------------------
    # TEST 9 — GET /api/conversations
    # ----------------------------------------------------
    conv_res = client.get("/api/conversations", headers=auth_headers)
    assert conv_res.status_code == 200
    conversations = conv_res.json()
    assert len(conversations) >= 1
    assert len(conversations[0]["messages"]) >= 4

    # ----------------------------------------------------
    # TEST 10 — GET /api/dashboard/summary
    # ----------------------------------------------------
    summary_res = client.get("/api/dashboard/summary", headers=auth_headers)
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["customers"] == 1
    assert summary["orders"] >= 2
    assert summary["bookings"] >= 1
    assert summary["messages"] >= 8

    # ----------------------------------------------------
    # TEST 11 — GET /api/analytics
    # ----------------------------------------------------
    analytics_res = client.get("/api/analytics", headers=auth_headers)
    assert analytics_res.status_code == 200
    analytics = analytics_res.json()
    assert analytics["total_messages"] >= 8
    assert "weekly_conversations" in analytics
    assert "traffic_sources" in analytics

    # ----------------------------------------------------
    # TEST 12 — GET & POST /api/settings
    # ----------------------------------------------------
    settings_get = client.get("/api/settings", headers=auth_headers)
    assert settings_get.status_code == 200

    settings_post = client.post(
        "/api/settings",
        json={
            "name": "Updated Business Pro",
            "business_type": "restaurant",
            "phone": "123456789",
            "email": "info@pro.com",
            "whatsapp_number": "+123456789",
        },
        headers=auth_headers,
    )
    assert settings_post.status_code == 200
    assert settings_post.json()["settings"]["name"] == "Updated Business Pro"

    # Re-fetch settings to verify persistence
    settings_get_2 = client.get("/api/settings", headers=auth_headers)
    assert settings_get_2.json()["name"] == "Updated Business Pro"
