# Migration QA strategy

## Phase VII verification

[Serial tests](TESTING_GUIDE.md) include three new isolation cases for endpoint rejection, credential scope, bootstrap refusal and paths. The [CI job](CI_CD_GUIDE.md) generates fresh BDD evidence before browser testing. A separate Linux Compose job verifies provisioning, HTTP health, 650 rows, one migration, one independent PASS report, downloads, persistence and three forbidden POSTs. Validate rendered demo counts in Chromium against the report as a separate review step. Distinguish application coverage from shell and image verification.

## Phase VI extension

The following local references supplement the Phase V matrix. All work uses real isolated stores. The browser suite in tests/e2e/test_dashboard.py covers one operator in Chromium. It does not measure concurrent throughput, cross-browser compatibility or production security.

| Local reference | Test and level | Expected observation |
|---|---|---|
| Web 1 | test_workflow, test_issues, test_penny · API | Replay skips, evidence persists and one minor unit fails comparison. |
| Web 2 | test_invalid, test_busy_and_storage, test_read_only · API | Reject invalid or competing requests, sanitize storage errors and prevent writes. |
| Web 3 | test_evidence · API | Distinguish missing, malformed and outdated reports. |
| Web 4 | test_dashboard_evidence · Streamlit AppTest and HTTP | Tables preserve financial values and unknown evidence stays unavailable. |
| Web 5 | test_overview, test_generate, test_migration · browser | Show actual populations, enforce generation checks and commit expected rows. |
| Web 6 | test_reconcile, test_finance, test_history · browser | Show validation, currency groups and associated audit entries. |
| Web 7 | test_bdd, test_download · browser | Show expanded evidence and download the persisted JSON. |

## Phase V QA strategy

## Objectives and levels

Protect insert-only transfer, rejection policy, financial precision and independent verification using synthetic data. Unit tests check pure transformations, configuration and comparison functions. SQLite integration tests check permissive storage and overwrite protection. PostgreSQL integration tests exercise real constraints, grants, Alembic, rollback and history. The BDD layer tests business behavior across the two stores and persisted reports. Preserve the lower-level tests for diagnosis.

## Test design

- Positive paths cover clean, empty, normalized and repeated imports. Negative paths introduce exactly identified source defects or controlled test-only target edits.
- Equivalence partitions separate accepted decimals, invalid syntax, excess scale and range errors. Boundary analysis checks zero, one cent, each signed BIGINT endpoint and the adjacent out-of-range values. A one-cent increase and compensating changes test monetary sensitivity independently of row counts.
- Data-driven outlines vary one business decision. Tables compare related rows in one action. Hand-written expected target values and amounts are independent of ETL conversion and the random generator. Deliberate alterations make a comparison failure the expected outcome of a passing negative test.
- Smoke tests check commit, empty input, replay, clean comparison and multiple currencies. All features carry regression and bdd tags. Run the entire pytest suite for a checkpoint. Markers overlap, so their counts cannot be added.
- Use only the temporary test directory and verified per-case schema described in the [BDD guide](BDD_GUIDE.md). Keep execution serial. The test owner role may introduce discrepancies inside its own fixture. Runtime roles retain their existing restrictions. Cleanup verifies identity and ownership again. JUnit output belongs under ignored reports/tests/.

## Requirements to scenario matrix

V01–V21 are local review references for this document. The approved specification does not assign these IDs. All rows are executable business integration tests using SQLite and PostgreSQL. Outline rows represent all Examples for that scenario.

