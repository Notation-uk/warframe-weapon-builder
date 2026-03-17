"""
Database configuration and session management.

Uses SQLAlchemy 2.0 style with async-ready patterns.
Connection URL is read from DATABASE_URL env var.
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://warframe:warframe@localhost:5432/warframe_optimiser",
)

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Session:
    """Dependency for FastAPI — yields a session and closes on exit."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
