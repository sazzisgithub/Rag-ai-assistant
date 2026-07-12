"""
Sets up the database connection using SQLAlchemy. Works with either
SQLite (simple, no server needed, good for local dev) or PostgreSQL
(better for production) - whichever DATABASE_URL points to in .env.

Every API route that needs the database will use `get_db()` below
to get a fresh session and automatically close it afterwards.
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

# SQLite needs this extra flag because, by default, it only allows the
# thread that created a connection to use it - but FastAPI handles each
# request in a different thread. Postgres doesn't need this at all.
connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

    # Make sure the folder for the .db file exists (e.g. "data/"),
    # otherwise SQLite fails with "unable to open database file".
    db_file_path = settings.database_url.replace("sqlite:///", "")
    db_dir = os.path.dirname(db_file_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# All our models (User, Document, ChatMessage) will inherit from this
Base = declarative_base()


def get_db():
    """FastAPI dependency: gives each request its own DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

