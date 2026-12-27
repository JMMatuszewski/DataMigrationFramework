# Executable banking examples

Behavior-driven development (BDD) uses concrete examples to agree on observable behavior and automate acceptance checks. Gherkin is the plain-text language for these examples. pytest-bdd 9.0.1 turns them into pytest tests backed by Python step functions.

## Follow one complete scenario

From [reconciliation.feature](../tests/bdd/features/reconciliation.feature), including the shared precondition and feature tags:

```gherkin
@bdd @regression @reconciliation
Feature: Detect differences independently of migration statistics

  Background:
    Given two independent customer portfolios

  @smoke
  Scenario: A correct migration reconciles every eligible row
    When the bank records are migrated
    And the run is reconciled
    Then all 6 eligible records match without discrepancies
```

These are the corresponding functions from [tests/bdd/conftest.py](../tests/bdd/conftest.py). Their imports and fixtures live in that file.

```python
@given("two independent customer portfolios")
def portfolios(case: Case) -> None:
    portfolio(case, 1, "PLN", "100.05", "12.50")
    portfolio(case, 2, "EUR", "-1.00", "-3.25")


@when("the bank records are migrated")
def transfer(case: Case) -> None:
    case.runs.append(migrate(case.settings, engine=case.engine, batch_size=1))


@when("the run is reconciled", target_fixture="report")
def check_run(case: Case) -> Report:
    return reconcile(
        case.settings, case.runs[-1]["run_id"], engine=case.engine, mapping_path=case.mapping
    )


@then(parsers.parse("all {n:d} eligible records match without discrepancies"))
def exact(report: Report, n: int) -> None:
    assert report.status == "PASS" and not report.discrepancies
    assert report.statistics["total"]["matched"] == report.statistics["total"]["eligible"] == n
```

1. The Background runs for each scenario in this feature. Given prepares two separate synthetic families. [portfolio](../tests/bdd/support.py) writes one customer, one account and one transaction to SQLite per family.
2. When calls [migrate](../src/data_migration_framework/migration/manager.py) through the restricted runtime engine. Batch size one deliberately separates duplicate rows. The returned run UUID selects the history entry.
3. And inherits the preceding step type, here When. [reconcile](../src/data_migration_framework/reconciliation/service.py) computes reference values and reads the real PostgreSQL target. The decorator's target_fixture exposes its return value as report for this scenario.
4. Then parses 6 as an integer using {n:d}. Checking both eligible and matched counts protects against a misleading pass on an empty population. The expectation comes from the two families defined by the example.

## Discovery and isolation

Pytest discovers [test_migration.py](../tests/bdd/test_migration.py) and [test_reconciliation.py](../tests/bdd/test_reconciliation.py). Each calls scenarios() with explicit feature paths relative to its module. pytest-bdd generates one test per ordinary scenario and one per Examples row in each outline. The shared decorators in the BDD conftest are visible to both modules. More specialized decorators are defined in the module that binds their feature. No test depends on another test running first.

The function-scoped isolated fixture in [tests/conftest.py](../tests/conftest.py) creates a temporary SQLite location and a unique schema in dmf_test. Alembic upgrades only that schema. The Case fixture initializes SQLite and stores run IDs, snapshots and configuration per test. A guarded schema owner is used only for deliberate changes to test evidence. Reports go inside the temporary folder. The XML test result survives scenario cleanup. Keep execution serial because migrations take a session lock across the target.

## Choose a test design

- Use a Scenario for one business story. Given states the starting point, When performs an action, Then verifies its outcome. But can introduce an unexpected surviving fact, as in the rollback example.
- Use Scenario Outline when the same rule applies to multiple inputs. In [quality.feature](../tests/bdd/features/quality.feature), the balance 12.3 must become 1230 minor units. The next valid example does not depend on that row. Each Examples row creates a separate invocation.
- A Data Table supplies several records to one step in one invocation. The datatable argument is a list of rows including a header. The financial_table step compares three currencies in a single scenario. It does not derive expected amounts from the migration code.
- Tags become pytest markers. The feature tag @bdd selects the entire suite. @financial crosses feature boundaries. @smoke identifies a short critical path. Register new markers in pyproject.toml because strict markers are enabled.

## Run and diagnose

Use the repository root and the [README setup](../README.md). PostgreSQL test roles and the test service must be ready. Running the migration CLI against development is unnecessary.

```powershell
uv run pytest tests/bdd --collect-only -q
uv run pytest tests/bdd -m idempotency -v
uv run pytest tests/bdd/test_reconciliation.py::test_a_correct_migration_reconciles_every_eligible_row -v
uv run pytest tests/bdd -m "financial and negative" -v
$bdd = 'reports/tests/bdd-results.xml'
if (Test-Path $bdd) { $bdd = "reports/tests/bdd-$([guid]::NewGuid()).xml" }
uv run pytest tests/bdd --junitxml=$bdd -v
```

The idempotency marker selects its single feature. Use the collected node ID to run an individual scenario. For a parameterized test, quote the complete node ID including brackets. A feature must be bound to a Python module before it can appear in collection.

If a step is undefined, check the exact sentence after Examples substitution, decorator type, parser, parameter names and fixture visibility. A missing fixture often means a plain text parser was used where a parameterized parser was needed. Inspect a failure with -vv -x --tb=long. Check whether setup, the business action or the assertion failed. Compare the observed primary key, reason code or amount with the explicit example. For a genuine defect keep the failing test and document reproduction steps. Never change a rule merely to get a green test.

To add a case, start with the observable business decision. Reuse an existing step if its meaning matches. Otherwise add a narrowly scoped decorator, then bind any new feature once with scenarios(). Run collection, the specific node and the complete suite. Update the [traceability matrix](QA_TEST_STRATEGY.md) and regenerate the XML. Review failures, errors and skips as well as the case count.
