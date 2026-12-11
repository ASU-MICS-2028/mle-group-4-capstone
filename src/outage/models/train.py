"""Train any model by name with fixed seeds; save the model file and train/val predictions.

    python -m outage.models.train logreg

Rules (models/README.md): fit on train, choose hyperparameters on val, never touch test here
(test is scored once, at the end, by predict.py).
"""
from __future__ import annotations

import argparse
import itertools

import pandas as pd

from outage.evaluation.metrics import expected_calibration_error, pr_auc, recall_at_budget
from outage.models.baselines import ID_COLS
from outage.models.classical import feature_columns, make_model
from outage.utils.seed import set_seed


def load_features(params: dict) -> pd.DataFrame:
    """features_v{N}.parquet as pandas, WITHOUT the test rows (so they cannot be used by accident)."""
    import polars as pl

    from outage.config import get_paths

    version = params["artifacts"]["features_version"]
    path = get_paths(params).processed / f"features_v{version}.parquet"
    return pl.read_parquet(path).filter(pl.col("split") != "test").to_pandas()


def hp_grid(model_name: str, params: dict) -> list[dict]:
    """Every hyperparameter combination to try: params.yaml -> models.<name>.grid."""
    grid = params["models"][model_name]["grid"]
    keys = list(grid)
    return [dict(zip(keys, values)) for values in itertools.product(*(grid[k] for k in keys))]


def _val_metrics(val: pd.DataFrame, scores, budget: int) -> dict:
    d = val[["cutoff_ts", "y"]].assign(score=scores)
    return {"pr_auc": pr_auc(d["y"], d["score"]), "recall_at_budget": recall_at_budget(d, budget),
            "ece": expected_calibration_error(d["y"], d["score"])}


LOWER_IS_BETTER = {"ece"}
SELECTABLE = {"pr_auc", "recall_at_budget", "ece"}


def _better(new: float, old: float | None, key: str) -> bool:
    """Is `new` a better validation score than `old`? NaN never wins (and never blocks a later real score)."""
    import math

    if new is None or math.isnan(new):
        return False
    if old is None or math.isnan(old):
        return True
    return new < old if key in LOWER_IS_BETTER else new > old


def tune(model_name: str, params: dict, seed: int, feats: pd.DataFrame):
    """Fit one model per grid point on TRAIN, score it on VAL, keep the best by params.evaluation.select_by.

    Returns (best fitted model, best hp, table with one row per grid point).
    """
    if (feats["split"] == "test").any():
        raise ValueError("test rows passed to tune(): drop them first (use load_features)")
    cols = feature_columns(feats)
    train, val = feats[feats["split"] == "train"], feats[feats["split"] == "val"]
    budget = params["decision"]["alert_budget_per_day"]
    key = params["evaluation"].get("select_by", "pr_auc")
    if key not in SELECTABLE:
        raise ValueError(f"evaluation.select_by must be one of {sorted(SELECTABLE)}, not {key!r}")

    rows, best = [], None
    for hp in hp_grid(model_name, params):
        set_seed(seed)
        model = make_model(model_name, params, seed, cols, **hp).fit(train[cols], train["y"])
        m = _val_metrics(val, model.predict_proba(val[cols])[:, 1], budget)
        # grid values kept as written (6 stays 6, not 6.0); None in a grid (e.g. max_depth) -> "none"
        rows.append({**{k: "none" if v is None else v for k, v in hp.items()}, **m})
        if _better(m[key], None if best is None else best[2][key], key):
            best = (model, hp, m)
    if best is None:
        raise ValueError(f"every grid point scored NaN on {key}: check the validation rows")
    table = pd.DataFrame(rows).astype({k: object for k in hp_grid(model_name, params)[0]})
    return best[0], best[1], table


def predictions_frame(model, feats: pd.DataFrame, model_name: str, seed: int) -> pd.DataFrame:
    """D's schema: site_id, district, cutoff_ts, split, y, score, model, seed."""
    out = feats[ID_COLS].copy()
    out["score"] = model.predict_proba(feats[feature_columns(feats)])[:, 1]
    out["model"] = model_name
    out["seed"] = seed
    return out


