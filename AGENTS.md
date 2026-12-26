# Repository instructions

## Approval policy

Work autonomously within the approved phase and sandbox. Routine repository reads and edits, non-destructive inspection, approved local dependency installs, tests, Ruff, corrections, documentation and minor decisions need no conversational confirmation. Keep updates concise. Respect tool approvals and never bypass restrictions.

Before system-wide installs, global configuration changes, unrelated edits, destructive database operations, major architectural changes, commits, pushes or publication, obtain explicit approval. State the proposed action, exact command when applicable, reason, affected resources and risks. Existing approval covers only its specified scope.

## Development rules

- Before work read PROJECT_SPEC.md, docs/DEVELOPMENT_STATUS.md, docs/ARCHITECTURE.md and the current phase in docs/IMPLEMENTATION_PLAN.md. Inspect existing files and Git status. Respect phase boundaries. Phase II requires explicit approval after Phase I.
- Deliver complete working functionality for the authorized phase. Leave no placeholders or unfinished MVP behavior at release. Run verification commands, diagnose failures and fix implementation errors. Never weaken tests to pass, fabricate results or claim unexecuted commands ran. Stop and report genuine blockers.
- Use English, meaningful names, type hints, focused modules preferably under 500 lines, Ruff formatting and linting, structured logging and clear exception handling. Explain non-obvious decisions in comments. Separate domain logic from infrastructure and views. Prefer composition. Avoid circular imports, duplication, premature optimization and excessive abstraction.
- Keep writes inside this repository. Leave global configuration untouched. No global dependencies without approval. Preserve unrelated user edits and staged changes. Never commit secrets, generated databases or sensitive runtime data. Never commit, push or publish without explicit approval for that action.
- Use synthetic data only. Require explicit confirmation for destructive user operations. Never perform destructive database actions on unverified targets. Follow the isolation checks in docs/ARCHITECTURE.md before fixture setup and teardown.
- Decide minor details autonomously and document important architectural decisions. Obtain approval before major requirement, architecture, security or data safety changes.
- After every phase update docs/DEVELOPMENT_STATUS.md and record actual AI-assisted work per docs/AI_WORKFLOW.md. Include commands, results, errors, corrections, approvals, limitations and remaining work.
