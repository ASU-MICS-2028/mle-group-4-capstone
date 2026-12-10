"""Bootstrap confidence intervals (resample days, not rows).

Sites in the same district share outages on the same day, so rows are not independent. Resampling
whole days (a block bootstrap with day blocks) keeps that correlation inside each resample; resampling
rows would give CIs that are too narrow.
"""
from __future__ import annotations

import warnings
from typing import Callable

import numpy as np
import pandas as pd

from outage.evaluation.metrics import _pandas


def _day_blocks(d: pd.DataFrame, day_col: str) -> list[np.ndarray]:
    return [np.asarray(ix) for ix in d.groupby(day_col, sort=True).indices.values()]


def _draw(blocks: list[np.ndarray], rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Row indices of one resample, and a new day id per drawn block.

    A day drawn twice must count as two days: otherwise per-day metrics (top-k alerts per day) would see
    one day with twice the sites. So `day_col` in a resample holds the draw number (0..n_days-1),
    not the date.
    """
    pick = rng.integers(0, len(blocks), size=len(blocks))
    ix = np.concatenate([blocks[i] for i in pick])
    day_id = np.repeat(np.arange(len(pick)), [len(blocks[i]) for i in pick])
    return ix, day_id


def _take(d: pd.DataFrame, ix: np.ndarray, day_id: np.ndarray, day_col: str) -> pd.DataFrame:
    out = d.iloc[ix].copy()
    out[day_col] = day_id
    return out


def _percentiles(stats, alpha: float) -> tuple[float, float]:
    """Percentile CI, warning when some resamples gave NaN (e.g. a small group with no outages drawn)."""
    stats = np.asarray(stats, dtype=float)
    bad = int(np.isnan(stats).sum())
    if bad == len(stats):
        return float("nan"), float("nan")
    if bad:
        warnings.warn(f"{bad} of {len(stats)} bootstrap resamples gave NaN and were left out of the CI",
                      stacklevel=3)
    low, high = np.nanpercentile(stats, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(low), float(high)


def bootstrap_ci(df, metric_fn: Callable[[pd.DataFrame], float], n: int = 1000, seed: int = 42,
                 day_col: str = "cutoff_ts", alpha: float = 0.05) -> tuple:
    """Return (point, low, high): metric on the full data and the percentile (1 - alpha) CI over
    `n` day-level resamples. `metric_fn` takes a pandas DataFrame and returns a float.
    Inside a resample `day_col` is a day id, not a date (see `_draw`).

    Example: bootstrap_ci(preds, lambda d: recall_at_budget(d, 10))
    """
    d = _pandas(df).reset_index(drop=True)
    blocks = _day_blocks(d, day_col)
    rng = np.random.default_rng(seed)
    point = float(metric_fn(d))
    stats = []
    for _ in range(n):
        ix, day_id = _draw(blocks, rng)
        stats.append(metric_fn(_take(d, ix, day_id, day_col)))
    low, high = _percentiles(stats, alpha)
    return point, low, high


def paired_bootstrap_diff(df_a, df_b, metric_fn: Callable[[pd.DataFrame], float], n: int = 1000,
                          seed: int = 42, day_col: str = "cutoff_ts", alpha: float = 0.05) -> tuple:
    """CI for metric(A) - metric(B) where A and B are two models scored on the SAME rows.

    The same days are drawn for both models in each resample, so the CI reflects the difference,
    not the two models' separate noise. If the CI excludes 0, A and B really differ.
    Returns (point_diff, low, high).
    """
    a, b = _pandas(df_a).reset_index(drop=True), _pandas(df_b).reset_index(drop=True)
    same = len(a) == len(b) and all((a[c].to_numpy() == b[c].to_numpy()).all()
                                    for c in (day_col, "y", "site_id") if c in a and c in b)
    if not same:
        raise ValueError("df_a and df_b must hold the same rows in the same order (sort both first)")
    blocks = _day_blocks(a, day_col)
    rng = np.random.default_rng(seed)
    point = float(metric_fn(a) - metric_fn(b))
    stats = []
    for _ in range(n):
        ix, day_id = _draw(blocks, rng)
        stats.append(metric_fn(_take(a, ix, day_id, day_col)) - metric_fn(_take(b, ix, day_id, day_col)))
    low, high = _percentiles(stats, alpha)
    return point, low, high
