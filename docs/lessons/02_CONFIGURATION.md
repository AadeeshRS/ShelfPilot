# Lesson 02: validated configuration

This walkthrough records the original exercise. The configuration is now
implemented and also reads the optional database settings from Lesson 03.
See the [repository README](../../README.md#run-the-api-locally) for current checks.

Prerequisite verified on 2026-11-05: the first health slice passes lint,
formatting, types and all four application tests. The user's curl output also
shows the empty 200 response. This does not prove database/queue readiness.

The assistant installed pinned pydantic-settings, updated the lockfile and
created placeholder files. You type the application and test code below.
Existing main.py/test_health.py behavior was not overwritten.

## Objective

Load configuration from environment variables or a private .env file; reject
unsupported values before creating the application. This slice adds no HTTP
routes, changes no public response shapes, and does not resolve Gate A.

For the current Phase 1 exercise, only local/test, fixture inference and a
disabled LLM are supported. These restrictions are widened only when those
real services are implemented/reviewed. The 8 MiB upload ceiling comes from
docs/03_API_CONTRACT.md; this module validates configuration, not image uploads.

## 1. services/api/src/shelfpilot_api/config.py

Replace the placeholder with:

~~~python
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

MAX_IMAGE_BYTES = 8 * 1024 * 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",
    )

    app_env: Literal["local", "test"] = "local"
    inference_mode: Literal["fixture"] = "fixture"
    llm_provider: Literal["disabled"] = "disabled"
    image_max_bytes: int = Field(
        default=MAX_IMAGE_BYTES,
        ge=1,
        le=MAX_IMAGE_BYTES,
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
~~~

BaseSettings loads matching environment variables such as APP_ENV.
SettingsConfigDict enables .env loading from the process working directory;
the dev script starts at the repository root. Real environment variables take
precedence over .env values. Literal limits supported strings; Field limits
the integer range. Unknown .env fields fail validation to catch misspellings.
lru_cache avoids re-reading settings on every use.

Do not return settings from a public endpoint or log a future settings object
containing credentials.

## 2. services/api/tests/conftest.py

Replace the placeholder with:

~~~python
from collections.abc import Iterator
from pathlib import Path

import pytest
from shelfpilot_api.config import get_settings


@pytest.fixture(autouse=True)
def isolated_settings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[None]:
    for name in (
        "APP_ENV",
        "INFERENCE_MODE",
        "LLM_PROVIDER",
        "IMAGE_MAX_BYTES",
    ):
        monkeypatch.delenv(name, raising=False)

    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
~~~

Pytest discovers conftest.py automatically. Each test runs with temporary
configuration and a temporary directory, so it cannot accidentally read your
real .env or reuse another test's cached settings. Monkeypatch restores the
environment and current directory afterward. Nothing deletes your actual .env.

## 3. services/api/tests/test_config.py

Replace the placeholder with:

~~~python
from pathlib import Path

import pytest
from pydantic import ValidationError
from shelfpilot_api.config import MAX_IMAGE_BYTES, Settings, get_settings
from shelfpilot_api.main import create_app


def test_default_settings() -> None:
    settings = Settings()

    assert settings.app_env == "local"
    assert settings.inference_mode == "fixture"
    assert settings.llm_provider == "disabled"
    assert settings.image_max_bytes == MAX_IMAGE_BYTES


def test_environment_overrides_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("IMAGE_MAX_BYTES", "2048")

    settings = Settings()

    assert settings.app_env == "test"
    assert settings.image_max_bytes == 2048


def test_dotenv_file_is_loaded(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "APP_ENV=test\nIMAGE_MAX_BYTES=1024\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.app_env == "test"
    assert settings.image_max_bytes == 1024


def test_environment_overrides_dotenv(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    (tmp_path / ".env").write_text("IMAGE_MAX_BYTES=1024\n", encoding="utf-8")
    monkeypatch.setenv("IMAGE_MAX_BYTES", "4096")

    assert Settings().image_max_bytes == 4096


def test_unknown_dotenv_field_is_rejected(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("IMAGE_MAX_BYTE=1024\n", encoding="utf-8")

    with pytest.raises(ValidationError):
        Settings()


def test_unsupported_environment_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "production")

    with pytest.raises(ValidationError):
        Settings()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("INFERENCE_MODE", "server_model"),
        ("LLM_PROVIDER", "openai"),
    ],
)
def test_phase_one_blocks_unavailable_modes(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    value: str,
) -> None:
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        Settings()


@pytest.mark.parametrize("value", ["0", str(MAX_IMAGE_BYTES + 1)])
def test_image_limit_rejects_invalid_values(
    monkeypatch: pytest.MonkeyPatch,
    value: str,
) -> None:
    monkeypatch.setenv("IMAGE_MAX_BYTES", value)

    with pytest.raises(ValidationError):
        Settings()


def test_settings_are_cached_until_cleared(monkeypatch: pytest.MonkeyPatch) -> None:
    first = get_settings()
    monkeypatch.setenv("IMAGE_MAX_BYTES", "4096")

    assert get_settings().image_max_bytes == first.image_max_bytes

    get_settings.cache_clear()

    assert get_settings().image_max_bytes == 4096


def test_invalid_settings_prevent_app_creation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("INFERENCE_MODE", "server_model")

    with pytest.raises(ValidationError):
        create_app()
~~~

These are 12 configuration cases, including parameterized cases. Combined with
the four existing health tests, the expected suite size is 16 after typing.
That is an expectation, not a test result for the placeholder files.

## 4. Update services/api/src/shelfpilot_api/main.py

Add the import:

~~~python
from shelfpilot_api.config import get_settings
~~~

At the start of create_app(), before constructing FastAPI:

~~~python
    settings = get_settings()
~~~

After constructing FastAPI, before the route decorator:

~~~python
    application.state.settings = settings
~~~

The complete result is:

~~~python
from fastapi import FastAPI, Response, status
from shelfpilot_api.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    application = FastAPI(
        title="ShelfPilot API",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    application.state.settings = settings

    @application.get("/healthz", operation_id="getLiveness", response_class=Response)
    def get_liveness() -> Response:
        return Response(status_code=status.HTTP_200_OK)

    return application


app = create_app()
~~~

Validation now happens before the app is constructed. App state holds the
validated instance for later server-side services; it does not expose settings
in an HTTP response. The health route remains unchanged.

## 5. Run and checkpoint

From the repository root:

~~~powershell
.\scripts\format.ps1
.\scripts\check.ps1
~~~

Expected: lint/types pass and 16 tests pass. If any check fails, preserve the
output and send it for review before starting another feature. Never suppress
the error or loosen configuration just to pass the check.

Restart the dev server after configuration changes:

~~~powershell
.\scripts\dev-api.ps1
~~~

The actual source/test placeholders have not been implemented or run as this
lesson. The assistant verifies the existing four-test slice and mechanical
setup only. No user application code is committed/pushed automatically.

After review, the next infrastructure slice is a local PostgreSQL connection
with tested configuration. Business endpoints and parallel work still require
the contract reconciliation in docs/planning/09_DECISIONS_AND_BLOCKERS.md.

References:
[FastAPI settings](https://fastapi.tiangolo.com/advanced/settings/),
[Pydantic settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/).
