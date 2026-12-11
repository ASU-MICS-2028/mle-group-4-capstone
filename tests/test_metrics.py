"""Evaluation metrics and day-level bootstrap on tiny hand-checked examples."""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import polars as pl
import pytest

from outage.evaluation.bootstrap import bootstrap_ci, paired_bootstrap_diff
from outage.evaluation.metrics import (confusion_at_threshold, expected_calibration_error, f1_at_threshold,
                                       pr_auc, precision_at_budget, recall_at_budget, summary)

D1, D2 = datetime(2020, 5, 2, 6), datetime(2020, 5, 3, 6)


def preds(rows):
    """rows: (day, y, score)"""
    return pd.DataFrame(rows, columns=["cutoff_ts", "y", "score"])


def test_pr_auc_perfect_and_no_positives():
    assert pr_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)
    assert np.isnan(pr_auc([0, 0], [0.1, 0.2]))


def test_pr_auc_hand_computed():
    # ranked: 1 (P=1/1), 0, 1 (P=2/3) -> AP = (1 + 2/3) / 2
    assert pr_auc([1, 0, 1], [0.9, 0.8, 0.7]) == pytest.approx(5 / 6)


def test_recall_at_budget_top_k_per_day():
    df = preds([(D1, 1, 0.9), (D1, 0, 0.8), (D1, 1, 0.1),     # k=1 catches 1 of 2
                (D2, 0, 0.9), (D2, 1, 0.5)])                  # k=1 catches 0 of 1
    assert recall_at_budget(df, 1) == pytest.approx(1 / 3)
    assert precision_at_budget(df, 1) == pytest.approx(1 / 2)
    assert recall_at_budget(df, 2) == pytest.approx(2 / 3)    # D1: 0.9, 0.8; D2: both


def test_recall_at_budget_ties_share_free_slots():
    # 4 sites tied at score 1, 2 of them positive, k = 2 -> expect 2 * 2/4 = 1 positive caught of 2
    df = preds([(D1, 1, 1.0), (D1, 1, 1.0), (D1, 0, 1.0), (D1, 0, 1.0), (D1, 0, 0.0)])
    assert recall_at_budget(df, 2) == pytest.approx(0.5)
    # order of rows must not matter
    assert recall_at_budget(df.iloc[::-1], 2) == pytest.approx(0.5)


def test_recall_at_budget_accepts_polars():
    df = preds([(D1, 1, 0.9), (D1, 0, 0.1)])
    assert recall_at_budget(pl.from_pandas(df), 1) == 1.0


def test_f1_and_confusion():
    y, s = [1, 1, 0, 0], [0.9, 0.2, 0.7, 0.1]
    assert confusion_at_threshold(y, s, 0.5) == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}
    assert f1_at_threshold(y, s, 0.5) == pytest.approx(0.5)
    assert f1_at_threshold(y, s, 0.95) == 0.0


def test_ece():
    assert expected_calibration_error([0, 1], [0.0, 1.0]) == pytest.approx(0.0)
    # all scores 0.5 in one bin, observed rate 0.25 -> ECE 0.25
    assert expected_calibration_error([1, 0, 0, 0], [0.5] * 4) == pytest.approx(0.25)
    with pytest.raises(ValueError):
        expected_calibration_error([1], [1.5])


def test_summary_has_headline_metrics():
    out = summary(preds([(D1, 1, 0.9), (D1, 0, 0.2), (D2, 0, 0.4)]), alerts_per_day=1, threshold=0.5)
    assert out["n"] == 3 and out["positives"] == 1 and out["recall_at_budget"] == 1.0 and "ece" in out


def _random_preds(n_days=60, n_sites=20, seed=0):
    rng = np.random.default_rng(seed)
    days = [D1 + timedelta(days=i) for i in range(n_days)]
    df = pd.DataFrame({"cutoff_ts": np.repeat(days, n_sites)})
    df["y"] = (rng.random(len(df)) < 0.1).astype(int)
    df["score"] = np.clip(df["y"] * 0.3 + rng.random(len(df)) * 0.7, 0, 1)
    return df


def test_bootstrap_ci_contains_point_and_is_reproducible():
    df = _random_preds()
    fn = lambda d: recall_at_budget(d, 3)
    point, lo, hi = bootstrap_ci(df, fn, n=200, seed=1)
    assert lo <= point <= hi and hi > lo
    assert bootstrap_ci(df, fn, n=200, seed=1) == (point, lo, hi)


def test_bootstrap_resamples_whole_days():
    df = _random_preds(n_days=10, n_sites=7)
    sizes = []
    bootstrap_ci(df, lambda d: sizes.append(len(d)) or 0.0, n=50)
    assert all(s % 7 == 0 for s in sizes)          # every resample = whole days of 7 sites


def test_paired_diff_of_identical_models_is_zero():
    df = _random_preds()
    point, lo, hi = paired_bootstrap_diff(df, df, lambda d: pr_auc(d["y"], d["score"]), n=100)
    assert point == lo == hi == 0.0


