from psycopg import sql

from data_migration_framework.core.settings import Settings

from .engines import postgres_engine
from .safety import endpoint


def provision(s: Settings, *, bootstrap: bool = False) -> None:
    with postgres_engine(s, "admin", bootstrap=bootstrap).begin() as conn:
        with conn.connection.driver_connection.cursor() as cursor:
            for role in ("runtime", "migrator"):
                url = endpoint(s, role)
                name = sql.Identifier(url.username)
                cursor.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (url.username,))
                if not cursor.fetchone():
                    cursor.execute(
                        sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                            name, sql.Literal(url.password)
                        )
                    )
                cursor.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(name))
                if role == "migrator":
                    cursor.execute(sql.SQL("GRANT CREATE ON SCHEMA public TO {}").format(name))
                    if s.environment == "test":
                        cursor.execute("GRANT CREATE ON DATABASE dmf_test TO dmf_test_migrator")
    if bootstrap:
        return  # Both logins are checked after the database rename.
    for role in ("runtime", "migrator"):
        with postgres_engine(s, role).connect():
            pass
