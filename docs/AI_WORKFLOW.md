# AI-assisted development record

## 2026-12-27 - Phase VIII.1 through VIII.5

The owner authorized local release preparation and confirmed the 2026 Jacek Matuszewski MIT notice. Codex reviewed the repository, audited history and OSV results, rehearsed clean installs and prepared documentation, license and 1.0.0 metadata. See [commands, evidence, limitations and follow-up](PHASE_VIII.md). No source, tests, workflow or frozen revisions changed.

The initial fingerprint script assumed the bootstrap database name and mishandled empty psql output. It was rerun against dmf_demo with quiet output before testing. The GitHub connector returned 404 and gh was absent. Read-only API calls using existing local authentication confirmed visibility and job results. The disposable Linux runner needed libatomic1 for Playwright. A direct server port of 5434 triggered the expected identity refusal. A private loopback relay forwarded 5434 to 5432, preserving the guard. The retry reused the empty output directory after a directory creation error. Windows fixture schemas were checked before teardown. The temporary Linux database used tmpfs. Docker reported a jobs extension warning during Windows teardown, so resources were inventoried separately.

## Phase VIII.6 - Private checkpoint

The owner accepted the existing author and committer metadata, approved 1.0.0 and authorized one commit and push to private main. Public visibility and publication remain separate decisions. Codex rechecked the baseline, started Docker Desktop after the engine was unavailable and recorded candidate hashes. The 57 original comparisons matched. The extended inventory covers 67 entries including prior candidate evidence and credential volumes. The Windows pytest run passed 124 cases in 238.68 seconds with the expected Linux skip and two existing warnings. XML comparison confirmed all identifiers and 1731/1897 statements (91.25%). The uv checks, Ruff (98 files), actionlint, both Alembic comparisons, read-only launcher and rebuilt Compose demo verification passed. No fixture schemas remained and all 67 fingerprints matched. The GitHub connector returned 404, so the checkpoint uses the existing authenticated API access. Hosted CI and artifact inspection follow the push. The completion report records the post-push result without a second commit.

## 2026-12-26 - Phase VII.1 and VII.2

The owner authorized the Phase VII publication and then a single corrective commit and push. Codex inspected the failed push run and its digest-verified artifact 17939790397. Seven browser fixtures failed on launcher.py line 57 with errno 98. The original remote socket table was unavailable.

Codex reproduced the same one pass and seven setup errors in 7.52 s using the unmodified checkout in a temporary Linux runner. Its private PostgreSQL 17 tmpfs service used a loopback relay on 5434 to preserve the test allowlist. The slim runner required libatomic1 for the Playwright installer. No host dependency changed. A server-first close produced Linux TCP state 06 and a failed plain bind. Reuse succeeded. The original browser run also left TIME_WAIT entries on 18501 without a listener.

Codex changed only the temporary launcher bind on Linux and added tests for release, active listeners, socket options, closed connections and five safety refusals. The workflow, subprocess supervision and database checks stayed intact. After 41 BDD passes generated fresh browser evidence, uv run pytest tests/unit/test_launcher.py tests/e2e -q passed 17 in 36.65 s with the fix. Full serial pytest with package coverage and the 85% gate ran on both platforms. See [measurements](DEVELOPMENT_STATUS.md) and ignored reports/tests/phase-vii-2 XML files.

Verification included uv lock --check, uv sync --locked --check, uv pip check, Ruff, git diff --check, Alembic current and check, run.py --read-only --check, demo Compose build and scripts/smoke.py verify. Temporary Linux containers and their network were removed. The retained demo was never seeded. Hosted results must be checked against the new commit after pushing.

## 2026-12-26 - Phase VII

The owner authorized local implementation, isolated Docker builds, demo writes, test provisioning and cleanup. Codex checked git status, HEAD, commit count and git ls-remote, inspected fixture protections, hashed files with Get-FileHash and compared read-only SQL counts and ordered row digests. The first report query used report_id and was corrected to reconciliation_id. The baseline ran pytest with coverage and separate phase-vii-baseline.xml.

