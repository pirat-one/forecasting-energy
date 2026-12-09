# Architecture Decision Records

Each file records one design decision: the context, two options with pros and cons, the choice
and its consequences. Records are never deleted. If a decision changes, a new ADR supersedes it.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-dedicated-repository.md) | Dedicated repository | Accepted |
| [0002](0002-target-two-linked-parts.md) | Target: two linked parts (load, then price) | Accepted |
| [0003](0003-data-source-smard.md) | Data source: SMARD, period 2019–2025 | Accepted (one check open) |
| [0004](0004-timestamps-in-utc.md) | Store timestamps in UTC | Accepted |
| [0005](0005-data-layer-common-schema.md) | Data layer: one module per source, common schema | Accepted |
| [0006](0006-environment-uv-lockfile.md) | Environment: uv with lock file | Accepted |
| [0007](0007-processed-data-parquet-csv-sample.md) | Processed data: Parquet plus a CSV sample | Accepted |
| [0008](0008-ci-github-actions.md) | CI with GitHub Actions | Accepted |
| [0009](0009-notebooks-with-outputs.md) | Notebooks with outputs, figures by command | Accepted |
| [0010](0010-experiment-logging.md) | Experiment logging: results file, MLflow-compatible interface | Accepted |
