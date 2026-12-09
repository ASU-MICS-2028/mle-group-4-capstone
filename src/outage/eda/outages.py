"""Step 6, questions 4 and 6: what outages look like, and how much yesterday tells about today."""
from __future__ import annotations

from datetime import date, timedelta

import polars as pl

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def duration_summary(events: pl.DataFrame) -> pl.DataFrame:
    """Duration quantiles by year, complete vs censored events."""
    e = events.with_columns(pl.col("start").dt.year().cast(pl.Utf8).alias("year"),
                            pl.when(pl.col("censored_start") | pl.col("censored_end")).then(pl.lit("censored"))
                              .otherwise(pl.lit("complete")).alias("kind"))
    q = lambda p: pl.col("duration_min").quantile(p).alias(f"p{int(p * 100)}_min")  # noqa: E731
    return (e.group_by("year", "kind").agg(pl.len().alias("events"), q(0.25), q(0.5), q(0.75), q(0.9), q(0.99),
                                           (pl.col("duration_min") >= 60).mean().alias("share_ge_60"))
              .sort("year", "kind"))


def timing_profile(events: pl.DataFrame, x: int) -> dict[str, pl.DataFrame]:
    """Starts of outages >= X by hour of day, weekday and month."""
    e = events.filter(pl.col("duration_min") >= x)
    return {
        "hour": e.group_by(pl.col("start").dt.hour().alias("hour")).agg(pl.len().alias("outages")).sort("hour"),
        "weekday": (e.group_by(pl.col("start").dt.weekday().alias("weekday")).agg(pl.len().alias("outages"))
                     .sort("weekday").with_columns(pl.col("weekday").map_elements(lambda d: WEEKDAYS[d - 1],
                                                                                   return_dtype=pl.Utf8))),
        "month": (e.group_by(pl.col("start").dt.year().cast(pl.Utf8).alias("year"), pl.col("start").dt.month().alias("month"))
                   .agg(pl.len().alias("outages")).sort("year", "month")),
    }


def monthly_rates(labels: pl.DataFrame) -> pl.DataFrame:
    """Positive rate per month and district (labelled site-days only): seasonality + lockdown view."""
    ok = labels.filter(pl.col("label_status") == "ok")
    by = [pl.col("cutoff_ts").dt.truncate("1mo").dt.date().alias("month")]
    per_d = ok.group_by(*by, "district").agg(pl.len().alias("site_days"), pl.col("y").mean().alias("pos_rate"))
    allr = ok.group_by(*by).agg(pl.len().alias("site_days"), pl.col("y").mean().alias("pos_rate")).with_columns(
        pl.lit("all").alias("district"))
    return pl.concat([per_d, allr.select(per_d.columns)]).sort("month", "district")


def period_effect(labels: pl.DataFrame, start: str, end: str) -> pl.DataFrame:
    """Positive rate in [start, end] vs the same length before and after (e.g. the 2020 lockdown)."""
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    n = (e - s).days + 1
    ok = labels.filter(pl.col("label_status") == "ok").with_columns(pl.col("cutoff_ts").dt.date().alias("d"))
    windows = [("before", s - timedelta(days=n), s - timedelta(days=1)), ("during", s, e),
               ("after", e + timedelta(days=1), e + timedelta(days=n))]
    rows = []
    for name, a, b in windows:
        w = ok.filter(pl.col("d").is_between(a, b))
        rows.append({"period": name, "from": str(a), "to": str(b), "site_days": w.height,
                     "pos_rate": w["y"].mean() if w.height else None})
    return pl.DataFrame(rows)


def persistence(labels: pl.DataFrame) -> pl.DataFrame:
    """P(outage today | outage yesterday) vs P(outage today | none yesterday), by year.
    Yesterday's window ends exactly at today's cutoff, so this uses only past information."""
    ok = labels.filter(pl.col("label_status") == "ok").sort("site_id", "cutoff_ts")
    lag = ok.select("site_id", (pl.col("cutoff_ts") + pl.duration(days=1)).alias("cutoff_ts"),
                    pl.col("y").alias("y_prev"))
    j = ok.join(lag, on=["site_id", "cutoff_ts"], how="inner").with_columns(
        pl.col("cutoff_ts").dt.year().cast(pl.Utf8).alias("year"))
    g = lambda df: df.group_by("y_prev").agg(pl.len().alias("site_days"), pl.col("y").mean().alias("p_outage_today"))  # noqa: E731
    out = [g(j.filter(pl.col("year") == y)).with_columns(pl.lit(y).alias("year")) for y in sorted(j["year"].unique())]
    out.append(g(j).with_columns(pl.lit("all").alias("year")))
    return pl.concat(out).select("year", "y_prev", "site_days", "p_outage_today").sort("year", "y_prev")
