"""Metrics per group under the one city-wide daily list (top-k sites per day across all sites).

The list is built once over all sites, as the planner would receive it; each group's numbers are then read
off that list. So recall here answers "what share of this group's outages made the daily list", which is
the service a group gets, not how well a separate per-group model would rank it.

Per group: sites, site-days, outages, share of all outages, share of all alerts, recall at the budget
(with a 95 % day-bootstrap interval), precision of the alerts it received, PR-AUC within the group (ranking
quality inside the group) and mean score against the outage rate (calibration in the large).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from outage.evaluation.metrics import alert_probability, pr_auc


def _day_group_sums(df: pd.DataFrame, group_col: str, p: np.ndarray, day_col: str) -> tuple[np.ndarray, ...]:
    """(alerted outages, outages, alerts) as day x group arrays, plus the group labels."""
    d = pd.DataFrame({"day": df[day_col].to_numpy(), "g": df[group_col].to_numpy(),
                      "tp": p * df["y"].to_numpy(float), "pos": df["y"].to_numpy(float), "alerts": p})
    s = d.groupby(["day", "g"])[["tp", "pos", "alerts"]].sum().unstack("g", fill_value=0.0)
    groups = s["tp"].columns.to_numpy()
    return s["tp"].to_numpy(), s["pos"].to_numpy(), s["alerts"].to_numpy(), groups


def recall_ci_by_group(df: pd.DataFrame, group_col: str, p: np.ndarray, n: int = 1000, seed: int = 42,
                       day_col: str = "cutoff_ts", alpha: float = 0.05) -> pd.DataFrame:
    """95 % interval for each group's recall, resampling whole days (a day drawn twice counts twice)."""
    tp, pos, _, groups = _day_group_sums(df, group_col, p, day_col)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, tp.shape[0], size=(n, tp.shape[0]))
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = tp[idx].sum(axis=1) / pos[idx].sum(axis=1)          # n x groups
    lo = np.nanpercentile(boot, 100 * alpha / 2, axis=0)
    hi = np.nanpercentile(boot, 100 * (1 - alpha / 2), axis=0)
    return pd.DataFrame({group_col: groups, "recall_lo": lo, "recall_hi": hi})


def metrics_by_group(df: pd.DataFrame, group_col: str, alerts_per_day: int, n_boot: int = 1000,
                     seed: int = 42, day_col: str = "cutoff_ts", p: np.ndarray | None = None) -> pd.DataFrame:
    """One row per group. df: one model's predictions (site_id, cutoff_ts, y, score) plus group_col.

    p: per-row alert probability; computed from the city-wide top-k list if not given (pass it to evaluate
    a re-ranked list, e.g. a mitigation)."""
    df = df.reset_index(drop=True)
    if p is None:
        p = alert_probability(df, alerts_per_day, day_col=day_col)
    y = df["y"].to_numpy(float)
    total_pos, total_alerts = y.sum(), p.sum()
    rows = []
    for g, ix in df.groupby(group_col, sort=True).indices.items():
        yg, pg, sg = y[ix], p[ix], df["score"].to_numpy(float)[ix]
        pos, alerts, tp = yg.sum(), pg.sum(), (pg * yg).sum()
        rows.append({
            group_col: g,
            "sites": df.loc[ix, "site_id"].nunique(),
            "site_days": len(ix),
            "outages": int(pos),
            "outage_rate": pos / len(ix),
            "outage_share": pos / total_pos,
            "alert_share": alerts / total_alerts,
            "alerts": alerts,
            "recall": tp / pos if pos else np.nan,
            "precision": tp / alerts if alerts else np.nan,
            "pr_auc_within": pr_auc(yg, sg) if 0 < pos < len(ix) else np.nan,
            "mean_score": sg.mean(),
        })
    out = pd.DataFrame(rows)
    out["score_vs_rate"] = out["mean_score"] / out["outage_rate"]
    ci = recall_ci_by_group(df, group_col, p, n=n_boot, seed=seed, day_col=day_col)
    return out.merge(ci, on=group_col, how="left")
