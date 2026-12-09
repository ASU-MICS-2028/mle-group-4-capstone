"""Step 3: each cleaning rule (D-011) does exactly what it says, on a hand-built table."""
from datetime import datetime, timedelta

import polars as pl
import pytest

from outage.data.clean import clean_readings
from outage.schemas import CLEAN_READINGS, validate

QUALITY = {
    "voltage_valid_range": [0, 300], "frequency_valid_range": [45, 55], "soc_valid_range": [0, 100],
    "conflict_powered_below_v": 50, "conflict_unpowered_above_v": 150,
}
T0 = datetime(2019, 6, 15)


def readings(rows):
    """rows: (minute, device, powered, voltage, frequency, soc)"""
    return pl.DataFrame(
        {
            "ts": [T0 + timedelta(minutes=m) for m, *_ in rows],
            "device_id": [d for _, d, *_ in rows],
            "site_id": ["s1"] * len(rows),
            "is_powered": [p for _, _, p, *_ in rows],
            "voltage": [v for *_, v, _, _ in rows],
            "frequency": [f for *_, f, _ in rows],
            "state_of_charge": [s for *_, s in rows],
            "was_moved": [False] * len(rows),
            "millis": [1.0] * len(rows),
            "last_unplug_millis": [0.0] * len(rows),
            "last_plug_millis": [0.0] * len(rows),
        },
        schema_overrides={"voltage": pl.Float64, "frequency": pl.Float64, "state_of_charge": pl.Float64},
    )


@pytest.fixture
def cleaned():
    df = readings([
        (0, "a", True, 230.0, 50.1, 84.0),     # normal
        (1, "a", True, 214748.36, 50.0, 84.0), # R1 impossible high voltage
        (2, "a", True, -161.9, 50.0, 84.0),    # R1 impossible negative voltage
        (3, "a", True, 175.0, 50.0, 84.0),     # R2 low voltage: kept
        (4, "a", True, 228.0, 99.9, 84.0),     # R3 junk frequency while powered
        (5, "a", False, 0.7, 50.2, 84.0),      # R4 frequency while unpowered
        (6, "a", True, 229.0, 50.0, 255.0),    # R5 battery placeholder
        (7, "a", True, 20.0, 50.0, 84.0),      # R6 powered but voltage < 50
        (8, "b", False, 231.0, None, 84.0),    # R6 unpowered but voltage > 150
        (8, "b", False, 231.0, None, 84.0),    # R7 duplicate (same device, same time)
    ])
    return clean_readings(df, QUALITY)


def col(df, name):
    return df[name].to_list()


def test_output_matches_contract_and_is_sorted(cleaned):
    out, _ = cleaned
    validate(out, CLEAN_READINGS, "clean")
    assert out.equals(out.sort(["device_id", "ts"]))


def test_r1_impossible_voltage_nulled_not_clipped(cleaned):
    out, counts = cleaned
    v = col(out.filter(pl.col("device_id") == "a"), "voltage")
    assert v[1] is None and v[2] is None and counts["R1_voltage_nulled"] == 2
    assert 300.0 not in v and 0.0 not in v


def test_r2_low_voltage_is_kept(cleaned):
    out, counts = cleaned
    assert 175.0 in col(out, "voltage") and counts["R2_low_voltage_kept"] == 1


def test_r3_r4_frequency_rules(cleaned):
    out, counts = cleaned
    f = col(out.filter(pl.col("device_id") == "a"), "frequency")
    assert f[4] is None and f[5] is None and f[0] == 50.1
    assert counts["R3_freq_nulled_powered"] == 1 and counts["R4_freq_nulled_unpowered"] == 1


def test_r5_battery_placeholder_nulled(cleaned):
    out, counts = cleaned
    assert col(out, "state_of_charge")[6] is None and counts["R5_soc_nulled"] == 1


def test_r6_conflicts_flagged_but_values_unchanged(cleaned):
    out, counts = cleaned
    a = out.filter(pl.col("device_id") == "a")
    assert col(a, "power_conflict") == [False, False, False, False, False, False, False, True]
    assert col(a, "voltage")[7] == 20.0 and col(a, "is_powered")[7] is True
    b = out.filter(pl.col("device_id") == "b")
    assert col(b, "power_conflict") == [True]
    assert counts["R6_power_conflict"] == 3  # 2 for device a/b + the duplicate row before R7 removes it


def test_r6_ignores_impossible_voltages(cleaned):
    out, _ = cleaned
    # 214748 V while powered must not count as "unpowered but > 150 V" or similar
    assert col(out.filter(pl.col("device_id") == "a"), "power_conflict")[1] is False


def test_r7_duplicates_removed_and_counts_add_up(cleaned):
    out, counts = cleaned
    assert counts["R7_duplicates_removed"] == 1
    assert counts["rows_in"] == 10 and counts["rows_out"] == out.height == 9
