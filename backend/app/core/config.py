from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AmanatVote API"
    environment: str = "development"
    database_url: str | None = None
    migration_database_url: str | None = None
    frontend_origins: str = "http://localhost:3000"

    jwt_secret: str = "local-only-change-this-secret-before-deployment-2026"
    jwt_issuer: str = "amanatvote-api"
    jwt_audience: str = "amanatvote-web"
    access_token_minutes: int = 30
    csrf_token_minutes: int = 480
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.frontend_origins.split(",") if origin.strip()]

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.environment == "production":
            if self.jwt_secret.startswith("local-only-") or len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET must be a unique random secret of at least 32 characters in production")
            if "*" in self.cors_origins:
                raise ValueError("Wildcard CORS origins are not allowed when credentials are enabled")
            if any(not origin.startswith("https://") for origin in self.cors_origins):
                raise ValueError("Production FRONTEND_ORIGINS must contain HTTPS origins only")
        return self

    @field_validator("cookie_samesite")
    @classmethod
    def validate_same_site(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"lax", "strict", "none"}:
            raise ValueError("COOKIE_SAMESITE must be lax, strict, or none")
        return normalized


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
