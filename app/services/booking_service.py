from sqlalchemy.exc import SQLAlchemyError

from app.database.database import SessionLocal
from app.database.models import Booking
from app.utils.logger import get_logger

logger = get_logger(__name__)


def create_booking(customer_id: int, service: str, date: str, time: str) -> dict:
    if not customer_id:
        return {"status": "error", "message": "Missing customer reference"}
    if not service or not date or not time:
        return {"status": "error", "message": "Booking details are incomplete"}

    db = SessionLocal()
    try:
        booking = Booking(customer_id=customer_id, service=service, date=date, time=time, status="pending")
        db.add(booking)
        db.commit()
        db.refresh(booking)
        return {"status": "created", "booking_id": booking.id}
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Failed to create booking for customer %s", customer_id)
        return {"status": "error", "message": "Could not save booking"}
    finally:
        db.close()
