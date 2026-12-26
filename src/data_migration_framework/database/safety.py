from pathlib import Path

from sqlalchemy import URL, Connection, text

from data_migration_framework.core.settings import Settings

ROOT = Path(__file__).resolve().parents[3]


def local_path(s: Settings, output: Path | None = None) -> Path:
    test = s.environment == "test"
    base = ROOT / (".tmp/tests" if test else "data")
    path = (output or (s.test_legacy_path if test else s.legacy_path)).resolve()
    if (
        not path.is_relative_to(base)
        or path.suffix not in {".sqlite3", ".db", ".sqlite"}
        or (path.exists() and path.stat().st_nlink != 1)
    ):
        raise ValueError(f"Expected an unlinked SQLite file below {base}")
    return path


def endpoint(s: Settings, role: str = "runtime") -> URL:
    if s.environment not in ("development", "test") or role not in ("runtime", "admin", "migrator"):
        raise ValueError("Invalid environment or role")
    secrets = []
    for prefix, db, port in [("", "dmf_dev", 5433), ("test_", "dmf_test", 5434)]:
        actual = tuple(getattr(s, prefix + "postgres_" + k) for k in ("host", "port", "db", "user"))
        if actual != ("127.0.0.1", port, db, db):
            raise ValueError("Endpoint outside Compose allowlist")
        secrets.extend(
            getattr(s, prefix + k + "_password") for k in ("admin", "postgres", "migrator")
        )
    if any(not x or not x.get_secret_value().strip() for x in secrets) or len(set(secrets)) != 6:
        raise ValueError("Configure six distinct local passwords")
    test = s.environment == "test"
    name = "dmf_test" if test else "dmf_dev"
    user = name if role == "runtime" else name + "_" + role
    key = "postgres" if role == "runtime" else role
    password = getattr(s, ("test_" if test else "") + key + "_password")
    return URL.create(
        "postgresql+psycopg",
        user,
        password.get_secret_value(),
        "127.0.0.1",
        5434 if test else 5433,
        name,
    )


def verify(conn: Connection, s: Settings, role: str) -> None:
    url = endpoint(s, role)
    row = conn.execute(
        text("""SELECT current_database(),current_user,session_user,
    rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls,inet_server_port()
    FROM pg_roles WHERE rolname=current_user""")
    ).one()
    if conn.engine.url != url or tuple(row) != (
        url.database,
        url.username,
        url.username,
        *([role == "admin"] * 5),
        5432,
    ):
        raise ValueError("Unexpected live identity or privileges")
