"""PR and calibration curves, recall at every alert budget, error analysis, permutation importance.

    python -m outage.evaluation.diagnostics

Validation split only (test is used once, at the end). Figures -> report/figures/models/,
tables (the numbers behind every figure) -> report/tables/models/. Uses the EDA figure style so all
report figures look like one set.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

from outage.eda.plots import GRID, SERIES, TEXT_2, figure, save
from outage.evaluation.metrics import _pandas, alert_probability, pr_auc, recall_at_budget

# Fixed colour per model in every figure (colour follows the model, never its rank).
MODEL_ORDER = ["logreg", "rf", "lgbm", "persistence_recent", "persistence_prev_day"]
MODEL_COLOR = dict(zip(MODEL_ORDER, SERIES))
MODEL_LABEL = {"logreg": "Logistic regression", "rf": "Random forest", "lgbm": "LightGBM",
               "persistence_recent": "Persistence (7 days)", "persistence_prev_day": "Persistence (yesterday)"}


def _ordered(preds: dict) -> list[str]:
    return [m for m in MODEL_ORDER if m in preds] + [m for m in preds if m not in MODEL_ORDER]


def pr_curves(preds: dict[str, pd.DataFrame], out_dir: Path) -> Path:
    """Precision-recall curve per model, with the no-skill line (= positive rate)."""
    fig, ax = figure(6.5, 4.2)
    for m in _ordered(preds):
        d = preds[m]
        prec, rec, _ = precision_recall_curve(d["y"], d["score"])
        ax.plot(rec, prec, color=MODEL_COLOR.get(m, GRID), lw=2,
                label=f"{MODEL_LABEL.get(m, m)} (PR-AUC {pr_auc(d['y'], d['score']):.3f})")
    base = next(iter(preds.values()))["y"].mean()
    ax.axhline(base, color=TEXT_2, lw=1, ls="--")
    ax.annotate(f"no skill = positive rate {base:.3f}", (0.02, base), xytext=(0, -11), textcoords="offset points",
                ha="left", fontsize=8, color=TEXT_2)
    ax.set(xlabel="Recall (share of outages caught)", ylabel="Precision (share of alerts that were outages)",
           xlim=(0, 1), ylim=(0, None), title="Precision-recall on validation")
    ax.legend(fontsize=8, loc="upper right")
    return save(fig, out_dir, "pr_curves_val")


def recall_by_budget(preds: dict[str, pd.DataFrame], budget: int, out_dir: Path, tables: Path,
                     ks: range = range(1, 41)) -> Path:
    """Recall when the crew can act on k alerts per day, for every k: the decision curve."""
    rows = [{"model": m, "k": k, "recall": recall_at_budget(preds[m], k)} for m in _ordered(preds) for k in ks]
    t = pd.DataFrame(rows)
    t.round(4).to_csv(tables / "recall_by_budget_val.csv", index=False)
    fig, ax = figure(6.5, 4.0)
    for m in _ordered(preds):                     # a legend, not end labels: the model lines overlap
        s = t[t["model"] == m]
        ax.plot(s["k"], s["recall"], color=MODEL_COLOR.get(m, GRID), lw=2, label=MODEL_LABEL.get(m, m))
    ax.legend(fontsize=8, loc="upper left", title="lines that overlap scored the same", title_fontsize=7)
    ax.axvline(budget, color=TEXT_2, lw=1, ls=":")
    ax.annotate(f"current budget k = {budget}", (budget, 0.02), xytext=(4, 0), textcoords="offset points",
                fontsize=8, color=TEXT_2)
    ax.set(xlabel="Alerts per day (k)", ylabel="Recall (share of outages caught)", ylim=(0, None),
           xlim=(0, ks[-1]))
    ax.set_title("Outages caught vs alerts per day, validation")
    return save(fig, out_dir, "recall_by_budget_val")


def calibration(preds: dict[str, pd.DataFrame], out_dir: Path, tables: Path, n_bins: int = 10) -> Path:
    """Reliability diagram: mean predicted probability vs observed rate, in equal-count bins.
    Only models whose scores are probabilities (not the persistence rules)."""
    models = [m for m in _ordered(preds) if not m.startswith("persistence")]
    rows = []
    fig, ax = figure(5.0, 4.2)
    top = 0.0
    for m in models:
        d = preds[m]
        b = pd.qcut(d["score"].rank(method="first"), n_bins, labels=False)
        g = d.groupby(b).agg(mean_pred=("score", "mean"), observed=("y", "mean"), n=("y", "size")).reset_index(drop=True)
        g.insert(0, "model", m)
        rows.append(g)
        top = max(top, g["mean_pred"].max(), g["observed"].max())
        ax.plot(g["mean_pred"], g["observed"], "o-", color=MODEL_COLOR.get(m, GRID), ms=6, lw=2,
                label=MODEL_LABEL.get(m, m))
    pd.concat(rows).round(4).to_csv(tables / "calibration_val.csv", index=False)
    lim = top * 1.1
    ax.plot([0, lim], [0, lim], color=TEXT_2, lw=1, ls="--")
    ax.annotate("perfect calibration", (lim, lim), xytext=(-4, -12), textcoords="offset points", ha="right",
                fontsize=8, color=TEXT_2)
    ax.set(xlim=(0, lim), ylim=(0, lim), xlabel="Mean predicted probability (bin)",
           ylabel="Observed outage rate (bin)", title="Calibration on validation (10 equal-size bins)")
    ax.legend(fontsize=8, loc="upper left")
    return save(fig, out_dir, "calibration_val")


def error_by_group(preds: dict[str, pd.DataFrame], budget: int, group: str) -> pd.DataFrame:
    """Recall at the budget broken down by a group (district, month): where are outages missed?
    Alerts are still ranked across ALL sites each day (the real decision), then counted per group."""
    rows = []
    for m in _ordered(preds):
        d = preds[m].copy()
        d["p_alert"] = alert_probability(d, budget)
        if group == "month":
            d["month"] = pd.to_datetime(d["cutoff_ts"]).dt.strftime("%Y-%m")
        for g, s in d.groupby(group):
            pos = s["y"].sum()
            rows.append({"model": m, group: g, "site_days": len(s), "outages": int(pos),
                         "pos_rate": s["y"].mean(), "alerts": s["p_alert"].sum(),
                         "recall_at_budget": (s["p_alert"] * s["y"]).sum() / pos if pos else np.nan,
                         "pr_auc": pr_auc(s["y"], s["score"])})
    return pd.DataFrame(rows)


SMALL_DISTRICTS = ["Swedru", "Koforidua", "Asesewa", "Asamankese", "Suhum", "Dodowa"]   # B, v2: tiny in train


def group_small_districts(d: pd.DataFrame, small=SMALL_DISTRICTS) -> pd.DataFrame:
    """Merge districts that are too small to report on their own into one 'Other (small)' group."""
    out = d.copy()
    out["district"] = out["district"].where(~out["district"].isin(small), "Other (small)")
    return out


def error_by_district_figure(t: pd.DataFrame, budget: int, out_dir: Path,
                             models=("logreg", "lgbm", "persistence_recent"), max_groups: int = 12) -> Path:
    """Recall at the budget for the districts with the most outages (bars), as a horizontal bar chart."""
    t = t[t["model"].isin(models)]
    order = (t.drop_duplicates("district").sort_values("outages", ascending=False)["district"].tolist())
    shown = order[:max_groups]
    t = t[t["district"].isin(shown)]
    models = [m for m in models if m in set(t["model"])]
    if not models:
        raise ValueError("none of the requested models is in the district table: nothing to plot")
    fig, ax = figure(7.0, 0.42 * len(shown) + 1.4)
    h = 0.8 / len(models)
    y0 = np.arange(len(shown))[::-1]
    for i, m in enumerate(models):
        s = t[t["model"] == m].set_index("district").reindex(shown)
        ax.barh(y0 + ((len(models) - 1) / 2 - i) * h, s["recall_at_budget"], height=h * 0.9,
                color=MODEL_COLOR.get(m, GRID), label=MODEL_LABEL.get(m, m))
    n = t.drop_duplicates("district").set_index("district").reindex(shown)["outages"]
    ax.set_yticks(y0, [f"{g} ({int(k):,})" for g, k in zip(shown, n)], fontsize=8)
    ax.grid(axis="y", visible=False)
    ax.set(xlabel=f"Recall at {budget} alerts/day", xlim=(0, 1))
    ax.set_title(f"Share of outages alerted by district, validation (k = {budget})", pad=16)
    note = "District (validation outages)"
    if len(order) > len(shown):
        note += f"; {len(order) - len(shown)} smaller districts in the table only"
    ax.annotate(note, (0, 1.01), xycoords="axes fraction", fontsize=8, color=TEXT_2)
    ax.legend(fontsize=8, loc="lower right")
    return save(fig, out_dir, "recall_by_district_val")


def permutation_importance_table(model, feats: pd.DataFrame, cols: list[str], seed: int,
                                 n_repeats: int = 5) -> pd.DataFrame:
    """Drop in validation PR-AUC when one feature's values are shuffled (fair across feature types,
    unlike built-in tree importance). Bigger drop = the model relies on that feature more."""
    from sklearn.inspection import permutation_importance

    r = permutation_importance(model, feats[cols], feats["y"], scoring="average_precision",
                               n_repeats=n_repeats, random_state=seed, n_jobs=-1)
    return (pd.DataFrame({"feature": cols, "pr_auc_drop": r.importances_mean, "sd": r.importances_std})
            .sort_values("pr_auc_drop", ascending=False).reset_index(drop=True))


def importance_figure(tables: dict[str, pd.DataFrame], out_dir: Path, top: int = 10) -> Path:
    names = list(tables)
    import matplotlib.pyplot as plt

    from outage.eda.plots import style

    style()
    fig, axes = plt.subplots(1, len(names), figsize=(8.5, 4.0), sharex=True, layout="constrained", squeeze=False)
    axes = axes[0]
    for ax, m in zip(axes, names):
        t = tables[m].head(top).iloc[::-1]
        ax.barh(t["feature"], t["pr_auc_drop"], xerr=t["sd"], color=MODEL_COLOR.get(m, GRID),
                error_kw={"ecolor": TEXT_2, "lw": 1})
        ax.set_title(MODEL_LABEL.get(m, m), fontsize=10)
        ax.tick_params(axis="y", labelsize=8)
        ax.set_xlabel("PR-AUC drop when shuffled")
        ax.grid(axis="y", visible=False)
    fig.suptitle("Permutation importance on validation (top features)", x=0.02, ha="left",
                 fontsize=11, fontweight="bold")
    return save(fig, out_dir, "permutation_importance_val")


def gini(p) -> float:
    """Gini impurity of a node with outage share p (binary case): 1 - p^2 - (1 - p)^2 = 2p(1 - p)."""
    return 2 * p * (1 - p)


def gini_split_table(train: pd.DataFrame, questions: list[tuple[str, float]]) -> pd.DataFrame:
    """Worked example for the decision tree appendix: for each candidate first split 'feature > threshold'
    on the TRAIN rows, the size, outage share and Gini of each child, the weighted Gini and the gain."""
    n, p = len(train), train["y"].mean()
    rows = []
    for col, thr in questions:
        yes = train[col] > thr
        nl, nr = int(yes.sum()), int((~yes).sum())
        pl, pr = train.loc[yes, "y"].mean(), train.loc[~yes, "y"].mean()
        w = nl / n * gini(pl) + nr / n * gini(pr)
        rows.append({"question": f"{col} > {thr:g}", "n_parent": n, "p_parent": p, "gini_parent": gini(p),
                     "n_yes": nl, "pos_yes": int(train.loc[yes, "y"].sum()), "p_yes": pl, "gini_yes": gini(pl),
                     "n_no": nr, "pos_no": int(train.loc[~yes, "y"].sum()), "p_no": pr, "gini_no": gini(pr),
                     "gini_weighted": w, "gain": gini(p) - w})
    return pd.DataFrame(rows).sort_values("gain", ascending=False).reset_index(drop=True)


GINI_QUESTIONS = [("f_prev_day_long", 0.5), ("f_out_min_168h", 60), ("f_hours_since_long", 48)]


def make_diagnostic_figures(predictions: dict[str, pd.DataFrame], out_dir, tables_dir, budget: int) -> list:
    """Write the report-ready diagnostic figures and their tables; return the figure paths."""
    out_dir, tables_dir = Path(out_dir), Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    preds = {m: group_small_districts(_pandas(d)) if "district" in _pandas(d) else _pandas(d)
             for m, d in predictions.items()}
    paths = [pr_curves(preds, out_dir), recall_by_budget(preds, budget, out_dir, tables_dir),
             calibration(preds, out_dir, tables_dir)]
    by_d = error_by_group(preds, budget, "district")
    by_d.round(4).to_csv(tables_dir / "error_by_district_val.csv", index=False)
    error_by_group(preds, budget, "month").round(4).to_csv(tables_dir / "error_by_month_val.csv", index=False)
    paths.append(error_by_district_figure(by_d, budget, out_dir))
    return paths


def main() -> None:
    import joblib

    from outage.config import REPO_ROOT, get_paths, load_params
    from outage.models.classical import feature_columns
    from outage.models.compare import load_val_predictions
    from outage.models.train import load_features

    params = load_params()
    version, seed = params["artifacts"]["features_version"], params["seed"]
    budget = params["decision"]["alert_budget_per_day"]
    figs, tables = REPO_ROOT / "report" / "figures" / "models", REPO_ROOT / "report" / "tables" / "models"

    paths = make_diagnostic_figures(load_val_predictions(params), figs, tables, budget)

    feats = load_features(params)
    train_rows = feats[feats["split"] == "train"]
    gini_split_table(train_rows, GINI_QUESTIONS).round(5).to_csv(tables / f"gini_worked_example_v{version}.csv",
                                                                  index=False)
    val = feats[feats["split"] == "val"]
    cols = feature_columns(feats)
    imp = {}
    for m in ("logreg", "lgbm"):
        f = get_paths(params).models / f"{m}_v{version}_seed{seed}.joblib"
        if f.exists():
            imp[m] = permutation_importance_table(joblib.load(f), val, cols, seed)
            imp[m].round(5).to_csv(tables / f"permutation_importance_{m}_val.csv", index=False)
    if imp:
        paths.append(importance_figure(imp, figs))
    for p in paths:
        print("wrote", Path(p).relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
