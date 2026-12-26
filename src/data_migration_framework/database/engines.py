from pathlib import Path

from sqlalchemy import URL, Connection, Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from data_migration_framework.core.settings import Settings

from .safety import endpoint, local_path, verify


def sqlite_engine(s: Settings, output: Path | None = None, *, initialize: bool = False) -> Engine:
    path = local_path(s, output)
    if initialize:
        path.parent.mkdir(parents=True, exist_ok=True)
    elif not path.is_file():
        raise FileNotFoundError("Initialize the legacy database first")
    return create_engine(URL.create("sqlite", database=str(path)), poolclass=NullPool)


def postgres_engine(s: Settings, role: str = "runtime", *, bootstrap: bool = False) -> Engine:
    url = endpoint(s, role)
    if bootstrap:
        if s.environment != "demo" or role not in ("admin", "migrator"):
            raise ValueError("Demo provisioning only")
        url = url.set(database="dmf_dev")
    engine = create_engine(
        url,
        poolclass=NullPool,
        hide_parameters=True,
        connect_args={"connect_timeout": 5, "options": "-c search_path=public"},
    )

    @event.listens_for(engine, "engine_connect")
    def check(conn: Connection) -> None:
        verify(conn, s, role, bootstrap=bootstrap)
        conn.rollback()

    return engine


def sessions(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine, expire_on_commit=False)
