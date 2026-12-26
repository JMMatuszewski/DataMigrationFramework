from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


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
