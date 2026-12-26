# Data Migration & Validation Framework

DataMigrationFramework is a local educational portfolio demo using synthetic data only. It has no affiliation or integration with any bank. Aim for a demonstrable MVP in 3–5 hours of assisted work. This is a planning target. Preserve correctness and disclose unfinished requirements if the estimate slips.

## Scope and stack

Phase I pins the project to CPython 3.13. The original 3.12 fallback would require a packaging change. Use email-validator for address validation and pytest-playwright for browser tests.

Use Windows, PyCharm, uv with locked dependencies, standard CPython 3.13 (3.12 fallback), Git and a src layout. Use SQLAlchemy 2 with SQLite for permissive legacy data and PostgreSQL via psycopg for constrained targets and persistent history. Alembic versions PostgreSQL. Use Pydantic and Pydantic Settings for contracts and configuration, Faker for generation, PyYAML for mappings and Pandas for tabular presentation. Keep money out of floating-point paths.

FastAPI and Uvicorn expose versioned operations with OpenAPI. Streamlit uses HTTPX exclusively to reach the API. Bind host services to localhost. No authentication or production use. Provide Dockerfile, Docker Compose and GitHub Actions for reproducible execution and CI. Release preparation stays local unless approved.

## Demonstration contract

1. Generate 100, 1,000 or 10,000 customers with one or more accounts each and zero or more transactions per account before corruption. Seed all random sources, pin dependencies and use a fixed date reference and stable IDs. Identical inputs reproduce ordered business rows. Require explicit confirmation before replacing source data. Generation leaves the target intact.
2. Accept 0–100 percent direct corruption across all rows. Select floor(total rows × percent / 100) distinct rows deterministically. Cycle through applicable defects including invalid email, missing values, duplicate business IDs, invalid dates, unsupported currency, unknown status, orphan references and malformed amounts. Track injected defects separately from resulting rejections. Duplicate groups and dependents can increase rejection counts.
3. Execute a full ordered extract, transform, validate and insert-only load. Support PLN, EUR and USD. Use Decimal and exact integer minor units. Preserve relationships and reject invalid rows with identifiers and reasons. Follow the [architecture](docs/ARCHITECTURE.md) for normative classification, retry and transaction rules.
4. Independently compare eligible records with persisted target data, including field differences and per-currency totals. Show discrepancies even when counts agree. Persist actual reports and expose JSON and CSV downloads. Repeating unchanged valid input inserts zero rows. Changed existing values produce conflicts. No updates, deletes, CDC or incremental sync in the migration.
5. Demonstrate generation, execution, validation, history and exports through the API and dashboard. Display actual BDD outcomes or clearly indicate unavailable results.

## Quality gates

Use pytest, pytest-bdd with executable Gherkin, pytest-cov, HTTPX, Playwright and Ruff. Cover units, database integration, API, business scenarios and a browser smoke journey. Aim for 85% coverage of core business logic and investigate gaps. Require real isolated SQLite and PostgreSQL integration tests with fail-closed fixture checks. See the [plan](docs/IMPLEMENTATION_PLAN.md) for scenario scope and acceptance evidence.

Prioritize databases → synthetic data → working ETL → reconciliation → executable BDD → API → dashboard. Defer larger datasets, background workers, advanced mapping, deployment and visual polish. Document any proposed additional framework and its benefit. See [agent rules](AGENTS.md), [AI workflow](docs/AI_WORKFLOW.md) and [current status](docs/DEVELOPMENT_STATUS.md).
