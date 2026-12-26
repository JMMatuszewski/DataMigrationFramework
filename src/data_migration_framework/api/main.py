"""Versioned, loopback-only synthetic data operations."""

import os
import re
import sqlite3
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import Engine, event, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from data_migration_framework.core.logging import configure_logging
from data_migration_framework.core.settings import Settings
from data_migration_framework.database.engines import postgres_engine, sqlite_engine
from data_migration_framework.database.legacy.storage import counts
from data_migration_framework.database.safety import ROOT, local_path
from data_migration_framework.database.target.models import (
    Account,
    Customer,
    Issue,
    Run,
    Transaction,
)
from data_migration_framework.database.target.models import ReconciliationReport as Saved
from data_migration_framework.etl.mapping import read_mapping
from data_migration_framework.generator import Config, generate
from data_migration_framework.migration.manager import migrate
from data_migration_framework.migration.repository import Busy
from data_migration_framework.reconciliation.models import Report
from data_migration_framework.reconciliation.service import reconcile, snapshot
from data_migration_framework.reporting.export import export, retrieve, save
from data_migration_framework.validation.reference import assess

from . import schemas as dto
from .evidence import evidence, features

Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
FILES = (
    "report.json",
    "summary.csv",
    "financial.csv",
    "checks.csv",
    "quality.csv",
    "discrepancies.csv",
)


def scoped_engine(s: Settings, schema: str | None) -> Engine:
    engine = postgres_engine(s)
    if s.environment in ("development", "demo"):
        if schema:
            raise ValueError("Unexpected testing schema")
        return engine
    if (
        not schema
        or not re.fullmatch("fixture_[a-f0-9]{32}", schema)
        or local_path(s).parent == ROOT / ".tmp/tests"
    ):
        raise ValueError("Disposable fixture required")

    @event.listens_for(engine, "engine_connect")
    def select_schema(conn):
        conn.exec_driver_sql(f"SET search_path TO {schema}")
        if (
            conn.scalar(text("select current_schema()")) != schema
            or conn.scalar(
                text(
                    "select pg_get_userbyid(nspowner) from pg_namespace"
                    " where nspname=current_schema()"
                )
            )
            != "dmf_test_migrator"
        ):
            raise ValueError("Invalid fixture")
        conn.commit()

    return engine


