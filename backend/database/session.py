import os

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://counselai:counselai@localhost:5432/counselai")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def initialize_database() -> None:
    """Create tables if PostgreSQL is reachable; otherwise skip initialization gracefully."""

    try:
        Base.metadata.create_all(bind=engine)
    except OperationalError:
        import logging

        logging.getLogger("counselai").warning("PostgreSQL is not available; continuing without database initialization")
