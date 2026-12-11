"""One comparison table for every model on the validation split (the results table for the report).

    python -m outage.models.compare

Reads models/predictions_*_v{N}.parquet (written by baselines.py and train.py), computes each metric with
a 95 % CI by day, and the paired difference against the baseline to beat (persistence_recent).
Writes report/tables/models/val_comparison_v{N}.csv. Test rows are never read here.
"""
from __future__ import annotations

import pandas as pd

from outage.evaluation.bootstrap import bootstrap_ci, paired_bootstrap_diff
from outage.evaluation.metrics import expected_calibration_error, pr_auc, precision_at_budget, recall_at_budget

BASELINE = "persistence_recent"


def load_predictions(params: dict, split: str = "val") -> dict[str, pd.DataFrame]:
    """{model name: its rows of `split`, sorted the same way so models can be paired}.

    val: predictions_*_vN.parquet (train.py, baselines.py, and any other model in D's schema, e.g. the
    neural networks); test: predictions_*_vN_test.parquet (predict.py --final)."""
    import polars as pl

    from outage.config import get_paths

    version = params["artifacts"]["features_version"]
    pattern = f"predictions_*_v{version}.parquet" if split == "val" else f"predictions_*_v{version}_{split}.parquet"
    out = {}
    for path in sorted(get_paths(params).models.glob(pattern)):
        df = pl.read_parquet(path).filter(pl.col("split") == split).to_pandas()
        for name, d in df.groupby("model"):
            if name in out:
                raise ValueError(f"model name {name!r} appears in more than one predictions file ({path.name}); "
                                 "give each model a unique name")
            out[name] = d.sort_values(["cutoff_ts", "site_id"]).reset_index(drop=True)
    return out


PRED_COLUMNS = ["site_id", "district", "cutoff_ts", "split", "y", "score", "model", "seed"]   # D's schema


def check_same_rows(preds: dict[str, pd.DataFrame], expected_rows: int | None = None) -> None:
    """Every model must be scored on exactly the same validation site-days (same sites, days and labels),
    or the paired comparison is meaningless. Raises with what differs, per model, against the baseline
    (or the first model). Typical cause: a sequence model that drops each site's first days.

    expected_rows: rows of this split in features_vN (from its .meta.json). Models are compared with the
    reference model, so this also checks the reference itself covers the whole split; otherwise rows that
    every model missed would go unnoticed (e.g. baseline file missing, stale, or filtering rows)."""
    if not preds:
        raise ValueError("no predictions found: expected predictions_*_vN.parquet in the models folder")
    if BASELINE not in preds:
        print(f"warning: {BASELINE} not found; comparing every model with {next(iter(preds))!r} instead")
    ref_name = BASELINE if BASELINE in preds else next(iter(preds))
    key = lambda d: d[["site_id", "cutoff_ts"]].astype(str).agg("|".join, axis=1)
    ref = preds[ref_name]
    ref_keys = set(key(ref))
    problems = []
    if expected_rows is not None and len(ref_keys) != expected_rows:
        problems.append(f"{ref_name}: {len(ref_keys):,} site-days but features has {expected_rows:,} in this "
                        "split (reference model missing rows, or from another build?)")
    for name, d in preds.items():
        missing = [c for c in ("site_id", "cutoff_ts", "y", "score") if c not in d]
        if missing:
            problems.append(f"{name}: missing columns {missing} (schema: {PRED_COLUMNS})")
            continue
        if d["score"].isna().any():
            problems.append(f"{name}: {int(d['score'].isna().sum())} NaN scores")
        dup = int(d.duplicated(["site_id", "cutoff_ts"]).sum())
        if dup:
            problems.append(f"{name}: {dup:,} duplicated site-days (several seeds under one model name? "
                            "average the seeds into one score per site-day first)")
            continue
        k = set(key(d))
        if k != ref_keys:
            problems.append(f"{name}: {len(ref_keys - k):,} val site-days missing and {len(k - ref_keys):,} extra "
                            f"vs {ref_name} ({len(ref_keys):,} rows)")
        elif len(d) != len(ref):
            problems.append(f"{name}: {len(d):,} rows vs {len(ref):,} in {ref_name}")
        elif not (d["y"].to_numpy() == ref["y"].to_numpy()).all():
            problems.append(f"{name}: labels differ from {ref_name} on the same rows (wrong label version?)")
    if problems:
        raise ValueError("predictions are not comparable:\n  " + "\n  ".join(problems))


