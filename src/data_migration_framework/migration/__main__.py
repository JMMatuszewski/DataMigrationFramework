import argparse
import json
import sqlite3
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from data_migration_framework.core.logging import configure_logging
from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.etl.mapping import DEFAULT

from .manager import migrate
from .repository import Busy, history, reasons


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("run", "history", "show", "rejections"))
    parser.add_argument("--target", required=True, choices=("development", "test"))
    parser.add_argument("--mapping", choices=("banking",), default="banking")
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--run-id", type=UUID)
    args = parser.parse_args()
    settings = Settings(environment=args.target)
    log = configure_logging(settings)
    try:
        if args.action == "run":
            result = migrate(
                settings,
                mapping_path=DEFAULT.with_name(args.mapping + ".yaml"),
                batch_size=args.batch_size,
            )
            print(json.dumps(result, default=str))
            return int(result["status"] == "failed")
        if args.action != "history" and not args.run_id:
            parser.error("--run-id is required")
        with postgres_engine(settings).connect() as conn:
            rows = history(conn, args.run_id)
            if args.run_id and not rows:
                parser.error("Unknown run ID")
            result = rows if args.action == "history" else rows[0]
            if args.action == "rejections":
                result = reasons(conn, args.run_id)
            print(json.dumps(result, default=str))
        return 0
    except Busy as exc:
        log.warning("%s", exc)
        return 3
    except (OSError, ValueError, SQLAlchemyError, sqlite3.Error) as exc:
        log.error("Check source, mapping and PostgreSQL availability: %s", type(exc).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
