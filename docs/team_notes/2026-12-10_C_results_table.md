# One results table for every model (classical + neural networks)

**From:** Elise-Oyi (classical models) · **To:** @1realMicheal (neural networks), cc A, B, D · **Date:** 10 Dec 2026

A asked for **one comparison table**: every model scored by the same code, on the same rows, with the same
95 % day-bootstrap intervals against persistence. The classical models are done on `features_v2` (PR #12).
This note explains how the neural networks join the same table with no change to the comparison code.

## What the table compares

- **Data:** `features_v2`. Train 2019-2021, validation 2022, test 2023 (D-007). v1 results (and the v1 test
  period, Sep-Dec 2020) are not comparable.
- **Rows:** every validation site-day in `features_v2` (127,068 rows, 441 sites). Every model must score
  **all** of them. A model that skips rows (e.g. a sequence model that drops each site's first days) cannot
  be paired with the others, and `compare` stops with a message naming the missing rows.
- **Metrics:** PR-AUC, recall and precision at **10 alerts/day**, ECE, cost at 5:1 / 10:1 / 20:1. All come
  from `outage.evaluation.metrics`, with CIs from `outage.evaluation.bootstrap` (whole days resampled).

## What to do (about 10 lines at the end of a notebook)

1. Rerun training on `features_v2` with the split above (validation 2022 for early stopping and model
   choice). Do not load the 2023 rows.
2. Save validation predictions in D's schema, one file per model family, in Drive `ics553/models/`:

```python
from outage.config import load_params, get_paths
from outage.io import write_artifact

params = load_params()
# val_df: the validation rows of features_v2 (same site_id / cutoff_ts / y as the features file)
out = val_df[["site_id", "district", "cutoff_ts", "split", "y"]].copy()
out["score"] = probs          # predicted probability of an outage, one per row, no NaN
out["model"] = "gru"          # short name: mlp, gru, lstm, cnn1d, dl_ensemble ...
out["seed"] = 42              # or the ensemble's first seed
write_artifact(out, get_paths(params).models / "predictions_gru_v2.parquet", params)
```

   Train rows can be added too (with `split = "train"`); then the train-vs-validation gap is reported as well.
3. Run `python -m outage.models.compare`. It finds every `predictions_*_v2.parquet`, checks that the rows
   match, and rewrites `report/tables/models/val_comparison_v2.csv` and `cost_sensitivity_v2.csv` with the
   neural networks included.

## The final test run (2023), once

When the team has agreed the final model(s) and the budget:

- Classical models: `python -m outage.models.predict --final` writes `predictions_*_v2_test.parquet`. It
  only applies the saved models; nothing is refitted.
- Neural networks: score the 2023 rows with the saved networks and write
  `predictions_<name>_v2_test.parquet` in the same schema (`split = "test"`).
- Then `python -m outage.models.compare --split test` writes `test_comparison_v2.csv` and
  `cost_sensitivity_test_v2.csv`. This is the table for the Abstract, Introduction, Results 5.9 and
  Conclusion.

## Questions for you

1. Which neural network (or ensemble) should be the one row in the main table? The others can go in an
   appendix table.
2. Does any of your models need history windows that drop rows at the start of 2022? If so, we can pad the
   windows with 2021 data (no leakage: it is before the cutoff), so every validation row gets a score.
3. Chronos: A suggests keeping it as a clearly labelled exploratory extension. Agreed?
