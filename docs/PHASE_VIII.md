# Phase VIII.1 through VIII.5 review - 2026-12-27

**Scope.** Unpublished 1.0.0 candidate based on main at `07dcdf29d18cc7d6a9454b577df5d1b73280dac2`. Local and remote tips agreed, with seven commits and a clean starting tree. GitHub reported private visibility. The original review ended before VIII.6. The owner subsequently approved one private commit and push with hosted verification.

## Architecture and correctness

- [Settings and engines](../src/data_migration_framework/database/engines.py) separate role selection, connection identity checks and infrastructure from synthetic generation. NullPool closes physical connections when scopes end, including sessions holding advisory locks. The launcher checks loopback ports and child health. Streamlit reads business data through HTTPX and FastAPI. The README diagram matches this path.
- [Extraction](../src/data_migration_framework/etl/extraction.py) uses a read-only SQLite transaction with stable row order. Batches accumulate in memory. The [manager](../src/data_migration_framework/migration/manager.py) checks file digest stability and records mapping identity. SafeLoader with duplicate-key rejection and an explicit field/rule registry constrain YAML. Fixed metadata supplies table names. SQLAlchemy binds business values.
- Transformation normalizes identifiers, required fields and dates, bounds decimal amounts before conversion to minor units and rejects ambiguous keys. Validation checks accepted parents, dates, currency and credit/debit signs. Equal existing rows skip, conflicts preserve target values. Run start, atomic business load with outcomes, and failure recording use separate transaction scopes. A storage outage can still prevent recording failure.
- [Reference validation](../src/data_migration_framework/validation/reference.py) shares the mapping contract but independently interprets the source. Reconciliation reads its own snapshot and compares keys, fields, counts and issue evidence. Integer balances, counts, net, credit and debit values stay separate by currency. Stored JSON survives an export failure. CSV cells guard formula prefixes.
- [API](../src/data_migration_framework/api/main.py) limits hosts, JSON types, extra fields, row counts, batches and pagination. Only banking mapping is selectable. Source replacement requires confirmation. Read-only mode blocks POST before dispatch. UUID directories, fixed filenames, resolved paths and link checks constrain downloads. BDD endpoints read local evidence without running tests. Public responses hide exception internals.
- Native and Compose published ports bind to loopback. Demo database access stays on the project network. The non-root app (UID 10001) receives runtime credentials. The build allowlist excludes local secrets and databases. Frozen revisions require the initial dmf_dev database and a NOLOGIN grant role. Provisioning renames the database to dmf_demo and verifies the restricted login. No revision changed.
- Test fixtures use separate paths, endpoint and role checks and recheck schema ownership before cleanup. Test tools are in the development group. Gherkin parsing and pandas have runtime consumers in evidence and dashboard modules. No production Python module exceeded 500 lines. No release placeholder or reason for a structural rewrite emerged.

## Findings and disposition

| Severity | Component and evidence | Impact and action |
|---|---|---|
| Medium | Git author metadata uses a non-noreply address | Public history would expose it. The owner reviewed and accepted retention of the existing address. History preserved. |
| Low | API middleware checks media type without a raw body byte ceiling | Large requests could consume memory before validation. Accepted for a trusted local operator. Require body limits, authentication, authorization and transport security before broader access. |
| Low | Pillow 13.0.0 via Streamlit matched [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) | ImageMath integer arithmetic can crash an affected process. No application ImageMath or user image processing path found. Monitor for a patched release and retest. No upgrade. |
| Low | Starlette TestClient falls back to deprecated HTTPX when httpx2 is absent. pytest-playwright defines the session base_url fallback as an instance method deprecated by pytest 9. | Future test upgrades may break collection or clients. Accepted with the locked versions. Retest compatible upstream releases separately without suppressing warnings. |
| Informational | README and CI guide lacked the successful corrective run and still proposed MIT | Corrected attribution, evidence and release status. Swagger screenshot explicitly identifies the earlier build. |
| Informational | Launcher closes its probe socket before child bind | Another process can take the port. Reserve free ports operationally and retry after checking listeners. Linux-only TIME_WAIT test skips on Windows. |
| Informational | Reports compare current state, service calls are synchronous, tests share ports | Historical snapshots remain NOT_VERIFIED. Preserve source and mapping, use one operator and run tests serially. Coverage excludes separately launched servers and scripts outside the package. |

No critical or high finding identified in this review.

## Repository and dependencies

Inspected 167 unique blobs across 119 historical paths with git rev-list, ls-tree and cat-file. Compared six native and three retained demo secret values locally without output. Pattern checks covered credential literals, connection strings, keys and workstation paths. Reviewed template fields, SecretStr declarations, runtime reads and synthetic fixtures. Only two PNGs were binary. No credential match, tracked runtime database, private report, browser profile or unexpected large object identified. A targeted scan cannot exclude every secret. Both 1440 x 920 screenshots show application UI and synthetic evidence without visible credentials or workstation identity. The Swagger capture shows the earlier application version.

