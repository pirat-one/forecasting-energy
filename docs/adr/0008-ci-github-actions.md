# ADR 0008 — CI with GitHub Actions

- **Status:** Accepted (2026-12-09)

## Options
| | A. GitHub Actions from the start | B. Local checks only |
|---|---|---|
| Pro | Green badge shows quality; errors are visible immediately | Simpler |
| Con | One more configuration file | No visible proof for a reviewer |

## Decision
**A.** `.github/workflows/ci.yml` runs `ruff check`, `ruff format --check` and `pytest` on each push to `main` and on pull requests.

## Consequences
- Tests never use the network. They use fixtures and `data/sample/`.
