import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

logger = logging.getLogger("counselai")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://counselai:counselai@localhost:5432/counselai")


def _create_engine_with_fallback():
    try:
        eng = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={"connect_timeout": 2})
        with eng.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        return eng
    except Exception as exc:
        logger.info("PostgreSQL is not reachable (%s); falling back to local SQLite database", exc)
        return create_engine("sqlite:///./counselai.db", connect_args={"check_same_thread": False})


engine = _create_engine_with_fallback()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def initialize_database() -> None:
    """Create database tables on startup."""
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        logger.warning("Database initialization warning: %s", exc)

