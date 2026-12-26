from datetime import UTC, date, datetime

import pytest
import yaml

from data_migration_framework.etl.loading import check_counts
from data_migration_framework.etl.mapping import DEFAULT, Mapping, read_mapping
from data_migration_framework.etl.transformation import REGISTRY, Invalid, money, transform
from data_migration_framework.etl.validation import duplicates, validate
from data_migration_framework.generator import Config, build

pytestmark = pytest.mark.unit


def test_mapping_validation(tmp_path):
    path = tmp_path / "mapping.yaml"
    for content in ("[", "!!python/object/apply:os.system ['bad']", "{}", "order: bad"):
        path.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError, match="Invalid banking"):
            read_mapping(path)
    config = yaml.safe_load(DEFAULT.read_bytes())
    for change in (
        lambda c: c["fields"]["customers"].pop("phone"),
        lambda c: c["fields"]["accounts"].update(currency=["ccy", "eval"]),
        lambda c: c["fields"]["transactions"].update(amount_minor=["amount_text", "text"]),
        lambda c: c["maps"]["customer_status"].update(A="fake"),
        lambda c: c["maps"].pop("account_type"),
        lambda c: c["order"].reverse(),
    ):
        import copy

        changed = copy.deepcopy(config)
        change(changed)
        with pytest.raises(ValueError):
            Mapping.model_validate(changed)


def test_canonical_record():
    mapping, _ = read_mapping()
    rows, _ = build(Config(customers=1, accounts=1, transactions=1, rate=0))
    row = rows["customers"][0] | dict(
        client_no="  ab-2 ",
        nation=" pl ",
        full_name=" Doe,  Ada  May ",
        birth_text="01/02/1980",
        mail=" Ada@EXAMPLE.ORG ",
        state_code=" i ",
    )
    customer = transform(row, mapping.fields["customers"], mapping.maps)
    assert customer == dict(
        customer_id="AB-2",
        country="PL",
        first_name="Ada May",
        last_name="Doe",
        date_of_birth=date(1980, 2, 1),
        email="Ada@example.org",
        status="inactive",
        phone=row["phone"],
        created_on=date(2018, 1, 1),
    )
    assert REGISTRY["timestamp"]("01/02/2020 10:11:12") == datetime(
        2020, 2, 1, 10, 11, 12, tzinfo=UTC
    )
    assert REGISTRY["text"](" a    b ") == "a b"
    assert REGISTRY["currency"]("eur") == "EUR"
    assert duplicates([{"k": x} for x in (" abc", "ABC", "def", None, None)], "k") == {"ABC"}
    with pytest.raises(RuntimeError):
        check_counts({"customers": dict(source=1, inserted=0, rejected=0, skipped=0, conflicts=0)})


def test_money():
    assert money("-92233720368547758.08") == -(2**63)
    assert money("+92233720368547758.07") == 2**63 - 1
    assert money("0.29") == 29
    assert money("-1.2") == -120
    for value in (
        "92233720368547758.08",
        "-92233720368547758.09",
        "9" * 40,
        "0.001",
        "1,23",
        "NaN",
        "Inf",
        "1e5",
        "1.",
        ".2",
        "1 000",
        "--2",
    ):
        with pytest.raises(Invalid):
            money(value)


@pytest.mark.parametrize(
    ("rule", "value"),
    [
        ("date", "1/1/2000"),
        ("date", "29/02/2001"),
        ("timestamp", "01/02/2022 24:00:00"),
        ("identifier", "a b"),
        ("currency", "BTC"),
        ("given", "single"),
        ("email", "invalid"),
    ],
)
def test_bad_transforms(rule, value):
    with pytest.raises(Invalid):
        REGISTRY[rule](value)


def test_business_rules():
    today = date(2020, 1, 1)
    owner = dict(created_on=today, currency="USD")
    parents = {"customers": {"C": owner}, "accounts": {"A": owner}}
    ids = {"customers": {"C", "X"}, "accounts": {"A"}}
    account = dict(customer_id="C", created_on=today)
    txn = dict(
        account_id="A",
        amount_minor=-1,
        transaction_type="debit",
        currency="USD",
        occurred_at=datetime(2021, 1, 1, tzinfo=UTC),
    )
    validate("transactions", txn, parents, ids)
    for entity, row, code in [
        ("customers", dict(date_of_birth=today, created_on=today), "birth_order"),
        ("accounts", account | dict(customer_id="X"), "blocked_parent"),
        ("accounts", account | dict(customer_id="unknown"), "orphan"),
        ("accounts", account | dict(created_on=date(2018, 1, 1)), "opening_order"),
        ("transactions", txn | dict(currency="EUR"), "currency_mismatch"),
        ("transactions", txn | dict(occurred_at=datetime(2019, 1, 1, tzinfo=UTC)), "booking_order"),
        ("transactions", txn | dict(amount_minor=0), "direction"),
        ("transactions", txn | dict(amount_minor=1), "direction"),
    ]:
        with pytest.raises(Invalid) as exc:
            validate(entity, row, parents, ids)
        assert exc.value.code == code
