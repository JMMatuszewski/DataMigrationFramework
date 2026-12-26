import csv
import json
from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then, when

from data_migration_framework.database.engines import sqlite_engine
from data_migration_framework.reconciliation.models import Report
from data_migration_framework.reporting.export import export, retrieve, save

from .support import Case, payment, portfolio

scenarios(
    "features/reconciliation.feature", "features/financial.feature", "features/reporting.feature"
)


@when(parsers.parse("the destination has a {change}"))
def destination(case: Case, change: str) -> None:
    sql = {
        "missing payment": "DELETE FROM transactions WHERE transaction_id='T1'",
        "new payment": """INSERT INTO transactions SELECT 'T9',account_id,amount_minor,currency,
        transaction_type,occurred_at,description,status
        FROM transactions WHERE transaction_id='T1'""",
        "replaced payment": "UPDATE transactions SET transaction_id='T9' WHERE transaction_id='T1'",
        "changed phone": "UPDATE customers SET phone='PRIVATE-999' WHERE customer_id='C1'",
    }
    with case.alter_fixture() as conn:
        assert conn.exec_driver_sql(sql[change]).rowcount == 1


@then(parsers.parse("the missing and unexpected payments are {missing} and {extra}"))
def population(report: Report, missing: str, extra: str) -> None:
    assert report.status == report.checks["population"] == "FAIL"
    rows = [d for d in report.discrepancies if d.check == "population"]
    assert all(d.entity == "transactions" for d in rows)
    assert {d.expected for d in rows if d.expected} == ({missing} - {"none"})
    assert {d.actual for d in rows if d.actual} == ({extra} - {"none"})
    stat = report.statistics["transactions"]
    assert stat["target"] == 2 + (extra != "none") - (missing != "none")
    assert stat["missing"] == int(missing != "none") and stat["unexpected"] == int(extra != "none")


@then("the C1 phone mismatch is redacted")
def masked(report: Report) -> None:
    assert report.status == "FAIL"
    (difference,) = report.discrepancies
    assert (difference.check, difference.business_id, difference.field) == ("fields", "C1", "phone")
    assert difference.expected == difference.actual == "[redacted]"
    assert "PRIVATE-999" not in report.model_dump_json()


@when("the audit claims four customer inserts")
def audit_count(case: Case) -> None:
    with case.alter_fixture() as conn:
        conn.exec_driver_sql("""UPDATE migration_runs SET counts=
            jsonb_set(counts,'{customers,inserted}','4')""")


@then("the customer accounting discrepancy shows 2 expected and 4 recorded")
def audit_difference(report: Report) -> None:
    assert report.status == report.checks["accounting"] == "FAIL"
    assert any(
        (d.entity, d.field, d.expected, d.actual) == ("customers", "accepted", 2, 4)
        for d in report.discrepancies
    )


@when(parsers.parse("the payment rejection evidence is {defect}"))
def evidence(case: Case, defect: str) -> None:
    sql = {
        "missing": "DELETE FROM migration_issues",
        "incorrect": "UPDATE migration_issues SET code='invalid_money'",
    }
    with case.alter_fixture() as conn:
        assert conn.exec_driver_sql(sql[defect] + " WHERE business_id='T1'").rowcount == 1


@then("rejection verification fails for T1 with expected reason orphan")
def bad_evidence(report: Report) -> None:
    assert report.status == report.checks["rejections"] == "FAIL"
    assert any(
        (d.business_id, d.field, d.expected) == ("T1", "reason", "orphan")
        for d in report.discrepancies
    )


@when(parsers.parse("the {kind} changes after migration"))
def fingerprint(case: Case, kind: str) -> None:
    if kind == "source":
        with sqlite_engine(case.settings).begin() as conn:
            conn.exec_driver_sql("UPDATE customers SET phone='CHANGED' WHERE row_id=1")
    else:
        assert kind == "mapping"
        copy = case.directory / case.mapping.name
        copy.write_bytes(case.mapping.read_bytes() + b"\n# changed version\n")
        case.mapping = copy


@then(parsers.parse("the {kind} fingerprint and historical comparison remain unverified"))
def incomplete(report: Report, kind: str) -> None:
    assert report.status == report.checks[kind + "_fingerprint"] == "NOT_VERIFIED"
    assert report.checks["fields"] == report.checks["financial"] == "NOT_VERIFIED"
    assert report.historical_snapshot == "NOT_VERIFIED" and not report.financial


