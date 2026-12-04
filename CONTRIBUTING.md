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

Before committing:
- Python: `ruff check .` and `pytest`
- Frontend: `npm run typecheck` and `npm run lint`
