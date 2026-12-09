# Learning log

Add 3–5 lines at the end of each session: what we did, the key concept, one interview question.

## 2026-12-09 — Session 1: decisions and skeleton (step 0)
- **Done:** Chose target, data source, timezone, data layer, environment, data format, CI, notebooks
  and logging (ADRs 0001–0010). Created the repository skeleton and the roadmap.
- **Key concept:** In a day-ahead forecast, a feature is valid only if it is known at the cut-off
  (12:00 on D−1). This rule defines the safe lags and forbids actual generation values as features.
- **Interview question:** "Why did you store timestamps in UTC, and where do you still need local time?"
