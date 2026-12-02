from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.routes.admin import router as admin_router
from app.api.routes.auditor import router as auditor_router
from app.api.routes.auth import router as auth_router
from app.api.routes.voters import router as voters_router
from app.core.config import settings

app = FastAPI(
    title="AmanatVote API",
    description="Research prototype API for privacy-preserving, biometric-gated and auditable campus voting.",
    version="0.2.0",
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url="/redoc" if settings.environment != "production" else None,
)

@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/v1/") and request.url.path not in {"/api/v1/health", "/api/v1/health/database"}:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(voters_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(auditor_router, prefix="/api/v1")


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"service": "AmanatVote API", "version": "0.2.0", "docs": "/docs" if settings.environment != "production" else "disabled"}
