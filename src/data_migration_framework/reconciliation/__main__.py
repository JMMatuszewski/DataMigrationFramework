import argparse
import json
from uuid import UUID

from data_migration_framework.core.logging import configure_logging
from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine
from data_migration_framework.reporting.export import export, retrieve, save, summary

from .service import DEFAULT, reconcile

EXIT = {"PASS": 0, "FAIL": 1, "NOT_VERIFIED": 3, "ERROR": 4}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True, choices=["development", "test"])
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run")
    run.add_argument("--run-id", required=True, type=UUID)
    run.add_argument("--mapping", choices=["banking"], default="banking")
    run.add_argument("--scope", choices=["auto", "full", "source"], default="auto")
    show = sub.add_parser("show")
    show.add_argument("--id", required=True, type=UUID)
    args = parser.parse_args()
    settings = Settings(environment=args.target)
    log = configure_logging(settings)
    try:
        engine = postgres_engine(settings)
        if args.action == "run":
            report = reconcile(
                settings,
                args.run_id,
                scope=args.scope,
                mapping_path=DEFAULT.with_name(args.mapping + ".yaml"),
                engine=engine,
            )
            save(engine, report)
            log.info("reconciliation_id=%s persisted", report.reconciliation_id)
            folder = export(report, settings.reports_dir)
        else:
            report = retrieve(engine, args.id)
            folder = settings.reports_dir / str(report.run_id) / str(report.reconciliation_id)
        print(json.dumps(summary(report) | {"directory": str(folder)}))
        return EXIT[report.status]
    except LookupError:
        parser.error("Unknown run or report")
    except Exception as exc:
        log.error("reconciliation status=ERROR type=%s", type(exc).__name__)
        return EXIT["ERROR"]


if __name__ == "__main__":
    raise SystemExit(main())
