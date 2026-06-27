"""SQLAlchemy engine, session factory, declarative base, and FastAPI dependency."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# DATABASE_URL is read from the environment (.env). Defaults to a local SQLite
# file named cars.db in the project root.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///cars.db")

# check_same_thread is required for SQLite when used with FastAPI's threadpool.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a scoped DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
