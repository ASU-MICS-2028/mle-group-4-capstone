"""Label rules (D-006) on hand-built panel + events: window, X, coverage, censoring."""
from datetime import datetime, timedelta

import polars as pl

from outage.features.labels import site_day_labels

PARAMS = {"label": {"min_outage_minutes": 60, "horizon_hours": 24, "cutoff_hour": 6, "slot_minutes": 5},
          "quality": {"min_label_coverage": 0.8}}
T = datetime(2019, 6, 15, 6)   # a cutoff


def panel(slots_per_hour=12, start=T, hours=24, site="s1"):
    return pl.DataFrame({"site_id": [site] * hours, "district": ["D"] * hours,
                         "hour": [start + timedelta(hours=h) for h in range(hours)],
                         "slots_observed": [slots_per_hour] * hours})


def events(*evs):
    """evs: (start, minutes, censored_start, censored_end)"""
    return pl.DataFrame({"site_id": ["s1"] * len(evs), "start": [e[0] for e in evs],
                         "duration_min": [e[1] for e in evs], "censored_start": [e[2] for e in evs],
                         "censored_end": [e[3] for e in evs]},
                        schema={"site_id": pl.Utf8, "start": pl.Datetime("us"), "duration_min": pl.Int32,
                                "censored_start": pl.Boolean, "censored_end": pl.Boolean})


def one(lab):
    assert lab.height == 1
    return lab.row(0, named=True)


def test_no_outage_is_negative():
    r = one(site_day_labels(panel(), events(), PARAMS))
    assert r["y"] == 0 and r["label_status"] == "ok" and r["coverage"] == 1.0 and r["cutoff_ts"] == T


def test_long_outage_in_window_is_positive():
    r = one(site_day_labels(panel(), events((T + timedelta(hours=5), 90, False, False)), PARAMS))
    assert r["y"] == 1 and r["n_outages_ge_x"] == 1


def test_outage_shorter_than_x_is_negative():
    assert one(site_day_labels(panel(), events((T + timedelta(hours=5), 55, False, False)), PARAMS))["y"] == 0


def test_window_edges():
    # starts exactly at the cutoff -> this window; starts at t + 24h -> the next window
    lab = site_day_labels(panel(hours=48), events((T, 60, False, False), (T + timedelta(days=1), 60, False, False)),
                          PARAMS)
    assert lab["y"].to_list() == [1, 1] and lab["cutoff_ts"].to_list() == [T, T + timedelta(days=1)]
    # starts at 05:55 -> belongs to the PREVIOUS day's window, not this one
    lab = site_day_labels(panel(), events((T - timedelta(minutes=5), 120, False, False)), PARAMS)
    assert one(lab)["y"] == 0


def test_low_coverage_dropped_even_if_positive():
    r = one(site_day_labels(panel(slots_per_hour=6), events((T + timedelta(hours=1), 90, False, False)), PARAMS))
    assert r["label_status"] == "low_coverage" and r["y"] is None and r["coverage"] == 0.5


def test_short_censored_outage_makes_day_unknown():
    r = one(site_day_labels(panel(), events((T + timedelta(hours=3), 30, False, True)), PARAMS))
    assert r["label_status"] == "censored" and r["y"] is None


def test_long_censored_outage_is_positive():
    r = one(site_day_labels(panel(), events((T + timedelta(hours=3), 75, False, True)), PARAMS))
    assert r["label_status"] == "ok" and r["y"] == 1


def test_x_and_coverage_can_be_overridden():
    ev = events((T + timedelta(hours=5), 40, False, False))
    assert one(site_day_labels(panel(), ev, PARAMS, x=30))["y"] == 1
    assert one(site_day_labels(panel(slots_per_hour=6), ev, PARAMS, x=30, min_coverage=0.5))["y"] == 1


def test_build_labels_excludes_dates_before_first_label_date(tmp_path):
    from outage.config import Paths
    from outage.features.labels import build_labels
    from outage.schemas import LABELS, validate

    paths = Paths(interim=tmp_path, processed=tmp_path / "p", models=tmp_path / "m", figures=tmp_path / "f",
                  tables=tmp_path / "t", docs=tmp_path / "d", suffix="_dev")
    paths.hourly_dir.mkdir(parents=True)
    paths.events_dir.mkdir(parents=True)
    start = datetime(2018, 12, 31, 6)
    panel(hours=48, start=start).write_parquet(paths.hourly_dir / "site_hourly.parquet")
    events((datetime(2019, 1, 1, 9), 90, False, False)).with_columns(pl.lit("D").alias("district")).write_parquet(
        paths.events_dir / "site_events.parquet")
    params = {**PARAMS, "label": {**PARAMS["label"], "first_label_date": "2019-01-01"}}
    lab = build_labels(params, paths, save_evidence=False)
    validate(lab, LABELS, "site_day_labels")
    assert lab["cutoff_ts"].to_list() == [datetime(2019, 1, 1, 6)] and lab["y"].to_list() == [1]
    assert (tmp_path / "labels_dev" / "site_day_labels.meta.json").exists()
