"""Function-scoped SQLite and PostgreSQL isolation for integration and BDD tests."""

from argparse import Namespace
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config as Alembic
from sqlalchemy import event, text

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.database.safety import ROOT, local_path, verify


@pytest.fixture
def isolated():
    root = ROOT / ".tmp/tests"
    assert root.resolve() == root
    root.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=root) as folder:
        path = ROOT / folder / "source.sqlite3"
        s = Settings(environment="test", test_legacy_path=path)
        assert s.environment == "test" and local_path(s) == path
        admin = postgres_engine(s, "migrator")
        engine = postgres_engine(s)
        schema = "fixture_" + uuid4().hex
        with admin.begin() as conn:
            verify(conn, s, "migrator")
            conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
            conn.exec_driver_sql(f"GRANT USAGE ON SCHEMA {schema} TO dmf_test")
            conn.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
            cfg = Alembic("alembic.ini", cmd_opts=Namespace(x=["target=test"]))
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")

        @event.listens_for(engine, "engine_connect")
        def select_fixture(conn):
            conn.exec_driver_sql(f"SET search_path TO {schema}")
            assert conn.scalar(text("select current_schema()")) == schema
            conn.commit()

        try:
            yield s, engine
        finally:
            assert s.environment == "test" and local_path(s) == path
            with admin.begin() as conn:
                verify(conn, s, "migrator")
                owner = conn.scalar(
                    text("""select pg_get_userbyid(nspowner)
                    from pg_namespace where nspname=:schema"""),
                    {"schema": schema},
                )
                if owner != "dmf_test_migrator":
                    raise RuntimeError("Unknown schema owner")
                conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
