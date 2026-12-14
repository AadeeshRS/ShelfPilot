from functools import lru_cache
from os import getenv
from pathlib import Path
from typing import Literal

from pydantic import Field, HttpUrl, RedisDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from redis.asyncio.connection import parse_url
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

MAX_IMAGE_BYTES = 8 * 1024 * 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.database"),
        env_file_encoding="utf-8",
        extra="forbid",
        hide_input_in_errors=True,
        env_ignore_empty=True,
    )

    app_env: Literal["local", "test"] = "local"
    inference_mode: Literal["fixture"] = "fixture"
    llm_provider: Literal["disabled"] = "disabled"
    image_max_bytes: int = Field(default=MAX_IMAGE_BYTES, ge=1, le=MAX_IMAGE_BYTES)
    database_url: SecretStr | None = None
    migration_database_url: SecretStr | None = None
    redis_url: SecretStr | None = None
    supabase_url: HttpUrl | None = None
    cors_origins: list[str] = ["http://127.0.0.1:3000", "http://localhost:3000"]
    s3_endpoint: HttpUrl | None = None
    s3_public_endpoint: HttpUrl | None = None
    s3_access_key: SecretStr | None = None
    s3_secret_key: SecretStr | None = None
    s3_region: str = "garage"
    s3_bucket: str = "shelfpilot-scans"
    image_max_pixels: int = Field(default=24_000_000, ge=1, le=40_000_000)
    fixture_manifest_path: Path = Path("contracts/fixtures/seed_manifest.json")

    @field_validator("redis_url")
    @classmethod
    def validate_redis_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None:
            url = value.get_secret_value()
            try:
                RedisDsn(url)
                parse_url(url)
            except ValueError:
                raise ValueError("REDIS_URL must be a valid Redis URL.") from None
        return value

    @field_validator("database_url", "migration_database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None

        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("DATABASE_URL must be a valid PostgreSQL URL.") from None

        if url.drivername != "postgresql+psycopg" or not all(
            (url.host, url.database, url.username, url.password)
        ):
            raise ValueError(
                "DATABASE_URL requires postgresql+psycopg, host, database, user and password."
            )

        return value


@lru_cache
def get_settings() -> Settings:
    if getenv("SHELFPILOT_SKIP_DOTENV") == "1":
        return Settings(_env_file=None)  # type: ignore[call-arg]
    return Settings()
