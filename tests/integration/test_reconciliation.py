import csv
import json
import re
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest
from sqlalchemy import text

from data_migration_framework.database.engines import postgres_engine, sqlite_engine
from data_migration_framework.database.safety import local_path, verify
from data_migration_framework.etl.mapping import DEFAULT
from data_migration_framework.generator import Config, generate
from data_migration_framework.migration.manager import migrate
from data_migration_framework.reconciliation import __main__ as cli
from data_migration_framework.reconciliation.service import reconcile
from data_migration_framework.reporting.export import export, retrieve, save

pytestmark = pytest.mark.integration


@contextmanager
def mutate(isolated):
    s, engine = isolated
    with engine.connect() as c:
        verify(c, s, "runtime")
        name = c.scalar(text("select current_schema()"))
    if s.environment != "test" or not re.fullmatch("fixture_[a-f0-9]{32}", name):
        raise ValueError("Disposable fixture required")
    with postgres_engine(s, "migrator").begin() as c:
        verify(c, s, "migrator")
        c.exec_driver_sql(f"SET LOCAL search_path TO {name}")
        assert c.scalar(text("select current_schema()")) == name
        yield c


def prepare(isolated, invalid=False):
    s, engine = isolated
    generate(s, Config(customers=3, accounts=3, transactions=3, currencies=("PLN",), rate=0))
    with sqlite_engine(s).begin() as conn:
        for i in range(3):
            conn.execute(
                text("""UPDATE transactions SET acct_no=:ref, amount_text='123.45',
                direction='credit' WHERE row_id=:i"""),
                dict(ref=f"A{i:08}", i=i + 1),
            )
        if invalid:
            conn.execute(text("UPDATE customers SET client_no=' c0000000 ' WHERE row_id=3"))
            conn.execute(text("UPDATE transactions SET amount_text='bad' WHERE row_id=1"))
    return migrate(s, engine=engine)["run_id"]


def test_clean_replay_export_and_history(isolated):
    s, engine = isolated
    first = prepare(isolated)
    second = migrate(s, engine=engine)["run_id"]
    for run in (first, second):
        r = reconcile(s, run, engine=engine)
        assert r.status == "PASS" and r.statistics["total"]["matched"] == 9
        assert r.historical_snapshot == "NOT_VERIFIED"
        assert r.statistics["total"]["recorded_skipped"] == (9 if run == second else 0)
        save(engine, r)
        folder = export(r, local_path(s).parent)
        payload = json.loads((folder / "report.json").read_text())
        assert retrieve(engine, r.reconciliation_id).model_dump(mode="json") == payload
        with (folder / "financial.csv").open(encoding="utf-8-sig") as file:
            data = list(csv.DictReader(file))
            assert len(data) == 15
            assert (
                next(
                    x["actual"]
                    for x in data
                    if x["currency"] == "PLN" and x["metric"] == "net_minor"
                )
                == "37035"
            )
        assert len(list(folder.glob("*.csv"))) == 5
    with mutate(isolated) as c:
        c.execute(
            text("""UPDATE migration_runs SET counts=jsonb_set(
            jsonb_set(counts,'{customers,inserted}','1'),'{customers,skipped}','2')
            WHERE run_id=:run"""),
            {"run": second},
        )
    assert reconcile(s, second, engine=engine).checks["accounting"] == "FAIL"


def test_correct_rejections_and_tampering(isolated):
    s, engine = isolated
    run = prepare(isolated, True)
    r = reconcile(s, run, engine=engine)
    assert r.status == "PASS" and r.statistics["total"]["expected_rejected"] == 6
    assert r.quality["customers"]["detected_duplicate_id"] == 2
    with mutate(isolated) as c:
        c.exec_driver_sql("""UPDATE migration_issues SET code='blocked_parent'
            WHERE entity='transactions' AND row_id=1""")
    assert reconcile(s, run, engine=engine).status == "PASS"
    with mutate(isolated) as c:
        c.exec_driver_sql("DELETE FROM migration_issues WHERE entity='customers' AND row_id=1")
        c.exec_driver_sql("UPDATE migration_issues SET code='bogus' WHERE entity='accounts'")
        c.exec_driver_sql("""INSERT INTO migration_issues
            SELECT run_id,'customers',2,'C0000001','rejected','required','wrong'
            FROM migration_runs""")
        c.exec_driver_sql("""INSERT INTO migration_issues
            SELECT run_id,'customers',999,'X','rejected','required','wrong' FROM migration_runs""")
        c.exec_driver_sql(
            """UPDATE migration_runs SET counts=jsonb_set(counts,'{customers,inserted}','12')"""
        )
    r = reconcile(s, run, engine=engine)
    assert r.status == "FAIL" and r.checks["accounting"] == r.checks["rejections"] == "FAIL"
    assert {1, 2, 999} <= {d.row_id for d in r.discrepancies if d.check == "rejections"}


