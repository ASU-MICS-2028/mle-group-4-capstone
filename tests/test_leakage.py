"""Step 8 leakage tests: features at cutoff t must not change when all data after t is removed,
and long outages count only from the moment they became long (start + X)."""
from datetime import datetime, timedelta

import polars as pl

from outage.features.build import build_features, truncation_check

PARAMS = {"label": {"min_outage_minutes": 60, "cutoff_hour": 6, "slot_minutes": 5},
          "features": {"windows_hours": [6, 24, 168], "hours_since_cap": 720}}
T = datetime(2019, 6, 15, 6)


def panel(days=10, sites=("s1", "s2"), seed=1):
    """Hourly rows for two sites; outage minutes and voltage vary so windows differ."""
    rows = []
    start = T - timedelta(days=days - 2)
    for s_i, s in enumerate(sites):
        for h in range(days * 24):
            hr = start + timedelta(hours=h)
            rows.append({"site_id": s, "district": "D", "hour": hr, "n_readings": 60, "n_devices": 2,
                         "slots_observed": 12 if (h + s_i) % 17 else 6, "coverage_frac": 1.0,
                         "mean_devices_reporting": 2.0, "outage_min": (h * 7 + s_i) % 13 if h % 5 == 0 else 0,
                         "device_off_min": h % 11, "v_mean": 220.0 + (h % 9), "v_min": 200.0 + (h % 7),
                         "v_std": 1.0, "sag_share": (h % 4) / 10, "low_v_share": (h % 3) / 10,
                         "f_mean": 50.0, "f_std": 0.05 + (h % 5) / 100, "f_maxdev": (h % 6) / 10})
    return pl.DataFrame(rows)


def events(*evs):
    """evs: (site, start, minutes)"""
    return pl.DataFrame({"site_id": [e[0] for e in evs], "start": [e[1] for e in evs],
                         "duration_min": [e[2] for e in evs]},
                        schema={"site_id": pl.Utf8, "start": pl.Datetime("us"), "duration_min": pl.Int32})


def rows(ts, site="s1"):
    return pl.DataFrame({"site_id": [site] * len(ts), "district": ["D"] * len(ts), "cutoff_ts": ts})


def one(ev, t=T):
    return build_features(panel(), ev, rows([t]), PARAMS).row(0, named=True)


def test_outage_not_long_yet_at_cutoff_is_ignored():
    r = one(events(("s1", T - timedelta(minutes=30), 300)))   # started 05:30: only 30 min old at 06:00
    assert r["f_prev_day_long"] == 0 and r["f_n_long_7d"] == 0 and r["f_hours_since_long"] == 720


def test_outage_long_by_cutoff_counts():
    r = one(events(("s1", T - timedelta(hours=3), 90)))
    assert r["f_prev_day_long"] == 1 and r["f_n_long_7d"] == 1 and r["f_hours_since_long"] == 3.0


def test_outage_after_cutoff_never_counts():
    r = one(events(("s1", T + timedelta(hours=1), 600)))
    assert r["f_prev_day_long"] == 0 and r["f_n_long_7d"] == 0


def test_hour_ending_after_cutoff_is_excluded():
    p = panel()
    base = build_features(p, events(), rows([T]), PARAMS).row(0, named=True)
    # change only the hour 06:00-07:00 (ends after t): features at t must not move
    p2 = p.with_columns(pl.when(pl.col("hour") == T).then(999).otherwise(pl.col("outage_min")).alias("outage_min"))
    assert build_features(p2, events(), rows([T]), PARAMS).row(0, named=True) == base
    # change the hour 05:00-06:00 (ended exactly at t): features must move
    p3 = p.with_columns(pl.when(pl.col("hour") == T - timedelta(hours=1)).then(999).otherwise(pl.col("outage_min"))
                        .alias("outage_min"))
    assert build_features(p3, events(), rows([T]), PARAMS).row(0, named=True)["f_out_min_6h"] != base["f_out_min_6h"]


def test_truncation_no_feature_changes():
    ev = events(("s1", T - timedelta(days=2), 120), ("s1", T - timedelta(minutes=30), 300),
                ("s1", T + timedelta(hours=2), 200), ("s2", T - timedelta(days=1, hours=2), 80))
    ts = [T - timedelta(days=d) for d in range(4)] + [T + timedelta(days=1)]
    r = pl.concat([rows(ts, "s1"), rows(ts, "s2")])
    bad = truncation_check(panel(), ev, r, PARAMS, n=r.height)
    assert bad.height == 0, bad


def test_window_sums_match_hand_count():
    p = panel()
    r = build_features(p, events(), rows([T]), PARAMS).row(0, named=True)
    hand = p.filter((pl.col("site_id") == "s1") & (pl.col("hour") >= T - timedelta(hours=24))
                    & (pl.col("hour") < T))["outage_min"].sum()
    assert r["f_out_min_24h"] == hand
    assert r["f_weekday"] == 6 and r["f_weekend"] == 1 and r["f_month"] == 6     # 2019-06-15 is a Saturday
