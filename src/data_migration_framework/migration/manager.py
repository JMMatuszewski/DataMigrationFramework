import logging
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns
from uuid import uuid4

from sqlalchemy import Engine

from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.database.safety import ROOT, local_path, verify
from data_migration_framework.etl.extraction import extract
from data_migration_framework.etl.loading import initial_counts, load
from data_migration_framework.etl.mapping import DEFAULT, read_mapping

from .repository import acquire, finish, runs


def migrate(
    settings: Settings,
    *,
    mapping_path: Path = DEFAULT,
    batch_size: int = 500,
    engine: Engine | None = None,
) -> dict:
    mapping, version = read_mapping(mapping_path)
    path = local_path(settings)
    started = datetime.now(UTC)
    start = perf_counter_ns()
    run_id = uuid4()
    engine = engine or postgres_engine(settings)
    with engine.connect() as conn:
        with conn.begin():
            verify(conn, settings, "runtime")
            acquire(conn)
            counts = {}
            run = dict(
                run_id=run_id,
                started=started,
                status="running",
                counts=counts,
                source=str(path.relative_to(ROOT)),
                target=engine.url.database,
                mapping=version,
                fingerprint=sha256(path.read_bytes()).hexdigest(),
            )
            conn.execute(runs.insert(), run)
        details = []

        def outcome(status: str, error: str | None = None) -> dict:
            return dict(
                status=status,
                finished=datetime.now(UTC),
                counts=counts,
                error=error,
                duration_ms=(perf_counter_ns() - start) // 1_000_000,
            )

        try:
            rows = extract(path, batch_size)
            counts = initial_counts(rows)
            if sha256(path.read_bytes()).hexdigest() != run["fingerprint"]:
                raise RuntimeError("Source changed during extraction")
            with conn.begin():
                load(conn, rows, mapping, batch_size, counts, details)
                final = outcome("completed_with_issues" if details else "completed")
                finish(conn, run_id, final, details)
        except Exception as exc:
            if conn.invalidated:
                raise
            for totals in counts.values():
                totals["inserted"] = 0
                totals["uncommitted"] = totals["source"] - sum(
                    totals[k] for k in ("skipped", "rejected", "conflicts")
                )
            error = type(exc).__name__
            stage = "load" if counts else "extraction"
            final = outcome("failed", f"{error} during {stage}. No business inserts committed.")
            with conn.begin():
                finish(conn, run_id, final, details)
        logging.getLogger(__name__).info("run=%s status=%s", run_id, final["status"])
        return run | final
