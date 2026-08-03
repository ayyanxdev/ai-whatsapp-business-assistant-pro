from sqlalchemy.exc import SQLAlchemyError

from app.database.database import SessionLocal
from app.database.models import Order
from app.utils.logger import get_logger

logger = get_logger(__name__)


def create_order(customer_id: int, items: str) -> dict:
    if not customer_id:
        return {"status": "error", "message": "Missing customer reference"}
    if not items or not str(items).strip():
        return {"status": "error", "message": "Order items are missing"}

    db = SessionLocal()
    try:
        order = Order(customer_id=customer_id, items=items, status="pending")
        db.add(order)
        db.commit()
        db.refresh(order)
        return {"status": "created", "order_id": order.id, "status_label": "pending"}
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to create order for customer %s", customer_id)
        return {"status": "error", "message": "Could not save order"}
    finally:
        db.close()