def test_equal_counts_missing_and_unexpected(isolated):
    s, engine = isolated
    run = prepare(isolated)
    with mutate(isolated) as c:
        c.exec_driver_sql(
            "UPDATE transactions SET transaction_id='EXTRA' WHERE transaction_id='T0000000000'"
        )
    r = reconcile(s, run, engine=engine)
    assert r.status == "FAIL"
    assert r.statistics["total"]["unexpected"] == r.statistics["total"]["missing"] == 1
    assert r.checks["financial"] == "FAIL"
    assert (
        reconcile(s, run, scope="source", engine=engine).statistics["total"]["outside_scope"] == 1
    )
    with mutate(isolated) as c:
        for table in ("transactions", "accounts", "customers"):
            c.exec_driver_sql(f"DELETE FROM {table}")
    assert reconcile(s, run, engine=engine).statistics["total"]["missing"] == 9


def test_cancelled_amounts_and_masking(isolated):
    s, engine = isolated
    run = prepare(isolated)
    with mutate(isolated) as c:
        c.exec_driver_sql("""UPDATE transactions SET amount_minor=amount_minor+
            CASE transaction_id WHEN 'T0000000000' THEN 1 WHEN 'T0000000001' THEN -1 ELSE 0 END""")
        c.exec_driver_sql(
            "UPDATE customers SET phone='sensitive-value' WHERE customer_id='C0000000'"
        )
    report = reconcile(s, run, engine=engine)
    assert report.status == "FAIL" and report.checks["financial"] == "PASS"
    assert report.discrepancy_counts == {"fields": 3}
    assert "sensitive-value" not in report.model_dump_json()
    with mutate(isolated) as c:
        c.exec_driver_sql(
            "UPDATE accounts SET balance_minor=balance_minor-1 WHERE account_id='A00000000'"
        )
        c.exec_driver_sql(
            "UPDATE transactions SET amount_minor=amount_minor+1 WHERE transaction_id='T0000000002'"
        )
    report = reconcile(s, run, engine=engine)
    assert {r.metric: r.difference for r in report.financial if r.status == "FAIL"} == {
        "balance_minor": -1,
        "net_minor": 1,
        "credit_minor": 1,
    }


def test_changed_inputs_and_conflicts(isolated):
    s, engine = isolated
    run = prepare(isolated)
    other = local_path(s).parent / DEFAULT.name
    other.write_bytes(DEFAULT.read_bytes() + b"\n")
    report = reconcile(s, run, engine=engine, mapping_path=other)
    assert report.status == report.checks["mapping_fingerprint"] == "NOT_VERIFIED"
    with sqlite_engine(s).begin() as c:
        c.exec_driver_sql("UPDATE customers SET phone='another' WHERE row_id=2")
    report = reconcile(s, run, engine=engine)
    assert report.status == report.checks["source_fingerprint"] == "NOT_VERIFIED"
    assert not report.financial
    second = migrate(s, engine=engine)
    r = reconcile(s, second["run_id"], engine=engine)
    assert r.checks["historical_conflicts"] == "NOT_VERIFIED"
    assert r.statistics["total"]["recorded_conflicts"] == 1


def test_cli(isolated, monkeypatch, capsys):
    s, engine = isolated
    run = prepare(isolated)
    monkeypatch.setattr(cli, "postgres_engine", lambda _: engine)
    monkeypatch.setenv("DMF_TEST_LEGACY_PATH", str(local_path(s)))
    monkeypatch.setenv("DMF_REPORTS_DIR", str(local_path(s).parent))

    def call(*args):
        monkeypatch.setattr(sys, "argv", ["reconciliation", "--target", "test", *args])
        status = cli.main()
        return status, capsys.readouterr().out

    code, out = call("run", "--run-id", str(run))
    assert code == 0
    data = json.loads(out)
    assert Path(data["directory"]).is_dir()
    assert call("show", "--id", data["reconciliation_id"])[0] == 0
    with mutate(isolated) as c:
        c.exec_driver_sql("DELETE FROM transactions")
    assert call("run", "--run-id", str(run))[0] == 1
    with sqlite_engine(s).begin() as c:
        c.exec_driver_sql("UPDATE customers SET nation='US' WHERE row_id=1")
        c.exec_driver_sql("UPDATE customers SET phone='changed' WHERE row_id=1")
    assert call("run", "--run-id", str(run))[0] == 3
    with pytest.raises(SystemExit) as exc:
        call("show", "--id", "invalid")
    assert exc.value.code == 2
    monkeypatch.setenv("DMF_TEST_LEGACY_PATH", str(local_path(s).parent / "absent.db"))
    assert call("run", "--run-id", str(run))[0] == 4
