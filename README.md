# Data Migration & Validation Framework

Local synthetic banking demo without real banking integrations. Generate synthetic SQLite rows, migrate them to PostgreSQL and inspect run history and rejection counts.

## Local application

After Windows setup, use the protected demonstration to browse existing records.

```powershell
uv run python run.py --read-only
```

Open [Migration desk](http://127.0.0.1:8501), [Swagger UI](http://127.0.0.1:8001/docs) or [health](http://127.0.0.1:8001/api/v1/health). Ctrl+C stops the launcher. Omit --read-only only when intentionally enabling generation, migrations and reconciliation. Use trusted loopback access only. Both services run locally without authentication.

Read the [API contract](docs/API_GUIDE.md), [dashboard walkthrough](docs/DASHBOARD_GUIDE.md) and [browser test setup](docs/PLAYWRIGHT_GUIDE.md). The full suite now requires local Chromium and the BDD XML evidence described there.

## Windows setup

Use PowerShell at the repository root with CPython 3.13, uv and Docker Desktop (Linux containers). Select `.venv\Scripts\python.exe` in PyCharm. Unit tests work without Docker.

```powershell
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
$env:TEMP = $env:TMP = "$PWD\.tmp"
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:UV_PYTHON_DOWNLOADS = "never"
uv sync --locked
uv run python --version
uv run pytest tests/unit -q
```

## PostgreSQL 17

For a fresh checkout only, run `uv run python scripts/local_env.py` once. It creates an ignored .env exclusively with six random passwords. Keep it with the development volume. Environment variables override the file. See [.env.example](.env.example). If Docker was installed recently, open a shell with Docker Desktop's resources\bin on PATH.

```powershell
docker compose config --quiet
docker compose --progress quiet pull
docker compose up -d --wait --wait-timeout 120
docker compose ps
uv run alembic heads
foreach ($t in 'development','test') {
    uv run python -m data_migration_framework.database bootstrap --target $t
    if ($LASTEXITCODE) {exit 1}
    uv run alembic -x target=$t upgrade head
    if ($LASTEXITCODE) {exit 1}
    uv run alembic -x target=$t current
    uv run alembic -x target=$t check
    uv run python -m data_migration_framework.database check --target $t
    uv run python -m data_migration_framework.database target --target $t
}
```

Development persists on port 5433. Test storage on 5434 disappears when stopped. Repeat provisioning and upgrades after restart. Never point tests at development. Only a disposable fixture schema may run the initial downgrade.

## SQLite demo

Run generation once on a new or empty source. Initialization is repeatable. For subsequent inspection run just the source command.

```powershell
uv run python -m data_migration_framework.database init --target development
uv run python -m data_migration_framework.database generate --target development --customers 1000 --accounts 1500 --transactions 10000 --seed 42 --rate 0.05
uv run python -m data_migration_framework.database source --target development
```

Use --output for a new SQLite path under data/ (test paths under .tmp/tests/). Counts include edits. Provide at least one account per customer. Rate is a fraction from zero to one. Options --currencies, --account-types, --transaction-types, --customer-statuses, --account-statuses and --transaction-statuses accept comma-separated subsets of the [generator defaults](src/data_migration_framework/generator/__init__.py). See [architecture](docs/ARCHITECTURE.md) for defect semantics.

## Run the migration

After upgrading both targets to 0003_reports and preparing the source, run from the project root. On this development installation the source already exists and has been migrated. Repeating the run adds audit history and skips identical records. Replace the example UUIDs with IDs returned by your own runs.

```powershell
uv run python -m data_migration_framework.migration run --target development --mapping banking --batch-size 500
uv run python -m data_migration_framework.migration history --target development
uv run python -m data_migration_framework.migration show --target development --run-id 78dd6210-f1ab-4681-bf5e-d997147d97ad
uv run python -m data_migration_framework.migration rejections --target development --run-id 341df317-a5ca-4a1c-8379-74a0ab1ccc87
```

Use --target test for the separate configured test SQLite file and PostgreSQL service. The CLI emits JSON. Exit 0 includes completed_with_issues, 1 indicates failure, 2 invalid CLI usage or unknown run, and 3 a busy target. Rejection statistics include distinct conflict codes. For every completed entity, source = inserted + skipped + rejected + conflicts. A failed load reports zero committed inserts and labels remaining unprocessed or rolled-back rows uncommitted.

The [mapping](configs/migrations/banking.yaml) defines required fields, code maps and transformations. See the [ETL guide](docs/ETL_GUIDE.md) for a walkthrough and the [development record](docs/DEVELOPMENT_STATUS.md) for measured outcomes.

## Reconciliation

Use an existing migration ID from history. These operations read the SQLite source, PostgreSQL business tables and audit history. Each run appends a report to reconciliation_reports and exports JSON and five CSVs under reports/<migration UUID>/<reconciliation UUID>/. No migration rerun is necessary.

```powershell
uv run python -m data_migration_framework.reconciliation --target development run --run-id 78dd6210-f1ab-4681-bf5e-d997147d97ad --mapping banking --scope auto
uv run python -m data_migration_framework.reconciliation --target development run --run-id 341df317-a5ca-4a1c-8379-74a0ab1ccc87 --mapping banking --scope auto
uv run python -m data_migration_framework.reconciliation --target development show --id b51b8241-c0ee-48b2-9c3a-8ecddb27c09f
uv run python -m data_migration_framework.reconciliation --target development show --id 9d87854e-c956-4bb6-8da5-5d34c5106704
```

Use --target test for isolated test data. Auto scope checks the complete dedicated target for one input lineage. Select --scope source when unrelated pre-existing rows are allowed, or --scope full for strict inventory comparison. Exit codes are 0 PASS, 1 FAIL, 2 invalid arguments, 3 NOT_VERIFIED and 4 ERROR. The [reconciliation guide](docs/RECONCILIATION_GUIDE.md) explains the independent rules and why historical snapshots remain unverified. Read [measured results](docs/DEVELOPMENT_STATUS.md) for the example UUIDs.

## Executable business scenarios

Follow the PostgreSQL setup above before running BDD. These tests use small SQLite files and disposable schemas on the test service. They do not require a populated development dataset. Keep execution serial. The [BDD guide](docs/BDD_GUIDE.md) walks through an example and the [QA strategy](docs/QA_TEST_STRATEGY.md) maps each declaration to its expected behavior.

```powershell
uv run pytest tests/bdd --collect-only -q
uv run pytest tests/bdd -v
uv run pytest tests/bdd -m smoke -v
uv run pytest tests/bdd -m financial -v
uv run pytest tests/bdd -m negative -v
uv run pytest -m bdd -v
uv run pytest tests/bdd --junitxml=reports/tests/bdd-results.xml -v
```

The final command runs all BDD cases and writes the actual JUnit result under ignored reports/tests/. Selections overlap. Only count the complete run once. Use [development status](docs/DEVELOPMENT_STATUS.md) for measured results.

## Verification

Run the PostgreSQL tests and full suite only after provisioning. Missing infrastructure fails the tests.

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest tests/integration/test_sqlite.py -q
uv run pytest tests/integration/test_postgres.py -q
uv run pytest tests/integration/test_postgres.py tests/integration/test_migration.py tests/integration/test_reconciliation.py -q
uv run pytest -q
uv run pytest --cov=data_migration_framework --cov-report=term-missing -q
```

See [development status](docs/DEVELOPMENT_STATUS.md) and [implementation plan](docs/IMPLEMENTATION_PLAN.md).
