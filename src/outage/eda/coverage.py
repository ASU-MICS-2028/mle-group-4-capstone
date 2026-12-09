"""Step 6, questions 1, 2 and 5: how much usable data, where, and what the coverage rule costs."""
from __future__ import annotations

import polars as pl

from ..features.labels import site_day_labels


def monthly_sites(panel: pl.DataFrame) -> pl.DataFrame:
    """Per month and district: sites with any reading, sites with >= 2 devices (usable), mean coverage."""
    return (panel.with_columns(pl.col("hour").dt.truncate("1mo").dt.date().alias("month"),
                               pl.col("district").cast(pl.Utf8))
                 .group_by("month", "district")
                 .agg(pl.col("site_id").n_unique().alias("sites_reporting"),
                      pl.col("site_id").filter(pl.col("slots_observed") > 0).n_unique().alias("sites_usable"),
                      pl.col("coverage_frac").mean().alias("mean_coverage"),
                      pl.len().alias("site_hours"))
                 .sort("month", "district"))


def coverage_loss(panel: pl.DataFrame, events: pl.DataFrame, params: dict, grid: list[float]) -> pl.DataFrame:
    """For each coverage threshold: site-days kept / dropped by year and district, and the positive
    rate among kept rows vs among rows only the strictest threshold drops (does dropping bias the label?)."""
    out = []
    base = site_day_labels(panel, events, params, min_coverage=0.0)          # every site-day, y where knowable
    for thr in grid:
        lab = base.with_columns((pl.col("coverage") >= thr).alias("kept"))
        for keys in (["year"], ["year", "district"]):
            g = (lab.with_columns(pl.col("cutoff_ts").dt.year().cast(pl.Utf8).alias("year"))
                    .group_by(keys)
                    .agg(pl.len().alias("site_days"),
                         pl.col("kept").sum().alias("kept"),
                         pl.col("y").filter(pl.col("kept")).mean().alias("pos_rate_kept"),
                         pl.col("y").filter(~pl.col("kept") & (pl.col("y").is_not_null())).mean()
                           .alias("pos_rate_dropped_known"))
                    .with_columns((pl.col("kept") / pl.col("site_days")).alias("share_kept"),
                                  pl.lit(thr).alias("min_coverage"))
                    .sort(keys))
            if "district" not in keys:
                g = g.with_columns(pl.lit("all").alias("district"))
            out.append(g.select("min_coverage", "year", "district", "site_days", "kept", "share_kept",
                                "pos_rate_kept", "pos_rate_dropped_known"))
    return pl.concat(out)


def group_counts(labels: pl.DataFrame, site_groups: pl.DataFrame) -> pl.DataFrame:
    """Sites, labelled site-days and positive rate by district and experimental group (input for D)."""
    lab = labels.filter(pl.col("label_status") == "ok").join(site_groups, on="site_id", how="left")
    rows = []
    for by in ("district", "experimental_group"):
        rows.append(lab.group_by(pl.col(by).fill_null("(blank)").alias("value"))
                       .agg(pl.col("site_id").n_unique().alias("sites"), pl.len().alias("site_days"),
                            pl.col("y").mean().alias("pos_rate"))
                       .with_columns(pl.lit(by).alias("group")).sort("value"))
    return pl.concat(rows).select("group", "value", "sites", "site_days", "pos_rate")


def site_groups_from_device_days(device_days: pl.DataFrame) -> pl.DataFrame:
    """One experimental group per site (most common over its devices and days)."""
    return (device_days.group_by("site_id")
                       .agg(pl.col("experimental_group").drop_nulls().mode().first().alias("experimental_group")))
