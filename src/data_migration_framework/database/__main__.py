"""Local database commands."""

import argparse
from pathlib import Path

from psycopg import Error
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from data_migration_framework.core.logging import configure_logging
from data_migration_framework.core.settings import Settings

from .bootstrap import provision
from .engines import postgres_engine, sqlite_engine
from .legacy.storage import counts, initialize
from .safety import verify


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=["bootstrap", "check", "init", "source", "target", "generate"]
    )
    parser.add_argument("--target", choices=["development", "test"], required=True)
    parser.add_argument("--output", type=Path)
    for name in ("customers", "accounts", "transactions", "seed"):
        parser.add_argument("--" + name, type=int)
    for name in (
        "rate",
        "currencies",
        "account_types",
        "transaction_types",
        "customer_statuses",
        "account_statuses",
        "transaction_statuses",
    ):
        parser.add_argument("--" + name.replace("_", "-"))
    args = vars(parser.parse_args())
    action = args.pop("action")
    s = Settings(environment=args.pop("target"))
    path = args.pop("output")
    log = configure_logging(s)
    try:
        if action == "bootstrap":
            provision(s)
        elif action == "init":
            initialize(s, path)
        elif action == "source":
            with sqlite_engine(s, path).connect() as conn:
                print(counts(conn))
        elif action == "generate":
            from data_migration_framework.generator import Config, generate

            options = {
                k: v.split(",") if isinstance(v, str) and k != "rate" else v
                for k, v in args.items()
                if v is not None
            }
            print(generate(s, Config(**options), path).model_dump_json(exclude={"changes"}))
        else:
            with postgres_engine(s).connect() as conn:
                verify(conn, s, "runtime")
                print(conn.execute(text("SELECT current_database(),current_user,version()")).one())
                if action == "target":
                    print(counts(conn))
        log.info("action=%s environment=%s complete", action, s.environment)
    except (SQLAlchemyError, Error) as exc:
        parser.error(
            f"{type(exc).__name__}: check service health, role credentials and migration revision"
        )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
