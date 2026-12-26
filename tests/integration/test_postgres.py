"""Requires the running and provisioned dmf_test service."""

from argparse import Namespace
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine, sessions
from data_migration_framework.database.safety import verify
from data_migration_framework.database.target.models import Account, Base, Customer, Transaction

pytestmark = pytest.mark.integration


@pytest.fixture
def settings():
    return Settings(environment="test")


def test_schema_and_roundtrip(settings):
    with postgres_engine(settings, "migrator").connect() as conn:
        with conn.begin():
            verify(conn, settings, "migrator")
            assert conn.scalar(text("select current_database()")) == "dmf_test"
            assert MigrationContext.configure(conn).get_current_revision() == "0003_reports"
            inspector = inspect(conn)
            assert set(inspector.get_table_names()) == set(Base.metadata.tables) | {
                "alembic_version"
            }
            for t in Base.metadata.sorted_tables:
                assert [c["name"] for c in inspector.get_columns(t.name)] == list(t.c.keys())
                assert {i.name for i in t.indexes} <= {
                    i["name"] for i in inspector.get_indexes(t.name)
                }
                assert {c.name for c in t.constraints if c.name} == {
                    c["name"] for c in inspector.get_check_constraints(t.name)
                }
                assert inspector.get_pk_constraint(t.name)["constrained_columns"] == list(
                    t.primary_key.columns.keys()
                )
                assert len(inspector.get_foreign_keys(t.name)) == len(t.foreign_key_constraints)
        with conn.begin() as tx:
            verify(conn, settings, "migrator")
            schema = "fixture_" + uuid4().hex
            conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
            conn.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
            cfg = Config("alembic.ini", cmd_opts=Namespace(x=["target=test"]))
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "0001_banking")
            assert MigrationContext.configure(conn).get_current_revision() == "0001_banking"
            command.upgrade(cfg, "0002_history")
            assert MigrationContext.configure(conn).get_current_revision() == "0002_history"
            command.upgrade(cfg, "head")
            assert set(inspect(conn).get_table_names(schema=schema)) == set(
                Base.metadata.tables
            ) | {"alembic_version"}
            verify(conn, settings, "migrator")
            command.downgrade(cfg, "base")
            assert inspect(conn).get_table_names(schema=schema) == ["alembic_version"]
            command.upgrade(cfg, "head")
            assert MigrationContext.configure(conn).get_current_revision() == "0003_reports"
            verify(conn, settings, "migrator")
            tx.rollback()
        assert not inspect(conn).has_schema(schema)
        assert MigrationContext.configure(conn).get_current_revision() == "0003_reports"


def test_isolation_runtime_permissions(settings):
    with postgres_engine(settings).connect() as conn:
        assert conn.scalar(text("select current_user")) == "dmf_test"
        with pytest.raises(ValueError):
            verify(conn, Settings(environment="development"), "runtime")
        assert not conn.scalar(text("select has_schema_privilege('public','CREATE')"))
        for t in Base.metadata.sorted_tables:
            assert not conn.scalar(
                text("select has_table_privilege(:t,'DELETE,UPDATE,TRUNCATE')"), {"t": t.name}
            )
        with pytest.raises(ProgrammingError) as err:
            conn.execute(text("CREATE TABLE forbidden_dmf(id integer)"))
        assert err.value.orig.sqlstate == "42501"
        conn.rollback()


def test_constraints_precision_and_rollback(settings):
    engine = postgres_engine(settings)
    factory = sessions(engine)
    key = uuid4().hex
    customer = dict(
        customer_id=key,
        first_name="Ada",
        last_name="Demo",
        phone="demo",
        email="a@example.org",
        date_of_birth=date(1980, 1, 1),
        country="PL",
        status="active",
        created_on=date(2010, 1, 1),
    )
    account = dict(
        customer_id=key,
        account_id=key,
        account_number=key,
        account_type="checking",
        balance_minor=9007199254740993,
        currency="PLN",
        status="active",
        created_on=date(2011, 1, 1),
    )
    txn = dict(
        transaction_id=key,
        account_id=key,
        transaction_type="debit",
        amount_minor=-123,
        occurred_at=datetime(2020, 1, 1, tzinfo=UTC),
        description="demo",
        currency="PLN",
        status="posted",
    )
    with factory() as session:
        conn = session.connection()
        verify(conn, settings, "runtime")
        for model, values in [(Customer, customer), (Account, account), (Transaction, txn)]:
            conn.execute(model.__table__.insert(), values)
        assert session.get(Account, key).balance_minor == 9007199254740993
        assert session.get(Transaction, key).amount_minor == -123
        other = key + "x"
        cases = [
            (Customer, customer, "23505"),
            (Customer, customer | dict(customer_id=other, email=None), "23502"),
            (Customer, customer | dict(customer_id=other, status="bad"), "23514"),
            (Account, account | dict(account_id=other), "23505"),
            (
                Account,
                account | dict(account_id=other, account_number=other, customer_id=other),
                "23503",
            ),
            (
                Account,
                account | dict(account_id=other, account_number=other, currency="BTC"),
                "23514",
            ),
            (Transaction, txn | dict(transaction_id=other, currency="EUR"), "23503"),
            (Transaction, txn | dict(transaction_id=other, amount_minor=42), "23514"),
        ]
        for model, values, code in cases:
            with pytest.raises(IntegrityError) as err, conn.begin_nested():
                conn.execute(model.__table__.insert(), values)
            assert err.value.orig.sqlstate == code
        verify(conn, settings, "runtime")
        session.rollback()
    with factory() as session:
        for model in (Customer, Account, Transaction):
            assert session.get(model, key) is None
