# Lesson 03: a real PostgreSQL connection

This walkthrough records the original exercise. The database connection and
restricted-role test now pass against local PostgreSQL. Use the current source,
[local setup](../../infra/README.md) and [checkpoint evidence](../handoffs/agent-b/2026-12-12-backend-baseline.md).

Still Phase 1. The configuration/health slice has 16 passing tests; the earlier
line-length issue is already formatted. The assistant replaced deprecated
HTTPX with HTTPX2 and verified the same 16 tests pass without warnings.

The assistant handles Docker, packages, private credentials and placeholders.
You type the Python application/test changes below. No table models, business
routes or migrations are introduced in this lesson.

## Prepared setup

- PostgreSQL 18.6 official Alpine image pinned by immutable digest in infra/compose.yaml.
- Loopback access at 127.0.0.1:5433; named volume preserves database data.
- Separate bootstrap administrator and shelfpilot_app account. The application
  account cannot create roles/databases/tables and is not a superuser.
- Ignored .env.postgres contains Docker initialization secrets.
- Ignored .env.database contains only the non-superuser application DATABASE_URL.
  The normal .env remains separate, so setup does not break the previous lesson.
- SQLAlchemy 2.1.8 and psycopg[binary] 3.3.8 installed and locked.
- scripts/setup-db.ps1 starts the service without deleting data or replacing
  existing credential files. scripts/check-db.ps1 runs real integration tests.
- Default checks/CI run unit/API tests; integration checks explicitly require
  your local PostgreSQL. A skipped/deselected integration test is not DB proof.

Do not paste the contents of the private credential files into chat, source,
screenshots or Git. You do not need to type the generated passwords.

## 1. Update services/api/src/shelfpilot_api/config.py

The changes are: read the separate DB environment file, keep its URL in
SecretStr, validate the explicit PostgreSQL driver, and hide invalid inputs
from validation error text. Replace the module with:

~~~python
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

MAX_IMAGE_BYTES = 8 * 1024 * 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", ".env.database"),
        env_file_encoding="utf-8",
        extra="forbid",
        hide_input_in_errors=True,
    )

    app_env: Literal["local", "test"] = "local"
    inference_mode: Literal["fixture"] = "fixture"
    llm_provider: Literal["disabled"] = "disabled"
    image_max_bytes: int = Field(
        default=MAX_IMAGE_BYTES,
        ge=1,
        le=MAX_IMAGE_BYTES,
    )
    database_url: SecretStr | None = None

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return None

        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("DATABASE_URL must be a valid PostgreSQL URL.") from None

        if (
            url.drivername != "postgresql+psycopg"
            or not url.host
            or not url.database
            or not url.username
            or not url.password
        ):
            raise ValueError(
                "DATABASE_URL requires postgresql+psycopg, host, database, user and password."
            )

        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
~~~

The database URL is optional so liveness and unit tests can run without a DB.
Asking for a database engine without configuration explicitly fails instead of
silently selecting SQLite or inventing a connection. SecretStr redacts repr;
get_secret_value() is used only when passing the URL to SQLAlchemy. Do not log
raw validation error dictionaries or database exception internals.

## 2. services/api/src/shelfpilot_api/database.py

Replace its placeholder with:

~~~python
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from shelfpilot_api.config import Settings


class DatabaseConfigurationError(RuntimeError):
    pass


class DatabaseConnectionError(RuntimeError):
    pass


def build_engine(settings: Settings) -> Engine:
    if settings.database_url is None:
        raise DatabaseConfigurationError("DATABASE_URL is not configured.")

    return create_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        hide_parameters=True,
        echo=False,
        connect_args={"connect_timeout": 5},
    )


def check_database_connection(engine: Engine) -> None:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise DatabaseConnectionError("PostgreSQL connection failed.") from None
~~~

An Engine manages connections; create_engine does not connect immediately.
pool_pre_ping checks pooled connections before reuse. The probe uses a real,
read-only SQL statement. A failure is re-raised as a safe message; exceptions
are not ignored or treated as a successful connection. Callers dispose engines
when their lifecycle ends.

## 3. Update services/api/tests/conftest.py

Add DATABASE_URL to the environment-variable tuple that is cleared for tests:

~~~python
    for name in (
        "APP_ENV",
        "INFERENCE_MODE",
        "LLM_PROVIDER",
        "IMAGE_MAX_BYTES",
        "DATABASE_URL",
    ):
~~~

Keep the rest of the fixture unchanged. Temporary test directories prevent
unit tests from reading real .env or .env.database files. The integration
test below deliberately loads its own absolute private DB file.

## 4. services/api/tests/test_database.py

Replace the placeholder with:

~~~python
from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import SecretStr, ValidationError
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from shelfpilot_api.config import Settings
from shelfpilot_api.database import (
    DatabaseConfigurationError,
    DatabaseConnectionError,
    build_engine,
    check_database_connection,
)

