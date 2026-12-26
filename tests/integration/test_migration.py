from argparse import Namespace
from hashlib import sha256
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config as Alembic
from sqlalchemy import event, select, text, update
from sqlalchemy.exc import ProgrammingError

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine, sqlite_engine
from data_migration_framework.database.legacy.models import customers, transactions
from data_migration_framework.database.legacy.storage import counts
from data_migration_framework.database.safety import ROOT, local_path, verify
from data_migration_framework.database.target.models import Account, Customer, Transaction
from data_migration_framework.generator import Config, generate
from data_migration_framework.migration.manager import migrate
from data_migration_framework.migration.repository import Busy, acquire, history, issues, reasons

pytestmark = pytest.mark.integration


def test_cli_history_and_contention(isolated, monkeypatch, capsys):
    import json
    import sys

    from data_migration_framework.migration import __main__ as cli
    from data_migration_framework.migration import manager

    s, engine = isolated
    seed(s)
    monkeypatch.setenv("DMF_TEST_LEGACY_PATH", str(local_path(s)))

    # Route both CLI entry points to the same real, disposable PostgreSQL schema.
    def fixture_engine(settings):
        assert settings.environment == "test" and local_path(settings) == local_path(s)
        return engine

    monkeypatch.setattr(cli, "postgres_engine", fixture_engine)
    monkeypatch.setattr(manager, "postgres_engine", fixture_engine)

    def invoke(action, *args):
        monkeypatch.setattr(sys, "argv", ["migration", action, "--target", "test", *args])
        code = cli.main()
        return code, capsys.readouterr().out

    with engine.begin() as conn:
        acquire(conn)
        assert invoke("run")[0] == 3
    code, output = invoke("run")
    assert code == 0
    run = json.loads(output)
    assert json.loads(invoke("history")[1]) == [run]
    assert json.loads(invoke("show", "--run-id", run["run_id"])[1]) == run
    assert json.loads(invoke("rejections", "--run-id", run["run_id"])[1]) == {}
    code, output = invoke("run", "--batch-size", "0")
    assert code == 1 and json.loads(output)["status"] == "failed"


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


def seed(s):
    generate(s, Config(customers=3, accounts=3, transactions=3, rate=0, currencies=("PLN",)))
    with sqlite_engine(s).begin() as conn:
        for i in range(3):
            conn.execute(
                update(transactions)
                .where(transactions.c.row_id == i + 1)
                .values(acct_no=f"A{i:08}", amount_text="90071992547409.93", direction="credit")
            )


def test_clean_replay_and_conflict(isolated):
    s, engine = isolated
    seed(s)
    original = sha256(local_path(s).read_bytes()).digest()
    first = migrate(s, engine=engine, batch_size=1)
    assert first["status"] == "completed"
    assert all(c["inserted"] == 3 for c in first["counts"].values())
    second = migrate(s, engine=engine)
    assert second["run_id"] != first["run_id"]
    assert all(c["skipped"] == 3 for c in second["counts"].values())
    assert original == sha256(local_path(s).read_bytes()).digest()
    with sqlite_engine(s).begin() as conn:
        conn.execute(
            update(customers).where(customers.c.row_id == 1).values(mail="changed@example.org")
        )
    third = migrate(s, engine=engine)
    assert third["counts"]["customers"]["conflicts"] == 1
    with engine.connect() as conn:
        assert reasons(conn, third["run_id"]) == dict(target_conflict=1, blocked_parent=2)
        assert (
            conn.scalar(select(Customer.email).where(Customer.customer_id == "C0000000"))
            == "user0@example.org"
        )
        assert conn.scalar(select(Transaction.amount_minor)) == 9007199254740993
        assert counts(conn) == dict(customers=3, accounts=3, transactions=3)
        assert len(history(conn)) == 3


def test_duplicate_across_batches_orphans_and_partial_target(isolated):
    s, engine = isolated
    seed(s)
    with sqlite_engine(s).begin() as conn:
        conn.execute(
            update(customers).where(customers.c.row_id == 3).values(client_no=" c0000000 ")
        )
        conn.execute(
            update(transactions).where(transactions.c.row_id == 3).values(acct_no="absent")
        )
    result = migrate(s, engine=engine, batch_size=1)
    assert result["status"] == "completed_with_issues"
    with engine.connect() as conn:
        assert reasons(conn, result["run_id"]) == dict(duplicate_id=2, orphan=2, blocked_parent=2)
        assert set(
            conn.execute(select(issues.c.row_id).where(issues.c.code == "duplicate_id")).scalars()
        ) == {1, 3}
        assert counts(conn) == dict(customers=1, accounts=1, transactions=1)
    with sqlite_engine(s).begin() as conn:
        conn.execute(update(customers).where(customers.c.row_id == 3).values(client_no="C0000002"))
    partial = migrate(s, engine=engine)
    assert partial["counts"]["customers"] == dict(
        source=3, inserted=2, skipped=1, rejected=0, conflicts=0
    )
    assert partial["counts"]["accounts"]["inserted"] == 2
    assert partial["counts"]["transactions"]["rejected"] == 1


def test_corrupt_source(isolated):
    s, engine = isolated
    generate(s, Config(customers=20, accounts=30, transactions=50, rate="0.2"))
    result = migrate(s, engine=engine)
    assert result["status"] == "completed_with_issues"
    with engine.connect() as conn:
        codes = reasons(conn, result["run_id"])
        assert {
            "invalid_email",
            "duplicate_id",
            "invalid_date",
            "invalid_money",
            "required",
            "invalid_currency",
            "invalid_account_status",
            "orphan",
        } <= codes.keys()
        assert sum(codes.values()) == sum(c["rejected"] for c in result["counts"].values())
        assert counts(conn) == {k: v["inserted"] for k, v in result["counts"].items()}


def test_rollback_persists_history(isolated):
    s, engine = isolated
    seed(s)
    with sqlite_engine(s).begin() as conn:
        conn.execute(update(customers).where(customers.c.row_id == 1).values(mail="broken"))

    @event.listens_for(engine, "before_cursor_execute")
    def fail(conn, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO transactions"):
            assert conn.scalar(select(Account.account_id))
            conn.exec_driver_sql("SELECT 1/0")

    result = migrate(s, engine=engine)
    assert result["status"] == "failed"
    with engine.connect() as conn:
        assert not any(counts(conn).values())
        saved = history(conn, result["run_id"])[0]
        assert saved["status"] == "failed" and saved["error"]
        assert all(not c["inserted"] for c in saved["counts"].values())
        assert all(c["uncommitted"] == 2 for c in saved["counts"].values())
        assert reasons(conn, result["run_id"]) == dict(invalid_email=1, blocked_parent=2)


def test_lock_and_privileges(isolated):
    s, engine = isolated
    seed(s)
    with engine.begin() as holder:
        acquire(holder)
        with pytest.raises(Busy):
            migrate(s, engine=engine)
        assert not history(holder)
    assert migrate(s, engine=engine)["status"] == "completed"
    with engine.connect() as conn:
        for sql in (
            "ALTER TABLE accounts ADD COLUMN bad int",
            "DELETE FROM customers",
            "UPDATE transactions SET amount_minor=1",
            "DELETE FROM migration_runs",
        ):
            with pytest.raises(ProgrammingError) as err, conn.begin_nested():
                conn.exec_driver_sql(sql)
            assert err.value.orig.sqlstate == "42501"
        assert counts(conn) == dict(customers=3, accounts=3, transactions=3)
