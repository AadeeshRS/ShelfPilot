from alembic import context
from shelfpilot_api.config import get_settings
from shelfpilot_api.database import build_engine

settings = get_settings()
if settings.migration_database_url is None:
    raise RuntimeError("MIGRATION_DATABASE_URL is required.")

engine = build_engine(settings.model_copy(update={"database_url": settings.migration_database_url}))
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