def test_bootstrap_counts_a_repeated_day_as_two_days():
    # one day, 4 sites, k=1: recall is 1/2 on every resample; merging repeated draws into one
    # 8-site "day" would give k=1 of 4 positives = 1/4 instead
    df = preds([(D1, 1, 0.9), (D1, 1, 0.8), (D1, 0, 0.1), (D1, 0, 0.0),
                (D2, 1, 0.9), (D2, 1, 0.8), (D2, 0, 0.1), (D2, 0, 0.0)])
    point, lo, hi = bootstrap_ci(df, lambda d: recall_at_budget(d, 1), n=50)
    assert point == lo == hi == 0.5


def test_alert_probability_matches_recall_at_budget():
    df = _random_preds(n_days=30, n_sites=12, seed=3)
    df["score"] = (df["score"] * 4).round() / 4                  # coarse scores -> many ties
    from outage.evaluation.metrics import alert_probability
    p = alert_probability(df, 3)
    assert ((p >= 0) & (p <= 1)).all()
    assert p.reshape(30, 12).sum(axis=1) == pytest.approx([3.0] * 30)   # exactly k alerts per day
    assert (p * df["y"]).sum() / df["y"].sum() == pytest.approx(recall_at_budget(df, 3))


def test_diagnostics_write_figures_and_group_recall_is_consistent(tmp_path):
    from outage.evaluation.diagnostics import error_by_group, make_diagnostic_figures
    df = _random_preds(n_days=40, n_sites=10, seed=5)
    df["site_id"] = np.tile([f"s{i}" for i in range(10)], 40)
    df["district"] = np.where(df["site_id"].isin(["s0", "s1", "s2"]), "A", "B")
    preds = {"logreg": df, "persistence_recent": df.assign(score=df["score"].round(1))}
    paths = make_diagnostic_figures(preds, tmp_path / "fig", tmp_path / "tab", budget=3)
    assert len(paths) == 4 and all(p.exists() for p in paths)
    t = error_by_group(preds, 3, "district")
    lr = t[t["model"] == "logreg"]
    overall = (lr["recall_at_budget"] * lr["outages"]).sum() / lr["outages"].sum()   # groups add back up
    assert overall == pytest.approx(recall_at_budget(df, 3))
    assert lr["alerts"].sum() == pytest.approx(3 * 40)


def test_gini_and_split_gain_by_hand():
    from outage.evaluation.diagnostics import gini, gini_split_table
    assert gini(0) == gini(1) == 0 and gini(0.5) == 0.5
    # 8 rows, 2 positives (p = 0.25, G = 0.375); question x > 0 puts both positives in a pure group
    df = pd.DataFrame({"x": [1, 1, 0, 0, 0, 0, 0, 0], "y": [1, 1, 0, 0, 0, 0, 0, 0]})
    t = gini_split_table(df, [("x", 0)]).iloc[0]
    assert t["gini_parent"] == pytest.approx(0.375) and t["gini_weighted"] == 0 and t["gain"] == pytest.approx(0.375)
    # a useless question (same share on both sides) has zero gain
    df2 = pd.DataFrame({"x": [1, 1, 1, 1, 0, 0, 0, 0], "y": [1, 0, 0, 0, 1, 0, 0, 0]})
    assert gini_split_table(df2, [("x", 0)]).iloc[0]["gain"] == pytest.approx(0)


def test_daily_cost_at_budget_by_hand():
    from outage.evaluation.metrics import daily_cost_at_budget
    # day 1: 3 sites, 2 outages, k = 1 alerts the top site (an outage): missed 1 -> cost 10*1 + 1*0 = 10
    # day 2: 3 sites, 1 outage, k = 1 alerts a non-outage: missed 1, wasted 1 -> 10 + 1 = 11
    df = preds([(D1, 1, 0.9), (D1, 1, 0.5), (D1, 0, 0.1),
                (D2, 0, 0.9), (D2, 1, 0.2), (D2, 0, 0.1)])
    assert daily_cost_at_budget(df, 1, cost_fn=10, cost_fp=1) == pytest.approx((10 + 11) / 2)
    # k covers every site: nothing missed, 1 + 2 wasted visits
    assert daily_cost_at_budget(df, 5, cost_fn=10, cost_fp=1) == pytest.approx((1 + 2) / 2)


def test_nan_scores_rejected_and_paired_rows_checked():
    from outage.evaluation.bootstrap import paired_bootstrap_diff
    df = preds([(D1, 1, 0.9), (D1, 0, float("nan")), (D2, 0, 0.1), (D2, 1, 0.2)])
    with pytest.raises(ValueError):
        recall_at_budget(df, 1)
    a = preds([(D1, 1, 0.9), (D1, 0, 0.1), (D2, 0, 0.1), (D2, 1, 0.2)])
    b = a.assign(y=[0, 1, 0, 1])                             # same days, different labels
    with pytest.raises(ValueError):
        paired_bootstrap_diff(a, b, lambda d: recall_at_budget(d, 1), n=5)


def test_summary_skips_ece_for_rules():
    from outage.evaluation.metrics import summary
    df = preds([(D1, 1, 1.0), (D1, 0, 0.0), (D2, 0, 1.0), (D2, 1, 0.0)])
    assert "ece" not in summary(df, 1, is_prob=False) and "ece" in summary(df, 1)


def test_alert_probability_rejects_nan():
    from outage.evaluation.metrics import alert_probability
    df = preds([(D1, 1, float("nan")), (D1, 0, 0.5), (D2, 0, 0.1), (D2, 1, 0.2)])
    with pytest.raises(ValueError, match="NaN"):
        alert_probability(df, 1)
