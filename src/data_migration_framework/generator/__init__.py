from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from random import Random
from time import perf_counter
from typing import Literal, Self

from faker import Faker
from pydantic import BaseModel, ConfigDict, Field, model_validator

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import sqlite_engine
from data_migration_framework.database.legacy.models import tables
from data_migration_framework.database.legacy.storage import counts, initialize

from .corruption import Change, Rows, corrupt


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    customers: int = Field(default=1000, ge=1)
    accounts: int = Field(default=1500, ge=1)
    transactions: int = Field(default=10000, ge=0)
    seed: int = 42
    rate: Decimal = Field(default=Decimal("0.05"), ge=0, le=1, decimal_places=12)
    currencies: tuple[Literal["PLN", "EUR", "USD"], ...] = Field(
        default=("PLN", "EUR", "USD"), min_length=1
    )
    account_types: tuple[Literal["checking", "savings"], ...] = Field(
        default=("checking", "savings"), min_length=1
    )
    transaction_types: tuple[Literal["credit", "debit"], ...] = Field(
        default=("credit", "debit"), min_length=1
    )
    customer_statuses: tuple[Literal["A", "I"], ...] = Field(default=("A", "I"), min_length=1)
    account_statuses: tuple[Literal["A", "C"], ...] = Field(default=("A", "C"), min_length=1)
    transaction_statuses: tuple[Literal["P", "N"], ...] = Field(default=("P", "N"), min_length=1)

    @model_validator(mode="after")
    def relationships(self) -> Self:
        if self.accounts < self.customers:
            raise ValueError("Provide at least one account per customer")
        return self


class Summary(BaseModel):
    seed: int
    requested: dict[str, int]
    actual: dict[str, int]
    corrupted: int
    by_entity: dict[str, int]
    by_category: dict[str, int]
    changes: list[Change]
    seconds: float


def money(cents: int) -> str:
    return format(Decimal(cents).scaleb(-2), ".2f")


def build(config: Config) -> tuple[Rows, list[Change]]:
    fake = Faker("en_US")
    fake.seed_instance(config.seed)
    rng = Random(config.seed)
    rows: Rows = {t.name: [] for t in tables}
    customers, accounts, transactions = rows.values()
    for i in range(config.customers):
        birth = date(1940, 1, 1) + timedelta(days=rng.randrange(21000))
        customers.append(
            dict(
                client_no=f"C{i:07}",
                full_name=f"{fake.last_name()}, {fake.first_name()}",
                mail=f"user{i}@example.org",
                phone=f"DEMO-{i:08}",
                birth_text=birth.strftime("%d/%m/%Y"),
                nation=rng.choice(("PL", "US", "DE")),
                state_code=rng.choice(config.customer_statuses),
                created_text="01/01/2018",
            )
        )
    for i in range(config.accounts):
        owner = customers[i] if i < len(customers) else rng.choice(customers)
        accounts.append(
            dict(
                acct_no=f"A{i:08}",
                client_no=owner["client_no"],
                account_number=f"DEMO{i:016}",
                kind=rng.choice(config.account_types),
                balance_text=money(rng.randint(-50000, 50000000)),
                ccy=rng.choice(config.currencies),
                state_code=rng.choice(config.account_statuses),
                opened_text=(date(2019, 1, 1) + timedelta(days=rng.randrange(730))).strftime(
                    "%d/%m/%Y"
                ),
            )
        )
    for i in range(config.transactions):
        account = rng.choice(accounts)
        direction = rng.choice(config.transaction_types)
        cents = rng.randint(1, 1000000) * (1 if direction == "credit" else -1)
        booked = datetime(2022, 1, 1) + timedelta(seconds=rng.randrange(90000000))
        transactions.append(
            dict(
                txn_no=f"T{i:010}",
                acct_no=account["acct_no"],
                amount_text=money(cents),
                ccy=account["ccy"],
                direction=direction,
                booked_text=booked.strftime("%d/%m/%Y %H:%M:%S"),
                memo=fake.sentence(nb_words=5),
                state_code=rng.choice(config.transaction_statuses),
            )
        )
    total = sum(map(len, rows.values()))
    return rows, corrupt(rows, int(total * config.rate), rng)


def generate(settings: Settings, config: Config, output: Path | None = None) -> Summary:
    start = perf_counter()
    initialize(settings, output)
    with sqlite_engine(settings, output).connect() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        if any(counts(conn).values()):
            raise ValueError("Existing data preserved. Select a new --output file.")
        rows, changes = build(config)
        requested = {t.name: getattr(config, t.name) for t in tables}
        for table in tables:
            if rows[table.name]:
                conn.execute(table.insert(), rows[table.name])
        actual = counts(conn)
        if actual != requested:
            raise RuntimeError("Unexpected insertion counts")
        conn.commit()
    return Summary(
        seed=config.seed,
        requested=requested,
        actual=actual,
        corrupted=len(changes),
        by_entity=Counter(c.entity for c in changes),
        by_category=Counter(c.category for c in changes),
        changes=changes,
        seconds=perf_counter() - start,
    )
