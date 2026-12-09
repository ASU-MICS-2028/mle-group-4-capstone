"""Column contracts between pipeline stages: the agreements teammates code against.

Kinds: "str", "datetime" (UTC, stored without timezone), "float", "int", "bool".
Changing a contract is a team decision: record it in knowledge/decisions/.

Status: READINGS and DEVICE_DAYS confirmed in step 2 (D-009). Later tables are
added when their step is built.
"""
from __future__ import annotations

from typing import Mapping

# One row per device reading (step 2). File: interim/readings/source=<name>/<YYYY-MM-DD>.parquet
READINGS = {
    "ts": "datetime",                 # reading time, UTC
    "device_id": "str",               # raw core_id: one sensor device = one participant
    "site_id": "str",                 # location; usually 2 devices per site
    "is_powered": "bool",             # explicit power flag from the device
    "voltage": "float",               # V
    "frequency": "float",             # Hz
    "state_of_charge": "float",       # device battery %
    "was_moved": "bool",
    "millis": "float",                # device uptime counter (ms)
    "last_unplug_millis": "float",
    "last_plug_millis": "float",
}

# Cleaned readings (step 3, D-011): READINGS with invalid values nulled, plus a conflict flag.
# Produced on the fly by clean.clean_readings(); not stored as a separate copy.
CLEAN_READINGS = {
    **READINGS,
    "power_conflict": "bool",         # is_powered disagrees with voltage (powered < 50 V or unpowered > 150 V)
}

# One row per device per day (step 2): metadata that is constant within a day.
# File: interim/device_days_<source>.parquet
DEVICE_DAYS = {
    "date": "datetime",
    "device_id": "str",
    "site_id": "str",
    "district": "str",
    "region": "str",
    "experimental_group": "str",      # Control / Treatment / null
    "n_readings": "int",
    "first_ts": "datetime",
    "last_ts": "datetime",
}


# Step 4 (D-006). One row per site per 5-min slot where >= label.site_min_devices devices reported.
# File: interim/events/site_slots.parquet
SITE_SLOTS = {
    "site_id": "str",
    "district": "str",
    "slot": "datetime",               # slot start (UTC = Accra time)
    "n": "int",                       # devices reporting in the slot
    "n_off": "int",                   # of which unpowered in every reading
    "off": "bool",                    # n_off == n
}

# Step 4 (D-006). One row per site-level outage event (all lengths; X is applied in step 7).
# File: interim/events/site_events.parquet
EVENTS = {
    "site_id": "str",
    "district": "str",
    "start": "datetime",
    "end": "datetime",                # exclusive: last off slot + slot length
    "duration_min": "int",
    "censored_start": "bool",         # starts at the data edge or right after a gap: true start unknown
    "censored_end": "bool",           # ends at the data edge or right before a gap: true end unknown
}

# Step 5. One row per site per hour with at least one reading.
# File: interim/hourly/site_hourly.parquet
HOURLY = {
    "site_id": "str",
    "district": "str",
    "hour": "datetime",               # hour start (UTC = Accra time)
    "n_readings": "int",
    "n_devices": "int",               # devices with readings in the hour
    "slots_observed": "int",          # 5-min site slots with >= 2 devices reporting (0-12)
    "coverage_frac": "float",         # slots_observed / 12; 0 = site outage state unknown
    "mean_devices_reporting": "float",
    "outage_min": "int",              # minutes the site was off (D-006)
    "device_off_min": "int",          # minutes at least one device was off
    "v_mean": "float", "v_min": "float", "v_std": "float",   # powered readings only
    "sag_share": "float",             # share of powered readings < sag_fraction x nominal
    "low_v_share": "float",           # share of powered readings 150-200 V
    "f_mean": "float", "f_std": "float",
    "f_maxdev": "float",              # max |frequency - 50|
}

# Step 7 (D-006, D-012). One row per site per day from label.first_label_date, incl. dropped rows.
# File: interim/labels/site_day_labels.parquet. Only label_status == "ok" rows become model rows.
LABELS = {
    "site_id": "str",
    "district": "str",
    "cutoff_ts": "datetime",          # 06:00; window [cutoff_ts, cutoff_ts + 24 h)
    "coverage": "float",              # share of the window's 5-min site slots observed
    "n_outages_ge_x": "int",          # outages >= X starting in the window
    "label_status": "str",            # ok | low_coverage | censored
    "y": "int",                       # 1 / 0; null unless label_status == "ok"
}

def _kind(dtype) -> str:
    """Map a pandas or polars dtype to one of the contract kinds."""
    s = str(dtype).lower()
    if "datetime" in s:
        return "datetime"
    if s in ("bool", "boolean"):
        return "bool"
    if s.startswith(("int", "uint")):
        return "int"
    if s.startswith("float"):
        return "float"
    if s in ("str", "string", "utf8", "object") or s.startswith("cat") or "string" in s:
        return "str"
    return s


_ACCEPTS = {"float": {"float", "int"}}  # an all-integer float column is still fine


def validate(df, schema: Mapping[str, str], name: str) -> None:
    """Raise ValueError if `df` (pandas or polars) is missing a column or has the wrong kind of type."""
    dtypes = dict(zip(df.columns, df.dtypes))
    missing = [c for c in schema if c not in dtypes]
    if missing:
        raise ValueError(f"[{name}] missing columns: {missing}")
    wrong = [
        f"{c}: expected {kind}, got {dtypes[c]}"
        for c, kind in schema.items()
        if _kind(dtypes[c]) != kind and _kind(dtypes[c]) not in _ACCEPTS.get(kind, set())
    ]
    if wrong:
        raise ValueError(f"[{name}] wrong types: " + "; ".join(wrong))
