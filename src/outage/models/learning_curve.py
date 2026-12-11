"""Does more training data help? Train on more or less data; always score on the same validation year.

Windows: the last year of training with 25 %, 50 % and all of its sites (the 25 % point is about the size of
the old features_v1 training set), then the last 2 and 3 years with all sites.

    python -m outage.models.learning_curve

The validation year (and so the "exam") stays fixed, so differences come from the amount of training
history, not from an easier year. Hyperparameters are the ones chosen by train.py on the full training
window (read from the predictions' .meta.json), so only the data changes. Test rows are never loaded.
Writes report/tables/models/learning_curve_v{N}.csv and report/figures/models/learning_curve_val.png.
"""
from __future__ import annotations

import pandas as pd

from outage.evaluation.bootstrap import bootstrap_ci
from outage.evaluation.metrics import pr_auc, recall_at_budget
from outage.models.baselines import persistence_scores
from outage.models.classical import feature_columns, make_model
from outage.utils.seed import set_seed

MODELS = ("logreg", "rf", "lgbm")


def train_window(train: pd.DataFrame, years: int, day_col: str = "cutoff_ts") -> pd.DataFrame:
    """The last `years` calendar years of the training split (counted back from its final year)."""
    last = pd.to_datetime(train[day_col]).dt.year.max()
    return train[pd.to_datetime(train[day_col]).dt.year > last - years]


def site_sample(tr: pd.DataFrame, fraction: float, seed: int) -> pd.DataFrame:
    """Keep a random `fraction` of the sites (all their rows), so a smaller set looks like fewer sensors."""
    if fraction >= 1:
        return tr
    import numpy as np

    sites = np.sort(tr["site_id"].unique())
    keep = np.random.default_rng(seed).choice(sites, size=max(1, round(fraction * len(sites))), replace=False)
    return tr[tr["site_id"].isin(keep)]


WINDOWS = ((1, 0.25), (1, 0.5), (1, 1.0), (2, 1.0), (3, 1.0))   # (years, share of sites)


def learning_curve(feats: pd.DataFrame, params: dict, hps: dict[str, dict], seed: int,
                   windows: tuple = WINDOWS, n_boot: int = 1000) -> pd.DataFrame:
    """One row per (model, training years): sizes, val PR-AUC and recall@budget with 95 % day-bootstrap CIs."""
    if (feats["split"] == "test").any():
        raise ValueError("test rows passed to learning_curve(): drop them first (use load_features)")
    cols = feature_columns(feats)
    train, val = feats[feats["split"] == "train"], feats[feats["split"] == "val"]
    budget = params["decision"]["alert_budget_per_day"]
    metrics = {"pr_auc": lambda d: pr_auc(d["y"], d["score"]),
               f"recall_at_{budget}": lambda d: recall_at_budget(d, budget)}

    def row(model: str, n_years, frac, tr: pd.DataFrame, scores) -> dict:
        d = val[["cutoff_ts", "y"]].assign(score=scores)
        out = {"model": model, "train_years": n_years, "site_share": frac, "train_rows": len(tr),
               "train_from": str(pd.to_datetime(tr["cutoff_ts"]).min().date()) if len(tr) else "",
               "train_sites": tr["site_id"].nunique() if len(tr) else 0}
        for name, fn in metrics.items():
            pt, lo, hi = bootstrap_ci(d, fn, n=n_boot, seed=seed)
            out[name], out[f"{name}_lo"], out[f"{name}_hi"] = round(pt, 4), round(lo, 4), round(hi, 4)
        return out

    # the persistence rule does not learn: one row, the same at every amount of data
    rows = [row("persistence_recent", 0, 0, train.iloc[:0], persistence_scores(val, "recent"))]
    for y, frac in windows:
        tr = site_sample(train_window(train, y), frac, seed)
        for m in MODELS:
            if m not in hps:
                continue
            set_seed(seed)
            model = make_model(m, params, seed, cols, **hps[m]).fit(tr[cols], tr["y"])
            rows.append(row(m, y, frac, tr, model.predict_proba(val[cols])[:, 1]))
            print(f"  {m:7s} {y} yr {frac:.0%} sites  rows {len(tr):,}  PR-AUC {rows[-1]['pr_auc']:.3f}")
    return pd.DataFrame(rows)


def learning_curve_figure(t: pd.DataFrame, budget: int, out_dir):
    """Validation PR-AUC (left) and recall@budget (right) against the number of training rows, with 95 % CIs;
    the persistence rule (which does not train) is a dashed reference line."""
    import matplotlib.pyplot as plt

    from outage.eda.plots import save, style
    from outage.evaluation.diagnostics import MODEL_COLOR, MODEL_LABEL

    style()
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.8), layout="constrained")
    base = t[t["model"] == "persistence_recent"].iloc[0]
    for ax, metric, label in [(axes[0], "pr_auc", "PR-AUC"),
                              (axes[1], f"recall_at_{budget}", f"Recall at {budget} alerts/day")]:
        for i, m in enumerate(MODELS):
            s = t[t["model"] == m].sort_values("train_rows")
            if s.empty:
                continue
            nudge = (i - 1) * 2.5                         # thousand rows: keep the three CIs apart
            ax.errorbar(s["train_rows"] / 1000 + nudge, s[metric], yerr=[s[metric] - s[f"{metric}_lo"], s[f"{metric}_hi"] - s[metric]],
                        color=MODEL_COLOR.get(m), lw=2, marker="o", ms=6, capsize=3, label=MODEL_LABEL.get(m, m))
        ax.axhline(base[metric], color=MODEL_COLOR.get("persistence_recent"), lw=1.5, ls="--",
                   label="Persistence (7 days): no training")
        ax.set(xlabel="Training rows (thousands; site-days up to Dec 2021)", ylabel=f"{label} on validation 2022",
               xlim=(0, None))
        ax.set_title(label)
    axes[0].legend(fontsize=8, loc="lower right")
    fig.suptitle("More training data, same validation year (2022)", fontweight="bold", x=0.01, ha="left")
    return save(fig, out_dir, "learning_curve_val")


def main() -> None:
    from outage.config import REPO_ROOT, get_paths, load_params
    from outage.io import read_meta
    from outage.models.train import load_features

    params = load_params()
    version = params["artifacts"]["features_version"]
    seed = params["seed"]
    models_dir = get_paths(params).models
    hps = {}
    for m in MODELS:
        meta = models_dir / f"predictions_{m}_v{version}.meta.json"
        if not meta.exists():
            print(f"  skip {m}: not trained on v{version} (run outage.models.train {m})")
            continue
        hps[m] = read_meta(meta)["hyperparameters"]     # chosen by train.py on the full window
    t = learning_curve(load_features(params), params, hps, seed, n_boot=params["evaluation"]["n_bootstrap"])
    out = REPO_ROOT / "report" / "tables" / "models" / f"learning_curve_v{version}.csv"
    t.to_csv(out, index=False)
    fig = learning_curve_figure(t, params["decision"]["alert_budget_per_day"],
                                REPO_ROOT / "report" / "figures" / "models")
    print(t.to_string(index=False))
    print(f"wrote {out}\nwrote {fig}")


if __name__ == "__main__":
    main()
