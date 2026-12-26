from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

type Status = Literal["PASS", "FAIL", "NOT_VERIFIED", "ERROR"]
type Scope = Literal["auto", "full", "source"]


class Difference(BaseModel):
    check: str
    entity: str
    row_id: int | None = None
    business_id: str | None = None
    field: str = ""
    expected: str | int | None = None
    actual: str | int | None = None
    severity: str = "error"
    message: str


class Financial(BaseModel):
    currency: str
    metric: str
    expected: int
    actual: int
    difference: int
    expected_count: int
    actual_count: int
    status: Status


class Report(BaseModel):
    schema_version: str = "1.0"
    synthetic: bool = True
    reconciliation_id: UUID = Field(default_factory=uuid4)
    run_id: UUID
    created: datetime = Field(default_factory=lambda: datetime.now(UTC))
    duration_ms: int = 0
    source: str
    target: str
    source_hash: str
    mapping_hash: str
    snapshot: str
    migration: dict
    scope: Scope
    status: Status = "NOT_VERIFIED"
    checks: dict[str, Status] = Field(default_factory=dict)
    statistics: dict[str, dict[str, int]] = Field(default_factory=dict)
    quality: dict[str, dict[str, int]] = Field(default_factory=dict)
    financial: list[Financial] = Field(default_factory=list)
    discrepancies: list[Difference] = Field(default_factory=list)
    discrepancy_counts: dict[str, int] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    historical_snapshot: Status = "NOT_VERIFIED"

    def fail(self, check: str, entity: str, message: str, **details) -> None:
        self.checks[check] = "FAIL"
        self.discrepancies.append(
            Difference(check=check, entity=entity, message=message, **details)
        )
        self.discrepancy_counts[check] = self.discrepancy_counts.get(check, 0) + 1

    def summarize(self) -> None:
        values = self.checks.values()
        self.status = next(
            (v for v in ("ERROR", "FAIL", "NOT_VERIFIED") if v in values),
            "PASS" if self.checks else "NOT_VERIFIED",
        )