Codex implemented the shared image, isolated provisioning, CI, tests, guides and captured synthetic browser views. The parser already locked through pytest-bdd became a direct dependency for API imports. Offline lock resolution lacked cached metadata. Online uv resolution changed only two root dependency references. An early build lacked the pending scripts. After adding them, internal HTTP returned 400 until the exact api hostname was allowed for demo only. A browser check initially counted two 650 values and was corrected after inspection showed the third was the inserted count. Screenshots were reviewed after waiting for tables.

Commands and outcomes are recorded in [test setup](TESTING_GUIDE.md), [quick start](QUICK_START.md) and [status](DEVELOPMENT_STATUS.md). Both launcher modes used --check. Local BDD evidence used --junitxml=reports/tests/phase-vii-bdd.xml to preserve the original. Docker build context inspection used a BuildKit bind mount. PyYAML and containerized actionlint checked the workflow. The separate demo-vii-rehearsal project alone used down --volumes. The final read-only rehearsal confirmed the retained IDs and downloads. Repeated fingerprints matched. Git diff --check passed with a line-ending notice for uv.lock. Remaining work requires approval for Git operations, hosted validation and license attribution. No Phase VIII work.

## Phase VI · Local API, dashboard and browser tests

The owner authorized local implementation, Chromium installation, isolated mutations and read-only demonstration. Codex reviewed the repository at cdd7ad9, started the two stopped Compose services, provisioned only the temporary test database and captured read-only fingerprints. The initial fingerprint query needed an escaped SQL wildcard. The 97 existing tests passed in 49.62 s. That invocation already included new API files in coverage, so its 88% is not directly comparable with Phase V.

Codex implemented the versioned API, HTTP-only dashboard, supervised subprocesses, test clients, browser page object and guides. During verification the test environment override was moved after launcher configuration. Streamlit startup stalled with a shutdown watcher reading standard input. A private temporary control directory now signals the UI, and the API drains on pipe closure. A screenshot locator matched a hidden USD grid cell and was refined to use the currency heading. A browser disconnect produced a Windows socket reset and a nonzero UI exit during one capture. A separate shutdown check exited both processes cleanly in 0.58 s.

The first 113-test run passed in 165.99 s at 84%. AppTest initially attributed no statements to the dashboard file. Running the actual dashboard module from its in-process fixture retained the table assertions and measured dashboard execution directly. Browser server coverage is not merged. After an interrupted verification request the owner asked to retry. See [development status](DEVELOPMENT_STATUS.md) for final evidence, [test commands](PLAYWRIGHT_GUIDE.md) and [launcher instructions](DASHBOARD_GUIDE.md). No development mutations, commits or publication were authorized.

## 2026-12-26 · Phase V

The owner authorized executable business examples, isolated testing, evidence generation and documentation. Codex reviewed the repository and protected data, moved the original isolated fixture to tests/conftest.py for shared discovery, added nine features with explicit bindings and created deterministic portfolios. Production logic and grants remained unchanged. Ruff found a long test SQL line, corrected by splitting the statement. No application defect was reproduced.

