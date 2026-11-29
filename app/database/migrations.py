import logging
from sqlalchemy import inspect
from app.database import engine
from app.models.prescription import Prescription

logger = logging.getLogger(__name__)


def migrate_prescriptions_table() -> bool:
    """
    Safely applies the Milestone 5 'prescriptions' table migration.
    Inspects existing tables first and only creates 'prescriptions' if not present.
    Never alters, drops, or recreates existing tables.
    """
    if engine is None:
        logger.warning("Database engine is not initialized. Skipping migration.")
        return False

    try:
        inspector = inspect(engine)
        existing_tables = set(inspector.get_table_names(schema="public"))
        logger.info("Existing database tables before migration: %s", sorted(existing_tables))

        if "prescriptions" in existing_tables:
            logger.info("Table 'prescriptions' already exists. Migration is up-to-date.")
            return True

        logger.info("Creating 'prescriptions' table safely in PostgreSQL...")
        Prescription.__table__.create(bind=engine, checkfirst=True)

        # Verify creation
        inspector_post = inspect(engine)
        updated_tables = set(inspector_post.get_table_names(schema="public"))
        if "prescriptions" in updated_tables:
            logger.info("Migration successful: 'prescriptions' table created with indexes and foreign keys.")
            return True
        else:
            logger.error("Migration failed: 'prescriptions' table was not found after creation.")
            return False

    except Exception as exc:
        logger.error("Error during prescriptions table migration: %s", exc)
        raise
