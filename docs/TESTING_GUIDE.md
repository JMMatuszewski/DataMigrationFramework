# Local test run

After [Windows setup](../README.md#windows-setup) and creation of the local .env, use PowerShell in the repository root. Start the disposable service and provision again after each stop. Keep ports 18001 and 18501 free.

```powershell
uv lock --check
uv sync --locked --check
uv pip check
uv run ruff check .
uv run ruff format --check .
docker compose up -d --wait postgres-test
uv run python -m data_migration_framework.database bootstrap --target test
uv run alembic -x target=test upgrade head
uv run alembic -x target=test check
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.tmp\browsers"
uv run playwright install chromium --only-shell
if (!(Test-Path reports/tests/bdd-results.xml)) {
    uv run pytest tests/bdd -q --junitxml=reports/tests/bdd-results.xml
    if ($LASTEXITCODE) { throw 'BDD failed' }
}
$run = "local-$([guid]::NewGuid())"
$env:COVERAGE_FILE = "reports/tests/$run.coverage"
uv run pytest -q --tb=short --cov=data_migration_framework --cov-report=term --cov-report=xml:reports/tests/${run}-coverage.xml --cov-fail-under=85 --junitxml=reports/tests/${run}.xml --screenshot only-on-failure --tracing retain-on-failure --output=.tmp/${run}-browser
Remove-Item Env:COVERAGE_FILE
docker compose stop postgres-test
```

The [shared fixture](../tests/conftest.py) selects test explicitly. PostgreSQL uses owner-checked temporary schemas and SQLite uses temporary directories under .tmp/tests. Do not parallelize. The browser fixture copies the BDD XML. Preserve existing evidence and direct extra scenario runs to another filename. See [browser diagnosis](PLAYWRIGHT_GUIDE.md) and [CI](CI_CD_GUIDE.md).
