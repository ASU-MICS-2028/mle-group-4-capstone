"""Step 6, question 7: which past-24-hour signals go with an outage the next day?

LEAKAGE GUARD: uses only site-days with cutoff before params eda.signals_end (the train end of the
fallback split, D-007 open), so features are not chosen by looking at validation/test months.
Signals are computed from hours strictly before the cutoff t: [t - 24 h, t).
"""
from __future__ import annotations

from datetime import datetime

import polars as pl

from ..features.labels import _cutoff

SIGNALS = {
    "v_mean": "mean voltage (powered)",
    "v_min": "lowest voltage (powered)",
    "sag_share": "share of readings < 207 V",
    "low_v_share": "share of readings 150-200 V",
    "f_std": "frequency variability",
    "device_off_min": "minutes any device off",
    "outage_min": "minutes the site was off",
    "district_outage_min": "district site-outage minutes per site",
}


def past_24h(panel: pl.DataFrame, cutoff_hour: int) -> pl.DataFrame:
    """One row per (site, cutoff t) summarising hours [t - 24h, t)."""
    p = panel.with_columns(pl.col("site_id", "district").cast(pl.Utf8)).with_columns(
        (_cutoff("hour", cutoff_hour) + pl.duration(days=1)).alias("cutoff_ts"))   # the NEXT cutoff after the hour
    site = p.group_by("site_id", "cutoff_ts").agg(
        pl.col("district").first(),
        pl.col("v_mean").mean(), pl.col("v_min").min(), pl.col("sag_share").mean(),
        pl.col("low_v_share").mean(), pl.col("f_std").mean(),
        pl.col("device_off_min").sum(), pl.col("outage_min").sum())
    district = (site.group_by("district", "cutoff_ts")
                    .agg((pl.col("outage_min").sum() / pl.len()).alias("district_outage_min")))
    return site.join(district, on=["district", "cutoff_ts"], how="left")


def signal_lift(labels: pl.DataFrame, panel: pl.DataFrame, params: dict, n_bins: int = 5) -> pl.DataFrame:
    """Positive rate by quintile of each signal, before eda.signals_end; lift = rate / base rate."""
    end = datetime.fromisoformat(params["eda"]["signals_end"])
    ok = labels.filter((pl.col("label_status") == "ok") & (pl.col("cutoff_ts") < end))
    df = ok.join(past_24h(panel, int(params["label"]["cutoff_hour"])).drop("district"),
                 on=["site_id", "cutoff_ts"], how="inner")
    base = df["y"].mean()
    rows = []
    for col, desc in SIGNALS.items():
        d = df.filter(pl.col(col).is_not_null())
        if d.height == 0:
            continue
        # rank-based bins with tied values kept together (many signals are 0 on most days),
        # so a signal may have fewer than n_bins bins
        r = pl.col(col).rank("average")
        d = d.with_columns(((r - 1) * n_bins / d.height).floor().cast(pl.Int32).clip(0, n_bins - 1).add(1).alias("bin"))
        g = (d.group_by("bin").agg(pl.len().alias("site_days"), pl.col(col).min().cast(pl.Float64).alias("from"),
                                   pl.col(col).max().cast(pl.Float64).alias("to"), pl.col("y").mean().alias("pos_rate"))
              .sort("bin").with_columns((pl.col("pos_rate") / base).alias("lift"),
                                        pl.lit(col).alias("signal"), pl.lit(desc).alias("description")))
        rows.append(g.select("signal", "description", "bin", "from", "to", "site_days", "pos_rate", "lift"))
    out = pl.concat(rows)
    return out.with_columns(pl.lit(base).alias("base_rate"), pl.lit(df.height).alias("n_site_days"))
