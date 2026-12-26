from decimal import Decimal

import pytest

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.safety import ROOT, endpoint, local_path
from data_migration_framework.generator import Config, build, money

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "kwargs",
    [
        {"customers": 0},
        {"accounts": 999},
        {"transactions": -1},
        {"rate": -1},
        {"rate": "1.01"},
        {"currencies": ["BTC"]},
        {"transaction_types": []},
    ],
)
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        Config(**kwargs)


@pytest.mark.parametrize("n", [100, 1000, 10000])
def test_clean_reproducible_relationships(n):
    config = Config(customers=n, accounts=n + 5, transactions=n, rate=0)
    rows, changes = build(config)
    assert (rows, changes) == build(config)
    assert not changes
    assert list(map(len, rows.values())) == [n, n + 5, n]
    assert {a["client_no"] for a in rows["accounts"]} == {c["client_no"] for c in rows["customers"]}
    currencies = {a["acct_no"]: a["ccy"] for a in rows["accounts"]}
    for t in rows["transactions"]:
        assert currencies[t["acct_no"]] == t["ccy"]
        assert (Decimal(t["amount_text"]) > 0) == (t["direction"] == "credit")
    assert money(9007199254740993) == "90071992547409.93"


def test_direct_changes_only():
    config = Config(customers=20, accounts=30, transactions=50, rate="0.57")
    rows, changes = build(config)
    clean, _ = build(config.model_copy(update={"rate": Decimal(0)}))
    assert (rows, changes) == build(config)
    assert len({(c.entity, c.row_id) for c in changes}) == len(changes) == 57
    for c in changes:
        record = rows[c.entity][c.row_id - 1]
        assert record[c.field] == c.after != c.before
        record[c.field] = c.before
    assert rows == clean


def test_full_corruption_without_duplicate_donor():
    _, changes = build(Config(customers=1, accounts=1, transactions=0, rate=1))
    assert len(changes) == 2


def test_unsafe_endpoints(monkeypatch):
    for key in ("admin", "postgres", "migrator", "test_admin", "test_postgres", "test_migrator"):
        monkeypatch.setenv("DMF_" + key.upper() + "_PASSWORD", key)
    s = Settings(environment="test")
    assert endpoint(s).port == 5434
    for field, value in [
        ("test_postgres_port", 5555),
        ("test_postgres_host", "localhost"),
        ("test_postgres_db", "other_test"),
        ("test_postgres_user", "postgres"),
        ("test_postgres_password", s.postgres_password),
    ]:
        with pytest.raises(ValueError):
            endpoint(s.model_copy(update={field: value}))
    with pytest.raises(ValueError):
        local_path(s, ROOT / "data/legacy.sqlite3")
