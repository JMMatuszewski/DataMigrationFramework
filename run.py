"""Run the two local services with one interpreter."""

import argparse
import subprocess

from data_migration_framework.launcher import services


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--read-only", action="store_true")
    parser.add_argument("--check", action="store_true", help="Stop after readiness checks")
    args = parser.parse_args()
    try:
        with services(read_only=args.read_only) as (api, ui, children):
            print(
                f"Dashboard {ui}\nAPI {api}\nSwagger {api}/docs\nHealth {api}/api/v1/health",
                flush=True,
            )
            while not args.check:
                for child in children:
                    try:
                        child.wait(timeout=0.5)
                    except TimeoutError:
                        continue
                    except subprocess.TimeoutExpired:
                        continue
                    raise RuntimeError("Service stopped")
    except KeyboardInterrupt:
        print("Stopped local services")
    except Exception as exc:
        raise SystemExit(
            f"Service failure ({type(exc).__name__}). Check ports, settings and database health."
        ) from None


if __name__ == "__main__":
    main()
