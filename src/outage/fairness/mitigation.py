"""One mitigation for uneven service across districts: a recent-outage district quota.

Problem it targets: with one city-wide list of k sites a day, a district's share of alerts can be far from
its share of outages (2023, random forest: Achimota had 22 % of outages but 11 % of alerts; Makola 4 % and
9 %). The quota reserves r of the k daily slots and shares them among districts in proportion to each
district's outages in the past `window` days; each district fills its slots with its own highest-scoring
sites, and the remaining k - r slots go to the highest scores city-wide, as before.

Only information available at the 06:00 cutoff is used: a day's label is final only once its 24-hour window
has closed and any outage starting near its end has had 60 minutes to qualify, so the most recent day used is
`lag` = 2 days before the cutoff. The quota changes who is on the list, not the model.

r is chosen on the validation year (choose_r) and then applied once to the test year.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from outage.evaluation.metrics import alert_probability


def _largest_remainder(weights: pd.Series, total: int) -> pd.Series:
    """Integer slots summing to `total`, proportional to weights (Hamilton / largest-remainder rule)."""
    q = weights / weights.sum() * total
    base = np.floor(q).astype(int)
    extra = total - int(base.sum())
    if extra:
        base[(q - base).sort_values(ascending=False, kind="stable").index[:extra]] += 1
    return base


def recent_outage_quota(df: pd.DataFrame, alerts_per_day: int, reserved: int, window: int = 28, lag: int = 2,
                        day_col: str = "cutoff_ts", group_col: str = "district") -> np.ndarray:
    """Per-row alert indicator (0/1) under the quota. reserved = 0 gives the plain top-k list (ties broken by
    row order; use alert_probability for the expected-value tie rule)."""
    if not 0 <= reserved <= alerts_per_day:
        raise ValueError("reserved must be between 0 and alerts_per_day")
    df = df.reset_index(drop=True)
    days = np.sort(df[day_col].unique())
    daily = (df.groupby([day_col, group_col])["y"].sum().unstack(fill_value=0)
             .reindex(days, fill_value=0))
    scores, groups = df["score"].to_numpy(float), df[group_col].to_numpy()
    out = np.zeros(len(df))
    index = df.groupby(day_col).indices
    for i, day in enumerate(days):
        ix = index[pd.Timestamp(day)]
        s, g = scores[ix], groups[ix]
        chosen = np.zeros(len(ix), bool)
        past = daily.iloc[max(0, i - window - lag + 1): max(0, i - lag + 1)].sum()
        past = past[past.index.isin(set(g)) & (past > 0)]
        if reserved and len(past):
            for district, n in _largest_remainder(past, reserved).items():
                if n == 0:
                    continue
                cand = np.flatnonzero((g == district) & ~chosen)
                chosen[cand[np.argsort(-s[cand], kind="stable")[:n]]] = True
        rest = np.flatnonzero(~chosen)
        chosen[rest[np.argsort(-s[rest], kind="stable")[: alerts_per_day - chosen.sum()]]] = True
        out[ix] = chosen
    return out


def list_summary(df: pd.DataFrame, p: np.ndarray, cost_fn: float = 10, cost_fp: float = 1,
                 group_col: str = "district", min_outages: int = 200, day_col: str = "cutoff_ts") -> dict:
    """Overall and between-district numbers for one daily list (p = per-row alert probability or 0/1).

    exposure_gap: half the sum over districts of |alert share - outage share| (0 = every district gets
    alerts in proportion to its outages; it is the share of alerts that would have to move).
    min/max_exposure: alert share / outage share for the least and most served districts with at least
    `min_outages` outages; worst_recall: lowest recall among those districts."""
    y = df["y"].to_numpy(float)
    by = pd.DataFrame({"g": df[group_col].to_numpy(), "tp": p * y, "pos": y, "alerts": p}).groupby("g").sum()
    day = pd.DataFrame({"d": df[day_col].to_numpy(), "tp": p * y, "pos": y, "alerts": p}).groupby("d").sum()
    alert_share, outage_share = by["alerts"] / by["alerts"].sum(), by["pos"] / by["pos"].sum()
    big = by[by["pos"] >= min_outages]
    ratio = (alert_share / outage_share)[big.index]
    recall = big["tp"] / big["pos"]
    return {
        "recall": float((p * y).sum() / y.sum()),
        "precision": float((p * y).sum() / p.sum()),
        "cost_per_day": float((cost_fn * (day["pos"] - day["tp"]) + cost_fp * (day["alerts"] - day["tp"])).mean()),
        "exposure_gap": float((alert_share - outage_share).abs().sum() / 2),
        "min_exposure": float(ratio.min()), "least_served": ratio.idxmin(),
        "max_exposure": float(ratio.max()), "most_served": ratio.idxmax(),
        "worst_recall": float(recall.min()), "worst_recall_district": recall.idxmin(),
        "districts_alerted": int((by["alerts"] > 0).sum()),
    }


def evaluate_grid(df: pd.DataFrame, alerts_per_day: int, reserved_grid, **kw) -> pd.DataFrame:
    """list_summary for the plain list (reserved = 0, expected-value tie rule) and each quota size."""
    rows = []
    for r in reserved_grid:
        p = alert_probability(df, alerts_per_day) if r == 0 else recent_outage_quota(df, alerts_per_day, r, **kw)
        rows.append({"reserved": r, **list_summary(df, p)})
    return pd.DataFrame(rows)


def choose_r(grid: pd.DataFrame, max_recall_loss: float = 0.005) -> int:
    """The quota size with the smallest exposure gap among those that lose at most `max_recall_loss` recall
    against the plain list (row reserved = 0). Applied to the validation grid only."""
    base = grid.loc[grid["reserved"] == 0, "recall"].iloc[0]
    ok = grid[grid["recall"] >= base - max_recall_loss]
    return int(ok.sort_values(["exposure_gap", "reserved"]).iloc[0]["reserved"])
