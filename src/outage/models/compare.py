"""One comparison table for every model on the validation split (the results table for the report).

    python -m outage.models.compare

Reads models/predictions_*_v{N}.parquet (written by baselines.py and train.py), computes each metric with
a 95 % CI by day, and the paired difference against the baseline to beat (persistence_recent).
Writes report/tables/models/val_comparison_v{N}.csv. Test rows are never read here.
"""
from __future__ import annotations

import pandas as pd

from outage.evaluation.bootstrap import bootstrap_ci, paired_bootstrap_diff
from outage.evaluation.metrics import expected_calibration_error, pr_auc, recall_at_budget

BASELINE = "persistence_recent"


def load_val_predictions(params: dict) -> dict[str, pd.DataFrame]:
    """{model name: its validation rows, sorted the same way so models can be paired}."""
    import polars as pl

    from outage.config import get_paths

    version = params["artifacts"]["features_version"]
    out = {}
    for path in sorted(get_paths(params).models.glob(f"predictions_*_v{version}.parquet")):
        df = pl.read_parquet(path).filter(pl.col("split") == "val").to_pandas()
        for name, d in df.groupby("model"):
            out[name] = d.sort_values(["cutoff_ts", "site_id"]).reset_index(drop=True)
    return out


def comparison_table(preds: dict[str, pd.DataFrame], budget: int, n_boot: int, seed: int) -> pd.DataFrame:
    metrics = {"pr_auc": lambda d: pr_auc(d["y"], d["score"]),
               f"recall_at_{budget}": lambda d: recall_at_budget(d, budget)}
    base = preds.get(BASELINE)
    rows = []
    for name, d in preds.items():
        row = {"model": name, "n": len(d), "pos_rate": round(d["y"].mean(), 3)}
        for m, fn in metrics.items():
            pt, lo, hi = bootstrap_ci(d, fn, n=n_boot, seed=seed)
            row[m], row[f"{m}_ci"] = round(pt, 3), f"[{lo:.3f}, {hi:.3f}]"
            if base is not None and name != BASELINE:
                dpt, dlo, dhi = paired_bootstrap_diff(d, base, fn, n=n_boot, seed=seed)
                row[f"{m}_vs_baseline"] = f"{dpt:+.3f} [{dlo:+.3f}, {dhi:+.3f}]"
        row["ece"] = round(expected_calibration_error(d["y"], d["score"]), 3) if d["score"].between(0, 1).all() else None
        rows.append(row)
    return pd.DataFrame(rows).sort_values("pr_auc", ascending=False).reset_index(drop=True)


def main() -> None:
    from outage.config import REPO_ROOT, load_params

    params = load_params()
    version = params["artifacts"]["features_version"]
    table = comparison_table(load_val_predictions(params), params["decision"]["alert_budget_per_day"],
                             params["evaluation"]["n_bootstrap"], params["seed"])
    out = REPO_ROOT / "report" / "tables" / "models" / f"val_comparison_v{version}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(table.to_string(index=False))
    print(f"\nwrote {out.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
