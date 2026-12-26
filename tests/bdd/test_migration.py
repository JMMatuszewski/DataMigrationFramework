from datetime import UTC, datetime

from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import Connection, event, select

from data_migration_framework.database.engines import sqlite_engine
from data_migration_framework.database.legacy.models import accounts, customers, transactions
from data_migration_framework.database.target.models import Account, Customer
from data_migration_framework.migration.manager import migrate
from data_migration_framework.migration.repository import history

from .support import Case, account_one, customer_one

scenarios(
    "features/migration.feature",
    "features/quality.feature",
    "features/integrity.feature",
    "features/idempotency.feature",
    "features/conflicts.feature",
    "features/transactional.feature",
)


@then("the committed relationships are")
def relationships(case: Case, datatable: list[list[str]]) -> None:
    data = case.snapshot()
    assert datatable[0] == ["customer", "account", "transaction", "currency", "amount"]
    assert {k: len(v) for k, v in data.items()} == dict(customers=2, accounts=2, transactions=2)
    for client, number, payment, currency, amount in datatable[1:]:
        assert client in data["customers"]
        account = data["accounts"][number]
        txn = data["transactions"][payment]
        assert account["customer_id"] == client and txn["account_id"] == number
        assert account["currency"] == txn["currency"] == currency
        assert txn["amount_minor"] == int(amount)


@given("the first portfolio has irregular spacing and letter case")
def irregular(case: Case) -> None:
    with sqlite_engine(case.settings).begin() as conn:
        conn.execute(
            customers.update()
            .where(customers.c.row_id == 1)
            .values(
                client_no=" c1 ",
                full_name=" Doe,  Ada ",
                mail=" user1@EXAMPLE.ORG ",
                nation=" pl ",
                state_code=" a ",
            )
        )
        conn.execute(
            accounts.update().where(accounts.c.row_id == 1).values(kind=" CHECKING ", ccy=" pln ")
        )
        conn.execute(
            transactions.update()
            .where(transactions.c.row_id == 1)
            .values(direction=" CREDIT ", memo=" Card   payment  ", acct_no=" a1 ")
        )


@then("the first portfolio has the agreed canonical values")
def canonical(case: Case) -> None:
    data = case.snapshot()
    assert data["customers"]["C1"] == customer_one()
    assert data["accounts"]["A1"] == account_one()
    assert data["transactions"]["T1"] == dict(
        transaction_id="T1",
        account_id="A1",
        amount_minor=1250,
        currency="PLN",
        transaction_type="credit",
        status="posted",
        occurred_at=datetime(2018, 1, 3, 10, 11, 12, tzinfo=UTC),
        description="Card payment",
    )


@given("a second source row claims customer C1")
def duplicate(case: Case) -> None:
    case.customer_rows = 3
    with sqlite_engine(case.settings).begin() as conn:
        row = dict(conn.execute(select(customers).where(customers.c.row_id == 1)).mappings().one())
        row.pop("row_id")
        conn.execute(customers.insert(), row | {"client_no": " c1 "})


@then("both C1 rows have duplicate evidence and their dependents are blocked")
def duplicate_evidence(case: Case) -> None:
    assert case.problems() == {
        ("customers", 1): ("C1", "rejected", "duplicate_id"),
        ("customers", 3): ("C1", "rejected", "duplicate_id"),
        ("accounts", 1): ("A1", "rejected", "blocked_parent"),
        ("transactions", 1): ("T1", "rejected", "blocked_parent"),
    }


@then(parsers.parse("the second portfolio remains complete and the first retains {survivors}"))
def survivors(case: Case, survivors: str) -> None:
    retained = {"none": 0, "customer": 1, "customer and account": 2}[survivors]
    data = case.snapshot()
    run = case.runs[-1]
    assert run["status"] == "completed_with_issues"
    for i, (name, prefix) in enumerate(
        [("customers", "C"), ("accounts", "A"), ("transactions", "T")]
    ):
        expected = {prefix + "2"}
        if i < retained:
            expected.add(prefix + "1")
        assert set(data[name]) == expected
        total = case.customer_rows if name == "customers" else 2
        assert run["counts"][name] == dict(
            source=total,
            inserted=len(expected),
            skipped=0,
            rejected=total - len(expected),
            conflicts=0,
        )


@then(parsers.parse("account A1 holds {minor:d} minor units"))
def balance(case: Case, minor: int) -> None:
    assert case.snapshot()["accounts"]["A1"]["balance_minor"] == minor


@when("the same records are migrated again")
def replay(case: Case) -> None:
    case.before = case.snapshot()
    assert all(len(rows) == 2 for rows in case.before.values())
    case.runs.append(migrate(case.settings, engine=case.engine))


@then("the original business values and both run entries are intact")
def preserved(case: Case) -> None:
    assert case.snapshot() == case.before
    with case.engine.connect() as conn:
        saved = history(conn)
    assert len(saved) == 2
    assert {r["run_id"]: r["counts"] for r in saved} == {
        r["run_id"]: r["counts"] for r in case.runs
    }


@given("the target already has C1 with a different surname")
def prior_customer(case: Case) -> None:
    with case.engine.begin() as conn:
        conn.execute(Customer.__table__.insert(), customer_one() | {"last_name": "Original"})


@then("the original C1 surname remains and its incoming dependents are blocked")
def preserved_customer(case: Case) -> None:
    data = case.snapshot()
    assert data["customers"]["C1"] == customer_one() | {"last_name": "Original"}
    assert set(data["accounts"]) == {"A2"} and set(data["transactions"]) == {"T2"}
    assert case.problems() == {
        ("customers", 1): ("C1", "conflicts", "target_conflict"),
        ("accounts", 1): ("A1", "rejected", "blocked_parent"),
        ("transactions", 1): ("T1", "rejected", "blocked_parent"),
    }


@given("the target already assigns number DEMO1 to account A9")
def prior_number(case: Case) -> None:
    with case.engine.begin() as conn:
        conn.execute(Customer.__table__.insert(), customer_one())
        conn.execute(Account.__table__.insert(), account_one() | {"account_id": "A9"})


@then("A9 keeps number DEMO1 and the incoming payment is blocked")
def preserved_number(case: Case) -> None:
    data = case.snapshot()
    assert data["accounts"]["A9"] == account_one() | {"account_id": "A9"}
    assert "A1" not in data["accounts"] and set(data["transactions"]) == {"T2"}
    assert case.problems() == {
        ("accounts", 1): ("A1", "conflicts", "number_conflict"),
        ("transactions", 1): ("T1", "rejected", "blocked_parent"),
    }


@given("the database will fail while accepting payments")
def payment_fault(case: Case) -> None:
    @event.listens_for(case.engine, "before_cursor_execute")
    def fail(
        conn: Connection, cursor, statement: str, parameters, context, executemany: bool
    ) -> None:
        if statement.startswith("INSERT INTO transactions"):
            assert set(conn.scalars(select(Account.account_id))) == {"A1", "A2"}
            case.fault_seen = True
            conn.exec_driver_sql("SELECT 1/0")


@then("the failed run remains with zero committed inserts")
def failed_history(case: Case) -> None:
    assert case.fault_seen
    with case.engine.connect() as conn:
        saved = history(conn, case.runs[-1]["run_id"])[0]
    assert saved["status"] == "failed" and "DataError" in saved["error"]
    assert all(c["inserted"] == 0 and c["uncommitted"] == 2 for c in saved["counts"].values())
