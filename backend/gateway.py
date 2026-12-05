"""Unified local/test ASGI gateway mounting all 5 independent AmanatVote microservices."""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from audit_service.app import router as audit_router
from ballot_service.app import router as ballot_router
from credential_service.app import router as credential_router
from identity_service.app import router as identity_router
from shared.ratelimit import install_rate_limit
from tally_service.app import router as tally_router

app = FastAPI(title="AmanatVote Platform Gateway", version="1.0.0")
install_rate_limit(app)   # added first = inside CORS, so 429 responses still carry CORS headers
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.include_router(identity_router)
app.include_router(credential_router)
app.include_router(ballot_router)
app.include_router(tally_router)
app.include_router(audit_router)