Codex ran the [README commands](../README.md#executable-business-scenarios), focused suites, the single clean reconciliation node, idempotency selection and financial/negative intersection. The last three passed 1, 1 and 3 cases respectively. A Gherkin parser and XML comparison verified expanded scenario names against collection. [Measured results](DEVELOPMENT_STATUS.md) include all 97 tests, 95% coverage and read-only preservation evidence. Scope excludes commits, publication and Phase VI work.

## 2026-12-26 · Phase IV

The owner approved independent verification and report persistence without changing existing development data. Codex inspected baseline files and role grants, captured six fingerprints, implemented independent reference checks and exports, and added 0003_reports for the architecture's immutable report JSON. The shared disposable fixture moved to tests/integration/conftest.py. Test-only schema owners introduced controlled errors including one-cent changes and forged audit evidence.

An empty-data test omitted skipped and correctly failed accounting. Codex supplied the zero count and kept a separate negative assertion for missing evidence. Ruff identified long lines and formatting in new files, corrected before final verification. The complete tests and [CLI commands](../README.md#reconciliation) passed. Codex compared exported records to stored JSON, checked live fingerprints again and recorded [measured evidence](DEVELOPMENT_STATUS.md). No development migration, staging, commit or push.

## 2026-12-26 · Phase III

The owner authorized ETL implementation, additive upgrades, isolated tests and two insert-only development runs. Codex inspected the clean Git baseline, roles, source fingerprint and counts, built the [ETL stages](ETL_GUIDE.md), mapping, audit schema, manager and CLI, and ran the commands in [README](../README.md). A patch failed to create the migration package directory. Codex inspected the partial result and created the missing directory and files. Ruff required explicit strict=False for final partial batches. An intentional PostgreSQL division-by-zero fault in an isolated test confirmed business rollback and durable failure diagnostics.

The [verification record](DEVELOPMENT_STATUS.md) includes measured results. Full-row digests, stored issue tuples, source metadata, CLI history and target counts were checked independently of CLI load counters. No Git staging, commit, push or Phase IV implementation was authorized.

## Phase II.12 · Repository preparation

The owner approved index-only IDE cleanup and initial staging. Codex inspected Git history, origin and the candidate inventory, checked for local credentials and sensitive patterns, replaced machine-specific documentation paths and extended ignore rules. No application changes were requested.

## 2026-12-26 · Phase II

The owner reported installing Docker and WSL and approved database implementation, isolated test cleanup and empty-source generation. OpenAI Codex (GPT-6) inspected the repository, implemented roles, safety checks, schema, migrations, generator, CLI, tests and documentation, then ran the [README commands](../README.md). See [actual results](DEVELOPMENT_STATUS.md).

The initial shell could not resolve docker. A session-only PATH adjustment reached Docker Desktop. A file creation attempt failed while adding the integration directory. Inspected disk and applied the missing SQLite test separately. Ruff fixed imports and formatting, and a long migration line was split. Initial 27 tests passed at 80% coverage. Added a CLI round-trip and overwrite-refusal test, reaching 28 passing tests and 92%. Used a transactional test schema for downgrade so neither service's public tables were dropped. No Phase III work.

## 2026-12-26 · Phase I

The owner accepted Phase 0 and authorized initialization only, including local installs and replacement of an empty .venv. OpenAI Codex (GPT-6) inspected the repository, found main already selected and verified the old environment had no installed packages. Codex configured packaging, dependencies, local ignores, settings, logging, Compose, tests and documentation. No manual authorship is claimed.

The first uv pip check selected the base interpreter through UV_PYTHON. Repeated with the explicit project executable to verify all 73 packages. Ruff formatted one new file. Tests passed. Docker was unavailable and browser installation deferred. Git index hashes were compared before and after the IDE module filename changed. See [Phase I evidence](DEVELOPMENT_STATUS.md) for commands, results, versions and outstanding approvals.

Record work by phase with date, tool and known model, prompt summary, decisions, changed paths, actual checks and results, errors and remedies, owner approvals and limitations. Distinguish plans from executions and manual review from automated tests. Omit secrets and unknown usage metrics. Link detailed status evidence. Label generated contributions accurately.

## 2026-12-26 · Phase 0

OpenAI Codex (GPT-6) assisted with repository inspection, environment checks, specification review and drafting the six documents named in the [plan](IMPLEMENTATION_PLAN.md). The owner requested documentation only, a reproducible synthetic banking migration demo and an explicit pause before Phase I. This request authorized Phase 0 only.

Key decisions were to preserve the existing virtual environment, separate row and business identifiers, reject ambiguous duplicate groups, checkpoint committed loads and verify independently. See [architecture](ARCHITECTURE.md) and [verification record](DEVELOPMENT_STATUS.md). Docker commands failed discovery. Recorded the dependency gap without installing software. No application code or tests were produced or run.
