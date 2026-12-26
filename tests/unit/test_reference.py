import csv
from uuid import uuid4

import pytest

from data_migration_framework.etl.mapping import read_mapping
from data_migration_framework.reconciliation.__main__ import EXIT
from data_migration_framework.reconciliation.compare import evaluate
from data_migration_framework.reconciliation.financial import compare
from data_migration_framework.reconciliation.models import Report
from data_migration_framework.reporting.export import write_csv
from data_migration_framework.validation.integrity import violations
from data_migration_framework.validation.reference import assess, cents, interpret

pytestmark = pytest.mark.unit


def test_independent_reference():
    mapping, _ = read_mapping()
    raw = dict(
        row_id=1,
        client_no=" c1 ",
        full_name="Doe,  Mary Jane",
        mail="m@EXAMPLE.ORG",
        phone=" 1 ",
        birth_text="01/02/1990",
        nation=" pl ",
        state_code=" a ",
        created_text="02/01/2020",
    )
    row = assess({"customers": [raw], "accounts": [], "transactions": []}, mapping)["customers"][0]
    assert row.key == "C1" and row.normalized and not row.reasons
    assert row.values["date_of_birth"].isoformat() == "1990-02-01"
    assert row.values["first_name"] == "Mary Jane" and row.values["country"] == "PL"
    assert row.values["status"] == "active" and row.values["email"] == "m@example.org"
    raw.update(mail="bad", state_code="?", phone=None, birth_text="31/02/1990")
    invalid = assess(
        {"customers": [raw, raw | {"row_id": 2}], "accounts": [], "transactions": []}, mapping
    )
    assert all(
        set(r.reasons)
        == {"required", "invalid_date", "invalid_email", "duplicate_id", "invalid_customer_status"}
        for r in invalid["customers"]
    )
    for value, rule in [
        ("GBP", "currency"),
        ("31/02/2020", "date"),
        ("bad", "given"),
        ("x y", "identifier"),
    ]:
        with pytest.raises(ValueError):
            interpret(value, rule, mapping.maps)


def test_financial():
    assert cents("-92233720368547758.08") == -(2**63)
    assert cents("+90071992547409.93") == 9007199254740993
    assert cents("0") == 0
    for invalid in ("0.001", "1e3", "1,02", "NaN", "92233720368547758.08", "9" * 60):
        with pytest.raises(ValueError):
            cents(invalid)
    rows = dict(
        accounts=[dict(currency="PLN", balance_minor=0)],
        transactions=[
            dict(currency=c, amount_minor=v, transaction_type="debit" if v < 0 else "credit")
            for c, v in [("USD", -10), ("USD", 13), ("EUR", 25)]
        ],
    )
    result = {(r.currency, r.metric): r for r in compare(rows, dict(accounts=[], transactions=[]))}
    assert result["USD", "net_minor"].expected == 3
    assert result["USD", "debit_minor"].expected == -10
    assert result["EUR", "credit_minor"].difference == -25
    assert result["PLN", "balance_minor"].status == "FAIL"


def test_empty_and_status():
    mapping, _ = read_mapping()
    empty = {name: [] for name in mapping.order}
    run = dict(
        counts={
            name: dict(source=0, inserted=0, skipped=0, rejected=0, conflicts=0) for name in empty
        }
    )
    r = Report(
        run_id=uuid4(),
        target="test",
        source="test",
        source_hash="",
        mapping_hash="",
        migration=run,
        scope="full",
        snapshot="",
    )
    evaluate(r, empty, empty, mapping, [], True)
    assert r.status == "PASS" and r.statistics["total"]["eligible"] == 0
    broken = r.model_copy(deep=True)
    del broken.migration["counts"]["accounts"]["skipped"]
    evaluate(broken, empty, empty, mapping, [], True)
    assert broken.status == broken.checks["accounting"] == "FAIL"
    for status, expected in [("NOT_VERIFIED", 3), ("FAIL", 1), ("ERROR", 4)]:
        r.checks[status] = status
        r.summarize()
        assert EXIT[r.status] == expected


def test_csv(tmp_path):
    path = tmp_path / "proof.csv"
    values = ["=1", "  +1", "-2", "@example", "\tX", 'x,"y"\nline', -9, 9007199254740993]
    write_csv(path, ["a"], [{"a": v} for v in values])
    with path.open(encoding="utf-8-sig", newline="") as stream:
        assert [row["a"] for row in csv.DictReader(stream)] == [
            "'=1",
            "'  +1",
            "'-2",
            "'@example",
            "'\tX",
            values[5],
            "-9",
            "9007199254740993",
        ]


def test_target_integrity():
    from datetime import date

    a = dict(
        account_id="A",
        customer_id="MISSING",
        currency="PLN",
        account_type="checking",
        account_number="1",
        status="bad",
        created_on=date(2020, 1, 1),
    )
    tx = dict(
        transaction_id="T",
        account_id="A",
        currency="EUR",
        amount_minor=0,
        transaction_type="credit",
        status="posted",
    )
    errors = violations(dict(customers=[], accounts=[a, a], transactions=[tx]))
    assert {
        "currency_mismatch",
        "duplicate_number",
        "orphan",
        "invalid_status",
        "direction",
        "invalid_or_duplicate_id",
    } <= {e[2] for e in errors}
