from pathlib import Path

import pytest
from shelfpilot_api.config import Settings
from shelfpilot_api.database import build_engine, check_database_connection
from sqlalchemy import text

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


@pytest.mark.integration
def test_real_postgres_connection_uses_restricted_account() -> None:
    settings = Settings(_env_file=REPOSITORY_ROOT / ".env.database")
    engine = build_engine(settings)

    try:
        check_database_connection(engine)

        with engine.connect() as connection:
            assert connection.scalar(text("SELECT current_user")) == "shelfpilot_app"
            has_admin_privileges = connection.scalar(
                text(
                    "SELECT rolsuper OR rolcreatedb OR rolcreaterole "
                    "FROM pg_roles WHERE rolname = current_user"
                )
            )
            assert has_admin_privileges is False
            can_create_in_public = connection.scalar(
                text("SELECT has_schema_privilege(current_user, 'public', 'CREATE')")
            )
            assert can_create_in_public is False
    finally:
        engine.dispose()
