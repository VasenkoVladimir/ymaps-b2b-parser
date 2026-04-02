from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.base import Base

settings = get_settings()

engine = create_engine(
    settings.database_url,
    connect_args={
        "check_same_thread": False,
        "timeout": 30,
    },
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@event.listens_for(engine, "connect")
def set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    # Для локального MVP уменьшаем шанс блокировок между job runner и API polling.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA busy_timeout = 30000;")
    cursor.execute("PRAGMA synchronous = NORMAL;")
    cursor.close()


def init_db() -> None:
    from app.models import category_preset, job_organization_link, organization, search_job

    Base.metadata.create_all(bind=engine)
    _ensure_search_jobs_compatibility()
    _ensure_organizations_compatibility()


def _ensure_search_jobs_compatibility() -> None:
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("search_jobs")}
    if "interactive" in columns:
        return

    with engine.begin() as connection:
        # Для текущей SQLite-базы добавляем колонку без потери данных.
        connection.execute(text("ALTER TABLE search_jobs ADD COLUMN interactive BOOLEAN NOT NULL DEFAULT 0"))


def _ensure_organizations_compatibility() -> None:
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns("organizations")}
    alter_statements: list[str] = []

    if "short_address" not in columns:
        alter_statements.append("ALTER TABLE organizations ADD COLUMN short_address VARCHAR(1024)")
    if "emails_json" not in columns:
        alter_statements.append("ALTER TABLE organizations ADD COLUMN emails_json JSON")

    if not alter_statements:
        return

    with engine.begin() as connection:
        # Для текущей SQLite-базы добавляем новые поля без пересоздания таблицы.
        for statement in alter_statements:
            connection.execute(text(statement))


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
