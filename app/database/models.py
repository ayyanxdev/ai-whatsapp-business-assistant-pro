# ============================================================
# AI WHATSAPP BUSINESS ASSISTANT PRO
# SQLAlchemy Database Models
# ============================================================

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Boolean,
)

from sqlalchemy.orm import relationship

from app.database.database import Base


# ============================================================
# BUSINESS
# ============================================================

class Business(Base):
    __tablename__ = "businesses"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    name = Column(
        String(255),
        nullable=False,
    )

    # Required by the existing SQLite database
    business_type = Column(
        String(100),
        nullable=False,
        default="General Business",
    )

    phone = Column(
        String(50),
        nullable=True,
    )

    email = Column(
        String(255),
        nullable=True,
    )

    whatsapp_number = Column(
        String(50),
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
    )

    customers = relationship(
        "Customer",
        back_populates="business",
        cascade="all, delete-orphan",
    )

    conversations = relationship(
        "Conversation",
        back_populates="business",
        cascade="all, delete-orphan",
    )

    orders = relationship(
        "Order",
        back_populates="business",
        cascade="all, delete-orphan",
    )

    bookings = relationship(
        "Booking",
        back_populates="business",
        cascade="all, delete-orphan",
    )

    services = relationship(
        "Service",
        back_populates="business",
        cascade="all, delete-orphan",
    )

    availabilities = relationship(
        "Availability",
        back_populates="business",
        cascade="all, delete-orphan",
    )


# ============================================================
# CUSTOMER
# ============================================================

class Customer(Base):
    __tablename__ = "customers"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    business_id = Column(
        Integer,
        ForeignKey("businesses.id"),
        nullable=True,
        index=True,
    )

    name = Column(
        String(255),
        nullable=False,
        default="Unknown Customer",
    )

    phone = Column(
        String(50),
        nullable=False,
        index=True,
    )

    email = Column(
        String(255),
        nullable=True,
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
    )

    business = relationship(
        "Business",
        back_populates="customers",
    )

    conversations = relationship(
        "Conversation",
        back_populates="customer",
        cascade="all, delete-orphan",
    )

    orders = relationship(
        "Order",
        back_populates="customer",
        cascade="all, delete-orphan",
    )

    bookings = relationship(
        "Booking",
        back_populates="customer",
        cascade="all, delete-orphan",
    )


# ============================================================
# CONVERSATION
# ============================================================

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    business_id = Column(
        Integer,
        ForeignKey("businesses.id"),
        nullable=True,
        index=True,
    )

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
    )

    status = Column(
        String(50),
        default="active",
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
    )

    last_message_at = Column(
        DateTime,
        default=datetime.utcnow,
    )

    business = relationship(
        "Business",
        back_populates="conversations",
    )

    customer = relationship(
        "Customer",
        back_populates="conversations",
    )

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.timestamp",
    )


# ============================================================
# MESSAGE
# ============================================================

class Message(Base):
    __tablename__ = "messages"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id"),
        nullable=False,
        index=True,
    )

    sender_type = Column(
        String(50),
        nullable=False,
    )

    content = Column(
        Text,
        nullable=False,
    )

    timestamp = Column(
        DateTime,
        default=datetime.utcnow,
        index=True,
    )

    conversation = relationship(
        "Conversation",
        back_populates="messages",
    )


# ============================================================
# ORDER
# ============================================================

class Order(Base):
    __tablename__ = "orders"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    business_id = Column(
        Integer,
        ForeignKey("businesses.id"),
        nullable=True,
        index=True,
    )

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
    )

    items = Column(
        Text,
        nullable=True,
    )

    status = Column(
        String(50),
        default="pending",
    )

    total_amount = Column(
        String(50),
        nullable=True,
    )

    payment_status = Column(
        String(50),
        default="unpaid",
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        index=True,
    )

    business = relationship(
        "Business",
        back_populates="orders",
    )

    customer = relationship(
        "Customer",
        back_populates="orders",
    )


# ============================================================
# BOOKING
# ============================================================

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    business_id = Column(
        Integer,
        ForeignKey("businesses.id"),
        nullable=True,
        index=True,
    )

    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
    )

    service = Column(
        String(255),
        nullable=True,
    )

    date = Column(
        String(50),
        nullable=True,
    )

    time = Column(
        String(50),
        nullable=True,
    )

    status = Column(
        String(50),
        default="confirmed",
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        index=True,
    )

    business = relationship(
        "Business",
        back_populates="bookings",
    )

    customer = relationship(
        "Customer",
        back_populates="bookings",
    )


# ============================================================
# SERVICE
# ============================================================

class Service(Base):
    __tablename__ = "services"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    business_id = Column(
        Integer,
        ForeignKey("businesses.id"),
        nullable=True,
        index=True,
    )

    name = Column(
        String(255),
        nullable=False,
    )

    description = Column(
        Text,
        nullable=True,
    )

    price = Column(
        String(50),
        nullable=True,
    )

    duration = Column(
        String(50),
        nullable=True,
    )

    active = Column(
        Boolean,
        default=True,
    )

    business = relationship(
        "Business",
        back_populates="services",
    )


# ============================================================
# AVAILABILITY
# ============================================================

class Availability(Base):
    __tablename__ = "availabilities"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    business_id = Column(
        Integer,
        ForeignKey("businesses.id"),
        nullable=True,
        index=True,
    )

    day_of_week = Column(
        String(20),
        nullable=True,
    )

    start_time = Column(
        String(20),
        nullable=True,
    )

    end_time = Column(
        String(20),
        nullable=True,
    )

    is_available = Column(
        Boolean,
        default=True,
    )

    business = relationship(
        "Business",
        back_populates="availabilities",
    )