def load_val_predictions(params: dict) -> dict[str, pd.DataFrame]:
    return load_predictions(params, "val")


def _slim(d: pd.DataFrame) -> pd.DataFrame:
    """Only the columns the metrics read: makes each bootstrap resample much cheaper on big tables."""
    return d[["cutoff_ts", "y", "score"]]


def train_val_gap(params: dict) -> pd.DataFrame:
    """PR-AUC on train vs val per model. A large drop = the model fits train-period patterns that do not
    carry over (overfitting or a shift between periods)."""
    import polars as pl

    from outage.config import get_paths

    version = params["artifacts"]["features_version"]
    rows = []
    for path in sorted(get_paths(params).models.glob(f"predictions_*_v{version}.parquet")):
        df = pl.read_parquet(path).filter(pl.col("split").is_in(["train", "val"])).to_pandas()
        for name, d in df.groupby("model"):
            tr, va = d[d["split"] == "train"], d[d["split"] == "val"]
            rows.append({"model": name, "pr_auc_train": round(pr_auc(tr["y"], tr["score"]), 3),
                         "pr_auc_val": round(pr_auc(va["y"], va["score"]), 3),
                         "pos_rate_train": round(tr["y"].mean(), 3), "pos_rate_val": round(va["y"].mean(), 3)})
    t = pd.DataFrame(rows)
    t["drop"] = (t["pr_auc_train"] - t["pr_auc_val"]).round(3)
    return t.sort_values("drop", ascending=False).reset_index(drop=True)


def split_sizes(params: dict) -> pd.DataFrame:
    """Rows, outage rate, sites and dates per split, copied from B's features_v{N}.meta.json (no data read)."""
    from outage.config import get_paths
    from outage.io import read_meta

    version = params["artifacts"]["features_version"]
    meta = read_meta(get_paths(params).processed / f"features_v{version}.parquet")
    return pd.DataFrame(meta["per_split"])[["split", "rows", "positives", "pos_rate", "sites", "from", "to"]]


def _baseline(preds: dict) -> pd.DataFrame | None:
    """The baseline to beat; warn (rather than silently drop the *_vs_baseline columns) if it is missing."""
    if BASELINE not in preds:
        import warnings

        warnings.warn(f"{BASELINE} predictions not found: no *_vs_baseline columns. Run outage.models.baselines.",
                      stacklevel=3)
    return preds.get(BASELINE)


def cost_sensitivity(preds: dict[str, pd.DataFrame], budget: int, ratios: list[float], n_boot: int,
                     seed: int) -> pd.DataFrame:
    """Mean daily cost per model for each c_FN : c_FP ratio (c_FP = 1), with a 95 % day-bootstrap CI and the
    paired difference from the baseline. Lower is better. Also reports the cost of sending no alerts."""
    from outage.evaluation.metrics import daily_cost_at_budget

    preds = {m: _slim(d) for m, d in preds.items()}
    base = _baseline(preds)
    rows = []
    for r in ratios:
        fn = lambda d, r=r: daily_cost_at_budget(d, budget, cost_fn=r, cost_fp=1)
        any_d = next(iter(preds.values()))
        no_alerts = float(any_d.groupby("cutoff_ts")["y"].sum().mean() * r)
        for name, d in preds.items():
            pt, lo, hi = bootstrap_ci(d, fn, n=n_boot, seed=seed)
            row = {"ratio_fn_fp": r, "model": name, "cost_per_day": round(pt, 2), "cost_ci": f"[{lo:.2f}, {hi:.2f}]",
                   "cost_no_alerts": round(no_alerts, 2), "saving_vs_no_alerts": round(1 - pt / no_alerts, 3) if no_alerts else float("nan")}
            if base is not None and name != BASELINE:
                dpt, dlo, dhi = paired_bootstrap_diff(d, base, fn, n=n_boot, seed=seed)
                row["vs_baseline"] = f"{dpt:+.2f} [{dlo:+.2f}, {dhi:+.2f}]"
            rows.append(row)
    return pd.DataFrame(rows)


