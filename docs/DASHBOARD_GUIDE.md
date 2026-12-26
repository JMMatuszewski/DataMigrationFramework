# Migration desk

Start the provisioned development PostgreSQL service first. The test service is needed only for testing. From the project root use one launcher command.

```powershell
uv run python run.py --read-only
uv run python run.py --read-only --check
uv run python run.py
```

The first command is recommended for the existing portfolio demonstration. The second runs readiness checks and exits. The third enables writes. The launcher checks configured loopback ports before starting child processes, waits for API health and Streamlit readiness and monitors both. Ctrl+C requests shutdown. If a port is busy inspect its owner instead of stopping it blindly.

For separate terminals use [the API command](API_GUIDE.md) and the following dashboard command.

```powershell
$env:DMF_API_PORT = "8001"
uv run streamlit run src/data_migration_framework/dashboard/app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
```

Open http://127.0.0.1:8501. [app.py](../src/data_migration_framework/dashboard/app.py) uses HTTPX against loopback with environment proxies disabled and a 180 second timeout. The sidebar displays the API environment, write mode and health. All business state comes from HTTP. A page refresh rereads state. Only explicit submissions initiate writes.

| Page | How to use it |
|---|---|
| Overview | Compare current populations, historical insert and skip counts, source quality and latest test evidence. A replay can insert zero valid records because they are already present. |
| Data Generator | Choose related counts, seed and percentage. Confirmation allows replacement of the SQLite source only. This can invalidate historical comparisons. Formatting edits and rejected parents explain differences between direct edits and rejected rows. |
| Migration | Validate the source, then explicitly submit the banking mapping and batch size. Existing values are preserved on conflicts. |
| Validation | Select a run, inspect existing reports or request reconciliation. Review source and mapping checks, quality, recorded evidence, missing records and filtered discrepancies. Historical target snapshots remain NOT_VERIFIED. |
| Financial Reconciliation | Read exact strings in minor units grouped by currency. Counts are integers. Check individual differences even when totals agree. |
| Migration History | Filter by status and page. Inspect timestamps, fingerprints, outcome counts, issue pages and linked reports. |
| BDD Test Results | Browse Gherkin and latest external JUnit evidence. Missing or malformed XML has no totals. A changed BDD file or different case count flags outdated evidence. Timestamps alone cannot certify the executing Git revision. |
| Reports | Select a reconciliation and download existing JSON and CSV files. A missing file is never silently rebuilt. |

Use the [test guide](PLAYWRIGHT_GUIDE.md) for a disposable workflow. The development dataset is shared between launches. Never use public interfaces for these unauthenticated services.
