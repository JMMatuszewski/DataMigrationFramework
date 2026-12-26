# Reading a scenario

Open [idempotency.feature](../tests/bdd/features/idempotency.feature). Given builds two independent portfolios. When invokes the same transfer twice. Then checks six insertions followed by six skips. The last assertion verifies both history entries and unchanged values.

After [test setup](TESTING_GUIDE.md), run `uv run pytest tests/bdd -m idempotency -v` while postgres-test is running. Follow the [bindings](../tests/bdd/test_migration.py) and shared [steps](../tests/bdd/conftest.py). For a scenario outline, each Examples row becomes a case. See the [BDD walkthrough](BDD_GUIDE.md).
