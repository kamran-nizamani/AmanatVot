from collections.abc import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def _normalise_url(url: str) -> str:
    """Use psycopg 3 explicitly while accepting Neon console's normal postgres URL."""
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    return url


def create_database_engine(url: str | None = None) -> Engine | None:
    connection_url = url or settings.database_url
    if not connection_url:
        return None
    return create_engine(
        _normalise_url(connection_url),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_recycle=300,
        connect_args={"connect_timeout": 8},
    )


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False) if engine else None


def get_db() -> Generator[Session, None, None]:
    if SessionLocal is None:
        raise RuntimeError("Database is not configured. Set DATABASE_URL in backend/.env.")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connection() -> bool:
    if engine is None:
        return[ЩB€Ъ][™Ъ[™KЫЫ›™XЭ

H\ИЫЫ›™XЭ[ЫЋ‚€ЫЫ›™XЭ[Ы‹™^XЭ]J^
”СSPХHЉJB€™]\›€ќYB