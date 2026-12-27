# Continuous integration and delivery boundaries

[CI](../.github/workflows/ci.yml) automatically checks proposed changes. Continuous delivery would additionally keep a releasable build ready for an authorized release. Continuous deployment would automatically promote it to a running environment. This project tests image construction and local operation only. No registry login, release or public deployment occurs.

## Reading the workflow

A push to main, pull request targeting main or workflow_dispatch event schedules two independent jobs. Each gets a clean Ubuntu 24.04 runner. Steps within a job share its checkout and execute in order. New runs cancel older runs for the same ref. The token grants contents read only. Checkout disables persisted credentials. The workflow pins [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1), [setup-uv v10.4.2](https://github.com/astral-sh/setup-uv/releases/tag/v10.4.2) and [upload-artifact v7.0.2](https://github.com/actions/upload-artifact/releases/tag/v7.0.2) by commit.

### Tests (30 minutes)

Install Python 3.13 and uv 0.13.15. UV_LOCKED prevents an implicit lock refresh. Check the lock, sync, check the installed environment and run both Ruff gates. scripts/local_env.py creates six distinct random local passwords on a fresh runner. No repository secrets are required. Only postgres-test starts, on loopback 5434 with tmpfs storage. Bootstrap and upgrade use target test. The same endpoint, role, owner and path checks guard each disposable fixture.

Chromium and Linux system dependencies install on the runner. PLAYWRIGHT_BROWSERS_PATH points under .tmp. The first pytest invocation creates genuine BDD XML for the browser fixture. The second runs all tests serially, including BDD, once for coverage. Never add those totals together. See [local commands](TESTING_GUIDE.md).

JUnit and coverage XML, service state and available failure PNGs and traces are collected for seven days even after a test failure. Terminal coverage lists missed lines. Falling below 85% fails the suite. Coverage targets data_migration_framework in the pytest process including AppTest. Separate servers, container scripts and browser subprocesses are outside that measurement. No environment files, databases or general log directories are selected.

### Demo (20 minutes)

The run ID and attempt isolate Compose resources. The job validates the template and builds the shared image. It starts writable, runs scripts/smoke.py seed, stops, starts read-only and runs verify. These commands exercise the real API, six files, feature parsing and write denial. The dashboard probe includes an internal request to api. Browser journeys run in the test job. The demo job prints service state and removes its own runner volumes on exit.

## Investigating failures

Inspect the first failing step. Dependency or lint errors occur before service setup. For PostgreSQL errors verify the selected service, credentials and migration head. Never redirect tests to development. Inspect JUnit cases and open retained traces locally with uv run playwright show-trace followed by the trace path. An early setup error may leave no artifacts. A successful artifact upload cannot override failing tests.

Local validation used PyYAML, actionlint, Windows quality and test commands and Linux application containers. To repeat the workflow check in PowerShell with Docker available, pipe the workflow through the validator.

```powershell
Get-Content .github/workflows/ci.yml -Raw | docker run --rm -i --network none rhysd/actionlint:latest -
```

## Hosted verification

[First push run 52017670136](https://github.com/JMMatuszewski/DataMigrationFramework/actions/runs/52017670136) on 6d3af6d failed. Docker verification passed in 81 seconds. The tests job took 108 seconds and successfully uploaded test-evidence. The standalone BDD selection passed all 41 cases. The full suite recorded 109 passes and seven Chromium setup errors at 91.18% coverage. Coverage alone cannot establish browser readiness.

[Corrective run 52020150494](https://github.com/JMMatuszewski/DataMigrationFramework/actions/runs/52020150494) verified `07dcdf29d18cc7d6a9454b577df5d1b73280dac2`. [Automated tests](https://github.com/JMMatuszewski/DataMigrationFramework/actions/runs/52020150494/job/160842375451) and [Docker verification](https://github.com/JMMatuszewski/DataMigrationFramework/actions/runs/52020150494/job/160842375194) passed. The archive records 125 passes including 41 BDD and eight Chromium cases, with 1,732 of 1,897 statements covered (91.30%). The workflow stayed unchanged. Linux reproduction isolated TIME_WAIT on a recently closed port. The probe now enables address reuse on Linux while preserving Windows listener protection. Nine regression cases cover the launcher. The authorized VIII.6 push triggers a separate run. Its outcome is pending at commit time.

The [launcher diagnosis](PLAYWRIGHT_GUIDE.md#linux-port-reuse) explains the correction. For each new push check the [CI runs](https://github.com/JMMatuszewski/DataMigrationFramework/actions/workflows/ci.yml) for the exact commit. Require both jobs to pass. Verify the artifact digest, all eight browser cases, nine Linux launcher cases, full suite XML and coverage XML. Local verification cannot certify the next hosted run.

## License review

The [MIT license](../LICENSE) covers this project. Dependencies retain their own terms. Installed direct package metadata indicates MIT for SQLAlchemy, Alembic, Gherkin, Pydantic and settings, Faker, PyYAML, FastAPI, pytest, pytest-bdd, pytest-cov and Ruff. pandas, Uvicorn and HTTPX list BSD-3-Clause. Streamlit and pytest-playwright list Apache 2.0. email-validator lists Unlicense and psycopg lists LGPL-3.0-only. Review binary distributions, notices, transitive packages and base image terms before redistribution. This inventory is not a legal audit.
