# Development status

## 2026-12-27 - Phase VIII.1 through VIII.5

[Local 1.0.0 candidate review](PHASE_VIII.md) completed with non-blocking limitations. Windows passed 124 with one intentional Linux skip. Isolated Linux passed 125. Both cleared 85% coverage and preserved the hosted identifiers. Fresh native and Docker installations passed. Protected fingerprints matched. The [corrective hosted run](CI_CD_GUIDE.md#hosted-verification) passed on 07dcdf2. The owner accepted all 44 criteria and authorized VIII.6. At commit time, hosted verification is pending the private push. Check the resulting run for this exact SHA. Public release remains a separate decision. See [draft notes](RELEASE_NOTES.md) and [study path](STUDY.md).

## 2026-12-26 - Phase VII.2 launcher verification

Phase VII.1 published 6d3af6d. [Run 52017670136](https://github.com/JMMatuszewski/DataMigrationFramework/actions/runs/52017670136) passed Docker verification and failed the test job with seven Chromium setup errors, 109 passes and 91.18% coverage. The original archive remains under ignored reports/tests/phase-vii-1-ci/52017670136.

The [Linux probe correction](PLAYWRIGHT_GUIDE.md#linux-port-reuse) adds nine regression cases. Both local JUnit inventories include all 116 original cases, including eight passing Chromium tests. Windows Python 3.13.0 passed 124 in 201.24 s with only the new Linux TIME_WAIT case skipped and 1731/1897 statements covered (91.25%). Linux Python 3.13.18 passed 125 in 91.05 s with 1732/1897 covered (91.30%). The two existing dependency warnings remain.

Lock, sync, package compatibility, Ruff, both Alembic comparisons, local read-only startup and shutdown, image rebuild and retained read-only demo verification passed. Ordered PostgreSQL content, SQLite, report files and earlier evidence matched before and after. All project containers were returned to stopped. At the pre-push checkpoint the corrective commit still requires [hosted verification](CI_CD_GUIDE.md#hosted-verification).

## 2026-12-26 - Phase VII

Local implementation verified on main starting at 80bc265. Review [startup](QUICK_START.md), [Docker](DOCKER_GUIDE.md), [CI](CI_CD_GUIDE.md) and [AI work](AI_WORKFLOW.md). The first GitHub-hosted run remains NOT_VERIFIED. MIT and attribution await owner approval. No publication.

| Serial execution | Passed | Seconds | Package coverage |
|---|---:|---:|---|
| Baseline | 113 | 174.50 | 1700/1860 |
| Final | 116 | 191.43 | 1726/1893 (91.18%) |
| Separate BDD evidence | 41 | 52.85 | Unmeasured |

Final breakdown is 42 unit, 17 integration, 41 BDD, eight API and view, eight Chromium. Two dependency deprecations remain. No failures or skips. Python 3.13.0, uv 0.13.15, 73 compatible packages, Ruff lint and formatting (86 files before the guides, 93 after), both launcher modes with --check and both local Alembic comparisons passed. Phase VII XML and coverage are under ignored reports/tests with phase-vii names.

Docker Engine 29.10.2 and Compose 5.8.1 ran the [sample](MIGRATION_GUIDE.md). Run d40914fe-570f-4f44-b9dd-5cdce46e7c9d inserted 650 rows in 81 ms. Report da3172ba-928d-4e29-aff6-57d74e81b09d returned PASS and six downloads. Repeated seed and restart preserved IDs. All three POSTs returned 403 in read-only mode. Chromium showed matching totals and 17 Swagger operations. A separate fresh project completed the build and smoke sequence in 80.74 s before cleanup. The primary demo is stopped with five named volumes retained.

Protected SQLite SHA-256 and 12500 rows, PostgreSQL content fingerprints (771/1027/6735 business rows, two runs, 7934 issues and two reports), twelve exports and original BDD XML matched. Original services were restored to stopped. No development data operations, revision edits or deployment.

## 2026-12-26 · Phase VI

Started on clean main at cdd7ad994a88ad7d2eb862e4510ee5940d543d9d. The [local launcher](DASHBOARD_GUIDE.md), [17 HTTP operations](API_GUIDE.md), eight Streamlit pages and [web tests](PLAYWRIGHT_GUIDE.md) are implemented. The launcher was started in read-only mode on 8001 and 8501. GET checks returned 200 for health, overview, BDD evidence, OpenAPI and Swagger. Eight local screenshots are under reports/screenshots. Both PostgreSQL 17.12 services were healthy at 0003_reports without metadata differences. Python 3.13.0 and uv 0.13.15 passed lock, sync check and compatibility checks for 73 packages. Ruff lint and formatting passed.

Final serial pytest run with coverage and reports/tests/phase-vi.xml passed 113 cases in 128.33 s, zero errors, failures or skips. This includes 39 unit, two SQLite, 15 PostgreSQL, 41 BDD, eight API and view tests, and eight Chromium cases. Coverage measured 1700 of 1860 package statements (91%) without merging service subprocesses. Two dependency deprecation warnings concern TestClient HTTPX support and the browser base_url fixture. No dependency changes were made.

Before and after fingerprints matched for 12500 SQLite records, PostgreSQL populations 771/1027/6735, two migration runs, 7934 issues, two persisted reports, twelve reconciliation artifacts and the original BDD XML. Both historical snapshots remain NOT_VERIFIED. No disposable schemas, temporary source folders or owned service processes remained after tests. The subsequent read-only demonstration is separate from tests. The app is for trusted loopback use only. No commit, push or Phase VII work. Await owner approval.

## 2026-12-26 · Phase V

Started on clean main at 7abe5cd363a47e0172b39b923c1d63c2ce741158. The original 56 tests passed in 17.04 s at 95% statement coverage. The [BDD guide](BDD_GUIDE.md) and [QA matrix](QA_TEST_STRATEGY.md) document all nine features. See [README](../README.md#executable-business-scenarios) for commands.

| Selection | Passed | Seconds |
| --- | ---: | ---: |
| Existing unit | 39 | 1.44 |
| Existing SQLite | 2 | 1.21 |
| Existing PostgreSQL and cross-database | 15 | 10.05 |
| tests/bdd -v | 41 | 29.15 |
| tests/bdd -m smoke | 5 | 3.42 |
| tests/bdd -m financial | 9 | 7.57 |
| tests/bdd -m negative | 29 | 20.32 |
| Repository-wide -m bdd | 41 | 27.91 |
| JUnit run | 41 | 29.405 |
| Full suite with coverage | 97 | 46.30 |

Collection found 41 cases in 0.09 s. The 21 declarations include 14 ordinary scenarios and 7 outlines with 27 Examples rows. Parsed Gherkin case multiplicities matched the 41 unique collected and executed names in reports/tests/bdd-results.xml. Zero failures, errors or skips. Marker selections overlap. Coverage 95% (1,201 of 1,261 production statements). Ruff lint and formatting passed. No dependency changes, Python 3.13.0, pytest-bdd 9.0.1 and 73 compatible packages. Both PostgreSQL 17.12 services were healthy at 0003_reports. No metadata drift.

The six Phase IV data fingerprints above matched before and after Phase V. The two persisted reports also matched (SHA-256 59bc2913bafdfdf04a4f7f0475bc383cbb5ad02a18fbd3106e5c52e02c6cebd8) and the twelve original artifact hashes had the same combined digest (13a0a0031e505bc89d1ca83e83b9a1b442168eedf59506bd9502408cb62d535d). Zero fixture schemas and zero entries under .tmp/tests after testing. No development run or report was created. Historical target snapshots remain NOT_VERIFIED.

Phase V.1 and Phase VI await explicit owner approval. The BDD XML is ignored local evidence and needs regeneration on a fresh checkout. No browser, API or CI behavior was exercised.

## 2026-12-26 · Phase IV

Baseline main 5cdbdc3a283c9afeaccde01c39d1ea477f4f7776 was clean with 45 passing tests. Both healthy PostgreSQL 17.12 services advanced from 0002_history to 0003_reports. Alembic heads, current and check agreed for both environments. Runtime report privileges are SELECT and INSERT. No development ETL run occurred.

The [README commands](../README.md#reconciliation) produced two full-scope PASS results against the same target snapshot. Both source and mapping digests matched. Each report directory under reports/<migration UUID>/<report UUID>/ contains verified JSON and five CSVs. Both show commands returned PASS. Exact historical target snapshots and the original insert/skip split cannot be independently reconstructed.

| Migration UUID | Report UUID | Measured duration |
| --- | --- | ---: |
| 78dd6210-f1ab-4681-bf5e-d997147d97ad | b51b8241-c0ee-48b2-9c3a-8ecddb27c09f | 762 ms |
| 341df317-a5ca-4a1c-8379-74a0ab1ccc87 | 9d87854e-c956-4bb6-8da5-5d34c5106704 | 819 ms |

Each assessment independently classified 12,500 rows. All 771 eligible customers, 1,027 accounts and 6,735 transactions matched every mapped field. Rejections matched 229, 473 and 3,265 respectively. Of 3,967 rejected records, 588 had direct defects and 3,379 were blocked only by dependencies. No missing or unexpected keys, integrity failures or incorrect issue rows.

Expected and observed amounts below are integer minor units. All differences were zero.

| Currency | Accounts | Balance | Transactions | Credits | Signed debits | Net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PLN | 332 | 8388886083 | 2191 | 535576340 | -553552614 | -17976274 |
| EUR | 328 | 8117985482 | 2143 | 512006817 | -514461826 | -2455009 |
| USD | 367 | 9734386330 | 2401 | 598421503 | -607189429 | -8767926 |

Before and after SHA-256 values matched. SQLite used raw bytes. PostgreSQL used ordered full-row representations.

| Resource | SHA-256 |
| --- | --- |
| SQLite | 0c6d308cdb19336c51b6bdd8840574d60bd93b688c89eda1687f976e057bcdf9 |
| Customers | c602684a7ff7723b5f7b77ee7a40a6ff8612510bf00714362bb3190efb777af9 |
| Accounts | 2263ae6740b2e7b7a7fc3bd8aaf277193d0654b7de5ce8c9c3fe8405d0e8698e |
| Transactions | 161b066d272797fcb966718e42b59c308b7578177c3ba7461a9bbda5f006a7c9 |
| Two runs | 928fd66e2c3986290593f25cc8fc1d5393f895cf29023292a3e4257dda345666 |
| 7,934 issues | 21072b903d924dbee19f3903eaa5487c89553e665649f7b7fcde98512cc896da |

Python 3.13.0 and uv 0.13.15 retained the lock and 73 packages. uv lock --check, uv sync --locked and both Ruff checks passed. Unit 39, SQLite 2, PostgreSQL including ETL and reconciliation 15. Complete pytest suite 56 passed, coverage 95% (1,198/1,261). Test public business tables remained empty. Phase V requires explicit approval and provisioned isolated test services at head. Use the shared integration fixture and [guide](RECONCILIATION_GUIDE.md) as references.

## 2026-12-26 · Phase III

Owner accepted the initial GitHub baseline 2c8ce0a5ed74ad61dfb69de3c86347a325bf7efe on main. Initial tree clean, 28 tests passing. Both empty PostgreSQL 17.12 targets advanced from 0001_banking to 0002_history with Alembic upgrade head. Both current revisions match heads and both check commands reported no new operations. Docker Compose services healthy. Final test public business counts remained zero.

The [README CLI](../README.md#run-the-migration) ran twice on the original seed-42 demo using banking and batch size 500. Both runs completed_with_issues, with zero conflicts. The first inserted 8,533 and skipped zero. The second inserted zero and skipped 8,533. Ordered target row hashes and complete issue tuples matched across runs. PostgreSQL constraints were validated and relationship and date checks passed.

| Entity | Source | First inserts / replay skips | Rejected each run |
| --- | ---: | ---: | ---: |
| Customers | 1000 | 771 | 229 |
| Accounts | 1500 | 1027 | 473 |
| Transactions | 10000 | 6735 | 3265 |

First 78dd6210-f1ab-4681-bf5e-d997147d97ad took 1176 ms. Replay 341df317-a5ca-4a1c-8379-74a0ab1ccc87 took 632 ms. Each has 3,967 issues, comprising blocked_parent 3,379, orphan 188, duplicate_id 58 and 57 each for invalid_account_status, invalid_currency, invalid_date, invalid_email, invalid_money and required. Direct edits can affect unchanged dependents.

SQLite before and after matched at 1,257,472 bytes, modified 2026-12-26T11:25:33.7052408Z, SHA-256 0c6d308cdb19336c51b6bdd8840574d60bd93b688c89eda1687f976e057bcdf9.

Python 3.13.0, uv 0.13.15. uv lock --check and uv sync --locked passed. Ruff check and format --check passed. pytest unit 34, SQLite 2, real PostgreSQL including ETL 9. Full suite 45 passed, zero skips. Coverage 94% (697/738 statements). The source snapshot and target comparisons are in memory. Keep the same source, mapping, history and populated target available for Phase IV independent reconciliation after owner approval.

## Phase II.12 · Initial commit preparation

Phase II accepted. The owner authorized removing IDE entries from the index and staging reviewed project files only. The existing origin is configured. Commit and push require separate approval.

## 2026-12-26 · Phase II

Phase I accepted. Owner authorized local project provisioning, generation into empty storage and disposable test operations. Phase III awaits explicit approval. Use the [verified PowerShell commands](../README.md) from the root. Python 3.13.0 and uv 0.13.15 retained the original .venv and lock. uv lock --check and uv sync --locked passed for 73 packages.

Docker CLI/Engine 29.10.2, Compose 5.8.1 and desktop-linux were reachable after adding Docker Desktop resources/bin to the shell session. Both ports were free and project container and volume inventories initially empty. Created ignored credentials. Compose config, pull, up --wait and ps succeeded. Both postgres:17 services healthy, PostgreSQL 17.12. Development dmf_dev on 5433 uses persistent storage. Test dmf_test on 5434 uses tmpfs. Reprovision test roles and upgrade after a stop.

Both CLI bootstrap, check and target operations succeeded. Both Alembic upgrades, current and check matched heads at 0001_banking. Reflected PKs, checks, FKs, unique constraints and indexes matched across services. Runtime privileges and disposable fixture downgrade/upgrade verified. All three business tables empty on both services. No development cleanup.

CLI init, generate and source succeeded for data/legacy.sqlite3. Seed 42 and rate 0.05 yielded 1,000 customers, 1,500 accounts and 10,000 transactions in 0.831 s. Rebuilt and compared all 12,500 rows. Direct edits totaled 625 (284, 171, 170 by entity). Each of duplicate, invalid_email, orphan_account, orphan_transaction, invalid_date, invalid_money, invalid_currency, missing and invalid_status occurred 57 times. Formatting and normalization occurred 56 times each. These include valid formatting changes and do not predict rejection counts.

Ruff check and format --check passed. pytest unit 23, SQLite 2, PostgreSQL 3. Full suite 28 passed with no skips. pytest-cov 92% (334/362 statements). Bootstrap was verified operationally outside the suite. All seven original index entries retained. No commits. Leave the source intact for Phase III and verify service health before implementing ETL.

## 2026-12-26 · Phase I

Owner accepted Phase 0 and approved Phase I including replacement of the empty Python 3.12 environment. Current configuration supersedes the earlier fallback and separate environment plan. Select .venv\Scripts\python.exe under the repository root in PyCharm. Standard CPython 3.13.0, uv 0.13.15, uv_build, editable data-migration-framework 0.1.0. See [setup](../README.md) for local caches and commands.

Git already reported unborn main at entry. No branch command needed. All seven staged object IDs remained identical. Review six staged IDE files and the original staged pyproject.toml before committing. The working module filename changed from datamigrationframework.iml to data-migration-framework.iml during setup. The new IDE file is ignored. No IDE edits, staging, commits or pushes by the agent.

### Installed versions

- SQLAlchemy 2.1.10, Alembic 1.20.1, psycopg and psycopg-binary 3.3.11, pandas 3.1.2, Pydantic 2.14.4, pydantic-settings 2.16.4, Faker 40.83.0, PyYAML 6.0.5, FastAPI 0.168.5, Uvicorn 0.58.0, Streamlit 1.69.0, HTTPX 0.29.0, email-validator 2.4.0.
- pytest 9.2.0, pytest-bdd 9.0.1, pytest-cov 7.1.0, pytest-playwright 0.10.0, Playwright 1.66.1, Ruff 0.17.8. Browser download deferred.

### Checks and handoff

- uv lock, uv lock --check and uv sync --locked succeeded. uv pip check --python .venv\Scripts\python.exe confirmed all 73 packages compatible. uv run python --version reported 3.13.0. uv run python -c "import data_migration_framework" succeeded.
- uv run ruff format src tests reformatted one file. uv run ruff check . and uv run ruff format --check . passed. Locked repeats passed.
- uv run pytest -v passed 10 tests. uv run pytest --cov=data_migration_framework --cov-report=term-missing passed 10 with 51/51 statements covered. uv run --locked pytest tests/unit -q passed 10. Only Phase I code is measured.
- Settings use DMF_ variables and .env. Defaults bind API 8001 and dashboard 8501 to loopback. Separate SQLite paths and PostgreSQL ports, roles and database names are validated. Logging uses a single application handler and excludes configuration secrets.
- Get-Command found neither docker nor docker-compose. PyYAML parsed both postgres:17 services. Compose validation and execution are BLOCKED locally. No services started. Development uses loopback 5433 and a volume, tests use loopback 5434 and tmpfs. Set distinct passwords before Compose validation.

Phase II awaits explicit approval and accessible Docker or isolated PostgreSQL services. Provision restricted roles and live safety checks before destructive fixtures. No database behavior has been verified.

## 2026-12-26 · Phase 0

Documentation only. Phase I awaits explicit owner approval. No installation, database creation, service startup, application work, commit or push.

### Baseline and checks

- Get-Location and Get-ChildItem -Force -Name identified the repository root with .git, .idea, .venv and pyproject.toml. git ls-files and git --no-optional-locks status --short --branch --untracked-files=all showed unborn master, seven staged additions including pyproject.toml and six IDE files. Three IDE files also had working changes and .idea/misc.xml was untracked.
- Get-Content pyproject.toml,.venv/pyvenv.cfg showed datamigrationframework 0.1.0, Python >=3.12, no declared dependencies and a 3.12 environment referencing uv-managed 3.12.13.
- python --version returned 3.14.6. py -0p listed 3.14, default 3.14t and 3.13. py -3.13 --version confirmed 3.13.0. uv python list --only-installed --no-cache --offline also found 3.12.13. Select standard 3.13.0 in a separate local environment in Phase I.
- uv --version returned 0.13.15 (4beab0863). git --version returned 2.52.0.windows.1.
- docker --version, docker compose version and docker version --format '{{.Server.Version}}' failed because docker was unavailable on PATH. Get-Command found neither docker-compose nor psql. Test-Path for the usual Docker Desktop CLI under Program Files returned false. Engine availability, Compose version and PostgreSQL connectivity remain unverified.

### Risks and open decisions

Phase I can proceed independently after approval. Verify dependency resolution under 3.13 and use 3.12 only if needed. Resolve Docker access or identify isolated PostgreSQL services before II. Docker remains necessary for VII. No system installation authorized. Before first commit the owner should decide whether staged IDE metadata belongs in version control.

The 3–5 hour target is tight for cross-service testing and guides. Prioritize the vertical slice and defer optional features. Measure memory and synchronous request duration at 10,000 customers. Source regeneration may yield conflicts and unexpected target rows by design. Invalid rates measure injected rows, not downstream rejection counts. See [architecture](ARCHITECTURE.md) for rollback and evidence rules.

### Review

Phase 0 verification covers document consistency, links, phase coverage and Git inventory. Application tests, runtime safety and CI remain unverified until implementation. Next authorized work after approval is [Phase I](IMPLEMENTATION_PLAN.md).
