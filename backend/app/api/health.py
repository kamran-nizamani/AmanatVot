from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.database.session import check_database_connection, engine

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", summary="API liveness")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name, "environment": settings.environment}


@router.get("/database", summary="Database readiness")
def database_health() -> dict[str, str]:
    if engine is None:
        return {"status": "not_configured", "database": "neon_postgresql"}
    try:
        check_database_connection()
        return {"status": "connected", "database": "neon_postgresql"}
    except (SQLAlchemyError, OSError) as exc:
        # Do not return exception text: it may contain host or connection details.
        raise HTTPException(status_code=503, detail="Database connection unavailable") from exc
