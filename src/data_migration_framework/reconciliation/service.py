import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns
from uuid import UUID

from sqlalchemy import Engine, select

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.database.safety import ROOT, local_path, verify
from data_migration_framework.database.target.models import (
    Account,
    Customer,
    Issue,
    Run,
    Transaction,
)
from data_migration_framework.etl.mapping import DEFAULT, read_mapping
from data_migration_framework.validation.reference import KEYS

from .compare import evaluate
from .models import Report, Scope


def snapshot(path: Path) -> tuple[dict, str]:
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        source = {
            name: [dict(row) for row in db.execute(f"SELECT * FROM {name} ORDER BY row_id")]
            for name in KEYS
        }
        if Path(str(path) + "-wal").exists():
            raise ValueError("File fingerprint requires a standalone SQLite database")
        return source, sha256(path.read_bytes()).hexdigest()


def reconcile(
    settings: Settings,
    run_id: UUID,
    *,
    scope: Scope = "auto",
    mapping_path: Path = DEFAULT,
    engine: Engine | None = None,
) -> Report:
    start = perf_counter_ns()
    created = datetime.now(UTC)
    path = local_path(settings)
    source, digest = snapshot(path)
    engine = engine or postgres_engine(settings)
    with engine.begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        verify(conn, settings, "runtime")
        runs = [
            dict(row)
            for row in conn.execute(select(Run.__table__).order_by(Run.started)).mappings()
        ]
        run = next((r for r in runs if r["run_id"] == run_id), None)
        if run is None:
            raise LookupError("Unknown migration run")
        evidence = [
            dict(r)
            for r in conn.execute(
                select(Issue.__table__)
                .where(Issue.run_id == run_id)
                .order_by(Issue.entity, Issue.row_id)
            ).mappings()
        ]
        target = {}
        for model in (Customer, Account, Transaction):
            table = model.__table__
            target[table.name] = [
                dict(row)
                for row in conn.execute(
                    select(table).order_by(*table.primary_key.columns)
                ).mappings()
            ]
    version = mapping_path.name + ":" + sha256(mapping_path.read_bytes()).hexdigest()
    same_source = digest == run["fingerprint"]
    same_mapping = version == run["mapping"]
    mapping = None
    if same_mapping:
        mapping, version = read_mapping(mapping_path)
        same_mapping = version == run["mapping"]
    complete = run["status"] in ("completed", "completed_with_issues")
    mixed = any(
        r["fingerprint"] != digest or r["mapping"] != version
        for r in runs
        if r["status"] in ("completed", "completed_with_issues")
    )
    resolved = ("source" if mixed else "full") if scope == "auto" else scope
    report = Report(
        run_id=run_id,
        created=created,
        source=str(path.relative_to(ROOT)),
        target=engine.url.database,
        source_hash=digest,
        mapping_hash=version,
        snapshot=sha256(repr(target).encode()).hexdigest(),
        scope=resolved,
        migration={k: v for k, v in run.items() if k not in ("error", "run_id")},
    )
    report.limitations.append(
        "Current target only. No pre-run snapshot proves the exact insert/skip split."
    )
    if any(r["started"] > run["started"] for r in runs):
        report.limitations.append(
            "Later migration activity exists. This is not a historical target snapshot."
        )
    if resolved == "source":
        report.limitations.append(
            "Keys absent from this source are outside the comparison population."
        )
    for name, ok in (
        ("source_fingerprint", same_source),
        ("mapping_fingerprint", same_mapping),
        ("completed_run", complete),
    ):
        report.checks[name] = "PASS" if ok else "NOT_VERIFIED"
        if not ok:
            report.limitations.append(f"{name} unavailable or changed. Historical replay withheld.")
    evaluate(report, source, target, mapping, evidence, complete and same_mapping and same_source)
    # Insert-only history can disprove a second insertion of the same accepted keys.
    # This check is conditional on the earlier evidence, never a reconstructed snapshot.
    if same_source and same_mapping and complete:
        for earlier in runs:
            if (
                earlier["started"] >= run["started"]
                or earlier["fingerprint"] != digest
                or earlier["mapping"] != version
                or earlier["status"] not in ("completed", "completed_with_issues")
            ):
                continue
            if any(row.get("conflicts") != 0 for row in earlier["counts"].values()):
                continue
            for name in KEYS:
                stat = report.statistics[name]
                prior = earlier["counts"].get(name, {})
                if (
                    prior.get("source") == stat["source"]
                    and prior.get("rejected") == stat["expected_rejected"]
                    and stat["recorded_inserted"]
                ):
                    report.fail(
                        "accounting",
                        name,
                        "Reinserted keys contradict prior insert-only history",
                        field="inserted",
                        expected=0,
                        actual=stat["recorded_inserted"],
                    )
            break
        report.summarize()
    report.duration_ms = (perf_counter_ns() - start) // 1_000_000
    return report