def comparison_table(preds: dict[str, pd.DataFrame], budget: int, n_boot: int, seed: int) -> pd.DataFrame:
    metrics = {"pr_auc": lambda d: pr_auc(d["y"], d["score"]),
               f"recall_at_{budget}": lambda d: recall_at_budget(d, budget)}
    preds = {m: _slim(d) for m, d in preds.items()}
    base = _baseline(preds)
    rows = []
    for name, d in preds.items():
        row = {"model": name, "n": len(d), "pos_rate": round(d["y"].mean(), 3)}
        for m, fn in metrics.items():
            pt, lo, hi = bootstrap_ci(d, fn, n=n_boot, seed=seed)
            row[m], row[f"{m}_ci"] = round(pt, 3), f"[{lo:.3f}, {hi:.3f}]"
            if base is not None and name != BASELINE:
                dpt, dlo, dhi = paired_bootstrap_diff(d, base, fn, n=n_boot, seed=seed)
                row[f"{m}_vs_baseline"] = f"{dpt:+.3f} [{dlo:+.3f}, {dhi:+.3f}]"
        row[f"precision_at_{budget}"] = round(precision_at_budget(d, budget), 3)   # share of alerts that hit
        # ECE only for probability scores: the persistence rules are 0/1 flags or rankings, not probabilities
        row["ece"] = (None if name.startswith("persistence")
                      else round(expected_calibration_error(d["y"], d["score"]), 3))
        rows.append(row)
    return pd.DataFrame(rows).sort_values("pr_auc", ascending=False).reset_index(drop=True)


def main() -> None:
    import argparse

    from outage.config import REPO_ROOT, load_params

    ap = argparse.ArgumentParser(description="Comparison and cost tables for every model in D's schema.")
    ap.add_argument("--split", choices=["val", "test"], default="val",
                    help="test needs predictions_*_vN_test.parquet from `predict --final`")
    split = ap.parse_args().split
    params = load_params()
    version = params["artifacts"]["features_version"]
    preds = load_predictions(params, split)
    sizes = split_sizes(params).set_index("split")["rows"]
    check_same_rows(preds, expected_rows=int(sizes[split]))
    table = comparison_table(preds, params["decision"]["alert_budget_per_day"],
                             params["evaluation"]["n_bootstrap"], params["seed"])
    tables = REPO_ROOT / "report" / "tables" / "models"
    tables.mkdir(parents=True, exist_ok=True)
    out = tables / f"{split}_comparison_v{version}.csv"
    table.to_csv(out, index=False)
    if split == "val":
        print("Validation comparison. Selection-biased: each model's settings were chosen on these rows and the")
        print("baseline was not tuned. It ranks the models; the final model-vs-persistence claim is made on test.")
    else:
        print("TEST comparison (2023, scored once): the result the report's conclusions rest on.")
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(table.to_string(index=False))
    cost = cost_sensitivity(preds, params["decision"]["alert_budget_per_day"],
                            params["decision"]["cost_ratio_sensitivity"], params["evaluation"]["n_bootstrap"],
                            params["seed"])
    cost_name = f"cost_sensitivity_v{version}.csv" if split == "val" else f"cost_sensitivity_{split}_v{version}.csv"
    cost.to_csv(tables / cost_name, index=False)
    print(f"\nCost per day ({split}; c_FP = 1, lower is better):")
    print(cost.to_string(index=False))
    if split == "test":
        print(f"\nwrote {out.relative_to(REPO_ROOT)} and {cost_name}")
        return
    split_sizes(params).round(4).to_csv(tables / f"split_sizes_v{version}.csv", index=False)
    gap = train_val_gap(params)
    gap.to_csv(out.parent / f"train_val_gap_v{version}.csv", index=False)
    print("\nTrain vs validation PR-AUC:")
    print(gap.to_string(index=False))
    print(f"\nwrote {out.relative_to(REPO_ROOT)} and train_val_gap_v{version}.csv")


if __name__ == "__main__":
    main()
