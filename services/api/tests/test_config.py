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


def test_redis_url_preserves_secret_and_rejects_wrong_scheme(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REDIS_URL", "redis://:unit-test-only@redis:6379/0")
    assert "unit-test-only" not in repr(Settings())

    monkeypatch.setenv("REDIS_URL", "https://unit-test-only@redis:6379/0")
    with pytest.raises(ValidationError, match="valid Redis URL") as error:
        Settings()
    assert "unit-test-only" not in str(error.value)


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
