# Architecture and decisions

## Phase VII runtime boundaries

[Demo Compose](DOCKER_GUIDE.md) runs separate one-shot key and provisioning commands before the shared non-root application image serves HTTP. The demo endpoint allowlist is demo-db:5432 with dmf_demo roles. Only verified provisioning sessions may use the maintenance and temporary bootstrap databases. The temporary grant compatibility name exists exclusively inside the demo cluster. Local test and development endpoint checks remain separate. The local launcher keeps its loopback checks. The demo API accepts the additional exact Host api for the HTTP-only dashboard.

Read Phase III and IV implementation sections as authoritative for recovery and explicit reconciliation. The original checkpoint proposal below remains historical. Current tests create and later drop owned fixture schemas as described in Phase V.

## Phase V executable specifications

The BDD suite lives in tests/bdd. Two pytest modules bind nine feature files explicitly using pytest-bdd scenarios(). The BDD conftest shares setup and common actions. Feature-specific steps live in the binding modules. support.py builds explicit source records and stores state on one Case per scenario. The scope of the report fixture is one scenario.

The original function-scoped isolated fixture moved from tests/integration/conftest.py to tests/conftest.py so BDD and integration tests use the same path guards, role verification, per-case schema upgrade and owner-checked cleanup. Cases run serially against the test service. The test-only schema owner introduces deliberate differences. Business operations still use restricted runtime privileges. The rollback test triggers a real PostgreSQL error after observing inserted accounts. No production service or privilege change was needed.

Scenario exports are removed with their temporary directory. The cross-run evidence is pytest JUnit XML at reports/tests/bdd-results.xml. This replaces the earlier planning example reports/bdd.xml. See the [QA matrix](QA_TEST_STRATEGY.md) for coverage boundaries.

## Phase IV implementation

Reconciliation is an explicit post-load operation. It leaves existing migration status and issues unchanged. The earlier automatic checkpoint design below remains a future integration option. Revision 0003_reports adds reconciliation_reports with a UUID key, indexed migration foreign key, UTC creation time and versioned JSONB payload. Runtime roles have only INSERT and SELECT on it. Export follows persistence so a failed filesystem write does not erase the stored report.

SQLite is opened read-only. Source and mapping SHA-256 fingerprints gate replay. PostgreSQL business rows and evidence share a read-only repeatable-read snapshot. The reference rules in validation/ share mapping schema validation, SQLAlchemy definitions and the email syntax library. They independently parse money and dates, classify records and assess relationships. No loader counters determine expected records. Conflicts can condition parent availability and force a historical limitation.

The [verification guide](RECONCILIATION_GUIDE.md) defines status precedence, full and source scopes, privacy, typed financial units and exports. Financial comparisons use eligible keys only. Additional keys are a separate inventory check. Checks concern synthetic data and current state. No historical target snapshot is inferred.

## Phase III implementation and boundaries

The CLI selects the banking profile and explicit environment. A SafeLoader subclass rejects duplicate keys. Mapping validation checks processing order, required targets, allowed source columns, code domains and transform compatibility before any target writes. A content digest identifies the mapping. SQLite mode=ro and an explicit read transaction provide a stable ordered snapshot. Do not edit the source or run external writers during migration. The file fingerprint assumes the project's ordinary SQLite journal mode.

The restricted runtime session takes a nonblocking PostgreSQL advisory lock across commits. NullPool closes the session and releases the lock. The initial committed migration_runs row stores UUID, source, target, mapping digest, fingerprint and start. Under the lock, any abandoned running entry is marked failed. A second transaction commits business inserts, migration_issues and final run counts together. A load exception rolls back all inserts, then records failure separately with zero inserted. A disconnected database may leave running status until the next lock holder recovers it. The CLI excludes secrets and record values from diagnostics.

Each issue has a composite key (run_id, entity, row_id), normalized business ID when usable, outcome, code and diagnostic. Record one primary reason per row. Indexes support time and reason lookups. Runtime gets SELECT/INSERT on both audit tables and UPDATE only on completion columns of migration_runs. Business grants remain SELECT/INSERT. Revision 0002_history adds this schema without changing 0001_banking.

Phase III completion statuses describe load outcomes. The awaiting_reconciliation checkpoint and subsequent independent verification described below are Phase IV design. No reconciliation is implied by load completion.

## Phase II implementation

