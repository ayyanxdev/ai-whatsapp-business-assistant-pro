from app.services.booking_service import create_booking


def test_booking_creation() -> None:
    result = create_booking(customer_id=1, service="Haircut", date="2026-08-03", time="5 PM")
    assert result["status"] == "created"
    assert result["booking_id"] is not None
