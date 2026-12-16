"""Experiment results log (ADR 0010).

All results go through `log_result(params, metrics, artifacts)`. It appends one row to
`reports/results.csv`. The column prefixes `params.` and `metrics.` follow MLflow, so that
extension 1 can replace only the body of this function.
"""

from pathlib import Path

import pandas as pd

RESULTS_PATH = Path("reports/results.csv")


def log_result(
    params: dict, metrics: dict, artifacts: list[str], path: Path = RESULTS_PATH
) -> None:
    """Append one run as one row. New keys add new columns; old rows get empty cells."""
    row = {
        "logged_at_utc": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
        **{f"params.{key}": value for key, value in params.items()},
        **{f"metrics.{key}": value for key, value in metrics.items()},
        "artifacts": ";".join(artifacts),
    }
    table = pd.DataFrame([row])
    if path.exists():
        table = pd.concat([pd.read_csv(path), table], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False)
