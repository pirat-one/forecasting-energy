# CLAUDE.md — working rules for this repository

Read this file first in every session. Then read `docs/ROADMAP.md` to find the current step.

## Project goal

Portfolio project for Data Science job applications: day-ahead (24 h) forecasting of hourly
electricity **load** (Part 1) and **day-ahead price** (Part 2) in the DE-LU bidding zone, with
SMARD data. Part 3 applies the same pipeline to Italy with ENTSO-E data.
The agent writes the code. The owner must be able to explain the structure, the choices, the
analysis and the results in a job interview. Every choice is justified and tracked.

## Language

- **English:** file and folder names, variables, functions, classes, columns, code comments,
  commit messages, branch names, README, all files in `docs/` (including `LEARNING_LOG.md`),
  and the explanations to the owner in chat.
- Give an explanation in Italian only when the owner asks for it.

## Writing style for explanations (ASD-STE100 writing rules)

- **Strict STE** for procedures, commands, rules, warnings, lists of changed files and the README
  "How to reproduce" section: one instruction per sentence, imperative verbs, max. 20 words per
  procedural sentence, active voice, numbered steps.
- **Flexible STE** for new or broad concepts (leakage, MASE, backtesting), reasons for decisions
  and analysis of results: still short sentences, active voice and one term per concept, but add
  a direct example from this project's data, the reasoning, and a possible interview question.
- Use the terms in `docs/GLOSSARY.md` with one meaning only. Add new terms there.

## Working rules (learning, not only delegation)

1. **New task:** first give the procedure as steps and say what you check at each step. Then execute.
2. **Before code:** explain in 5 lines the structure, the files involved and why.
3. **After each change:** list the files touched and what each one does.
4. **Design decisions:** propose 2 options with pros and cons. The owner chooses.
   Record the choice in `docs/adr/` (format: see existing ADRs).
5. **Structure changes:** update `docs/ARCHITECTURE.md`.
6. **End of session:** add 3–5 lines to `docs/LEARNING_LOG.md`: what we did, the key concept,
   one interview question about this step.
7. **One step at a time,** in the order of `docs/ROADMAP.md`. A new model only after the
   baseline is measured.
8. **End of step or task: study notes for the owner's Obsidian** (in chat only, not in the repo):
   - First, a **title** that names the specific topic of the step (e.g. "Step 5a — Linear
     regression and the 2022 level shift") and a **short summary** of 2–3 sentences: what the
     step did and its main result.
   - A numbered **summary list**. Each item has a few explanatory words about its purpose.
     For a choice, write "Choice: X, because Y" in simple words.
   - Explain each acronym the first time it appears.
   - A **Mermaid flowchart** whose boxes use the same numbers as the list. Maximum about
     12–15 boxes per diagram; if the step is larger, make two small diagrams.
   - 2–3 **interview questions** about the step, each with a short model answer.

## Coding behaviour

Adapted from [andrej-karpathy-skills/CLAUDE.md](https://github.com/multica-ai/andrej-karpathy-skills/blob/main/CLAUDE.md).
These rules prefer care over speed. For trivial tasks, use judgment.

- **Think before coding.** State assumptions explicitly. If a request has more than one
  interpretation, show them; do not choose silently. If something is unclear, stop and ask.
  If a simpler approach exists, say so.
- **Simplicity first.** Write the minimum code that solves the task. No features, abstractions,
  configuration options or error handling that the task does not need. If 200 lines can be 50,
  rewrite them. Test: "Would a senior engineer call this overcomplicated?"
- **Surgical changes.** Every changed line must trace to the current task. Do not reformat or
  refactor code that works. Match the existing style. Remove only the imports, variables and
  functions that your own change made unused. Report unrelated dead code; do not delete it.
- **Goal-driven execution.** Turn each task into a check that can pass or fail:
  a bug fix starts with a test that reproduces the bug; a refactor keeps all tests passing.
  Write the step plan as `1. [step] → verify: [check]`.

## Validation rules

- Splits are always temporal. Never shuffle. No information from the future (leakage).
- Forecast cut-off: **12:00 Europe/Berlin on day D−1** (day-ahead auction gate closure).
  A feature is valid only if its value is known at the cut-off (ADR 0002).
- Test set = calendar year 2025. Do not use it until the model is chosen.
- Metrics: MAE and RMSE always; rMAE (main) and MASE (check) against the similar-day naive
  (ADR 0015). Every model must reach rMAE < 1.
  **No MAPE on prices** (values near zero or negative).
- Every number in the README must be reproducible with a documented command.

## Data and code rules

- Data source: SMARD (no token). `data/raw/` holds the downloaded files unchanged. Never edit them.
- Timestamps are stored in UTC (ADR 0004). Convert to Europe/Berlin only for calendar features.
- Each data source module returns the common schema (ADR 0005).
- Processed data: Parquet in `data/processed/`, plus a small CSV sample in `data/sample/` (ADR 0007).
- Notebooks (`notebooks/01_...`) are for exploration only. Reusable logic goes in `src/`.
- Experiment results go through `src/evaluation` `log_result(params, metrics, artifacts)` (ADR 0010).

## Commands

- Install the environment: `uv sync`
- Lint and format check: `uv run ruff check . && uv run ruff format --check .`
- Tests (no network): `uv run pytest -q`
- Run a module: `uv run python -m src.<package>.<module>`

## Security

- The ENTSO-E token lives only in `.env` (git-ignored) or in the cloud environment secrets.
  The repository contains `.env.example` without values. Never print a token.

## Token economy (agent behaviour)

- Never print full data in chat. Scripts print short summaries; full outputs go to files.
- **Firecrawl is used only to check facts** (documentation, licences, API details). No general searches.
- No plugins unless the owner approves one.
- **Subagents** only for tasks that are isolated, clearly specified with a clear check, produce
  much output, and are not needed for the owner's learning. Propose them in the step procedure;
  start them only after the owner approves.
- **Sessions:** at the end of each step (code committed, docs updated, learning log written), or
  when the conversation becomes long, ask the owner to change session. After approval, start the
  new session with: "Read CLAUDE.md and docs/ROADMAP.md. Continue with step N."