def create_app(
    settings: Settings | None = None, *, schema: str | None = None, read_only: bool = False
) -> FastAPI:
    s = settings or Settings()
    log = configure_logging(s)
    engine = scoped_engine(s, schema)
    path = local_path(s)
    root = path.parent / "reports" if s.environment == "test" else s.reports_dir.absolute()
    if root.resolve() != root or (
        s.environment in ("development", "demo") and not root.is_relative_to(ROOT / "reports")
    ):
        raise ValueError("Invalid reports directory")
    app = FastAPI(title=s.app_name, version=s.app_version)
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["127.0.0.1", "localhost", "api"]
        if s.environment == "demo"
        else ["127.0.0.1", "localhost", "testserver"],
    )
    router = APIRouter(prefix="/api/v1")

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.method == "POST":
            if read_only:
                return JSONResponse({"detail": "Read-only demonstration"}, 403)
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return JSONResponse({"detail": "JSON required"}, 415)
        try:
            return await call_next(request)
        except Exception as exc:
            log.error("operation=api failure=%s", type(exc).__name__)
            if isinstance(exc, Busy):
                return JSONResponse({"detail": "Operation in progress"}, 409)
            if isinstance(exc, (SQLAlchemyError, sqlite3.Error, OSError)):
                return JSONResponse({"detail": "Storage unavailable"}, 503)
            return JSONResponse({"detail": "Execution error"}, 500)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        return JSONResponse(
            {"detail": "Invalid request. Check field types, limits and identifiers."}, 422
        )

    def exclusive() -> Iterator[None]:
        # Separate session lock serializes API writers across processes.
        with engine.connect() as conn:
            if not conn.scalar(text("select pg_try_advisory_lock(1749235, 2)")):
                raise Busy
            yield

    writer = [Depends(exclusive)]

    def rows(query) -> list[dict]:
        with engine.connect() as conn:
            return [dict(row) for row in conn.execute(query).mappings()]

    @router.get("/source/summary")
    def source() -> dict[str, int]:
        if not path.exists():
            return dict(customers=0, accounts=0, transactions=0)
        with sqlite_engine(s).connect() as conn:
            return counts(conn)

    @router.get("/target/summary")
    def target() -> dict[str, int]:
        with engine.connect() as conn:
            return {
                t.__tablename__: conn.scalar(select(func.count()).select_from(t))
                for t in (Customer, Account, Transaction)
            }

    @router.get("/health")
    def health() -> dto.Health:
        target()
        source()
        return dto.Health(
            environment=s.environment,
            read_only=read_only,
            postgres="healthy",
            sqlite="ready" if path.exists() else "missing",
        )

    @router.get("/migrations", response_model=list[dto.RunInfo])
    def runs(
        limit: Limit = 20,
        offset: Offset = 0,
        status: Literal["completed", "completed_with_issues", "failed", "running"] | None = None,
    ):
        q = select(Run.__table__).order_by(Run.started.desc(), Run.run_id)
        if status:
            q = q.where(Run.status == status)
        return rows(q.limit(limit).offset(offset))

    @router.get("/migrations/{run_id}", response_model=dto.RunInfo)
    def run(run_id: UUID):
        result = rows(select(Run.__table__).where(Run.run_id == run_id))
        if not result:
            raise HTTPException(404, "Unknown migration")
        return result[0]

    @router.get("/migrations/{run_id}/issues", response_model=list[dto.IssueInfo])
    def issues(
        run_id: UUID,
        limit: Limit = 50,
        offset: Offset = 0,
        entity: Literal["accounts", "customers", "transactions"] | None = None,
        outcome: Literal["conflicts", "rejected"] | None = None,
    ):
        run(run_id)
        q = (
            select(Issue.__table__)
            .where(Issue.run_id == run_id)
            .order_by(Issue.entity, Issue.row_id)
        )
        if entity:
            q = q.where(Issue.entity == entity)
        if outcome:
            q = q.where(Issue.outcome == outcome)
        return rows(q.limit(limit).offset(offset))

    @router.get("/reconciliations", response_model=list[dto.ReportInfo])
    def reports(limit: Limit = 20, offset: Offset = 0, run_id: UUID | None = None):
        q = select(
            Saved.reconciliation_id,
            Saved.run_id,
            Saved.created,
            Saved.payload["status"].astext.label("status"),
        ).order_by(Saved.created.desc(), Saved.reconciliation_id)
        if run_id:
            q = q.where(Saved.run_id == run_id)
        return rows(q.limit(limit).offset(offset))

    @router.get("/overview")
    def overview() -> dto.Overview:
        return dto.Overview(
            source=source(),
            target=target(),
            migration=next(iter(runs(1)), None),
            reconciliation=next(iter(reports(1)), None),
        )

    @router.post(
        "/source/generate", dependencies=writer, status_code=201, response_model=dto.Generated
    )
    def create(body: dto.Generation):
        if body.accounts < body.customers:
            raise HTTPException(422, "Every customer needs an account")
        with engine.connect() as lock:
            if not lock.scalar(text("select pg_try_advisory_lock(1749235, 1)")):
                raise Busy
            if path.exists():
                if not body.confirm_replace:
                    raise HTTPException(409, "Confirm source replacement")
                source()
            if any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-journal", "-shm")):
                raise HTTPException(409, "Source in use")
            path.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=path.parent) as tmp:
                candidate = Path(tmp) / "new.sqlite3"
                result = generate(
                    s, Config(**body.model_dump(exclude={"confirm_replace"})), candidate
                )
                if body.confirm_replace:
                    candidate.replace(path)
                else:
                    # Exclusive creation even when another process created the file meanwhile.
                    try:
                        os.link(candidate, path)
                    except FileExistsError:
                        raise HTTPException(409, "Source exists") from None
                return result.model_dump()

    @router.get("/validation", dependencies=writer)
    def validate() -> dict[str, dict[str, int]]:
        if not path.exists():
            raise HTTPException(409, "Generate a source first")
        records = assess(snapshot(path)[0], read_mapping()[0])
        return {
            name: dict(source=len(items), invalid_or_blocked=sum(bool(i.reasons) for i in items))
            for name, items in records.items()
        }

    @router.post("/migrations", dependencies=writer, status_code=201, response_model=dto.RunInfo)
    def execute(body: dto.Migration):
        if not path.exists():
            raise HTTPException(409, "Generate a source first")
        result = migrate(s, batch_size=body.batch_size, engine=engine)
        if result["status"] == "failed":
            raise HTTPException(500, f"Migration failed: {result['run_id']}")
        return result

    @router.post("/reconciliations", dependencies=writer, status_code=201)
    def compare(body: dto.Reconciliation) -> Report:
        run(body.run_id)
        if not path.exists():
            raise HTTPException(409, "Source missing")
        with engine.connect() as lock:
            if not lock.scalar(text("select pg_try_advisory_lock(1749235, 1)")):
                raise Busy
            report = reconcile(s, body.run_id, engine=engine)
            save(engine, report)
            try:
                export(report, root)
            except (OSError, ValueError):
                raise HTTPException(
                    503, f"Report {report.reconciliation_id} saved but export failed"
                ) from None
            return report

    @router.get("/reconciliations/{report_id}")
    def detail(report_id: UUID) -> Report:
        try:
            return retrieve(engine, report_id)
        except LookupError:
            raise HTTPException(404, "Unknown report") from None

    def artifacts(report_id: UUID) -> dict[str, Path]:
        folder = root / str(detail(report_id).run_id) / str(report_id)
        return {
            name: p
            for name in FILES
            if (p := folder / name).resolve() == p and p.is_file() and p.stat().st_nlink == 1
        }

    @router.get("/reports/{report_id}/files")
    def files(report_id: UUID) -> list[str]:
        return list(artifacts(report_id))

    @router.get("/reports/{report_id}/files/{filename}", response_class=FileResponse)
    def download(report_id: UUID, filename: str):
        available = artifacts(report_id)
        if filename not in available:
            raise HTTPException(404, "Artifact unavailable")
        return FileResponse(available[filename], filename=filename)

    @router.get("/testing/bdd/results")
    def results() -> dto.Evidence:
        return evidence(root / "tests/bdd-results.xml")

    router.get("/testing/bdd/features")(features)
    app.include_router(router)
    return app


def configured() -> FastAPI:
    return create_app(
        schema=os.getenv("DMF_FIXTURE"), read_only=os.getenv("DMF_READ_ONLY", "0") != "0"
    )
