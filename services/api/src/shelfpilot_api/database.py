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
