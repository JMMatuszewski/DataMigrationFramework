# Implementation plan

Each phase depends on the preceding accepted phase unless stated otherwise. Commands below are planned PowerShell checks. Run from the repository root with repository-local caches and temporary paths. Record actual outcomes, failures, fixes and outstanding risks in each completion report. Add tests alongside behavior from the start.

## Phase 0 — Master Project Specification

Start with the initialized repository and owner brief. Inspect files, Git and tool versions. Deliver PROJECT_SPEC.md, AGENTS.md and the architecture, plan, AI workflow and status documents in docs/. Verify with git --no-optional-locks status --short --branch --untracked-files=all, python --version, py -0p, uv --version, docker --version and docker compose version. Review all six documents for consistency. Accept when tool gaps and risks are recorded, migration and isolation rules are explicit, phases are measurable and only documentation was added. Report inspection, versions, files, decisions, clarifications, risks, acceptance, Git status and readiness.

## Phase I — Project Initialization and Environment

Owner-approved revision. Use the standard .venv after confirming the prior environment contains no important dependencies. Preserve IDE metadata. Use main and prepare both PostgreSQL Compose services without starting them.

1. Reinspect Git and pyproject.toml. Use data-migration-framework 0.1.0 and Python >=3.13,<3.14. Set session-local UV_PROJECT_ENVIRONMENT to .venv under the repository and UV_CACHE_DIR, TEMP, TMP and test artifact paths inside the repository. Disable interpreter downloads. Record the PyCharm interpreter path. Check available Docker and Compose commands again.
2. Add .gitignore for environments, caches, secrets, databases, reports, logs and local IDE files. Ignoring files does not unstage existing entries. Preserve the index. Add a secret-free .env.example with separate development and test settings.
3. Configure src packaging, runtime and development groups from PROJECT_SPEC.md, Ruff, pytest and coverage. Generate uv.lock, sync locally and add package metadata, validated settings and tests for safe defaults. Add README setup commands. Leave database initialization for II.

Verify with uv lock --check, uv sync --locked --python 3.13, uv run --locked python -V, uv run --locked python -c "import data_migration_framework", uv run --locked ruff check ., uv run --locked ruff format --check . and uv run --locked pytest tests/unit -q. Accept when imports, settings tests and quality checks pass under the selected interpreter, lock is current and generated files are ignored. Report versions, environment path, changed files, results and PostgreSQL readiness.

## Phase II — Database Systems and Synthetic Data Generation

Requires a working Compose installation or verified separate local PostgreSQL services. Deliver development and isolated test configuration, early Compose database services, Alembic schema, SQLite creation and seeded generator. Implement confirmation and fixture guards first. Test relationship counts, all defect classes and reproducibility.

Verify with docker compose config --quiet when using Compose and uv run pytest tests/integration -k "schema or generator or isolation" -q against live isolated databases. Accept when fresh test upgrades work, unsafe fixtures refuse, all three sizes generate, same inputs reproduce rows and invalid source data is permitted while target constraints reject violations. Report database identities without credentials, counts and guard evidence.

## Phase III — ETL Engine and Migration Management

Build a clean 100-customer path through all three tables first. Deliver validated YAML mappings, registry, ordered extraction, transformations, row checks, transactional loader, manager and persistent run checkpoints. Add mixed data, rerun, conflict and forced late failure cases.

Verify with uv run pytest tests/unit tests/integration -q. Accept when clean keys survive, unchanged reruns add zero, conflicts preserve old values, bad parents block children and forced failure leaves all business tables unchanged with a failed audit record. Report outcomes per entity and rollback evidence.

## Phase IV — Data Validation, Reconciliation and Reporting

Complete preflight, independent comparisons, report finalization and JSON/CSV exports. Test missing and unexpected keys, equal-count swaps, altered fields, rejected rows, post-commit errors and exact currency deltas.

Verify with uv run pytest tests/integration -k "validation or reconciliation or report" -q. Accept when known discrepancies match expected details, per-currency totals are exact and both exports agree with persisted history after reopening. Report measured counts, deltas and failure states.

## Phase V — Gherkin, BDD and Automated Testing

Deliver real pytest-bdd features and reusable steps for customer, account and transaction migration, transformation, invalid input, duplicate prevention, idempotency, monetary reconciliation, referential integrity, rollback and reporting. Use business language, tags, Feature, Background, Scenario, Scenario Outline, Examples, Given, When, Then, And and suitable data tables. Expand unit and real database regression tests.

Verify with uv run pytest tests/bdd --junitxml=reports/bdd.xml and uv run pytest tests/unit tests/integration tests/bdd --cov=data_migration_framework --cov-report=term-missing. Accept when all eleven areas execute real operations and pass, artifact reflects results and core coverage is measured against the 85% goal. Report scenario outcomes and uncovered risks.

## Phase VI — REST API and Streamlit Dashboard

Expose the architecture contracts, OpenAPI and six dashboard sections. Add HTTPX tests and a Playwright smoke journey using isolated services and a repository-local browser installation. Verify missing BDD results, confirmation, errors and downloads.

Run uv run pytest tests/api -q and uv run pytest tests/e2e -q. Accept when browser generation through report export works, replay skips identical data, API errors match contracts and UI uses only HTTP. Report endpoint and browser evidence.

## Phase VII — Documentation, Docker and CI/CD

See [quick start](QUICK_START.md), [Docker](DOCKER_GUIDE.md), [CI](CI_CD_GUIDE.md) and [verification](DEVELOPMENT_STATUS.md). Local implementation and checks are complete. Hosted execution and any Git publication require separate authorization.

Complete Dockerfile, Compose, local runner, README and GitHub Actions for locked setup, lint, isolated tests, coverage and browser smoke. Publish ports on loopback only. Write docs/ETL_GUIDE.md, docs/BDD_GUIDE.md, docs/GHERKIN_GUIDE.md, docs/TESTING_GUIDE.md, docs/MIGRATION_GUIDE.md and docs/DATA_RECONCILIATION_GUIDE.md with real symbols, paths and executable examples.

Verify with docker compose config --quiet, docker compose build, docker compose up -d --wait on a dedicated demo project and uv run pytest -q with isolated test settings. Accept when documented startup and examples work from clean state and workflow steps pass locally. Report build, examples and CI evidence separately. Remote CI remains unverified until actually run.

## Phase VIII — Final Review, Verification and Release Preparation

The [review record](PHASE_VIII.md) covers VIII.1 architecture and correctness, VIII.2 security and dependencies, VIII.3 isolated installation, VIII.4 portfolio documentation and VIII.5 local release preparation. VIII.6 authorizes staging the 18 reviewed files, one private commit and push, then verification of the resulting CI jobs and artifact. Tags, visibility changes and public release remain outside scope.

Review requirements, tracked artifacts and AI record. Rehearse all sizes, mixed defects, replay, conflict, rollback and exports. Run uv lock --check, uv run ruff check ., uv run ruff format --check ., uv run pytest --cov=data_migration_framework --cov-report=term-missing and git status --short. Accept when required suites pass without unexplained skips, evidence matches reports, secrets and runtime data are excluded and all MVP requirements are accounted for. Report measured performance, coverage, limitations and release readiness. No automatic commit, push or publication.
