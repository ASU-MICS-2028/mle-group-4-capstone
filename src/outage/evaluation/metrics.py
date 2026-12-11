"""PR-AUC, recall/precision at alert budget, F1 at threshold, calibration error.

Every metric in the report is a function here (D's fairness code calls the same ones per group).
Frame-based metrics accept a pandas or polars DataFrame with the predictions-file columns
(`cutoff_ts`, `y`, `score`; see models/README.md).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score


def _np(x) -> np.ndarray:
    return x.to_numpy() if hasattr(x, "to_numpy") else np.asarray(x)


def _pandas(df) -> pd.DataFrame:
    return df.to_pandas() if hasattr(df, "to_pandas") and not isinstance(df, pd.DataFrame) else df


def pr_auc(y_true, scores) -> float:
    """Area under the precision-recall curve (average precision). NaN if there are no positives.

    The no-skill value is the positive rate (~0.08 here), not 0.5: always report it next to PR-AUC.
    """
    y, s = _np(y_true).astype(int), _np(scores).astype(float)
    if y.sum() == 0:
        return float("nan")
    return float(average_precision_score(y, s))


def _budget_counts(df, alerts_per_day: int, day_col: str, y_col: str, score_col: str) -> tuple[float, float, int]:
    """Return (expected true positives alerted, alerts sent, total positives) over all days.

    Each day the top-k scores are alerted. When sites tie at the k-th score (common for binary baselines
    such as persistence), the free slots are shared at random among the tied sites, so a tied site is
    alerted with probability free_slots / n_tied. Using that expected value instead of an arbitrary
    tie-break makes the metric deterministic and fair to coarse scores.
    """
    if alerts_per_day < 1:
        raise ValueError("alerts_per_day must be >= 1")
    d = _pandas(df)[[day_col, y_col, score_col]]
    if d[score_col].isna().any():
        raise ValueError(f"{int(d[score_col].isna().sum())} NaN scores: a missing score cannot be ranked")
    tp = alerts = 0.0
    for _, g in d.groupby(day_col, sort=False):
        s, y = g[score_col].to_numpy(float), g[y_col].to_numpy(int)
        if len(s) <= alerts_per_day:          # budget covers every site that day
            tp += y.sum()
            alerts += len(s)
            continue
        kth = np.sort(s)[::-1][alerts_per_day - 1]
        above, tied = s > kth, s == kth
        free = alerts_per_day - above.sum()
        tp += y[above].sum() + y[tied].sum() * free / tied.sum()
        alerts += alerts_per_day
    return tp, alerts, int(d[y_col].sum())


def alert_probability(df, alerts_per_day: int, day_col: str = "cutoff_ts", score_col: str = "score") -> np.ndarray:
    """Per row: the chance the row is alerted under the top-k-per-day rule (1 above the k-th score, 0 below,
    free_slots / n_tied for rows tied at it). Same rule as recall_at_budget, row by row, so recall can be
    broken down by any group: sum(p * y) / sum(y) within the group.
    """
    if alerts_per_day < 1:
        raise ValueError("alerts_per_day must be >= 1")
    d = _pandas(df).reset_index(drop=True)
    scores = d[score_col].to_numpy(float)          # once, not per day (the cost bootstrap calls this a lot)
    if np.isnan(scores).any():
        raise ValueError(f"{int(np.isnan(scores).sum())} NaN scores: a missing score cannot be ranked")
    p = np.zeros(len(d))
    for _, ix in d.groupby(day_col, sort=False).indices.items():
        s = scores[ix]
        if len(s) <= alerts_per_day:
            p[ix] = 1.0
            continue
        kth = np.sort(s)[::-1][alerts_per_day - 1]
        above, tied = s > kth, s == kth
        p[ix] = np.where(above, 1.0, np.where(tied, (alerts_per_day - above.sum()) / tied.sum(), 0.0))
    return p


def recall_at_budget(df, alerts_per_day: int, day_col: str = "cutoff_ts", y_col: str = "y",
                     score_col: str = "score") -> float:
    """Recall when only the top-k scores per day are alerted: share of all positives that were alerted.

    NaN if there are no positives. k = params.yaml -> decision.alert_budget_per_day.
    """
    tp, _, pos = _budget_counts(df, alerts_per_day, day_col, y_col, score_col)
    return float("nan") if pos == 0 else tp / pos


def precision_at_budget(df, alerts_per_day: int, day_col: str = "cutoff_ts", y_col: str = "y",
                        score_col: str = "score") -> float:
    """Share of the alerts sent (top-k per day) that were real outages."""
    tp, alerts, _ = _budget_counts(df, alerts_per_day, day_col, y_col, score_col)
    return float("nan") if alerts == 0 else tp / alerts


def daily_cost_at_budget(df, alerts_per_day: int, cost_fn: float, cost_fp: float,
                         day_col: str = "cutoff_ts", y_col: str = "y", score_col: str = "score") -> float:
    """Mean cost per day when the top-k sites are alerted each day (A's cost matrix, report 3.5).

    For a day with P outage sites, A alerts and TP outages among the alerts:
    cost = c_FN * (P - TP) + c_FP * (A - TP). A = min(k, sites that day). Ties at the k-th score count in
    expectation (same rule as recall_at_budget).
    """
    d = _pandas(df)[[day_col, y_col, score_col]].reset_index(drop=True)
    p = alert_probability(d, alerts_per_day, day_col, score_col)
    y = d[y_col].to_numpy(float)
    per_day = pd.DataFrame({"day": d[day_col], "tp": p * y, "alerts": p, "pos": y}).groupby("day").sum()
    cost = cost_fn * (per_day["pos"] - per_day["tp"]) + cost_fp * (per_day["alerts"] - per_day["tp"])
    return float(cost.mean())


def confusion_at_threshold(y_true, scores, threshold: float) -> dict:
    """Counts tp, fp, fn, tn when score >= threshold is an alert."""
    y, pred = _np(y_true).astype(int), _np(scores).astype(float) >= threshold
    return {"tp": int((pred & (y == 1)).sum()), "fp": int((pred & (y == 0)).sum()),
            "fn": int((~pred & (y == 1)).sum()), "tn": int((~pred & (y == 0)).sum())}


def f1_at_threshold(y_true, scores, threshold: float) -> float:
    """F1 when score >= threshold is an alert. 0 if there are no true positives."""
    c = confusion_at_threshold(y_true, scores, threshold)
    denom = 2 * c["tp"] + c["fp"] + c["fn"]
    return 0.0 if denom == 0 else 2 * c["tp"] / denom


def expected_calibration_error(y_true, probs, n_bins: int = 10) -> float:
    """ECE: |mean predicted prob - observed positive rate| per equal-width bin, weighted by bin size.

    Only meaningful for scores that are probabilities (not for persistence or raw ranks).
    """
    y, p = _np(y_true).astype(float), _np(probs).astype(float)
    if len(y) == 0:
        return float("nan")
    if (p < 0).any() or (p > 1).any():
        raise ValueError("probs must be in [0, 1]")
    bins = np.minimum((p * n_bins).astype(int), n_bins - 1)   # p == 1.0 goes to the last bin
    ece = 0.0
    for b in np.unique(bins):
        m = bins == b
        ece += m.sum() / len(y) * abs(p[m].mean() - y[m].mean())
    return float(ece)


def summary(df, alerts_per_day: int, threshold: float | None = None, day_col: str = "cutoff_ts",
            y_col: str = "y", score_col: str = "score", is_prob: bool = True) -> dict:
    """All headline metrics for one predictions frame (one model, one split). Used for the results table."""
    d = _pandas(df)
    y, s = d[y_col], d[score_col]
    out = {"n": len(d), "positives": int(y.sum()), "pos_rate": float(y.mean()) if len(d) else float("nan"),
           "pr_auc": pr_auc(y, s),
           "recall_at_budget": recall_at_budget(d, alerts_per_day, day_col, y_col, score_col),
           "precision_at_budget": precision_at_budget(d, alerts_per_day, day_col, y_col, score_col)}
    if threshold is not None:
        out["f1"] = f1_at_threshold(y, s, threshold)
    # ECE only for scores meant as probabilities: a 0/1 rule (persistence) also lies in [0, 1]
    if is_prob and len(d) and s.between(0, 1).all():
        out["ece"] = expected_calibration_error(y, s)
    return out
