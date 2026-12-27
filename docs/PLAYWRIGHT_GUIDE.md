# Testing the local web application

Run commands from the repository root in PowerShell. Use the README database setup first. Both live tests and the in-process Streamlit test use ports 18001 and 18501. Keep these ports free and run suites serially. No development services need to be running.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.tmp\browsers"
uv run playwright install chromium --only-shell
uv run pytest tests/unit -q
uv run pytest tests/integration/test_sqlite.py -q
uv run pytest tests/integration/test_postgres.py tests/integration/test_migration.py tests/integration/test_reconciliation.py -q
$bdd = 'reports/tests/bdd-results.xml'
if (Test-Path $bdd) { $bdd = "reports/tests/bdd-$([guid]::NewGuid()).xml" }
uv run pytest tests/bdd --junitxml=$bdd -v
uv run pytest tests/api --collect-only -q
uv run pytest tests/api -q
uv run pytest tests/e2e --collect-only -q
uv run pytest tests/e2e -q --screenshot only-on-failure --output=.tmp/browser-results
uv run pytest --cov=data_migration_framework --cov-report=term-missing --junitxml=reports/tests/local-$([guid]::NewGuid()).xml -q
```

The commands preserve existing bdd-results.xml. Additional runs use unique filenames and do not refresh the original browser fixture. Generate the BDD XML on a fresh checkout before running browser tests. The browser fixture copies this local evidence into a temporary directory. The application never executes pytest. Keep the two XML names separate. The full suite includes the BDD tests but is not a BDD-only report.

## Follow a browser test

[Desk](../tests/e2e/test_dashboard.py) implements the Page Object Model. Methods express page operations and use accessible button names, visible navigation text, numeric field labels and Playwright's retrying expect assertions. Keep business assertions in tests.

```python
def test_reconcile(page: Page, migrated):
    client, ui, key = migrated
    desk = Desk(page, ui)
    desk.navigate("Validation")
    desk.click("Run reconciliation")
    desk.see("Reconciliation: PASS")
    desk.see("Historical snapshot: NOT_VERIFIED")
    assert client.get("reconciliations").json()[0]["run_id"] == key
```

The migrated fixture builds two synthetic customers, three accounts and four payments through the test API. It then invokes a real migration. The browser submits the reconciliation, checks two distinct statuses and verifies the API associates the persisted report with the right run. Run this journey with `uv run pytest tests/e2e -k test_reconcile -v`.

## Linux port reuse

The API drains on pipe closure. The dashboard watcher signals shutdown when the launcher removes the control directory. The launcher waits for each child and reaps it even on timeout. A completed process can leave a TCP connection in TIME_WAIT. On Linux, inspect local ports 18001 and 18501 with `ss -tan` if available. A LISTEN entry indicates a live listener. Investigate its owner before taking any action.

The temporary loopback [probe](../src/data_migration_framework/launcher.py) sets SO_REUSEADDR on Linux to match Streamlit and the asyncio bind used by Uvicorn. An active listener still blocks the probe. Windows retains the original plain bind because address reuse can permit a second bind to a live endpoint. The probe releases the socket before launch, so a later bind can still fail if another process claims the port.

Run `uv run pytest tests/unit/test_launcher.py -q -rs` for the nine cases. Only the server-first close regression requires Linux. It uses a real connection on an ephemeral port and waits for EOF. After [test setup](TESTING_GUIDE.md), repeat with `uv run pytest tests/unit/test_launcher.py tests/e2e -q` to exercise all eight supervised Chromium journeys serially.

## Isolation and diagnosis

[The shared fixture](../tests/conftest.py) verifies identities and creates a temporary directory and a new PostgreSQL schema. The [launcher](../src/data_migration_framework/launcher.py) passes explicit environment, fixture name, SQLite path and ports to the children. PostgreSQL connections recheck the schema and owner after runtime identity verification. Only setup and teardown use fixture privileges. On exit both child processes are reaped before schema ownership is checked and the fixture is dropped.

[API tests](../tests/api/test_routes.py) use TestClient and the same schema guards. The deliberate one-unit fault is confined to the fixture with the test migrator. [AppTest](../tests/api/test_views.py) executes Streamlit in the pytest process to check exact DataFrame contents against real HTTP responses. Playwright checks the browser experience separately. Ordinary coverage measures the pytest process, including AppTest. It does not merge separate browser service processes.

For a startup failure inspect the first exception, Docker status and port availability. For a locator failure inspect the accessibility snapshot and failure screenshot. Prefer a heading role when visible text also occurs in hidden grid cells. For incorrect totals compare the selected run and report IDs before debugging rendering. Never reproduce mutation failures on development data.
