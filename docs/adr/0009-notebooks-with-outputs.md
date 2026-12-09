# ADR 0009 — Notebooks with outputs, figures by command

- **Status:** Accepted (2026-12-09)

## Options
| | A. Keep notebook outputs + `reports/figures/` | B. Strip notebook outputs |
|---|---|---|
| Pro | A reviewer sees plots and analysis directly on GitHub | Clean git diffs |
| Con | Noisier diffs | The notebook looks empty on GitHub |

## Decision
**A.** Notebooks keep their outputs. The final README figures are produced by a command and saved
in `reports/figures/`, so notebooks stay light.