| Local ref | Feature | Scenario | Level | Expected business result |
| --- | --- | --- | --- | --- |
| V01 | [migration.feature](../tests/bdd/features/migration.feature) | Two customers retain their accounts and payments | BDD integration | C1/A1/T1 and C2/A2/T2 retain currency, signed amount and links after commit. |
| V02 | [migration.feature](../tests/bdd/features/migration.feature) | An empty source completes without inventing records | BDD integration | A completed history entry has zero counts and all three business tables remain empty. |
| V03 | [migration.feature](../tests/bdd/features/migration.feature) | Formatting differences preserve business meaning | BDD integration | Names, status, date, UTC booking, identifiers, text, amount and currency normalize exactly. |
| V04 | [quality.feature](../tests/bdd/features/quality.feature) | Reject an invalid &lt;attribute&gt; without losing another customer | BDD integration | Reject the defective row and blocked descendants with exact codes. Keep the second portfolio intact. |
| V05 | [quality.feature](../tests/bdd/features/quality.feature) | All members of a duplicate customer group are rejected | BDD integration | Reject both normalized C1 rows across batches and block A1 and T1. |
| V06 | [quality.feature](../tests/bdd/features/quality.feature) | Store a balance of &lt;value&gt; exactly | BDD integration | Accept zero, one decimal, one cent and both signed BIGINT limits without rounding. |
| V07 | [integrity.feature](../tests/bdd/features/integrity.feature) | Protect valid parents when the &lt;attribute&gt; is incorrect | BDD integration | Missing parents and mismatched currency block only affected children. |
| V08 | [idempotency.feature](../tests/bdd/features/idempotency.feature) | Replaying an unchanged file retains values and both audit entries | BDD integration | Insert six once, then skip six, preserve all fields and both audit entries. |
| V09 | [conflicts.feature](../tests/bdd/features/conflicts.feature) | A competing customer identity blocks the incoming family | BDD integration | Keep the existing surname, record one conflict and two blocked rows. |
| V10 | [conflicts.feature](../tests/bdd/features/conflicts.feature) | An account number cannot be reassigned to another identifier | BDD integration | Keep A9 as the owner of DEMO1 and block T1. |
| V11 | [transactional.feature](../tests/bdd/features/transactional.feature) | A payment load failure leaves no partial business records | BDD integration | A real SQL failure after account insertion leaves only a failed run with zero committed inserts. |
| V12 | [reconciliation.feature](../tests/bdd/features/reconciliation.feature) | A correct migration reconciles every eligible row | BDD integration | Six independent reference matches and no discrepancies. |
| V13 | [reconciliation.feature](../tests/bdd/features/reconciliation.feature) | Identify a &lt;change&gt; in the destination | BDD integration | An omission, addition or replacement identifies the exact missing and unexpected payment keys. |
| V14 | [reconciliation.feature](../tests/bdd/features/reconciliation.feature) | A changed phone is detected without disclosure | BDD integration | Report C1.phone with values redacted. |
| V15 | [reconciliation.feature](../tests/bdd/features/reconciliation.feature) | Incorrect recorded customer totals are detected | BDD integration | Identify the discrepancy between two actual and four recorded customer inserts. |
| V16 | [reconciliation.feature](../tests/bdd/features/reconciliation.feature) | Detect &lt;defect&gt; evidence for a rejected payment | BDD integration | Missing and incorrect reasons for T1 both fail rejection verification. |
| V17 | [reconciliation.feature](../tests/bdd/features/reconciliation.feature) | Historical comparison requires the original &lt;input&gt; | BDD integration | Changed source or mapping bytes prevent historical field and money comparisons. |
| V18 | [financial.feature](../tests/bdd/features/financial.feature) | Three currencies retain their exact independent totals | BDD integration | PLN, EUR and USD counts, balances, signed credits, debits and net match independent integers. |
| V19 | [financial.feature](../tests/bdd/features/financial.feature) | A single minor unit matters for &lt;record&gt; | BDD integration | A one-unit account or payment error fails the expected PLN metrics and field. |
| V20 | [financial.feature](../tests/bdd/features/financial.feature) | Offsetting errors do not hide incorrect payments | BDD integration | USD credits change by opposite units. Field checks fail while sums pass. |
| V21 | [reporting.feature](../tests/bdd/features/reporting.feature) | A correctly rejected payment reconciles and remains in history | BDD integration | A legitimate T1 rejection permits reconciliation. Reopened audit JSON equals the export and CSV counts and amounts agree. Historical snapshot remains unverified. |

## Evidence and defect handling

Use pytest collection and the JUnit test case names to distinguish declarations, expanded cases, selections and skips. The full coverage command in README measures production statements, not requirements coverage. For a defect record the commit, command, scenario and Examples row, isolated initial state, expected and actual keys or minor units, traceback and reproducibility. Redact personal values and credentials. Retain the failing example until the rule is reviewed and a correction is verified.

## Limits

BDD does not enumerate every status, email grammar, relationship graph, concurrency interleaving or possible currency combination. The underlying integration suite separately exercises lock contention and schema downgrade. Crash recovery, large-volume throughput, parallel workers, external writers, API behavior, browser journeys and deployment remain outside this acceptance suite. No original historical target snapshot exists. The scenario verifies disclosure of that limitation. This matrix does not assert exhaustive specification coverage.