@given("a USD portfolio with two credits and a debit")
def dollars(case: Case) -> None:
    portfolio(case, 3, "USD", "2.50", "1.00")
    with sqlite_engine(case.settings).begin() as conn:
        payment(conn, 4, 3, "USD", "2.00")
        payment(conn, 5, 3, "USD", "-1.00")


@then("the exact amounts in minor units are")
def financial_table(report: Report, datatable: list[list[str]]) -> None:
    assert report.status == "PASS" and len(report.financial) == 15
    assert datatable[0] == ["currency", "balance", "credits", "debits", "net", "payments"]
    metrics = ["balance_minor", "credit_minor", "debit_minor", "net_minor", "transaction_count"]
    for currency, *values in datatable[1:]:
        expected = dict(zip(metrics, map(int, values), strict=True))
        items = [r for r in report.financial if r.currency == currency]
        assert {r.metric: r.actual for r in items} == expected
        assert {r.metric: r.expected for r in items} == expected
        assert all(r.difference == 0 and r.status == "PASS" for r in items)


@when(parsers.parse("{record} increases by one minor unit"))
def increment(case: Case, record: str) -> None:
    sql = {
        "A1": "UPDATE accounts SET balance_minor=balance_minor+1 WHERE account_id='A1'",
        "T1": "UPDATE transactions SET amount_minor=amount_minor+1 WHERE transaction_id='T1'",
    }
    with case.alter_fixture() as conn:
        assert conn.exec_driver_sql(sql[record]).rowcount == 1


@then(parsers.parse("the {metric} discrepancy for {record} is one PLN minor unit"))
def penny(report: Report, metric: str, record: str) -> None:
    assert report.status == report.checks["financial"] == "FAIL"
    (field,) = [d for d in report.discrepancies if d.check == "fields"]
    assert (field.business_id, field.field) == (record, metric)
    assert field.actual == field.expected + 1
    assert {
        (f.currency, f.metric, f.difference) for f in report.financial if f.status == "FAIL"
    } == (
        {("PLN", "balance_minor", 1)}
        if record == "A1"
        else {("PLN", "credit_minor", 1), ("PLN", "net_minor", 1)}
    )


@when("two USD credits are offset by opposite minor units")
def offset(case: Case) -> None:
    with case.alter_fixture() as conn:
        assert (
            conn.exec_driver_sql("""UPDATE transactions SET amount_minor=amount_minor+
            CASE transaction_id WHEN 'T3' THEN 1 ELSE -1 END
            WHERE transaction_id in ('T3','T4')""").rowcount
            == 2
        )


@then("USD financial totals agree but both credit amounts fail comparison")
def cancellation(report: Report) -> None:
    assert report.status == report.checks["fields"] == "FAIL"
    assert report.checks["financial"] == "PASS"
    assert {(d.business_id, d.field, d.expected, d.actual) for d in report.discrepancies} == {
        ("T3", "amount_minor", 100, 101),
        ("T4", "amount_minor", 200, 199),
    }


@when("the reconciliation is saved and exported", target_fixture="folder")
def save_report(case: Case, report: Report) -> Path:
    save(case.engine, report)
    return export(report, case.directory)


@then("the stored and exported evidence agrees for the selected run")
def persisted(case: Case, report: Report, folder: Path) -> None:
    saved = retrieve(case.engine, report.reconciliation_id)
    assert saved.run_id == case.runs[-1]["run_id"]
    payload = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    assert saved.model_dump(mode="json") == payload == report.model_dump(mode="json")
    assert payload["quality"]["transactions"]["recorded_orphan"] == 1
    with (folder / "summary.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = {r["entity"]: r for r in csv.DictReader(stream)}
    assert rows["total"]["matched"] == "5" and rows["transactions"]["recorded_rejected"] == "1"
    with (folder / "financial.csv").open(encoding="utf-8-sig", newline="") as stream:
        assert {
            r["currency"]: r["actual"] for r in csv.DictReader(stream) if r["metric"] == "net_minor"
        } == {"PLN": "0", "EUR": "-325", "USD": "0"}


@then("the exact historical target snapshot remains unverified")
def limitation(report: Report) -> None:
    assert report.historical_snapshot == "NOT_VERIFIED"
    assert any("pre-run snapshot" in note for note in report.limitations)
