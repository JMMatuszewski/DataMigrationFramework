import csv
from pathlib import Path
from uuid import UUID

from sqlalchemy import Engine, select

from data_migration_framework.database.safety import ROOT
from data_migration_framework.database.target.models import ReconciliationReport
from data_migration_framework.reconciliation.models import Difference, Financial, Report

TABLE = ReconciliationReport.__table__


def save(engine: Engine, report: Report) -> None:
    with engine.begin() as conn:
        conn.execute(
            TABLE.insert().values(
                reconciliation_id=report.reconciliation_id,
                run_id=report.run_id,
                created=report.created,
                payload=report.model_dump(mode="json"),
            )
        )


def retrieve(engine: Engine, report_id: UUID) -> Report:
    with engine.connect() as conn:
        data = conn.scalar(select(TABLE.c.payload).where(TABLE.c.reconciliation_id == report_id))
    if not data:
        raise LookupError("Unknown reconciliation")
    return Report.model_validate(data)


def cell(value: object) -> object:
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\r", "\n", "\t"))
    ):
        return "'" + value
    return value


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: cell(v) for k, v in row.items()})


def export(report: Report, root: Path) -> Path:
    base = root.resolve()
    if not any(base.is_relative_to(ROOT / name) for name in ("reports", ".tmp/tests")):
        raise ValueError("Choose a local reports directory")
    folder = (base / str(report.run_id) / str(report.reconciliation_id)).resolve()
    if not folder.is_relative_to(base):
        raise ValueError("Report path escaped root")
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    summary = [dict(entity=k, **v) for k, v in report.statistics.items()]
    write_csv(folder / "summary.csv", list(summary[0]), summary)
    write_csv(
        folder / "checks.csv",
        ["check", "status"],
        [{"check": k, "status": v} for k, v in report.checks.items()],
    )
    write_csv(
        folder / "discrepancies.csv",
        list(Difference.model_fields),
        [d.model_dump() for d in report.discrepancies],
    )
    write_csv(
        folder / "financial.csv",
        list(Financial.model_fields),
        [f.model_dump() for f in report.financial],
    )
    write_csv(
        folder / "quality.csv",
        ["entity", "category", "count"],
        [
            dict(entity=e, category=k, count=n)
            for e, v in report.quality.items()
            for k, n in v.items()
        ],
    )
    return folder


def summary(report: Report) -> dict:
    counts = {
        name: report.discrepancy_counts.get(name, 0)
        for name in ("fields", "financial", "rejections", "population", "integrity", "accounting")
    }
    result = report.model_dump(
        mode="json",
        include={
            "run_id",
            "reconciliation_id",
            "status",
            "checks",
            "statistics",
            "discrepancy_counts",
            "duration_ms",
            "limitations",
            "scope",
            "historical_snapshot",
        },
    )
    result["discrepancy_counts"] = counts
    return result
