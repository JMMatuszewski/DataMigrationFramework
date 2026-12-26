"""Append-only reconciliation evidence."""

from alembic import op
from sqlalchemy import text

revision = "0003_reports"
down_revision = "0002_history"


def upgrade() -> None:
    op.execute("""CREATE TABLE reconciliation_reports (
        reconciliation_id uuid PRIMARY KEY,
        run_id uuid NOT NULL REFERENCES migration_runs(run_id),
        created timestamptz NOT NULL,
        payload jsonb NOT NULL)""")
    op.create_index("ix_reconciliation_reports_run_id", "reconciliation_reports", ["run_id"])
    role = {"dmf_dev": "dmf_dev", "dmf_test": "dmf_test"}[op.get_bind().engine.url.database]
    op.execute(f"GRANT SELECT, INSERT ON reconciliation_reports TO {role}")


def downgrade() -> None:
    if not op.get_bind().scalar(
        text("""SELECT current_database()='dmf_test'
        AND current_user='dmf_test_migrator' AND current_schema() ~ '^fixture_[0-9a-f]{32}$'
        AND current_setting('search_path')=current_schema()""")
    ):
        raise ValueError("Only disposable test schemas can be downgraded")
    op.drop_table("reconciliation_reports")
