"""Step 5: site x hour panel on hand-built readings."""
from datetime import datetime

import polars as pl

from outage.config import Paths
from outage.data.aggregate import build_hourly, hourly_day
from outage.schemas import HOURLY, validate
from tests.test_events import LABEL, QUALITY, T0, readings

PARAMS = {"quality": {**QUALITY, "nominal_voltage": 230, "sag_fraction": 0.9}, "label": LABEL}
META = pl.DataFrame({"device_id": ["a", "b"], "district": ["D", "D"]})


def two_devices(off_a, off_b, minutes=range(0, 60, 2)):
    """Readings for devices a and b at site s1; off_x(m) -> True if unpowered at minute m."""
    return readings([(m, d, "s1", not off(m)) for m in minutes for d, off in (("a", off_a), ("b", off_b))])


def row(df):
    assert df.height == 1
    return df.row(0, named=True)


def test_full_hour_powered():
    r = row(hourly_day(two_devices(lambda m: False, lambda m: False), META, PARAMS))
    assert r["coverage_frac"] == 1.0 and r["outage_min"] == 0 and r["device_off_min"] == 0
    assert r["n_devices"] == 2 and r["n_readings"] == 60 and r["v_mean"] == 230.0 and r["district"] == "D"


def test_site_outage_counts_only_when_all_devices_off():
    r = row(hourly_day(two_devices(lambda m: m >= 30, lambda m: m >= 30), META, PARAMS))
    assert r["outage_min"] == 30 and r["device_off_min"] == 30


def test_one_device_off_is_not_a_site_outage():
    r = row(hourly_day(two_devices(lambda m: True, lambda m: False), META, PARAMS))
    assert r["outage_min"] == 0 and r["device_off_min"] == 60


def test_single_device_hour_kept_with_zero_coverage():
    df = readings([(m, "a", "s1", True) for m in range(0, 60, 2)])
    r = row(hourly_day(df, META, PARAMS))
    assert r["coverage_frac"] == 0.0 and r["slots_observed"] == 0 and r["v_mean"] == 230.0


def test_voltage_and_frequency_use_powered_readings_only():
    df = (readings([(0, "a", "s1", True), (2, "a", "s1", True), (4, "a", "s1", True), (6, "a", "s1", False)])
          .with_columns(pl.Series("voltage", [230.0, 180.0, 205.0, 0.0]),
                        pl.Series("frequency", [50.0, 49.0, 50.5, None])))
    r = row(hourly_day(df, META, PARAMS))
    assert r["v_min"] == 180.0                                   # the 0 V unpowered reading is not "low voltage"
    assert abs(r["sag_share"] - 2 / 3) < 1e-9                    # 180 and 205 < 207
    assert abs(r["low_v_share"] - 1 / 3) < 1e-9                  # only 180 is in 150-200
    assert r["f_maxdev"] == 1.0


def test_build_hourly_end_to_end(tmp_path):
    paths = Paths(interim=tmp_path, processed=tmp_path / "p", models=tmp_path / "m", figures=tmp_path / "f",
                  tables=tmp_path / "t", docs=tmp_path / "d", suffix="_dev")
    d = paths.readings_root / "source=test"
    d.mkdir(parents=True)
    two_devices(lambda m: False, lambda m: m < 10, minutes=range(0, 180, 2)).write_parquet(d / "2019-06-15.parquet")
    pl.DataFrame({"date": [datetime(2019, 6, 15)] * 2, "device_id": ["a", "b"], "district": ["D", "D"]}).write_parquet(
        tmp_path / "device_days_test.parquet")
    panel = build_hourly(PARAMS, paths, save_evidence=False)
    validate(panel, HOURLY, "site_hourly")
    assert panel.height == 3 and panel["hour"].to_list()[0] == T0
    assert panel["device_off_min"].to_list() == [10, 0, 0]
    assert (paths.hourly_dir / "site_hourly.meta.json").exists()
