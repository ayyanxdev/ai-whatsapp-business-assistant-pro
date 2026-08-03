from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from config.settings import DATABASE_URL

Base = declarative_base()

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    from app.database.models import Business, Customer, Conversation, Message, Order, Booking, Service, Availability

    Base.metadata.create_all(bind=engine)


init_db()


def get_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
