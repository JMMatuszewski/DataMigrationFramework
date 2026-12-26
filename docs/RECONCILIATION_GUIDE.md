# How to verify a banking migration

This exercise uses fictional data. Accuracy means conformance to the banking mapping and constraints. A syntactically valid email cannot establish anyone's real identity.

## What should have arrived?

Start with the [CLI examples](../README.md#reconciliation). A migration explains what the loader did. A reconciliation asks whether those decisions agree with the rows. For example, swapping two account balances can leave both row counts and currency totals unchanged. A comparison keyed by account ID still finds two errors.

Follow [reconcile](../src/data_migration_framework/reconciliation/service.py). It reads SQLite in a read-only transaction ordered by physical row_id. A PostgreSQL read-only repeatable-read transaction captures run metadata, issues and all target business fields. A SHA-256 digest of ordered values identifies this observation. PostgreSQL report persistence happens separately.

The reconciler shares connection safety, schemas, mapping structure validation and declarative configuration with the loader. Both use the email-validator library offline. The reference code does not invoke ETL extraction, transformations, duplicate detection, validation or loading. It never uses generator labels. A wrong shared mapping can still affect both paths. Hand-defined cases in [test_reference.py](../tests/unit/test_reference.py) give the mapping an external check.

## Classify the source

Read [assess](../src/data_migration_framework/validation/reference.py). Physical row numbers distinguish repeated business IDs. Keys are trimmed and uppercased, duplicates counted across the whole entity, and every duplicate group member marked. Required string checks assess completeness. Codes, emails, dates and amounts assess validity. Date order, sign and currency agreement assess consistency. Relationships are evaluated against the reference parents.

A missing parent key is an orphan. A known unusable parent blocks a child. Direct defects take precedence in quality counts when a row also has a dependency error. The blocked category counts dependency-only failures. Detected reason counts may overlap. The normalized_valid category counts eligible rows with detected formatting changes such as outer whitespace, collapsed memo spaces or normalized case. It does not claim a particular generator edit count.

Compare the independent reasons with the selected run's issues by entity and physical ID. The loader records one primary reason. Any independently valid reason is acceptable for a multiply invalid row. Missing evidence, invented source references, mismatched business IDs and rejection of eligible data are errors. A recorded conflict is an eligible row with a competing target value. Conflict-dependent classifications are conditional and full historical conflict verification remains NOT_VERIFIED.

## Compare populations before sums

For each entity, source equals expected rejected plus eligible. Recorded inserted, skipped, rejected and conflicting counts must partition the source. Conflicts are counted once. An earlier completed, conflict-free migration of identical inputs with consistent eligibility can contradict a later claim of new inserts. The original insert versus skip split cannot generally be proved from today's state.

Full scope expects a dedicated target. Source scope excludes unrelated keys absent from the source but still checks unexpected rows for rejected keys. Auto uses full scope for one input lineage and source scope when completed runs used other inputs. Choose source explicitly when unrelated pre-existing data shares a target. Target integrity is checked across the database regardless of scope.

[compare_entity](../src/data_migration_framework/reconciliation/compare.py) compares primary-key sets first, then every canonical field on shared keys. Matched means exact agreement. Private field differences retain the field and key but redact the values. [violations](../src/data_migration_framework/validation/integrity.py) separately inspects current target relationships, identifiers, unique account numbers, dates, types, currencies and signs.

## Work in minor units

The reference parser splits a signed amount into digits and pads one fractional digit. For example, -12.3 becomes -1230. Reject excess precision, exponent notation, commas and values outside signed BIGINT. Python integer sums can exceed BIGINT. No exchange rate or floating point is involved.

[financial.py](../src/data_migration_framework/reconciliation/financial.py) compares all eligible rows with actual rows having eligible keys. Missing rows reduce the observed population. Unexpected keys are counted separately. Each currency has balance, transaction count, positive credit, signed debit and net metrics. Difference equals actual minus expected. Counts must agree even if the missing amount was zero. An opening balance is independent of the available transaction history.

Read [test_reconciliation.py](../tests/integration/test_reconciliation.py). The cancellation test adds one minor unit to one transaction and subtracts one from another in a disposable schema. Financial checks pass while fields fail. The next assertion shows a single-unit balance error. Never practice these edits against development.

## Interpret the evidence

A PASS covers current data and reproducible recorded evidence. It does not reconstruct the target at an earlier instant. The separate historical_snapshot field is advisory and remains NOT_VERIFIED. A different SQLite file digest, different mapping bytes or incomplete migration withholds dependent checks. Integrity of the current target can still be assessed. Mandatory check priority is ERROR, FAIL, NOT_VERIFIED, PASS. An execution error can prevent creation of a report entirely.

[export.py](../src/data_migration_framework/reporting/export.py) stores a versioned immutable JSON document in PostgreSQL and exports report.json, summary.csv, checks.csv, discrepancies.csv, financial.csv and quality.csv. The JSON is authoritative for typed values and historical limitations. CSV files use UTF-8 with BOM, quotation and protection for formula-like strings. For very large integers import spreadsheet columns as text to avoid spreadsheet rounding. Duration measures evaluation before export.

Use the report UUID to inspect persisted evidence. A subsequent run creates a new report and directory. Retain the source file and the exact mapping alongside the original migration metadata when reproducibility matters.
