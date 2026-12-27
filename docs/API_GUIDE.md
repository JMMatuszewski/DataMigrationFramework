# Local REST API

Run from the repository root with the development database provisioned and the local credentials configured. The API uses the existing runtime role. The synthetic demonstration has no authentication or TLS. Schema and pagination limits apply after parsing. There is no request body byte cap. Keep both services on loopback and use a trusted workstation. Swagger UI uses external static assets. OpenAPI JSON is available locally even if those assets are offline.

```powershell
uv run python run.py --read-only
# Alternatively, start just the API
$env:DMF_READ_ONLY = "1"
uv run uvicorn data_migration_framework.api.main:configured --factory --host 127.0.0.1 --port 8001 --no-access-log
```

Open http://127.0.0.1:8001/docs or http://127.0.0.1:8001/openapi.json. See [schemas](../src/data_migration_framework/api/schemas.py) and [routes](../src/data_migration_framework/api/main.py). The launcher passes its own explicit mode. The standalone factory reads DMF_READ_ONLY (0 enables writes). A test process additionally requires a verified disposable fixture schema and a private SQLite path under .tmp/tests.

## Contract

Prefix every route with /api/v1. POST requires JSON, rejects extra fields and returns 201 on creation. GET returns 200. Run and report keys are UUIDs. List responses are arrays. Page through lists using offset from 0 and limit from 1 to 100. Defaults are 20 for history and 50 for issues.

| Method | Path | Input and output |
|---|---|---|
| GET | /health | Environment, read_only, postgres and sqlite readiness. A missing source can be generated. |
| GET | /overview | Source and target populations plus newest RunInfo and ReportInfo, nullable. |
| GET | /source/summary, /target/summary | Customer, account and transaction counts. |
| GET | /validation | Source-only preflight counts invalid or blocked records using assess. Target conflicts require migration. |
| POST | /source/generate | Generation to Generated. Customers 1–10000, accounts 1–20000 and at least customers, transactions 0–100000, integer seed 0–2147483647, rate 0–1, confirm_replace false by default. Returns actual counts, seed, direct edits by category and entity, seconds. |
| POST | /migrations | Migration to RunInfo. Only mapping banking and batch_size 1–5000 (default 500). |
| GET | /migrations | Page of RunInfo, optional status running, completed, completed_with_issues or failed. |
| GET | /migrations/{run_id} | RunInfo with timestamps, duration, fingerprints, counts and execution error. |
| GET | /migrations/{run_id}/issues | Page of IssueInfo. Filter entity customers/accounts/transactions or outcome rejected/conflicts. |
| POST | /reconciliations | Reconciliation with run_id to persisted Report and six local exports. |
| GET | /reconciliations | Page of ReportInfo containing IDs, creation time and status. Optional run_id. |
| GET | /reconciliations/{report_id} | Full Report including checks, quality, discrepancies and integer financial values. |
| GET | /reports/{report_id}/files | Available names from six fixed files. Missing exports stay missing. |
| GET | /reports/{report_id}/files/{filename} | Download report.json, summary.csv, checks.csv, discrepancies.csv, financial.csv or quality.csv. Resolved path must match and multiple hard links are rejected. |
| GET | /testing/bdd/results | Evidence state, modification time, duration, totals and cases when available. |
| GET | /testing/bdd/features | Parsed feature names, source text, scenario names and expanded counts. |

## Example

```powershell
$base = "http://127.0.0.1:8001/api/v1"
Invoke-RestMethod "$base/overview"
Invoke-RestMethod "$base/migrations?limit=5&status=completed_with_issues"
```

In an isolated API test the following request invokes the same handler as a dashboard submission.

```python
response = client.post("migrations", json={"mapping": "banking", "batch_size": 500})
assert response.status_code == 201
```

FastAPI constructs Migration, resolves the exclusive dependency and calls migrate with the selected engine. RunInfo validates the response. A completed run can contain rejected records. A successful HTTP report creation can contain FAIL or NOT_VERIFIED. Inspect checks and historical_snapshot separately.

## Boundaries

Read-only mode denies POST with 403. Unknown IDs or exports return 404. Busy or unconfirmed requests return 409. Invalid content type returns 415 and validation errors return 422. Storage failures return 503. Unexpected execution errors return 500. Check history after a timeout, especially if persistence succeeded before an export failure. Responses use detail without raw database errors.

API writers use a PostgreSQL session advisory lock. Generation and reconciliation also respect the migration lock. A new SQLite file is prepared in the same directory tree. First creation requires an unused destination and confirmed replacement swaps the file. No target reset exists. Keep external CLI writers and manual file changes offline while serving. This is a synchronous, single-operator MVP with no durable request replay store. Explicit repeat migrations create separate history entries.
