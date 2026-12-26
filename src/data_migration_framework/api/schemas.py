from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class Input(BaseModel, extra="forbid"):
    pass


class Generation(Input):
    customers: int = Field(1000, ge=1, le=10000, strict=True)
    accounts: int = Field(1500, ge=1, le=20000, strict=True)
    transactions: int = Field(10000, ge=0, le=100000, strict=True)
    seed: int = Field(42, ge=0, le=2147483647, strict=True)
    rate: Decimal = Field(Decimal("0.05"), ge=0, le=1, decimal_places=6)
    confirm_replace: bool = Field(False, strict=True)


class Generated(BaseModel):
    actual: dict[str, int]
    seed: int
    corrupted: int
    by_entity: dict[str, int]
    by_category: dict[str, int]
    seconds: float


class Migration(Input):
    mapping: Literal["banking"] = "banking"
    batch_size: int = Field(500, ge=1, le=5000, strict=True)


class Reconciliation(Input):
    run_id: UUID


class RunInfo(BaseModel):
    run_id: UUID
    started: datetime
    finished: datetime | None
    duration_ms: int | None
    mapping: str
    fingerprint: str
    status: str
    counts: dict[str, dict[str, int]]
    error: str | None


class ReportInfo(BaseModel):
    run_id: UUID
    reconciliation_id: UUID
    created: datetime
    status: str


class IssueInfo(BaseModel):
    entity: str
    row_id: int
    business_id: str | None
    outcome: str
    code: str
    message: str


class Health(BaseModel):
    environment: str
    read_only: bool
    postgres: str
    sqlite: str


class Overview(BaseModel):
    source: dict[str, int]
    target: dict[str, int]
    migration: RunInfo | None
    reconciliation: ReportInfo | None


class Evidence(BaseModel):
    state: str
    modified: datetime | None = None
    duration: str | None = None
    totals: dict[str, int] | None = None
    cases: list[dict[str, str]] = Field(default_factory=list)
