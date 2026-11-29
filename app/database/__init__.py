import logging
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.core.config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()


def normalize_database_url(url: str) -> str:
    """
    Normalize a PostgreSQL connection string for SQLAlchemy + psycopg (v3).
    Converts 'postgres://' or 'postgresql://' prefixes to 'postgresql+psycopg://'.
    """
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://"):]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://"):]
    if not cleaned.startswith("postgresql+psycopg://"):
        raise ValueError(
            "DATABASE_URL must be a PostgreSQL connection string "
            "(postgres://, postgresql://, or postgresql+psycopg://)."
        )
    return cleaned


engine = None
SessionLocal = None

if settings.DATABASE_URL:
    try:
        database_url = normalize_database_url(settings.DATABASE_URL)
        engine = create_engine(
            database_url,
            echo=settings.DEBUG,
            pool_pre_ping=True,
        )
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        logger.info("PostgreSQL database engine initialized successfully.")
    except Exception as exc:
        logger.warning("Could not initialize database engine: %s", exc)
else:
    logger.info("DATABASE_URL not set; running without an active database connection.")


def init_db() -> bool:
    """Create all registered ORM tables in the configured PostgreSQL database."""
    if engine is None:
        logger.info("Skipping table creation; database engine is not initialized.")
        return False
    # Import models so Base.metadata has all table definitions registered.
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("PostgreSQL tables verified/created successfully.")
    return True


def check_db_connection() -> bool:
    """Verify connectivity to the configured PostgreSQL database."""
    if engine is None:
        return False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.error("PostgreSQL connection check failed: %s", exc)
        return False


def save_record(db: Session | None, record: object) -> None:
    """Persist an ORM model instance to the database if a session is active."""
    if db is None:
        return
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to persist %s to database: %s", type(record).__name__, exc)


def get_db() -> Generator[Session | None, None, None]:
    """
    Yields an active database session when database connection is available.
    Yields None if database is not configured.
    """
    if SessionLocal is None:
        yield None
        return
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


from app.database.migrations import migrate_prescriptions_table

__all__ = [
    "Base",
    "engine",
    "SessionLocal",
    "get_db",
    "init_db",
    "save_record",
    "normalize_database_url",
    "check_db_connection",
    "migrate_prescriptions_table",
]
