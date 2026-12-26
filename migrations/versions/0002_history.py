"""Atomic migration outcomes and row diagnostics."""

from alembic import op
from sqlalchemy import text

revision = "0002_history"
down_revision = "0001_banking"


def upgrade() -> None:
    op.execute("""CREATE TABLE migration_runs(
        run_id uuid PRIMARY KEY, started timestamptz NOT NULL, finished timestamptz,
        duration_ms bigint, source varchar NOT NULL, target varchar NOT NULL,
        mapping varchar NOT NULL, fingerprint varchar NOT NULL, status varchar NOT NULL,
        counts jsonb NOT NULL, error varchar,
        CONSTRAINT run_status CHECK(status IN
        ('running','completed','completed_with_issues','failed')))""")
    op.execute("""CREATE TABLE migration_issues(
        run_id uuid REFERENCES migration_runs, entity varchar, row_id bigint,
        business_id varchar, outcome varchar NOT NULL, code varchar NOT NULL,
        message varchar NOT NULL, PRIMARY KEY(run_id,entity,row_id),
        CONSTRAINT issue_kind CHECK(outcome IN ('rejected','conflicts')))""")
    op.create_index("ix_migration_runs_started", "migration_runs", ["started"])
    op.create_index("ix_migration_issues_code", "migration_issues", ["code"])
    role = {"dmf_dev": "dmf_dev", "dmf_test": "dmf_test"}[op.get_bind().engine.url.database]
    op.execute(f"GRANT SELECT, INSERT ON migration_runs,migration_issues TO {role}")
    op.execute(f"""GRANT UPDATE(finished,duration_ms,status,counts,error)
                   ON migration_runs TO {role}""")


def downgrade() -> None:
    if not op.get_bind().scalar(
        text("""SELECT current_database()='dmf_test'
        AND current_user='dmf_test_migrator' AND current_schema() ~ '^fixture_[0-9a-f]{32}$'
        AND current_setting('search_path')=current_schema()""")
    ):
        raise ValueError("Only disposable test schemas can be downgraded")
    op.drop_table("migration_issues")
    op.drop_table("migration_runs")
