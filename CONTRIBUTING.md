# Contributing to Overthinker Voice Engine (OVE)

Thank you for contributing to Overthinker Voice Engine.

## Branch Strategy

- `main`: stable release
- `develop`: integration branch
- `feature/*`: new features
- `fix/*`: bug fixes
- `release/*`: release preparation

## Commit Conventions

Use Conventional Commits:
- `feat:` new feature
- `fix:` bug fix
- `refactor:` code refactoring
- `test:` adding or updating tests
- `docs:` documentation updates
- `build:` build system or dependencies
- `chore:` maintenance tasks

## Quality Checks

Before committing, run the full verification suite:

```bash
bash scripts/release/verify_release.sh
```

Individual checks:
- Python: `.venv/bin/ruff format --check .`, `.venv/bin/ruff check .`, `.venv/bin/mypy services/api/app services/inference-worker engines database scripts/benchmark/run_benchmark.py scripts/benchmark/prepare_dataset.py`, and `.venv/bin/pytest -v`
- Frontend: `npm run typecheck`, `npm run lint`, `npm test`, `npm run build:web`, and `npm run build:desktop`
