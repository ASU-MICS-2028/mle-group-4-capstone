"""Step 4: site-level outage events (D-006) on hand-built data.

Covers: slot rule, single-device sites, disagreeing devices, events across midnight,
gaps that end an event, censoring flags, and the full stage on two tiny ingested days.
"""
from datetime import datetime, timedelta

import polars as pl

from outage.config import Paths
from outage.data.events import detect_events, device_slots_day, runs, site_slots, summarise_events
from outage.schemas import EVENTS, SITE_SLOTS, validate

QUALITY = {
    "voltage_valid_range": [0, 300], "frequency_valid_range": [45, 55], "soc_valid_range": [0, 100],
    "conflict_powered_below_v": 50, "conflict_unpowered_above_v": 150, "offline_gap_minutes": 10,
}
LABEL = {"slot_minutes": 5, "site_min_devices": 2, "area_min_devices": 2, "area_check_theta": 0.3,
         "min_outage_minutes": 60, "sensitivity_grid": [15, 60]}
T0 = datetime(2019, 6, 15)


def readings(rows, t0=T0):
    """rows: (minute, device, site, powered); voltage follows the power state (no conflicts)."""
    return pl.DataFrame(
        {
            "ts": [t0 + timedelta(minutes=m) for m, *_ in rows],
            "device_id": [d for _, d, _, _ in rows],
            "site_id": [s for _, _, s, _ in rows],
            "is_powered": [p for *_, p in rows],
            "voltage": [230.0 if p else 0.0 for *_, p in rows],
            "frequency": [50.0 if p else None for *_, p in rows],
            "state_of_charge": [90.0] * len(rows),
            "was_moved": [False] * len(rows),
            "millis": [1.0] * len(rows),
            "last_unplug_millis": [0.0] * len(rows),
            "last_plug_millis": [0.0] * len(rows),
        },
        schema_overrides={"frequency": pl.Float64},
    )


def site_series(states, start=T0, step=5, site="s1"):
    """Site slots from a list of states: True = off, False = on, None = missing slot."""
    rows = [(start + timedelta(minutes=step * i), s) for i, s in enumerate(states) if s is not None]
    return pl.DataFrame({"site_id": [site] * len(rows), "slot": [t for t, _ in rows], "off": [s for _, s in rows]})


def ev(states, **kw):
    return runs(site_series(states, **kw), "site_id", 5, 10)


# ----------------------------------------------------------------------------- slots
def test_device_slot_off_only_if_all_readings_unpowered():
    df = readings([(0, "a", "s1", False), (2, "a", "s1", False),     # slot 00:00 all off -> off
                   (5, "a", "s1", False), (7, "a", "s1", True)])     # slot 00:05 mixed   -> on
    out = device_slots_day(df, QUALITY, 5).sort("slot")
    assert out["off"].to_list() == [True, False]


def test_power_conflict_readings_are_ignored():
    df = readings([(0, "a", "s1", True)]).with_columns(pl.lit(10.0).alias("voltage"))  # powered at 10 V
    assert device_slots_day(df, QUALITY, 5).height == 0


def _dev(rows):
    return pl.DataFrame({"device_id": [r[0] for r in rows], "site_id": ["s1"] * len(rows),
                         "district": ["D"] * len(rows), "slot": [T0] * len(rows), "off": [r[1] for r in rows]})


def test_site_needs_two_reporting_devices():
    assert site_slots(_dev([("a", True)]), 2).height == 0          # one device: unknown, not an outage


def test_site_off_only_if_all_devices_off():
    assert site_slots(_dev([("a", True), ("b", False)]), 2)["off"].to_list() == [False]   # unplugging
    assert site_slots(_dev([("a", True), ("b", True)]), 2)["off"].to_list() == [True]


# ----------------------------------------------------------------------------- events
def test_event_crosses_midnight_as_one():
    start = datetime(2019, 6, 15, 23, 30)
    e = ev([False] + [True] * 18 + [False], start=start)           # 23:35 -> 01:05
    assert e.height == 1
    assert e["start"][0] == datetime(2019, 6, 15, 23, 35)
    assert e["end"][0] == datetime(2019, 6, 16, 1, 5)
    assert e["duration_min"][0] == 90
    assert not e["censored_start"][0] and not e["censored_end"][0]


def test_one_missing_slot_continues_event():
    e = ev([False, True, True, None, True, True, False])          # 10-min step over the missing slot
    assert e.height == 1 and e["duration_min"][0] == 25


def test_long_gap_splits_event_and_censors_both_sides():
    e = ev([False, True, True, None, None, None, True, True, False])   # 20-min gap = offline
    assert e.height == 2
    assert e["censored_start"].to_list() == [False, True]
    assert e["censored_end"].to_list() == [True, False]


def test_event_at_data_edges_is_censored():
    e = ev([True, True, False, True])
    assert e["censored_start"].to_list() == [True, False]
    assert e["censored_end"].to_list() == [False, True]


def test_no_event_when_always_on():
    assert ev([False] * 5).height == 0


def test_summary_positive_rate():
    slots = site_series([False] * 20 + [True] * 14 + [False])        # one 70-min event on one site-day
    e = runs(slots, "site_id", 5, 10)
    rows = summarise_events("site", slots, e, "site_id", [60, 120])
    assert rows[-1]["pos_rate_X60"] == 1.0 and rows[-1]["pos_rate_X120"] == 0.0


# ----------------------------------------------------------------------------- stage
def test_detect_events_end_to_end(tmp_path):
    paths = Paths(interim=tmp_path, processed=tmp_path / "p", models=tmp_path / "m", figures=tmp_path / "f",
                  tables=tmp_path / "t", docs=tmp_path / "d", suffix="_dev")
    day_dir = paths.readings_root / "source=test"
    day_dir.mkdir(parents=True)
    rows = []
    for m in range(0, 24 * 60, 2):                                  # two devices, 2-min cadence
        off = 23 * 60 <= m                                          # both off from 23:00 ...
        rows += [(m, "a", "s1", not off), (m, "b", "s1", not off)]
    readings(rows).write_parquet(day_dir / "2019-06-15.parquet")
    rows = [(m, d, "s1", m >= 30) for m in range(0, 120, 2) for d in ("a", "b")]   # ... until 00:30
    readings(rows, t0=datetime(2019, 6, 16)).write_parquet(day_dir / "2019-06-16.parquet")
    pl.DataFrame({"date": [datetime(2019, 6, 15)] * 2 + [datetime(2019, 6, 16)] * 2,
                  "device_id": ["a", "b"] * 2, "district": ["D"] * 4}).write_parquet(
        tmp_path / "device_days_test.parquet")

    out = detect_events({"quality": QUALITY, "label": LABEL}, paths, save_evidence=False)
    assert out.height == 1 and out["duration_min"][0] == 90 and out["district"][0] == "D"
    slots = pl.read_parquet(paths.events_dir / "site_slots.parquet")
    validate(slots, SITE_SLOTS, "site_slots")
    validate(pl.read_parquet(paths.events_dir / "site_events.parquet"), EVENTS, "site_events")
    assert (paths.events_dir / "site_events.meta.json").exists()
