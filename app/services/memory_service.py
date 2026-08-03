from sqlalchemy.exc import SQLAlchemyError

from app.database.database import SessionLocal
from app.database.models import Business, Customer, Conversation, Message
from app.utils.logger import get_logger

logger = get_logger(__name__)


def ensure_customer_context(customer_phone: str, business_name: str = "Demo Business") -> dict:
    db = SessionLocal()
    try:
        business = db.query(Business).first()
        if not business:
            business = Business(name=business_name, business_type="service", phone="+123456789")
            db.add(business)
            db.commit()
            db.refresh(business)

        customer = db.query(Customer).filter(Customer.phone == customer_phone).first()
        if not customer:
            customer = Customer(business_id=business.id, name="Demo Customer", phone=customer_phone)
            db.add(customer)
            db.commit()
            db.refresh(customer)

        conversation = db.query(Conversation).filter(Conversation.customer_id == customer.id).order_by(Conversation.id.desc()).first()
        if not conversation:
            conversation = Conversation(customer_id=customer.id, status="active")
            db.add(conversation)
            db.commit()
            db.refresh(conversation)

        return {
            "business_id": business.id,
            "customer_id": customer.id,
            "conversation_id": conversation.id,
            "customer_name": customer.name or "Demo Customer",
        }
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to initialize customer context for %s", customer_phone)
        raise RuntimeError("Could not initialize customer context") from exc
    finally:
        db.close()


def save_message(conversation_id: int, sender_type: str, content: str) -> None:
    if not conversation_id:
        return

    db = SessionLocal()
    try:
        message = Message(conversation_id=conversation_id, sender_type=sender_type, content=content)
        db.add(message)
        db.commit()

        conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conversation:
            conversation.last_message_at = message.timestamp
            db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to save message for conversation %s", conversation_id)
    finally:
        db.close()


def get_customer_context(customer_phone: str) -> dict:
    db = SessionLocal()
    try:
        customer = db.query(Customer).filter(Customer.phone == customer_phone).first()
        if not customer:
            return {"customer": None, "conversation": None}

        conversation = db.query(Conversation).filter(Conversation.customer_id == customer.id).order_by(Conversation.id.desc()).first()
        messages = db.query(Message).filter(Message.conversation_id == conversation.id).order_by(Message.timestamp.asc()).all() if conversation else []
        return {
            "customer": {"id": customer.id, "name": customer.name, "phone": customer.phone},
            "conversation": {
                "id": conversation.id if conversation else None,
                "messages": [m.content for m in messages[-8:]],
            },
        }
    except SQLAlchemyError as exc:
        logger.exception("Failed to retrieve customer context for %s", customer_phone)
        return {"customer": None, "conversation": None}
    finally:
        db.close()
