from pathlib import Path

import pytest
from pydantic import ValidationError
from shelfpilot_api.config import MAX_IMAGE_BYTES, Settings, get_settings


def test_default_settings() -> None:
    settings = Settings()

    assert settings.app_env == "local"
    assert settings.inference_mode == "fixture"
    assert settings.llm_provider == "disabled"
    assert settings.image_max_bytes == MAX_IMAGE_BYTES
    assert settings.database_url is None
    assert settings.redis_url is None


def test_redis_url_preserves_authenticated_url_with_valid_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = "redis://:unit-test-only@redis:6379/0?db=1&socket_timeout=0.5"
    monkeypatch.setenv("REDIS_URL", url)
    settings = Settings()

    assert settings.redis_url is not None
    assert settings.redis_url.get_secret_value() == url
    assert "unit-test-only" not in repr(settings)


@pytest.mark.parametrize(
    "url_template",
    [
        "https://:{password}@redis:6379/0",
        "redis://:{password}@redis:6379/0?db=invalid",
        "redis://:{password}@redis:6379/0?socket_timeout=invalid",
    ],
    ids=["wrong-scheme", "invalid-db", "invalid-socket-timeout"],
)
def test_redis_url_rejects_invalid_settings_without_exposing_password(
    monkeypatch: pytest.MonkeyPatch,
    url_template: str,
) -> None:
    password = "unit-test-only"
    monkeypatch.setenv("REDIS_URL", url_template.format(password=password))

    with pytest.raises(ValidationError, match=r"REDIS_URL must be a valid Redis URL\.") as error:
        Settings()
    assert password not in str(error.value)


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
    from shelfpilot_api.main import create_app

    monkeypatch.setenv("INFERENCE_MODE", "server_model")
    get_settings.cache_clear()

    with pytest.raises(ValidationError):
        create_app()
