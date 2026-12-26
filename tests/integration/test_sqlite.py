from collections import Counter
from tempfile import TemporaryDirectory

import pytest
from sqlalchemy import inspect, select

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import sqlite_engine
from data_migration_framework.database.legacy.models import tables
from data_migration_framework.database.legacy.storage import counts, initialize
from data_migration_framework.database.safety import ROOT, local_path
from data_migration_framework.generator import Config, generate

pytestmark = pytest.mark.integration


def test_cli_roundtrip_and_refusal(monkeypatch, capsys):
    import json
    import sys

    from data_migration_framework.database.__main__ import main

    root = ROOT / ".tmp/tests"
    assert root.resolve() == root
    root.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=root) as folder:
        path = local_path(Settings(environment="test"), ROOT / folder / "cli.db")

        def run(action, *args):
            argv = ["database", action, "--target", "test", "--output", str(path), *args]
            monkeypatch.setattr(sys, "argv", argv)
            main()
            return capsys.readouterr().out

        run("init")
        summary = json.loads(
            run(
                "generate",
                "--customers",
                "1",
                "--accounts",
                "1",
                "--transactions",
                "0",
                "--rate",
                "0",
                "--currencies",
                "EUR",
            )
        )
        assert summary["actual"] == {"customers": 1, "accounts": 1, "transactions": 0}
        assert summary["corrupted"] == 0
        with pytest.raises(SystemExit) as exc:
            run("generate")
        assert exc.value.code == 2
        assert "Existing data preserved" in capsys.readouterr().err
        assert "'transactions': 0" in run("source")
        assert local_path(Settings(environment="test"), path) == path


def test_generator_schema_isolation_and_overwrite():
    s = Settings(environment="test")
    root = ROOT / ".tmp/tests"
    assert root.resolve() == root
    root.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=root) as folder:
        path = local_path(s, ROOT / folder / "legacy.db")
        initialize(s, path)
        config = Config(customers=100, accounts=120, transactions=180, rate="0.25")
        result = generate(s, config, path)
        assert (
            result.actual == result.requested == dict(customers=100, accounts=120, transactions=180)
        )
        assert result.corrupted == 100
        assert result.by_category == Counter(c.category for c in result.changes)
        assert result.by_entity == Counter(c.entity for c in result.changes)
        assert len(result.by_category) == 11
        with pytest.raises(ValueError, match="preserved"):
            generate(s, config, path)
        with sqlite_engine(s, path).connect() as conn:
            assert counts(conn) == result.actual
            data = {}
            for t in tables:
                assert inspect(conn).get_pk_constraint(t.name)["constrained_columns"] == ["row_id"]
                data[t.name] = conn.execute(select(t).order_by(t.c.row_id)).mappings().all()
            for c in result.changes:
                assert data[c.entity][c.row_id - 1][c.field] == c.after
            ids = {r["client_no"] for r in data["customers"]}
            assert len(ids) < 100
            assert any(r["mail"] == "invalid" for r in data["customers"])
            assert any(r["balance_text"] == "12.x" for r in data["accounts"])
            assert any(r["client_no"] not in ids for r in data["accounts"])
            assert any(r["acct_no"] == "missing" for r in data["transactions"])
        assert local_path(s, path) == path
