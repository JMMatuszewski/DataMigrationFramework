"""Initial target business tables."""

from alembic import op
from sqlalchemy import text

revision = "0001_banking"
down_revision = None


def upgrade() -> None:
    op.execute("""CREATE TABLE customers (
        customer_id varchar PRIMARY KEY, first_name varchar NOT NULL,last_name varchar NOT NULL,
        email varchar NOT NULL,phone varchar NOT NULL,date_of_birth date NOT NULL,
        country varchar NOT NULL,status varchar NOT NULL,created_on date NOT NULL,
        CONSTRAINT customer_status CHECK(status in ('active','inactive')),
        CONSTRAINT birth_before_creation CHECK(date_of_birth < created_on),
        CONSTRAINT email_shape CHECK(email LIKE '_%@_%._%'))""")
    op.execute("""CREATE TABLE accounts (
        account_id varchar PRIMARY KEY,customer_id varchar NOT NULL REFERENCES customers,
        account_number varchar NOT NULL UNIQUE,account_type varchar NOT NULL,
        balance_minor bigint NOT NULL,currency varchar NOT NULL,status varchar NOT NULL,
        created_on date NOT NULL, UNIQUE(account_id,currency),
        CONSTRAINT currency_code CHECK(currency in ('PLN','EUR','USD')),
        CONSTRAINT account_status CHECK(status in ('active','closed')),
        CONSTRAINT account_kind CHECK(account_type in ('checking','savings')))""")
    op.execute("""CREATE TABLE transactions (
        transaction_id varchar PRIMARY KEY,account_id varchar NOT NULL,amount_minor bigint NOT NULL,
        currency varchar NOT NULL,transaction_type varchar NOT NULL,
        occurred_at timestamptz NOT NULL,
        description varchar NOT NULL,status varchar NOT NULL,
        FOREIGN KEY(account_id,currency) REFERENCES accounts(account_id,currency),
        CONSTRAINT transaction_status CHECK(status in ('posted','pending')),
        CONSTRAINT signed_amount CHECK((transaction_type='credit' AND amount_minor>0)
        OR (transaction_type='debit' AND amount_minor<0)))""")
    for table, column in [
        ("accounts", "customer_id"),
        ("transactions", "account_id"),
        ("transactions", "occurred_at"),
    ]:
        op.create_index(f"ix_{table}_{column}", table, [column])
    role = {"dmf_dev": "dmf_dev", "dmf_test": "dmf_test"}[op.get_bind().engine.url.database]
    op.execute(f"GRANT SELECT, INSERT ON customers,accounts,transactions TO {role}")


def downgrade() -> None:
    conn = op.get_bind()
    if (
        conn.execute(
            text("""SELECT current_database()='dmf_test'
        AND current_user='dmf_test_migrator' AND current_schema() ~ '^fixture_[0-9a-f]{32}$'
        AND current_setting('search_path')=current_schema()""")
        ).scalar_one()
        is not True
    ):
        raise ValueError("Downgrade restricted to a disposable test fixture")
    for name in ("transactions", "accounts", "customers"):
        op.drop_table(name)
