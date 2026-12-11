# ADR 0013 — Development environment and data access

- **Status:** Accepted (2026-12-11)

## Context
Each cloud session starts in a new, empty container. The setup script installs the libraries,
but the SMARD download takes about 10 minutes: 2,562 small HTTP requests for 15 MB of JSON.
The whole raw folder is 2.9 MB as a `.tar.gz`; all 7 series as one Parquet file are 2.6 MB.
The owner also wants a reusable, containerised setup (a CV skill), and uses VS Code locally.

## Options — E1: container setup
| | A. Dev Container now, Dockerfile in Extension 1 | B. Dockerfile + Dev Container now |
|---|---|---|
| Pro | 1–2 small files; useful now in VS Code; the Dockerfile comes when it has a job to run | Docker on the CV sooner |
| Con | The Dockerfile comes later | The image has nothing to run yet; rewritten in Extension 1 |

We need no custom system packages (only Python libraries in `uv.lock`), so a Dev Container
based on a ready image is enough for development.

## Options — E2: data access in new containers
| | A. SMARD API at each new session (current) | B. Snapshot of `data/raw/` as a GitHub Release asset |
|---|---|---|
| Pro | Nothing to build; always the original source | 1 request, a few seconds; raw files unchanged, so the manifest checksums still verify them; public and free |
| Con | About 10 minutes and 2,562 requests per session | A fixed snapshot; new data needs a new release (our period is fixed anyway) |

## Decision
**E1 = A** and **E2 = B** (owner's choice). Both are small tasks after step 2 (see ROADMAP).

- Dev Container: `.devcontainer/devcontainer.json` with a ready Python image, `uv` and
  `uv sync` as the post-create command. No Dockerfile now.
- Dockerfile: in Extension 1, for the daily batch forecast job. The Dev Container can then reuse it.
- Data snapshot: one `.tar.gz` of `data/raw/smard/` attached to a GitHub Release; the setup script
  downloads it and runs the manifest check. `src/data/smard.py` stays the reference download.
- Remote reading (DuckDB reads Parquet over HTTPS and fetches only the needed columns and row
  groups) is evaluated in Extension 2, together with dbt + DuckDB.

## Amendment (2026-12-11, step 2b)
Two facts changed the implementation of E2, not the decision:
- **The repository was private.** A setup script has no GitHub token, so it cannot download a
  private release asset. Owner's choice: make the repository public (it is a portfolio project;
  SMARD data is CC BY 4.0). Rejected option: keep it private and download with `gh` inside each
  session (one more manual step per session).
- **The agent session may not create releases.** Owner's choice: a manual GitHub Actions workflow
  (`.github/workflows/data-snapshot.yml`) downloads SMARD, checks the manifest and creates the
  release with `GITHUB_TOKEN`. Rejected option: manual upload in the web UI (not reproducible
  from the repository).
- `scripts/get_raw_data.sh` downloads the asset, unpacks it and runs `check_manifest()`. It skips
  the download if `manifest.csv` exists. The Dev Container runs it after `uv sync`.

## Consequences
- New cloud sessions get the data in seconds instead of minutes.
- `ARCHITECTURE.md` and the README "How to reproduce" section change when the tasks are done.
