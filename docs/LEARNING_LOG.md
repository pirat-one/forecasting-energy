# Learning log

Add 3–5 lines at the end of each session: what we did, the key concept, one interview question.

## 2026-12-09 — Session 1: decisions and skeleton (step 0)
- **Done:** Chose target, data source, timezone, data layer, environment, data format, CI, notebooks
  and logging (ADRs 0001–0010). Created the repository skeleton and the roadmap.
- **Key concept:** In a day-ahead forecast, a feature is valid only if it is known at the cut-off
  (12:00 on D−1). This rule defines the safe lags and forbids actual generation values as features.
- **Interview question:** "Why did you store timestamps in UTC, and where do you still need local time?"

## 2026-12-10 — Session 2: data download (step 1)
- **Done:** `src/data/smard.py` downloads 7 SMARD series (366 weekly files each) to `data/raw/smard/`
  with a SHA-256 manifest, and loads them in the common schema. 61,368 rows per series, 0 duplicates,
  a second run downloads 0 files. Closed the licence and 15-minute price checks (ADR 0003, ADR 0011).
- **Finding:** SMARD generation forecasts are published at 18:00 D−1, after our 12:00 cut-off:
  a leakage risk to solve at the start of Part 2.
- **Key concept:** An idempotent, checksummed download makes the raw data reproducible and
  verifiable: anyone can re-run it and prove that the input files are the same.
- **Interview question:** "After 2025-10-01 the auction is in 15-minute products. What does your
  hourly price mean, and how did you check it?"