SQLite tables customers, accounts and transactions use SQLAlchemy Core metadata. The mapping below also carries phone → phone, customer created_text → created_on, account_number → account_number and transaction state_code → status (P posted, N pending). SQLite initialization accepts the expected schema or creates tables in an empty database. Generation checks for existing rows under BEGIN IMMEDIATE and refuses replacement.

Seeded Faker and a separate seeded Random use fixed calendar anchors. Amounts start as integer cents and become two-place Decimal strings. Requested counts include edits. The generator samples distinct positions within shuffled entity pools and cycles through applicable categories until floor(rate × total) changes are made. Duplicate IDs reuse an existing donor. Other defects include malformed email, date or money, unsupported currency, missing name, invalid status and both orphan types. Memo spacing and country whitespace/case are valid normalization exercises. Summary.changes records one-based positions, category, field and before/after values in memory only. Rebuild with the same configuration to replay. Validation must derive outcomes from actual source values.

PostgreSQL revision 0001_banking uses declarative target models and frozen migration SQL. Unique account numbers, a composite transaction FK to (account_id, currency), signed BIGINT checks, typed dates and timezone-aware timestamps enforce integrity. Indexes support both FK lookups and timestamp queries. Run history and rejection persistence belong to later phases.

Local Compose pins 127.0.0.1 and separate ports, networks, credentials and storage. Bootstrap administrators create restricted logins. Migrators own DDL, with test-only database CREATE for transactional fixture schemas. Runtime users get SELECT and INSERT on business tables. Each connection checks endpoint, database, session and effective users and role flags. Secrets share one ignored local file for this demo. Tests roll back their own writes, including the fixture schema. No development downgrade or broad cleanup is needed.

## Planned layout

Create paths only with their first useful contents.

    src/data_migration_framework/
        core/                  settings, types, logging
        database/legacy/       SQLite schema and ordered reads
        database/target/       PostgreSQL models, reads and writes
        generator/             reproducible fixtures and corruption
        etl/                   extract, transform and load
        migration/             orchestration, run state and transactions
        validation/            record and relationship rules
        reconciliation/        independent comparisons
        reporting/             report schemas and exports
        api/                   FastAPI routes and contracts
        dashboard/             Streamlit pages and HTTPX client
    configs/migrations/        YAML mapping definitions
    migrations/                Alembic revisions
    tests/
        unit/
        integration/
        api/
        bdd/features/
        bdd/step_definitions/
        e2e/
    scripts/                   repeatable local tasks
    data/ reports/ logs/       ignored runtime outputs
    docs/
    .github/workflows/

Root files will include run.py, README.md, pyproject.toml, uv.lock, .env.example, .gitignore, Dockerfile and docker-compose.yml alongside the specification and agent instructions. Keep domain functions independent of sessions, HTTP and UI. Migration manager composes stages. API and local runner invoke the same operations.

## Source and target

SQLite uses a unique integer row_id per table and nullable text fields with no business uniqueness or FK enforcement. Read a consistent snapshot in row_id order. Preserve source table, row_id and business ID for diagnostics. PostgreSQL uses stable text business IDs as primary keys, required fields, foreign keys, typed dates, checked enums and BIGINT minor units.

| Entity | Legacy fields | Target fields |
| --- | --- | --- |
| Customers | client_no, full_name, mail, birth_text, nation, state_code | customer_id, first_name, last_name, email, date_of_birth, country, status |
| Accounts | acct_no, client_no, kind, balance_text, ccy, state_code, opened_text | account_id, customer_id, account_type, balance_minor, currency, status, created_on |
| Transactions | txn_no, acct_no, amount_text, ccy, direction, booked_text, memo | transaction_id, account_id, amount_minor, currency, transaction_type, occurred_at, description |

Use unambiguous surname-comma-given names, trim whitespace, normalize currency and country to uppercase and validate email structure. Parse DD/MM/YYYY and DD/MM/YYYY HH:MM:SS in UTC. Map customer A/I to active/inactive and account A/C to active/closed. Use checking/savings and positive credit or negative debit, with account currency matching each transaction. Allow signed balances. Accept plain signed decimal amounts with at most two fractional digits, reject nonfinite, malformed, excess precision and out-of-range values. Convert exactly with Decimal times 100 after range checks. Sum Python integers separately by currency and entity. Balances need not equal generated transaction sums.

Load YAML via safe_load, validate schema, field names, parameters and transform names before writes. Dispatch only through an explicit allowlist of pure functions. No eval, dynamic imports or executable expressions. Invalid configuration fails the run. Bad individual values become structured rejections.

