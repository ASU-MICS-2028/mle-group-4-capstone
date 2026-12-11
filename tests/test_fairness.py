"""Fairness module: site groups, per-group metrics under the city-wide list, and the district quota."""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from outage.fairness.disaggregate import metrics_by_group
from outage.fairness.groups import UNASSIGNED, add_groups, site_groups
from outage.fairness.mitigation import _largest_remainder, choose_r, list_summary, recent_outage_quota

D0 = datetime(2023, 1, 2, 6)


def day(i):
    return D0 + timedelta(days=i)


def device_days(rows):
    """rows: (date, device, site, group, n_readings)"""
    return pd.DataFrame(rows, columns=["date", "device_id", "site_id", "experimental_group", "n_readings"])


def test_site_groups_coverage_counts_missing_days_and_bands():
    dd = device_days([
        ("2021-01-01", "a1", "A", "Control", 720), ("2021-01-03", "a1", "A", "Control", 720),  # day 2 missing
        ("2021-01-01", "b1", "B", None, 720), ("2021-01-02", "b1", "B", None, 720),
        ("2023-03-01", "c1", "C", "Treatment", 720),                                           # test year only
    ])
    g = site_groups(dd).set_index("site_id")
    assert g.loc["A", "coverage"] == pytest.approx(2 / 3)
    assert g.loc["B", "coverage"] == pytest.approx(1.0)
    assert g.loc["B", "study_group"] == UNASSIGNED
    assert g.loc["C", "study_group"] == "Treatment"
    assert g.loc["C", "coverage_band"] == "New in 2023"
    assert g.loc["A", "coverage_band"] == "Lower" and g.loc["B", "coverage_band"] == "Higher"


def test_site_groups_rejects_two_study_groups():
    dd = device_days([("2021-01-01", "a1", "A", "Control", 720), ("2021-01-02", "a2", "A", "Treatment", 720)])
    with pytest.raises(ValueError, match="more than one study group"):
        site_groups(dd)


def test_add_groups_requires_every_site():
    groups = pd.DataFrame({"site_id": ["A"], "study_group": ["Control"], "coverage": [0.9],
                           "coverage_band": ["Higher"]})
    with pytest.raises(ValueError, match="no group row"):
        add_groups(pd.DataFrame({"site_id": ["A", "Z"]}), groups)


def preds(rows):
    """rows: (day index, site, district, y, score)"""
    df = pd.DataFrame(rows, columns=["d", "site_id", "district", "y", "score"])
    df["cutoff_ts"] = df["d"].map(day)
    return df.drop(columns="d")


def test_metrics_by_group_reads_one_city_wide_list():
    # k = 1 per day; district X always holds the top score, so Y's outage is never alerted
    df = preds([(0, "a", "X", 1, 0.9), (0, "b", "Y", 1, 0.5), (1, "a", "X", 0, 0.8), (1, "b", "Y", 0, 0.1)])
    m = metrics_by_group(df, "district", 1, n_boot=50).set_index("district")
    assert m.loc["X", "recall"] == 1.0 and m.loc["Y", "recall"] == 0.0
    assert m.loc["X", "alert_share"] == 1.0 and m.loc["X", "outage_share"] == 0.5
    assert m.loc["X", "precision"] == 0.5
    assert m["recall_lo"].le(m["recall"]).all() and m["recall_hi"].ge(m["recall"]).all()


def test_largest_remainder_sums_to_total():
    s = _largest_remainder(pd.Series({"a": 5, "b": 3, "c": 2}), 6)
    assert s.sum() == 6 and s["a"] == 3 and s["b"] == 2 and s["c"] == 1


def test_quota_uses_only_matured_past_outages_and_fills_the_rest_by_score():
    # Y had an outage on day 0 only. With lag 2, the quota on day 2 can see it; on day 1 it cannot.
    rows = []
    for d in range(3):
        rows += [(d, "x1", "X", 0, 0.9), (d, "x2", "X", 0, 0.8), (d, "y1", "Y", int(d == 0), 0.1)]
    df = preds(rows)
    p = recent_outage_quota(df, alerts_per_day=2, reserved=1, window=28, lag=2)
    alerted = df.assign(p=p).query("p == 1").groupby("cutoff_ts")["site_id"].apply(set)
    assert alerted[day(1)] == {"x1", "x2"}            # no matured past outages yet: plain list
    assert alerted[day(2)] == {"y1", "x1"}            # one slot reserved for Y, the other goes to the top score
    assert (pd.Series(p).groupby(df["cutoff_ts"]).sum() == 2).all()


def test_quota_zero_reserved_is_plain_top_k():
    df = preds([(0, "a", "X", 1, 0.9), (0, "b", "Y", 0, 0.5), (0, "c", "Y", 1, 0.7)])
    assert list(recent_outage_quota(df, 2, 0)) == [1.0, 0.0, 1.0]


def test_list_summary_and_choose_r():
    df = preds([(0, "a", "X", 1, 0.9), (0, "b", "Y", 1, 0.5)])
    s = list_summary(df, np.array([1.0, 0.0]), min_outages=1)
    assert s["recall"] == 0.5 and s["exposure_gap"] == pytest.approx(0.5)
    assert s["cost_per_day"] == pytest.approx(10 * 1 + 1 * 0)
    grid = pd.DataFrame({"reserved": [0, 2, 4], "recall": [0.110, 0.108, 0.100], "exposure_gap": [0.2, 0.15, 0.1]})
    assert choose_r(grid, max_recall_loss=0.005) == 2
