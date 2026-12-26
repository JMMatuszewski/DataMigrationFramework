# Data Migration & Validation Framework

Local synthetic banking demo without real banking integrations. Phase II provides generation and database inspection. Target tables stay empty until the later ETL phase.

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

## Verification

Run the PostgreSQL tests and full suite only after provisioning. Missing infrastructure fails the tests.

```powershell
uv run ruff check .
uv run ruff format --check .
uv run pytest tests/integration/test_sqlite.py -q
uv run pytest tests/integration/test_postgres.py -q
uv run pytest -q
uv run pytest --cov=data_migration_framework --cov-report=term-missing -q
```

See [development status](docs/DEVELOPMENT_STATUS.md) and [implementation plan](docs/IMPLEMENTATION_PLAN.md).
