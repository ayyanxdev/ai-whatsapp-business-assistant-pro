# ============================================================
# AI WHATSAPP BUSINESS ASSISTANT PRO
# Database Configuration
# ============================================================

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ------------------------------------------------------------
# DATABASE URL
# ------------------------------------------------------------
# SQLite is used for the MVP.
# The database file will be created in the project root.
# ------------------------------------------------------------

DATABASE_URL = "sqlite:///./ai_assistant.db"


# ------------------------------------------------------------
# ENGINE
# ------------------------------------------------------------

engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False
    },
)


# ------------------------------------------------------------
# SESSION
# ------------------------------------------------------------

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# ------------------------------------------------------------
# BASE MODEL
# ------------------------------------------------------------

Base = declarative_base()


# ------------------------------------------------------------
# DATABASE INITIALIZATION
# ------------------------------------------------------------

from sqlalchemy import create_engine, text

def init_db():
    """
    Create all database tables.

    Models are imported here so SQLAlchemy knows about
    every table before create_all() is executed.
    """

    from app.database import models  # noqa: F401

    Base.metadata.create_all(
        bind=engine
    )

    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE orders ADD COLUMN payment_status VARCHAR(50) DEFAULT 'unpaid'"))
            conn.commit()
        except Exception:
            pass


# ------------------------------------------------------------
# DATABASE SESSION DEPENDENCY
# ------------------------------------------------------------

def get_db():
    """
    Provide a database session and close it safely
    after the request is completed.
    """

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()