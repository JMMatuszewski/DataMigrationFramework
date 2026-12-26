from pathlib import Path

from sqlalchemy import URL, Connection, text

from data_migration_framework.core.settings import Settings

ROOT = Path(__file__).resolve().parents[3]


def local_path(s: Settings, output: Path | None = None) -> Path:
    if s.environment == "demo" and (
        ROOT != Path("/app")
        or s.legacy_path != ROOT / "data/legacy.sqlite3"
        or s.reports_dir != ROOT / "reports"
    ):
        raise ValueError("Invalid demo paths")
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
    if s.environment == "demo":
        return demo_endpoint(s, role)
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


def verify(
    conn: Connection, s: Settings, role: str, *, bootstrap: bool = False, control: bool = False
) -> None:
    url = endpoint(s, role)
    if control:
        if s.environment != "demo" or role != "admin" or bootstrap:
            raise ValueError("Demo admin only")
        url = url.set(database="postgres")
    if bootstrap:
        if s.environment != "demo" or role == "runtime":
            raise ValueError("Demo provisioning only")
        url = url.set(database="dmf_dev")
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


def demo_endpoint(s: Settings, role: str) -> URL:
    identity = (s.postgres_host, s.postgres_port, s.postgres_db, s.postgres_user)
    if identity != ("demo-db", 5432, "dmf_demo", "dmf_demo"):
        raise ValueError("Invalid demo endpoint")
    passwords = {
        "runtime": s.postgres_password,
        "migrator": s.migrator_password,
        "admin": s.admin_password,
    }
    password = passwords.get(role)
    if not password or not password.get_secret_value().strip():
        raise ValueError("Missing demo credential")
    if role != "runtime" and (None in passwords.values() or len(set(passwords.values())) != 3):
        raise ValueError("Distinct provisioning credentials required")
    name = "dmf_demo" if role == "runtime" else "dmf_demo_" + role
    return URL.create(
        "postgresql+psycopg", name, password.get_secret_value(), "demo-db", 5432, "dmf_demo"
    )
