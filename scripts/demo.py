"""Container-only commands. No host configuration or development connections."""

import os
import secrets
import sys
from argparse import Namespace
from pathlib import Path

import uvicorn
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from data_migration_framework.api.main import create_app
from data_migration_framework.core.settings import Settings
from data_migration_framework.database.bootstrap import provision
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.database.safety import endpoint, verify
from data_migration_framework.database.target.models import Base

ADMIN = Path("/app/keys/admin")
MIGRATOR = Path("/app/keys/migrator")
RUNTIME = Path("/app/runtime/password")


def generate() -> None:
    for path in (ADMIN, MIGRATOR, RUNTIME):
        if not path.exists():
            with path.open("x") as output:
                output.write(secrets.token_hex(32))
            path.chmod(0o444 if path == ADMIN else 0o400)


def settings(privileged: bool) -> Settings:
    return Settings(
        _env_file=None,
        environment="demo",
        postgres_host="demo-db",
        postgres_port=5432,
        postgres_user="dmf_demo",
        postgres_db="dmf_demo",
        legacy_path="/app/data/legacy.sqlite3",
        reports_dir="/app/reports",
        admin_password=ADMIN.read_text() if privileged else None,
        migrator_password=MIGRATOR.read_text() if privileged else None,
        postgres_password=RUNTIME.read_text(),
    )


def initialize(s: Settings) -> None:
    # Only the private demo cluster starts with this temporary database name.
    # Frozen revisions grant to a local NOLOGIN group named after the database.
    control = create_engine(
        endpoint(s, "admin").set(database="postgres"),
        poolclass=NullPool,
        isolation_level="AUTOCOMMIT",
    )
    with control.connect() as admin:
        verify(admin, s, "admin", control=True)
        databases = (
            admin.execute(
                text(
                    "SELECT datname FROM pg_database WHERE datname IN ('dmf_demo','dmf_dev')"
                    " AND datdba = current_user::regrole"
                )
            )
            .scalars()
            .all()
        )
        if databases == ["dmf_dev"]:
            provision(s, bootstrap=True)
            with postgres_engine(s, "admin", bootstrap=True).begin() as conn:
                if not conn.scalar(text("SELECT 1 FROM pg_roles WHERE rolname='dmf_dev'")):
                    conn.exec_driver_sql("CREATE ROLE dmf_dev NOLOGIN")
                if conn.scalar(
                    text("SELECT rolcanlogin OR rolsuper FROM pg_roles WHERE rolname='dmf_dev'")
                ):
                    raise RuntimeError("Unexpected grant role")
                conn.exec_driver_sql("GRANT dmf_dev TO dmf_demo")
            with postgres_engine(s, "migrator", bootstrap=True).begin() as conn:
                cfg = Config("alembic.ini", cmd_opts=Namespace(x=["target=demo"]))
                cfg.attributes.update(connection=conn, demo_settings=s)
                command.upgrade(cfg, "head")
                conn.exec_driver_sql("GRANT SELECT ON alembic_version TO dmf_demo")
            admin.exec_driver_sql("ALTER DATABASE dmf_dev RENAME TO dmf_demo")
        elif databases != ["dmf_demo"]:
            raise RuntimeError("Unexpected demo database inventory")
    with postgres_engine(s, "migrator").connect() as conn:
        if compare_metadata(MigrationContext.configure(conn), Base.metadata):
            raise RuntimeError("Demo schema differs from models")
    check(s)


def check(s: Settings) -> None:
    with postgres_engine(s).connect() as conn:
        if conn.execute(text("SELECT version_num FROM alembic_version")).scalars().all() != [
            "0003_reports"
        ]:
            raise RuntimeError("Expected 0003_reports")
        for table in Base.metadata.sorted_tables:
            conn.execute(table.select().limit(0))
        print("Verified dmf_demo runtime and 0003_reports", flush=True)


def main(action: str) -> None:
    if action == "keys":
        generate()
    elif action == "init":
        initialize(settings(True))
    elif action == "serve":
        s = settings(False)
        check(s)
        app = create_app(s, read_only=os.getenv("DMF_READ_ONLY") != "0")
        uvicorn.run(app, host="0.0.0.0", port=8001, access_log=False)
    else:
        raise ValueError("Unknown demo command")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as exc:
        raise SystemExit(
            f"Demo {sys.argv[1]} failed ({type(exc).__name__}). "
            "Check credentials, database identity and schema."
        ) from None