TEST_URL = "postgresql+psycopg://demo:unit-test-only@127.0.0.1:1/demo"


def test_missing_database_url_is_rejected() -> None:
    with pytest.raises(DatabaseConfigurationError, match="not configured"):
        build_engine(Settings())


def test_engine_security_defaults_without_connecting() -> None:
    engine = build_engine(Settings(database_url=SecretStr(TEST_URL)))

    try:
        assert engine.url.drivername == "postgresql+psycopg"
        assert engine.echo is False
        assert engine.hide_parameters is True
    finally:
        engine.dispose()


def test_connection_failure_hides_driver_details() -> None:
    engine = Mock(spec=Engine)
    engine.connect.side_effect = SQLAlchemyError("driver details: unit-test-only")

    with pytest.raises(DatabaseConnectionError) as error:
        check_database_connection(engine)

    assert str(error.value) == "PostgreSQL connection failed."
    assert "unit-test-only" not in str(error.value)


@pytest.mark.parametrize(
    "url",
    [
        "not-a-database-url",
        "sqlite:///test.db",
        "postgresql://demo:unit-test-only@127.0.0.1/demo",
    ],
)
def test_invalid_database_urls_are_rejected(url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(database_url=SecretStr(url))


def test_settings_repr_hides_database_password() -> None:
    settings = Settings(database_url=SecretStr(TEST_URL))

    assert "unit-test-only" not in repr(settings)


def test_invalid_url_error_hides_database_password() -> None:
    with pytest.raises(ValidationError) as error:
        Settings(database_url="sqlite://demo:unit-test-only@127.0.0.1/demo")

    assert "unit-test-only" not in str(error.value)


def test_database_env_file_is_loaded(tmp_path: Path) -> None:
    (tmp_path / ".env.database").write_text(
        f"DATABASE_URL={TEST_URL}\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.database_url is not None
    assert settings.database_url.get_secret_value() == TEST_URL
~~~

These are nine unit cases including parameterized URLs. The unit tests neither
connect to a server nor use your generated credentials. The mock tests a safe
failure boundary; it is not evidence that PostgreSQL works.

## 5. services/api/tests/integration/test_postgres.py

Replace its placeholder with:

~~~python
from pathlib import Path

import pytest
from sqlalchemy import text

from shelfpilot_api.config import Settings
from shelfpilot_api.database import build_engine, check_database_connection

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


@pytest.mark.integration
def test_real_postgres_connection_uses_restricted_account() -> None:
    settings = Settings(_env_file=REPOSITORY_ROOT / ".env.database")
    engine = build_engine(settings)

    try:
        check_database_connection(engine)

        with engine.connect() as connection:
            assert connection.scalar(text("SELECT current_user")) == "shelfpilot_app"
            assert connection.scalar(
                text("SELECT rolsuper FROM pg_roles WHERE rolname = current_user")
            ) is False
            assert connection.scalar(
                text("SELECT has_schema_privilege(current_user, 'public', 'CREATE')")
            ) is False
    finally:
        engine.dispose()
~~~

This test requires the actual database and cannot pass by mocking a connection.
It checks SELECT 1, the expected role, no superuser privilege and no schema
creation permission. It writes no application rows or tables.

## Run after typing

~~~powershell
.\scripts\format.ps1
.\scripts\check.ps1
.\scripts\check-db.ps1
~~~

Expected after typing: 25 unit/API cases pass; the PostgreSQL check separately
passes one integration case. These are expectations, not results of the
placeholder files. Normal CI explicitly excludes local integration tests.

For later sessions:

~~~powershell
.\scripts\setup-db.ps1
~~~

Safe stop, preserving credentials and database data:

~~~powershell
docker compose --env-file .env.postgres -f infra/compose.yaml stop postgres
~~~

Do not delete the volume or regenerate credentials to fix a connection error.
The initializer runs only on a new data directory; changing an environment
password later does not change existing database passwords.

## Scope and next checkpoint

Health still reports process liveness. This lesson adds no readiness HTTP
response, application tables, stock mutations, identity bypass or approval
workflow. Gate A contract/storage decisions remain pending. After review,
schema migrations and identity design are the next work, subject to the
contract lock.

References: [SQLAlchemy PostgreSQL/psycopg](https://docs.sqlalchemy.org/en/21/dialects/postgresql.html#module-sqlalchemy.dialects.postgresql.psycopg),
[official PostgreSQL image](https://hub.docker.com/_/postgres).


## Guidance verification

The assistant checked the proposed lesson in an isolated temporary copy: 25 unit/API tests passed, with the real integration test deselected. Your actual database.py/test_database.py/integration test remain placeholders for you to type. This preview is not a claim that your workspace DB lesson is implemented. Real-server probe/integration status is recorded separately in the handoff.
