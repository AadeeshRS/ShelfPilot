from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import SecretStr, ValidationError
from shelfpilot_api.config import Settings
from shelfpilot_api.database import (
    DatabaseConfigurationError,
    DatabaseConnectionError,
    build_engine,
    check_database_connection,
)
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

TEST_URL = "postgresql+psycopg://demo:unit-test-only@127.0.0.1:1/demo"


def test_missing_database_url_is_rejected() -> None:
    with pytest.raises(DatabaseConfigurationError, match="not configured"):
        build_engine(Settings())


def test_engine_defaults_without_connecting() -> None:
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
    assert error.value.__suppress_context__


@pytest.mark.parametrize(
    "url",
    [
        "not-a-database-url",
        "sqlite:///test.db",
        "postgresql://demo:unit-test-only@127.0.0.1/demo",
        "postgresql+psycopg://demo@127.0.0.1/demo",
        "postgresql+psycopg://demo:unit-test-only@127.0.0.1:badport/demo",
    ],
)
def test_invalid_database_urls_are_rejected(url: str) -> None:
    with pytest.raises(ValidationError) as error:
        Settings(database_url=SecretStr(url))

    assert "unit-test-only" not in str(error.value)


def test_settings_repr_hides_database_password() -> None:
    settings = Settings(database_url=SecretStr(TEST_URL))

    assert "unit-test-only" not in repr(settings)


def test_invalid_env_url_error_hides_database_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite://demo:unit-test-only@127.0.0.1/demo")

    with pytest.raises(ValidationError) as error:
        Settings()

    assert "unit-test-only" not in str(error.value)


def test_database_env_file_is_loaded(tmp_path: Path) -> None:
    (tmp_path / ".env.database").write_text(f"DATABASE_URL={TEST_URL}\n", encoding="utf-8")

    settings = Settings()

    assert settings.database_url is not None
    assert settings.database_url.get_secret_value() == TEST_URL
