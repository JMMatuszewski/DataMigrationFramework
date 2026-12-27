# Changelog

## 1.0.0 - Unreleased

First portfolio release candidate. Release date pending.

- Established a Python 3.13 package, locked environment, isolated database roles and Alembic schema history. Added deterministic synthetic banking records in SQLite and a constrained PostgreSQL target.
- Added configurable mappings, validation, transactional inserts, rejection history, repeatable loads and conflict preservation.
- Added independent reconciliation with per-currency financial checks, persistent reports and JSON and CSV evidence.
- Exposed the workflow through FastAPI and Streamlit. Added pytest, executable Gherkin, database integration tests and Chromium workflows.
- Added an isolated Docker demonstration and GitHub Actions checks. Corrected Linux launcher port reuse after reproducing browser setup failures.
- Prepared MIT licensing, installation guidance and a [verification record](docs/PHASE_VIII.md).
