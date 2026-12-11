"""Persistence baselines: "tomorrow looks like the recent past". Every model must beat these clearly.

EDA (docs/eda_summary.md): P(outage today) is 17.6 % after a long outage yesterday vs 7.7 % otherwise.
Both baselines only read `f_` columns, so they inherit the features' leakage guarantee.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from outage.evaluation.metrics import _pandas

ID_COLS = ["site_id", "district", "cutoff_ts", "split", "y"]   # carried into the predictions file


def persistence_scores(features, variant: str = "prev_day") -> np.ndarray:
    """Score each site-day from recent outage activity. Needs no fitting.

    variant
      "prev_day": f_prev_day_long (1 if the site had an outage >= 60 min in the past 24 h, else 0).
                  The textbook persistence rule from the team notes; binary, so many ties.
      "recent":   ranks by f_prev_day_long, then f_n_long_7d, then f_out_min_168h. Same idea with
                  more history, and a full ranking (useful for PR curves and the alert budget).
    """
    d = _pandas(features)
    prev = d["f_prev_day_long"].to_numpy(float)
    if variant == "prev_day":
        return prev
    if variant == "recent":
        # A few rows have no observed history (null minutes): count that as no observed outage.
        n7 = np.nan_to_num(d["f_n_long_7d"].to_numpy(float), nan=0.0)
        mins = np.nan_to_num(d["f_out_min_168h"].to_numpy(float), nan=0.0)
        # Lexicographic order squeezed into one score: each term is < 1 unit of the term before it.
        return prev + np.minimum(n7, 99) / 100 + np.minimum(mins, 10_080) / 10_080 / 1000
    raise ValueError(f"unknown variant {variant!r}: use 'prev_day' or 'recent'")


def persistence_predictions(features, variant: str = "prev_day", seed: int = 0) -> pd.DataFrame:
    """Predictions frame for D and the results table:
    site_id, district, cutoff_ts, split, y, score, model, seed.
    """
    d = _pandas(features)
    out = d[ID_COLS].copy()
    out["score"] = persistence_scores(d, variant)
    out["model"] = f"persistence_{variant}"
    out["seed"] = seed          # deterministic model; kept so every model shares one schema
    return out


def main() -> None:
    """python -m outage.models.baselines

    Scores both persistence baselines on train + val (never test: it is used once, for final numbers),
    writes models/predictions_baseline_v{N}.parquet for D, and prints the validation metrics.
    """
    import polars as pl

    from outage.config import get_paths, load_params
    from outage.evaluation.metrics import summary
    from outage.io import write_artifact

    params = load_params()
    paths = get_paths(params)
    version = params["artifacts"]["features_version"]
    src = paths.processed / f"features_v{version}.parquet"
    feats = pl.read_parquet(src).filter(pl.col("split") != "test").to_pandas()
    preds = pd.concat([persistence_predictions(feats, v) for v in ("prev_day", "recent")], ignore_index=True)

    budget = params["decision"]["alert_budget_per_day"]
    rows = []
    for (model, split), d in preds.groupby(["model", "split"]):
        for k in sorted({5, 10, budget}):
            rows.append({"model": model, "split": split, "k": k, **summary(d, k, is_prob=False)})
    print(pd.DataFrame(rows).round(3).to_string(index=False))

    out = paths.models / f"predictions_baseline_v{version}.parquet"
    write_artifact(preds, out, params, extra={"source": src.name, "splits": ["train", "val"],
                                              "models": sorted(preds["model"].unique())})
    print(f"\nwrote {len(preds):,} rows -> {out}")


if __name__ == "__main__":
    main()
