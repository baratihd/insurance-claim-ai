"""Validated runtime configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CLAIMS_AI_", env_file=".env", extra="ignore", case_sensitive=False
    )

    environment: Literal["local", "test", "staging", "production"] = "local"
    database_url: str = "postgresql+asyncpg://claims_app:claims_app@localhost:5432/claims_ai"
    migration_database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/claims_ai"
    redis_url: str = "redis://localhost:6379/0"
    integration_stream: str = "claims_ai.integration_events"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: SecretStr = SecretStr("minioadmin")
    minio_secret_key: SecretStr = SecretStr("minioadmin")
    minio_secure: bool = False
    minio_bucket: str = "claims-quarantine"
    oidc_issuer: str = "http://localhost:8080/realms/claims-ai"
    oidc_audience: str = "claims-ai-api"
    oidc_algorithms: tuple[str, ...] = ("RS256",)
    auth_disabled: bool = False
    fake_malware_scanner: bool = True
    clamav_host: str = "localhost"
    clamav_port: int = 3310
    maximum_upload_bytes: int = 50 * 1024 * 1024
    maximum_pdf_pages: int = 100
    maximum_image_pixels: int = 25_000_000
    upload_expiry_seconds: int = 900
    classification_confidence_threshold: float = Field(default=0.8, ge=0, le=1)
    otel_endpoint: str | None = None
    log_level: str = "INFO"

    @model_validator(mode="after")
    def validate_secure_defaults(self) -> "Settings":
        if self.environment in {"staging", "production"}:
            if self.auth_disabled:
                raise ValueError("Authentication cannot be disabled outside local/test")
            if self.fake_malware_scanner:
                raise ValueError("A real malware scanner is required outside local/test")
            if not self.minio_secure:
                raise ValueError("TLS is required for object storage outside local/test")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
