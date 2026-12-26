import sqlite3
from contextlib import closing
from pathlib import Path

from data_migration_framework.database.legacy.models import tables


def extract(path: Path, batch_size: int) -> dict[str, list[dict]]:
    if batch_size < 1:
        raise ValueError("Batch size must be positive")
    result = {}
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        for table in tables:
            cursor = db.execute(f"SELECT * FROM {table.name} ORDER BY row_id")
            result[table.name] = []
            while batch := cursor.fetchmany(batch_size):
                result[table.name].extend(map(dict, batch))
    return result