## Execution and recovery

Use a single local API worker and serialize generation, validation and migration against each other. Return busy on overlap. Run synchronously for the MVP. Keep the bounded source snapshot and canonical expected rows in memory. Measure the largest dataset before considering batching.

1. Commit a UUID run with running status, UTC start, dataset fingerprint and mapping version in a separate audit transaction. Measure elapsed time with a monotonic clock. If audit storage is unavailable, refuse to load and surface the error.
2. Detect duplicate nonblank normalized IDs across each entire source table before loading. Reject every member of a duplicate group. Reject missing required values, schema or conversion violations and invalid relationships. Process customers, accounts, transactions in order. Require a parent from this source classified as inserted or identical for a child to proceed. Reject children of absent, rejected or conflicting parents even if an old target parent exists. Do not cascade rejection upward. Customers may remain without accepted accounts after filtering.
3. In one PostgreSQL business transaction compare all mapped fields for each valid key. Insert absent rows, skip identical rows and report different rows as conflicts with field differences. Never overwrite. Treat unexpected SQL or constraint failures as fatal. Roll back all three tables together. Concurrent external writes are unsupported. Unique constraints remain the final safeguard.
4. Commit successful load outcomes and an awaiting_reconciliation audit checkpoint atomically with business rows. After commit read the full target in a fresh consistent transaction. Persist final report and end time separately. Use completed for clean runs, completed_with_issues for rejections, conflicts or differences, failed for unexpected failures. On load rollback persist failure separately with zero committed inserts. After commit a comparison failure retains committed counts and marks reconciliation incomplete. On restart after confirming no active writer, flag interrupted runs failed using the checkpoint to distinguish committed work. Preserve unknown metrics as unavailable. Retry with a new run ID and full comparison.

## Evidence

For fully processed runs per entity, source = rejected + eligible and eligible = inserted + skipped + conflicting. Eligible includes valid conflicting rows so differences remain visible. Reconciliation builds expected values from the frozen source and mapping, independent of load counters. Compare keyed sets in both directions and every canonical field for shared keys. Include old target rows outside the eligible set as unexpected, even after regeneration. Compare eligible and entire target balances and transaction sums separately for PLN, EUR and USD. Include deltas, source, eligible, target and outcome counts, rejection reasons and missing, unexpected and mismatched details. Test mappings against hand-calculated expectations to catch shared transformation errors.

Store immutable final report JSON in PostgreSQL with run ID, UTC boundaries, duration, status, checkpoint outcome, validation, reconciliation and sanitized error details. Export the same evidence as JSON or long-form CSV with section, entity, key, field, expected, actual and reason columns, including metadata and counts. Keep history independent of mutable source data.

## HTTP and dashboard

The implemented [Phase VI API contract](API_GUIDE.md) supersedes the earlier candidate names. The dashboard reads /api/v1/overview and summary routes via HTTPX. Source preflight is GET /validation. The only approved mapping is banking. Report downloads use reconciliation UUIDs and the six fixed export names. GET requests do not create missing reports.

The synchronous FastAPI factory selects Settings and a restricted engine at startup. PostgreSQL session lock (1749235, 2) serializes API writers and preflight. Existing migration locking remains in place. Generation and reconciliation also acquire (1749235, 1) without changing migration history. Generation writes a temporary sibling dataset before publishing. Report metadata is saved before file export. Partial export failures leave discoverable report metadata.

The launcher supplies explicit environment and ports. Test children receive the fixture path and schema name and verify ownership on each connection. Test exports stay next to the temporary source. The UI receives only HTTP responses for business data. Read-only mode denies POST before dispatch and disables corresponding controls.

Dashboard shows statistics and latest results. Data Generator exposes size, seed, defect rate and replacement confirmation. Migration shows endpoints without credentials, mappings, action and results. Validation shows checks, rejected rows and differences. Migration History opens reports and exports. BDD Test Results reads actual pytest JUnit XML through the API with timestamp and missing or invalid artifact states.

## Test safety

Use temporary SQLite paths resolved within a repository-local test root and a dedicated PostgreSQL test service, database and restricted role separate from development. Before any destructive fixture action require test mode, an explicit allowlisted test endpoint, database and role, distinct development settings, and a live current_database() and current_user match. Refuse missing, ambiguous or mismatched settings and paths escaping the test root. Restrict cleanup to fixture-owned objects. Recheck on teardown. Exercise refusal cases without touching development. Use the same safeguards for API, BDD and browser tests.
