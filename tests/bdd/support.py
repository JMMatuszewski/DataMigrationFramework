"""Small hand-defined portfolios and guarded access to the scenario's own schema."""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from sqlalchemy import Connection, Engine, select, text

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine, sqlite_engine
from data_migration_framework.database.legacy.models import accounts, customers, transactions
from data_migration_framework.database.safety import local_path, verify
from data_migration_framework.database.target.models import Account, Customer, Issue, Transaction
from data_migration_framework.etl.mapping import DEFAULT


@dataclass
class Case:
    settings: Settings
    engine: Engine
    mapping: Path = DEFAULT
    runs: list[dict] = field(default_factory=list)
    before: dict = field(default_factory=dict)
    fault_seen: bool = False
    customer_rows: int = 2

    @property
    def directory(self) -> Path:
        return local_path(self.settings).parent

    def snapshot(self) -> dict:
        with self.engine.connect() as conn:
            return {
                model.__tablename__: {
                    row[0]: dict(row._mapping) for row in conn.execute(select(model.__table__))
                }
                for model in (Customer, Account, Transaction)
            }

    def problems(self) -> dict:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(Issue.__table__).where(Issue.run_id == self.runs[-1]["run_id"])
            )
            return {(r.entity, r.row_id): (r.business_id, r.outcome, r.code) for r in rows}

    @contextmanager
    def alter_fixture(self) -> Iterator[Connection]:
        """Restrict deliberate discrepancies to a schema created by the verified fixture."""
        with self.engine.connect() as conn:
            verify(conn, self.settings, "runtime")
            name = conn.scalar(text("select current_schema()"))
        if self.settings.environment != "test" or not re.fullmatch("fixture_[a-f0-9]{32}", name):
            raise ValueError("Disposable test schema required")
        with postgres_engine(self.settings, "migrator").begin() as conn:
            verify(conn, self.settings, "migrator")
            conn.exec_driver_sql(f"SET LOCAL search_path TO {name}")
            if conn.scalar(text("select current_schema()")) != name:
                raise ValueError("Schema mismatch")
            yield conn


def portfolio(case: Case, n: int, currency: str, balance: str, amount: str) -> None:
    with sqlite_engine(case.settings).begin() as conn:
        conn.execute(
            customers.insert(),
            dict(
                client_no=f"C{n}",
                full_name="Doe, Ada",
                mail=f"user{n}@example.org",
                phone=f"DEMO-{n}",
                birth_text="01/02/1980",
                nation="PL",
                state_code="A",
                created_text="01/01/2018",
            ),
        )
        conn.execute(
            accounts.insert(),
            dict(
                acct_no=f"A{n}",
                client_no=f"C{n}",
                account_number=f"DEMO{n}",
                kind="checking",
                balance_text=balance,
                ccy=currency,
                state_code="A",
                opened_text="02/01/2018",
            ),
        )
        payment(conn, n, n, currency, amount)


def payment(conn: Connection, n: int, account: int, currency: str, amount: str) -> None:
    conn.execute(
        transactions.insert(),
        dict(
            txn_no=f"T{n}",
            acct_no=f"A{account}",
            amount_text=amount,
            ccy=currency,
            direction="debit" if amount.startswith("-") else "credit",
            booked_text="03/01/2018 10:11:12",
            memo="Card payment",
            state_code="P",
        ),
    )


def customer_one() -> dict:
    return dict(
        customer_id="C1",
        first_name="Ada",
        last_name="Doe",
        email="user1@example.org",
        phone="DEMO-1",
        date_of_birth=date(1980, 2, 1),
        country="PL",
        status="active",
        created_on=date(2018, 1, 1),
    )


def account_one() -> dict:
    return dict(
        account_id="A1",
        customer_id="C1",
        account_number="DEMO1",
        account_type="checking",
        balance_minor=10005,
        currency="PLN",
        status="active",
        created_on=date(2018, 1, 2),
    )
