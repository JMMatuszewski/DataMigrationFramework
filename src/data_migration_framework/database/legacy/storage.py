from pathlib import Path

from sqlalchemy import Connection, func, inspect, select

from data_migration_framework.core.settings import Settings

from ..engines import sqlite_engine
from .models import metadata, tables


def initialize(s: Settings, output: Path | None = None) -> None:
    with sqlite_engine(s, output, initialize=True).begin() as conn:
        inspector = inspect(conn)
        if not inspector.get_table_names():
            metadata.create_all(conn)
        elif set(inspector.get_table_names()) != set(metadata.tables) or any(
            [c["name"] for c in inspector.get_columns(t.name)] != list(t.columns.keys())
            for t in tables
        ):
            raise ValueError("Existing SQLite schema differs from the legacy schema")


def counts(conn: Connection) -> dict[str, int]:
    return {t.name: conn.scalar(select(func.count()).select_from(t)) for t in tables}
