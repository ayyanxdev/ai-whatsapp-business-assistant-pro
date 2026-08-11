# ============================================================
# AI WHATSAPP BUSINESS ASSISTANT PRO
# Conversation / Memory Service
# ============================================================

from datetime import datetime
from typing import Optional, List, Dict, Any

from sqlalchemy.orm import Session

from app.database.models import (
    Business,
    Customer,
    Conversation,
    Message,
)


# ============================================================
# CUSTOMER
# ============================================================

def get_or_create_customer(
    db: Session,
    phone: str,
    name: Optional[str] = None,
    business: Optional[Business] = None,
) -> Customer:

    phone = str(phone).strip()

    query = db.query(Customer).filter(
        Customer.phone == phone
    )

    if business:
        query = query.filter(
            Customer.business_id == business.id
        )

    customer = query.first()

    if customer:
        if name and (
            not customer.name
            or customer.name == "Unknown Customer"
        ):
            customer.name = name
            db.commit()
            db.refresh(customer)

        return customer

    customer = Customer(
        business_id=(
            business.id
            if business
            else None
        ),
        name=name or "Unknown Customer",
        phone=phone,
    )

    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer


# ============================================================
# CONVERSATION
# ============================================================

def get_or_create_conversation(
    db: Session,
    customer: Customer,
    business: Optional[Business] = None,
) -> Conversation:

    query = db.query(Conversation).filter(
        Conversation.customer_id == customer.id,
        Conversation.status == "active",
    )

    if business:
        query = query.filter(
            Conversation.business_id == business.id
        )

    conversation = (
        query
        .order_by(
            Conversation.last_message_at.desc()
        )
        .first()
    )

    if conversation:
        return conversation

    conversation = Conversation(
        business_id=(
            business.id
            if business
            else customer.business_id
        ),
        customer_id=customer.id,
        status="active",
        created_at=datetime.utcnow(),
        last_message_at=datetime.utcnow(),
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


# ============================================================
# ADD MESSAGE
# ============================================================

def add_message(
    db: Session,
    conversation: Conversation,
    content: str,
    sender_type: str,
) -> Message:

    message = Message(
        conversation_id=conversation.id,
        content=str(content),
        sender_type=sender_type,
        timestamp=datetime.utcnow(),
    )

    db.add(message)

    conversation.last_message_at = datetime.utcnow()

    db.commit()
    db.refresh(message)

    return message


# ============================================================
# SAVE CUSTOMER MESSAGE
# ============================================================

def save_customer_message(
    db: Session,
    phone: str,
    content: str,
    name: Optional[str] = None,
    business: Optional[Business] = None,
) -> Message:

    customer = get_or_create_customer(
        db=db,
        phone=phone,
        name=name,
        business=business,
    )

    conversation = get_or_create_conversation(
        db=db,
        customer=customer,
        business=business,
    )

    return add_message(
        db=db,
        conversation=conversation,
        content=content,
        sender_type="customer",
    )


# ============================================================
# SAVE AI RESPONSE
# ============================================================

def save_assistant_message(
    db: Session,
    conversation: Conversation,
    content: str,
) -> Message:

    return add_message(
        db=db,
        conversation=conversation,
        content=content,
        sender_type="assistant",
    )


# ============================================================
# GET CONVERSATION
# ============================================================

def get_conversation(
    db: Session,
    conversation_id: int,
) -> Optional[Conversation]:

    return (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id
        )
        .first()
    )


# ============================================================
# GET CUSTOMER CONVERSATIONS
# ============================================================

def get_customer_conversations(
    db: Session,
    customer_id: int,
) -> List[Conversation]:

    return (
        db.query(Conversation)
        .filter(
            Conversation.customer_id == customer_id
        )
        .order_by(
            Conversation.last_message_at.desc()
        )
        .all()
    )


# ============================================================
# GET BUSINESS CONVERSATIONS
# ============================================================

def get_business_conversations(
    db: Session,
    business_id: int,
) -> List[Conversation]:

    return (
        db.query(Conversation)
        .filter(
            Conversation.business_id == business_id
        )
        .order_by(
            Conversation.last_message_at.desc()
        )
        .all()
    )


# ============================================================
# GET RECENT MESSAGES
# ============================================================

def get_recent_messages(
    db: Session,
    conversation_id: int,
    limit: int = 20,
) -> List[Message]:

    return (
        db.query(Message)
        .filter(
            Message.conversation_id == conversation_id
        )
        .order_by(
            Message.timestamp.desc()
        )
        .limit(limit)
        .all()
    )[::-1]


# ============================================================
# CONVERSATION SERIALIZER
# ============================================================

def conversation_to_dict(
    conversation: Conversation,
) -> Dict[str, Any]:

    customer_name = "Unknown Customer"
    customer_phone = ""

    if conversation.customer:

        customer_name = (
            conversation.customer.name
            or "Unknown Customer"
        )

        customer_phone = (
            conversation.customer.phone
            or ""
        )

    return {
        "id": conversation.id,

        "customer_id": (
            conversation.customer_id
        ),

        "customer_name": customer_name,

        "customer_phone": customer_phone,

        "status": (
            conversation.status
            or "active"
        ),

        "message_count": len(
            conversation.messages
        ),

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
    }


# ============================================================
# MESSAGE SERIALIZER
# ============================================================

def message_to_dict(
    message: Message,
) -> Dict[str, Any]:

    return {
        "id": message.id,

        "conversation_id": (
            message.conversation_id
        ),

        "sender": (
            message.sender_type
        ),

        "sender_type": (
            message.sender_type
        ),

        "content": (
            message.content
        ),

        "timestamp": (
            message.timestamp.isoformat()
            if message.timestamp
            else None
        ),
    }


# ============================================================
# CLOSE CONVERSATION
# ============================================================

def close_conversation(
    db: Session,
    conversation_id: int,
) -> Optional[Conversation]:

    conversation = get_conversation(
        db,
        conversation_id,
    )

    if not conversation:
        return None

    conversation.status = "closed"

    db.commit()
    db.refresh(conversation)

    return conversation


# ============================================================
# REOPEN CONVERSATION
# ============================================================

def reopen_conversation(
    db: Session,
    conversation_id: int,
) -> Optional[Conversation]:

    conversation = get_conversation(
        db,
        conversation_id,
    )

    if not conversation:
        return None

    conversation.status = "active"

    conversation.last_message_at = datetime.utcnow()

    db.commit()
    db.refresh(conversation)

    return conversation