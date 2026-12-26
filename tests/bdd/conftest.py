"""Shared Given, When and Then bindings for the banking features."""

import pytest
from pytest_bdd import given, parsers, then, when
from sqlalchemy import Engine

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import sqlite_engine
from data_migration_framework.database.legacy.models import accounts, customers, transactions
from data_migration_framework.database.legacy.storage import initialize
from data_migration_framework.migration.manager import migrate
from data_migration_framework.migration.repository import history
from data_migration_framework.reconciliation.models import Report
from data_migration_framework.reconciliation.service import reconcile

from .support import Case, portfolio


@pytest.fixture
def case(isolated: tuple[Settings, Engine]) -> Case:
    settings, engine = isolated
    assert settings.environment == "test"
    initialize(settings)
    return Case(settings, engine)


@given("an empty source")
def empty(case: Case) -> None:
    from data_migration_framework.database.legacy.storage import counts

    with sqlite_engine(case.settings).connect() as conn:
        assert counts(conn) == dict(customers=0, accounts=0, transactions=0)


@given("two independent customer portfolios")
def portfolios(case: Case) -> None:
    portfolio(case, 1, "PLN", "100.05", "12.50")
    portfolio(case, 2, "EUR", "-1.00", "-3.25")


@given(parsers.parse('the first {attribute} is "{value}"'))
def change(case: Case, attribute: str, value: str) -> None:
    table, column = {
        "name": (customers, "full_name"),
        "email": (customers, "mail"),
        "birth date": (customers, "birth_text"),
        "customer status": (customers, "state_code"),
        "balance": (accounts, "balance_text"),
        "currency": (accounts, "ccy"),
        "customer reference": (accounts, "client_no"),
        "account reference": (transactions, "acct_no"),
        "transaction currency": (transactions, "ccy"),
    }[attribute]
    with sqlite_engine(case.settings).begin() as conn:
        result = conn.execute(
            table.update()
            .where(table.c.row_id == 1)
            .values({column: None if value == "missing" else value})
        )
        assert result.rowcount == 1


@when("the bank records are migrated")
def transfer(case: Case) -> None:
    case.runs.append(migrate(case.settings, engine=case.engine, batch_size=1))


@then("the target has no business records")
def no_records(case: Case) -> None:
    assert case.snapshot() == {"customers": {}, "accounts": {}, "transactions": {}}


@then(
    parsers.re(
        r"the run records (?P<added>\d+) inserts, (?P<skips>\d+) skips?, "
        r"(?P<rejected>\d+) rejections? and (?P<conflicts>\d+) conflicts?"
    )
)
def outcomes(case: Case, added: str, skips: str, rejected: str, conflicts: str) -> None:
    run = case.runs[-1]
    expected = list(map(int, (added, skips, rejected, conflicts)))
    with case.engine.connect() as conn:
        saved = history(conn, run["run_id"])[0]
    assert saved["counts"] == run["counts"]
    assert saved["status"] == ("completed_with_issues" if any(expected[2:]) else "completed")
    assert [
        sum(c[k] for c in saved["counts"].values())
        for k in ("inserted", "skipped", "rejected", "conflicts", "source")
    ] == [*expected, sum(expected)]


@then(parsers.parse("the issues for the first portfolio are {issues}"))
def problems(case: Case, issues: str) -> None:
    codes = issues.split(",")
    entities = [("customers", "C1"), ("accounts", "A1"), ("transactions", "T1")][-len(codes) :]
    assert case.problems() == {
        (entity, 1): (key, "rejected", code)
        for (entity, key), code in zip(entities, codes, strict=True)
    }


@when("the run is reconciled", target_fixture="report")
def check_run(case: Case) -> Report:
    return reconcile(
        case.settings, case.runs[-1]["run_id"], engine=case.engine, mapping_path=case.mapping
    )


@then(parsers.parse("all {n:d} eligible records match without discrepancies"))
def exact(report: Report, n: int) -> None:
    assert report.status == "PASS" and not report.discrepancies
    assert report.statistics["total"]["matched"] == report.statistics["total"]["eligible"] == n
