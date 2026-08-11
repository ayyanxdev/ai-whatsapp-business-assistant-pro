from datetime import datetime

from app.database.database import SessionLocal, init_db
from app.database.models import (
    Business,
    Customer,
    Conversation,
    Message,
    Order,
    Booking,
)


def seed_data():

    init_db()

    db = SessionLocal()

    try:

        # Avoid duplicate seed data
        existing = db.query(Customer).first()

        if existing:
            print("Demo data already exists.")
            return


        # Business
        business = Business(
            name="AI Assistant Pro Demo",
            business_type="Automation Agency",
            phone="+923001234567"
        )

        db.add(business)
        db.commit()
        db.refresh(business)



        customers_data = [
            {
                "name": "Sarah Ahmed",
                "phone": "+923001234567",
                "order": "AI Customer Support Setup",
                "service": "Business Automation Demo"
            },

            {
                "name": "Ali Khan",
                "phone": "+923219876543",
                "order": "WhatsApp Ordering System",
                "service": "Product Consultation"
            },

            {
                "name": "John Smith",
                "phone": "+15551234567",
                "order": "AI Receptionist Package",
                "service": "AI Strategy Call"
            },

            {
                "name": "Emma Wilson",
                "phone": "+447700900123",
                "order": "Workflow Automation Setup",
                "service": "Automation Meeting"
            },

            {
                "name": "Ahmed Raza",
                "phone": "+923331112222",
                "order": "CRM Integration Service",
                "service": "System Demo"
            },
        ]



        for item in customers_data:

            customer = Customer(
                business_id=business.id,
                name=item["name"],
                phone=item["phone"]
            )

            db.add(customer)
            db.commit()
            db.refresh(customer)



            conversation = Conversation(
                customer_id=customer.id,
                status="active"
            )

            db.add(conversation)
            db.commit()
            db.refresh(conversation)



            db.add(
                Message(
                    conversation_id=conversation.id,
                    sender_type="customer",
                    content="I need information about your service."
                )
            )


            db.add(
                Message(
                    conversation_id=conversation.id,
                    sender_type="assistant",
                    content="Sure, I can help you with that."
                )
            )



            db.add(
                Order(
                    customer_id=customer.id,
                    items=item["order"],
                    status="completed"
                )
            )



            db.add(
                Booking(
                    customer_id=customer.id,
                    service=item["service"],
                    date="2026-08-10",
                    time="5 PM",
                    status="confirmed"
                )
            )

            db.commit()



        print("Professional demo data added successfully.")


    finally:
        db.close()



if __name__ == "__main__":
    seed_data()