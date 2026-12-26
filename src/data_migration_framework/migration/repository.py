from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Connection, func, select, text

from data_migration_framework.database.target.models import Issue, Run

runs = Run.__table__
issues = Issue.__table__


class Busy(RuntimeError):
    """The target already has an active migration."""


def acquire(conn: Connection) -> None:
    # NullPool closes the session and releases this lock after the final audit write.
    if not conn.scalar(text("select pg_try_advisory_lock(1749235, 1)")):
        raise Busy("Target migration already running")
    conn.execute(
        runs.update()
        .where(runs.c.status == "running")
        .values(status="failed", finished=datetime.now(UTC), error="Interrupted before commit")
    )


def finish(conn: Connection, run_id: UUID, values: dict, details: list[dict]) -> None:
    if details:
        conn.execute(issues.insert(), [dict(run_id=run_id, **item) for item in details])
    conn.execute(runs.update().where(runs.c.run_id == run_id).values(**values))


def history(conn: Connection, run_id: UUID | None = None) -> list[dict]:
    query = select(runs).order_by(runs.c.started.desc())
    if run_id:
        query = query.where(runs.c.run_id == run_id)
    return [dict(row) for row in conn.execute(query).mappings()]


def reasons(conn: Connection, run_id: UUID) -> dict:
    query = (
        select(issues.c.code, func.count()).where(issues.c.run_id == run_id).group_by(issues.c.code)
    )
    return dict(conn.execute(query).all())
