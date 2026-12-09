"""Step 6, question 3: positive rate of the REAL label (06:00 windows, coverage + censoring rules)
for each X, by year and district. Evidence for confirming X (D-006)."""
from __future__ import annotations

import polars as pl

from ..features.labels import site_day_labels


def label_sensitivity(panel: pl.DataFrame, events: pl.DataFrame, params: dict, xs: list[int]) -> pl.DataFrame:
    rows = []
    for x in xs:
        lab = site_day_labels(panel, events, params, x=x).with_columns(
            pl.col("cutoff_ts").dt.year().cast(pl.Utf8).alias("year"))
        for keys in (["year"], ["district"], []):
            agg = [pl.len().alias("site_days"),
                   (pl.col("label_status") == "ok").sum().alias("labelled"),
                   (pl.col("label_status") == "censored").sum().alias("dropped_censored"),
                   (pl.col("label_status") == "low_coverage").sum().alias("dropped_low_coverage"),
                   pl.col("y").sum().alias("positives"),
                   pl.col("y").mean().alias("pos_rate")]
            g = lab.group_by(keys).agg(agg) if keys else lab.select(agg)
            g = g.with_columns(pl.lit(x).alias("x_min"),
                               pl.lit(keys[0] if keys else "all").alias("by"),
                               (pl.col(keys[0]).cast(pl.Utf8) if keys else pl.lit("all")).alias("value"))
            rows.append(g.select("x_min", "by", "value", "site_days", "labelled", "dropped_censored",
                                 "dropped_low_coverage", "positives", "pos_rate").sort("value"))
    return pl.concat(rows)