OSV querybatch on 2026-12-27 returned the one match above across 72 registry packages. This does not cover OS packages, container layers, browser binaries or future advisories. Installed metadata included MIT, BSD, Apache, LGPL and other terms, with four missing simple license fields. See [dependency review](CI_CD_GUIDE.md#license-review). No separately copied implementation or external portfolio art was identified. Check notices and binary redistribution terms separately. This is not a legal clearance.

## Rehearsal and evidence

Two clean local clones under ignored .tmp contained only tracked checkout files before installation. Both used Python 3.13.0 and uv 0.13.15 with the local package cache. The first ran the accepted baseline through native readiness and shutdown in 56.19 seconds. The second received only LICENSE, pyproject.toml, uv.lock, Dockerfile and .dockerignore for runtime verification. Documentation was reviewed separately. No prior environment file, virtual environment, data, report or demo credential was transferred.

Native projects dmf8native and dmf8rc ran sequentially on free allowlisted ports. Each used uv sync --locked, scripts/local_env.py, Compose config and up --wait, database bootstrap, Alembic upgrade head/current/check for development and test, and run.py --read-only --check. Both reached 0003_reports without metadata drift, started API and dashboard and exited. A new Chromium installation and a fresh 41-case BDD XML supplied the Windows candidate browser tests.

Docker Engine 29.10.2 and Compose 5.8.1 used project dmf8demo with an image-name-only override, five fresh volumes and a separate network. Config, build, key generation, PostgreSQL 17.12 initialization, provisioning, health checks, seed and read-only restart through verification took 119.91 seconds on this workstation. Seed 42 loaded 100 customers, 150 accounts and 400 transactions. Run `4ff77dde-8742-444e-82d5-20083ae2af28` produced PASS report `62017617-ec1b-43cb-943d-4e7f7bebace5`. All 15 EUR, PLN and USD differences were zero before and after restart. Six files downloaded, JSON matched the API and all three POSTs returned 403 in read-only mode. OpenAPI reported 1.0.0 and 17 operations. Retained demo verify ran separately without provisioning or seed.

### Verification method

Run `uv run pytest tests/bdd -q --junitxml=reports/tests/bdd-results.xml` in a fresh checkout, then `uv run pytest -q --cov=data_migration_framework --cov-fail-under=85 --cov-report=term --cov-report=xml:coverage.xml --junitxml=suite.xml` with isolated output paths. Candidate evidence uses ignored reports/tests/phase-viii names with a Linux suffix for the second run. Python ElementTree compared classname and name multisets with the successful hosted ZIP and recomputed coverage from lines-covered and lines-valid.

| Verification | Passed | Skipped | Covered | Coverage |
|---|---:|---:|---:|---:|
| Historical [hosted Linux](CI_CD_GUIDE.md#hosted-verification) | 125 | 0 | 1732/1897 | 91.30% |
| Candidate Windows | 124 | 1 | 1731/1897 | 91.25% |
| Candidate Linux container | 125 | 0 | 1732/1897 | 91.30% |

The inventory is 51 unit, 17 integration, 41 BDD, eight API/view and eight Chromium cases. Windows took 191.99 seconds. The only skip was test_recently_closed_linux_listener_can_restart. Linux Python 3.13.18 took 63.21 seconds. Both runs preserved the 125 identifiers and had zero errors or failures. No new hosted run was requested.

Additional checks passed with `uv run python --version`, `uv lock --check`, `uv sync --locked --check`, `uv pip check` (73 compatible), `uv run ruff check .`, `uv run ruff format --check .` (94 files), `git diff --check`, both Compose configurations and local actionlint. Offline lock regeneration changed only the project version. Installed metadata and OpenAPI agree on 1.0.0. Docker now includes LICENSE in the allowlist and build so package license metadata is available.

### Preservation

Before and after, read-only PostgreSQL queries hashed full row JSON sorted under C collation for all seven public tables per database. All 57 comparison entries matched, comprising 42 local files, 14 table digests and the demo file digest list. The development source had 12,500 rows. The target retained 771 customers, 1,027 accounts, 6,735 transactions, two runs, 7,934 issues, two reports and 12 artifacts. The retained demo had 650 rows on each side, one run, no issues, one PASS report and six files. All original IDs matched. Both SQLite hashes, the original BDD XML and both hosted archive hashes matched the supplied baseline. ZIP integrity and XML counts agreed with the respective failed and successful jobs.

### Decision

**READY WITH NON-BLOCKING LIMITATIONS** for the owner's final checkpoint. The local review covers acceptance items 1 through 44. The owner accepted all 44 criteria. At the VIII.6 checkpoint, hosted verification awaits the push. Visibility and release publication require separate decisions. No public release exists from this work.