def train(model_name: str, params: dict, seed: int, feats: pd.DataFrame | None = None):
    """Tune on val, save the model file, train/val predictions and the tuning table. Returns the outputs.

    One seed per run (params.seed). params.evaluation.n_seeds is for the neural-network ensembles; the
    classical models are deterministic given the seed, and the predictions file holds that one seed."""
    import joblib

    from outage.config import REPO_ROOT, get_paths
    from outage.io import write_artifact

    paths = get_paths(params)
    version = params["artifacts"]["features_version"]
    feats = load_features(params) if feats is None else feats
    model, hp, table = tune(model_name, params, seed, feats)

    paths.models.mkdir(parents=True, exist_ok=True)
    model_path = paths.models / f"{model_name}_v{version}_seed{seed}.joblib"
    joblib.dump(model, model_path)
    preds = predictions_frame(model, feats, model_name, seed)
    pred_path = paths.models / f"predictions_{model_name}_v{version}.parquet"
    write_artifact(preds, pred_path, params, extra={"splits": ["train", "val"], "hyperparameters": hp,
                                                    "model_file": model_path.name})
    tables = REPO_ROOT / "report" / "tables" / "models"
    tables.mkdir(parents=True, exist_ok=True)
    table.round(4).to_csv(tables / f"{model_name}_tuning_v{version}.csv", index=False)
    return model, hp, table, preds


def main() -> None:
    from outage.config import REPO_ROOT, load_params
    from outage.evaluation.bootstrap import bootstrap_ci, paired_bootstrap_diff
    from outage.models.baselines import persistence_predictions
    from outage.models.classical import feature_columns as fcols, logreg_coefficients, tree_importances

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model", choices=["logreg", "rf", "lgbm"])
    args = ap.parse_args()

    params = load_params()
    seed, version = params["seed"], params["artifacts"]["features_version"]
    budget, n_boot = params["decision"]["alert_budget_per_day"], params["evaluation"]["n_bootstrap"]
    feats = load_features(params)
    model, hp, table, preds = train(args.model, params, seed, feats)

    print("Tuning on validation (one row per setting tried):")
    print(table.round(3).to_string(index=False))
    print(f"\nChosen: {hp}")

    # Compare with the baseline to beat, on the same validation rows.
    val = preds[preds["split"] == "val"].sort_values(["cutoff_ts", "site_id"]).reset_index(drop=True)
    base = persistence_predictions(feats[feats["split"] == "val"], "recent")
    base = base.sort_values(["cutoff_ts", "site_id"]).reset_index(drop=True)
    ap_fn = lambda d: pr_auc(d["y"], d["score"])
    rb_fn = lambda d: recall_at_budget(d, budget)
    print(f"\nValidation, 95% CIs by day ({n_boot} resamples). Selection-biased: the hyperparameters were")
    print("chosen on these same rows and persistence was not tuned. The final claim is made on test (2023).")
    for name, d in [(args.model, val), ("persistence_recent", base)]:
        p = bootstrap_ci(d, ap_fn, n=n_boot, seed=seed)
        r = bootstrap_ci(d, rb_fn, n=n_boot, seed=seed)
        print(f"  {name:20s} PR-AUC {p[0]:.3f} [{p[1]:.3f}, {p[2]:.3f}]   "
              f"recall@{budget} {r[0]:.3f} [{r[1]:.3f}, {r[2]:.3f}]")
    for label, fn in [("PR-AUC", ap_fn), (f"recall@{budget}", rb_fn)]:
        dpt, lo, hi = paired_bootstrap_diff(val, base, fn, n=n_boot, seed=seed)
        verdict = "better" if lo > 0 else ("worse" if hi < 0 else "no clear difference")
        print(f"  {args.model} - persistence {label}: {dpt:+.3f} [{lo:+.3f}, {hi:+.3f}] -> {verdict}")

    tables = REPO_ROOT / "report" / "tables" / "models"
    if args.model == "logreg":
        coefs = pd.DataFrame(logreg_coefficients(model), columns=["feature", "coefficient"])
        coefs.to_csv(tables / f"logreg_coefficients_v{version}.csv", index=False)
        print("\nLargest coefficients (effect per 1 sd on the log-odds):")
        print(coefs.head(12).to_string(index=False))
    else:
        imp = pd.DataFrame(tree_importances(model, fcols(feats)), columns=["feature", "importance_share"])
        imp.to_csv(tables / f"{args.model}_importances_v{version}.csv", index=False)
        print("\nMost used features (share of built-in importance; rough, see diagnostics):")
        print(imp.head(12).to_string(index=False))


if __name__ == "__main__":
    main()
