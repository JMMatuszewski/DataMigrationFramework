from alembic import context

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.database.safety import verify
from data_migration_framework.database.target.models import Base


def run() -> None:
    target = context.get_x_argument(as_dictionary=True).get("target")
    if target == "demo":
        # The isolated bootstrap database has the historical grant name until upgrade.
        conn = context.config.attributes["connection"]
        settings = context.config.attributes["demo_settings"]
        if settings.environment != "demo":
            raise ValueError("Expected demo settings")
        verify(conn, settings, "migrator", bootstrap=True)
        context.configure(connection=conn, target_metadata=Base.metadata)
        context.run_migrations()
        return
    if target not in ("development", "test"):
        raise ValueError("Specify -x target=development or -x target=test")
    settings = Settings(environment=target)
    supplied = context.config.attributes.get("connection")
    if supplied is not None:
        verify(supplied, settings, "migrator")
        context.configure(connection=supplied, target_metadata=Base.metadata)
        context.run_migrations()
    else:
        with postgres_engine(settings, "migrator").begin() as conn:
            context.configure(connection=conn, target_metadata=Base.metadata)
            context.run_migrations()


run()
