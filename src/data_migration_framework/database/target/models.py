from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Run(Base):
    __tablename__ = "migration_runs"
    run_id: Mapped[UUID] = mapped_column(primary_key=True)
    started: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    finished: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(BigInteger)
    source: Mapped[str]
    target: Mapped[str]
    mapping: Mapped[str]
    fingerprint: Mapped[str]
    status: Mapped[str]
    counts: Mapped[dict] = mapped_column(JSONB)
    error: Mapped[str | None]
    __table_args__ = (
        CheckConstraint(
            """status IN ('running','completed',
    'completed_with_issues','failed')""",
            name="run_status",
        ),
    )


class ReconciliationReport(Base):
    __tablename__ = "reconciliation_reports"
    reconciliation_id: Mapped[UUID] = mapped_column(primary_key=True)
    run_id: Mapped[UUID] = mapped_column(ForeignKey("migration_runs.run_id"), index=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    payload: Mapped[dict] = mapped_column(JSONB)


class Issue(Base):
    __tablename__ = "migration_issues"
    run_id: Mapped[UUID] = mapped_column(ForeignKey("migration_runs.run_id"), primary_key=True)
    entity: Mapped[str] = mapped_column(primary_key=True)
    row_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    business_id: Mapped[str | None]
    outcome: Mapped[str]
    code: Mapped[str] = mapped_column(index=True)
    message: Mapped[str]
    __table_args__ = (CheckConstraint("outcome IN ('rejected','conflicts')", name="issue_kind"),)


class Customer(Base):
    __tablename__ = "customers"
    customer_id: Mapped[str] = mapped_column(primary_key=True)
    first_name: Mapped[str]
    last_name: Mapped[str]
    email: Mapped[str]
    phone: Mapped[str]
    date_of_birth: Mapped[date]
    country: Mapped[str]
    status: Mapped[str]
    created_on: Mapped[date]
    accounts: Mapped[list["Account"]] = relationship(back_populates="customer")
    __table_args__ = (
        CheckConstraint("status in ('active','inactive')", name="customer_status"),
        CheckConstraint("date_of_birth < created_on", name="birth_before_creation"),
        CheckConstraint("email LIKE '_%@_%._%'", name="email_shape"),
    )


class Account(Base):
    __tablename__ = "accounts"
    account_id: Mapped[str] = mapped_column(primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), index=True)
    account_number: Mapped[str] = mapped_column(unique=True)
    account_type: Mapped[str]
    balance_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str]
    status: Mapped[str]
    created_on: Mapped[date]
    customer: Mapped[Customer] = relationship(back_populates="accounts")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="account")
    __table_args__ = (
        UniqueConstraint("account_id", "currency"),
        CheckConstraint("currency in ('PLN','EUR','USD')", name="currency_code"),
        CheckConstraint("status in ('active','closed')", name="account_status"),
        CheckConstraint("account_type in ('checking','savings')", name="account_kind"),
    )


class Transaction(Base):
    __tablename__ = "transactions"
    transaction_id: Mapped[str] = mapped_column(primary_key=True)
    account_id: Mapped[str] = mapped_column(index=True)
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str]
    transaction_type: Mapped[str]
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    description: Mapped[str]
    status: Mapped[str]
    account: Mapped[Account] = relationship(back_populates="transactions")
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_id", "currency"], ["accounts.account_id", "accounts.currency"]
        ),
        CheckConstraint("status in ('posted','pending')", name="transaction_status"),
        CheckConstraint(
            """(transaction_type='credit' AND amount_minor>0) OR
        (transaction_type='debit' AND amount_minor<0)""",
            name="signed_amount",
        ),
    )
