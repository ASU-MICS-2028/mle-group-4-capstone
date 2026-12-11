"""Group definitions for the fairness review: district, nLine study group, sensor-coverage band.

Groups are site attributes. None of them is a model input as such (district enters only through district
outage activity; coverage enters through the f_cov_* features), so they can be used to ask who the daily
list serves. All group attributes are computed from data before the test year (2021-2022), so the groups
do not depend on test outcomes.

    site_groups(device_days)   -> one row per site: study_group, coverage, coverage_band
    add_groups(preds, groups)  -> predictions with the group columns attached
"""
from __future__ import annotations

import pandas as pd

READINGS_PER_DAY = 720          # one reading every two minutes
GROUP_START, GROUP_END = "2021-01-01", "2023-01-01"   # years used to describe each site (before the test year)
UNASSIGNED = "Unassigned"


def site_groups(device_days: pd.DataFrame, start: str = GROUP_START, end: str = GROUP_END) -> pd.DataFrame:
    """One row per site from the device-day table (date, device_id, site_id, experimental_group, n_readings).

    study_group: the site's nLine study group (Control / Treatment); 'Unassigned' when the data give none.
        Each site has at most one group in the data (checked here).
    coverage: readings received / readings expected, where each device is expected to report 720 times a
        day on every day from its first to its last day with data in [start, end). Days with no data at all
        count as missing, so long gaps lower coverage.
    coverage_band: 'Lower' / 'Higher' coverage, split at the median site; 'New in 2023' for sites with no
        data in [start, end).
    """
    d = device_days[["date", "device_id", "site_id", "experimental_group", "n_readings"]].copy()
    d["date"] = pd.to_datetime(d["date"]).dt.normalize()

    groups = d.dropna(subset=["experimental_group"]).groupby("site_id")["experimental_group"].unique()
    multi = groups[groups.map(len) > 1]
    if len(multi):
        raise ValueError(f"{len(multi)} sites have more than one study group, e.g. {multi.index[0]!r}")
    study = groups.map(lambda g: g[0])

    w = d[(d["date"] >= pd.Timestamp(start)) & (d["date"] < pd.Timestamp(end))]
    per_dev = w.groupby(["site_id", "device_id"]).agg(first=("date", "min"), last=("date", "max"),
                                                      readings=("n_readings", "sum"))
    per_dev["expected"] = ((per_dev["last"] - per_dev["first"]).dt.days + 1) * READINGS_PER_DAY
    per_site = per_dev.groupby("site_id")[["readings", "expected"]].sum()
    coverage = (per_site["readings"] / per_site["expected"]).clip(upper=1.0)

    out = pd.DataFrame({"site_id": sorted(set(d["site_id"]))})
    out["study_group"] = out["site_id"].map(study).fillna(UNASSIGNED)
    out["coverage"] = out["site_id"].map(coverage)
    median = coverage.median()
    out["coverage_band"] = "New in 2023"
    out.loc[out["coverage"].notna(), "coverage_band"] = "Higher"
    out.loc[out["coverage"] < median, "coverage_band"] = "Lower"
    out.attrs["coverage_median"] = float(median)
    return out


def add_groups(predictions: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """Attach study_group, coverage and coverage_band to prediction rows (by site_id).

    Every predicted site must have a group row; a missing one would silently drop from every group table."""
    missing = set(predictions["site_id"]) - set(groups["site_id"])
    if missing:
        raise ValueError(f"{len(missing)} predicted sites have no group row, e.g. {sorted(missing)[0]!r}")
    return predictions.merge(groups[["site_id", "study_group", "coverage", "coverage_band"]],
                             on="site_id", how="left", validate="many_to_one")
