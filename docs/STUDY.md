# Study the migration one record at a time

Start with the [quick start](QUICK_START.md). The paths below are relative to [the Python package](../src/data_migration_framework). Follow one customer, one account and one transaction through the demo before exploring invalid data in isolated tests.

1. Read [architecture](ARCHITECTURE.md) and compare Pydantic settings in `core/settings.py` with SQLAlchemy Core metadata in `database/legacy/models.py` and `database/target/models.py`. Trace engine checks through `database/safety.py` and inspect the [Alembic revisions](../migrations/versions). Identify which role owns DDL.
2. Follow `generator.build` and [the mapping](../configs/migrations/banking.yaml) through [ETL](ETL_GUIDE.md) and [migration](MIGRATION_GUIDE.md). In `migration/manager.py` locate the three transaction scopes. Explain why a failed load can leave a run without partial business rows.
3. Compare `validation/reference.py` with the ETL rules. Use [reconciliation](RECONCILIATION_GUIDE.md) and [data checks](DATA_RECONCILIATION_GUIDE.md) to trace a one-unit fault through `reconciliation/financial.py` and `reporting/export.py`.
4. Read [test setup](TESTING_GUIDE.md), [fixture ownership](../tests/conftest.py) and [QA strategy](QA_TEST_STRATEGY.md). Follow [Gherkin](GHERKIN_GUIDE.md) from [financial scenarios](../tests/bdd/features/financial.feature) to [pytest-bdd bindings](BDD_GUIDE.md).
5. Match a [FastAPI operation](API_GUIDE.md) to its [Streamlit view](DASHBOARD_GUIDE.md) and [Playwright test](PLAYWRIGHT_GUIDE.md). Compare HTTP contracts with rendered values.
6. Study [Docker isolation](DOCKER_GUIDE.md) and [CI evidence](CI_CD_GUIDE.md). Compare the first failed browser setup with [launcher regression tests](../tests/unit/test_launcher.py). Explain why coverage alone missed the failure.
