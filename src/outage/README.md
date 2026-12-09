# `outage` package

Install once with `pip install -e .` from the repo root, then `import outage` works in notebooks, tests and the app.

| Module | Owner | Purpose | README |
|---|---|---|---|
| `config.py` | B | `params.yaml` + paths for Colab or laptop | — |
| `io.py` | B | Versioned Parquet + `.meta.json` | — |
| `schemas.py` | B (agreed with all) | Column contracts between stages | — |
| `pipeline.py` | B | `python -m outage.pipeline <stage>` | — |
| `utils/seed.py` | B | `set_seed()` for everyone | — |
| `data/` | B | Ingest, clean, events, hourly panel | [README](data/README.md) |
| `eda/` | B | Coverage, outage patterns, label sensitivity | [README](eda/README.md) |
| `features/` | B | Labels, features, splits | [README](features/README.md) |
| `models/` | C | Baselines, classical models, GRU | [README](models/README.md) |
| `evaluation/` | C | Metrics, bootstrap, diagnostics | [README](evaluation/README.md) |
| `fairness/` | D | Groups, disaggregated metrics, mitigation | [README](fairness/README.md) |

Functions marked `TODO(<member>, step N)` raise `NotImplementedError` until built.
