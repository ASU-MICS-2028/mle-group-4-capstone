"""Step 8. Features: one row per labelled site-day, cutoff t = 06:00. Model inputs are the f_* columns.

LEAKAGE RULES (checked by the truncation test, tests/test_leakage.py and the `features` stage):
    1. Panel hours are used only if they ENDED by t (hour + 1 h <= t).
    2. An outage counts as "long" (>= X) only from the moment it BECAME long: known_at = start + X <= t.
       Its final end/duration is never used. This also applies to yesterday's flag: an outage starting
       at 05:30 is not "long" at 06:00.
    3. No label column, no future window, no statistic fitted on other rows.

Missing data: a window with no panel hours gives null (not 0), except coverage (= 0, it is known).
"""
from __future__ import annotations

import math
import sys
from datetime import date

import polars as pl

from .labels import _cutoff

HOURLY_AGGS = {   # name: (expression over panel hours in the window, used for windows)
    "out_min": lambda: pl.col("outage_min").sum(),
    "dev_off_min": lambda: pl.col("device_off_min").sum(),
    "cov": None,  # special: slots observed / slots possible
    "n_devices": lambda: pl.col("n_devices").mean(),
    "v_mean": lambda: pl.col("v_mean").mean(),
    "v_min": lambda: pl.col("v_min").min(),
    "sag_share": lambda: pl.col("sag_share").mean(),
    "low_v_share": lambda: pl.col("low_v_share").mean(),
    "f_std": lambda: pl.col("f_std").mean(),
    "f_maxdev": lambda: pl.col("f_maxdev").max(),
}
SHORT = ["out_min", "cov"]                       # features for windows < 24 h
LONG = list(HOURLY_AGGS)                         # features for windows >= 24 h


def _windowed(hourly: pl.DataFrame, keys: list[str], aggs: list[pl.Expr], w: int, cutoff_hour: int) -> pl.DataFrame:
    """Aggregate hours [t - w, t) for every cutoff t. An hour h is usable from the first cutoff >= h + 1 h."""
    t0 = _cutoff("hour", cutoff_hour) + pl.duration(days=1)          # first cutoff at or after the hour's end
    h = hourly.with_columns(t0.alias("_t0"))
    parts = [h.with_columns((pl.col("_t0") + pl.duration(days=k)).alias("cutoff_ts"))
              .filter(pl.col("hour") >= pl.col("cutoff_ts") - pl.duration(hours=w))
             for k in range(math.ceil(w / 24))]
    return pl.concat(parts).group_by(*keys, "cutoff_ts").agg(aggs)


SITE_BATCH = 60   # sites per batch: windows copy the panel ceil(w / 24) times, too large for RAM on 2018-2023
PANEL_COLS = ["site_id", "hour", "outage_min", "device_off_min", "slots_observed", "n_devices", "v_mean", "v_min",
              "sag_share", "low_v_share", "f_std", "f_maxdev"]


def site_window_features(panel: pl.DataFrame, params: dict) -> pl.DataFrame | None:
    """Per-site window features. A site's windows use only its own hours, so sites are done in batches
    (identical result, bounded memory)."""
    panel = panel.select(PANEL_COLS)
    sites = panel["site_id"].unique().sort().to_list()
    parts = [_site_window_features(panel.filter(pl.col("site_id").is_in(sites[b:b + SITE_BATCH])), params)
             for b in range(0, len(sites), SITE_BATCH)]
    parts = [p for p in parts if p is not None]
    return pl.concat(parts, how="diagonal_relaxed") if parts else None


def _site_window_features(panel: pl.DataFrame, params: dict) -> pl.DataFrame | None:
    c = int(params["label"]["cutoff_hour"])
    slots_per_hour = 60 // int(params["label"]["slot_minutes"])
    out = None
    for w in [int(v) for v in params["features"]["windows_hours"]]:
        names = SHORT if w < 24 else LONG
        aggs = []
        for n in names:
            if n == "cov":
                aggs.append((pl.col("slots_observed").sum() / (w * slots_per_hour)).alias(f"f_cov_{w}h"))
            else:
                aggs.append(HOURLY_AGGS[n]().alias(f"f_{n}_{w}h"))
        f = _windowed(panel, ["site_id"], aggs, w, c)
        out = f if out is None else out.join(f, on=["site_id", "cutoff_ts"], how="full", coalesce=True)
    return out


def district_window_features(panel: pl.DataFrame, params: dict) -> pl.DataFrame | None:
    """Site-outage minutes per reporting site in the district, summed over the window."""
    c = int(params["label"]["cutoff_hour"])
    per_hour = (panel.group_by("district", "hour")
                     .agg((pl.col("outage_min").sum() / (pl.col("slots_observed") > 0).sum()).alias("d")))
    per_hour = per_hour.with_columns(pl.when(pl.col("d").is_finite()).then(pl.col("d")).otherwise(None))
    out = None
    for w in [int(v) for v in params["features"]["windows_hours"]]:
        f = _windowed(per_hour, ["district"], [pl.col("d").sum().alias(f"f_dist_out_min_{w}h")], w, c)
        out = f if out is None else out.join(f, on=["district", "cutoff_ts"], how="full", coalesce=True)
    return out


def event_features(events: pl.DataFrame, rows: pl.DataFrame, params: dict) -> pl.DataFrame:
    """Long-outage history known at t (rule 2): count in the past 7 days, hours since the last one,
    yesterday's flag (a long outage started in [t - 24 h, t) and was already long at t)."""
    x = int(params["label"]["min_outage_minutes"])
    cap = float(params["features"]["hours_since_cap"])
    long_ev = (events.filter(pl.col("duration_min") >= x)
                     .select("site_id", "start", (pl.col("start") + pl.duration(minutes=x)).alias("known_at"))
                     .sort("site_id", "known_at"))
    r = rows.select("site_id", "cutoff_ts").unique()
    j = (r.join(long_ev, on="site_id", how="inner").filter(pl.col("known_at") <= pl.col("cutoff_ts"))
          .with_columns((pl.col("known_at") > pl.col("cutoff_ts") - pl.duration(days=7)).alias("_in_7d"),
                        ((pl.col("cutoff_ts") - pl.col("start")).dt.total_minutes() / 60).alias("_hours_ago"),
                        (pl.col("start") >= pl.col("cutoff_ts") - pl.duration(days=1)).alias("_prev_day")))
    agg = j.group_by("site_id", "cutoff_ts").agg(
        pl.col("_in_7d").sum().cast(pl.Int32).alias("f_n_long_7d"),
        pl.col("_hours_ago").min().alias("f_hours_since_long"),
        pl.col("_prev_day").any().cast(pl.Int8).alias("f_prev_day_long"))
    return (r.join(agg, on=["site_id", "cutoff_ts"], how="left")
             .with_columns(pl.col("f_n_long_7d").fill_null(0), pl.col("f_prev_day_long").fill_null(0),
                           pl.col("f_hours_since_long").fill_null(cap).clip(upper_bound=cap)))


def build_features(panel: pl.DataFrame, events: pl.DataFrame, rows: pl.DataFrame, params: dict) -> pl.DataFrame:
    """rows: site_id, district, cutoff_ts (+ any other columns, kept). Returns rows + f_* columns."""
    panel = panel.with_columns(pl.col("site_id", "district").cast(pl.Utf8))
    events = events.with_columns(pl.col("site_id").cast(pl.Utf8))
    rows = rows.with_columns(pl.col("site_id", "district").cast(pl.Utf8))
    out = (rows.join(site_window_features(panel, params), on=["site_id", "cutoff_ts"], how="left")
               .join(district_window_features(panel, params), on=["district", "cutoff_ts"], how="left")
               .join(event_features(events, rows, params), on=["site_id", "cutoff_ts"], how="left"))
    cov = [c for c in out.columns if c.startswith("f_cov_")]
    out = out.with_columns(pl.col(cov).fill_null(0.0),
                           pl.col("cutoff_ts").dt.weekday().cast(pl.Int8).alias("f_weekday"),
                           (pl.col("cutoff_ts").dt.weekday() >= 6).cast(pl.Int8).alias("f_weekend"),
                           pl.col("cutoff_ts").dt.month().cast(pl.Int8).alias("f_month"))
    f_cols = sorted(c for c in out.columns if c.startswith("f_"))
    return out.select([c for c in out.columns if not c.startswith("f_")] + f_cols).sort("site_id", "cutoff_ts")


# ----------------------------------------------------------------------------- leakage check
def truncate_at(panel: pl.DataFrame, events: pl.DataFrame, t) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The world as seen at time t: hours that ended by t; events started before t, cut at t."""
    p = panel.filter(pl.col("hour") + pl.duration(hours=1) <= t)
    e = (events.filter(pl.col("start") < t)
               .with_columns(pl.min_horizontal(pl.col("duration_min"),
                                               ((pl.lit(t) - pl.col("start")).dt.total_minutes())).alias("duration_min")))
    return p, e


def truncation_check(panel, events, rows, params, n: int = 200, seed: int = 0, full=None) -> pl.DataFrame:
    """Recompute features for n random rows with all data after their cutoff deleted.
    Returns the mismatching (row, feature) pairs; empty = no leakage found."""
    panel = panel.with_columns(pl.col("site_id", "district").cast(pl.Utf8))
    events = events.with_columns(pl.col("site_id").cast(pl.Utf8))
    full = build_features(panel, events, rows, params) if full is None else full
    sample = full.sample(n=min(n, full.height), seed=seed)
    f_cols = [c for c in full.columns if c.startswith("f_")]
    bad = []
    for r in sample.iter_rows(named=True):
        t = r["cutoff_ts"]
        p = panel.filter((pl.col("district") == r["district"]) & (pl.col("hour") >= t - pl.duration(days=8)))
        e = events.filter(pl.col("site_id") == r["site_id"])
        p, e = truncate_at(p, e, t)
        one = build_features(p, e, pl.DataFrame({"site_id": [r["site_id"]], "district": [r["district"]],
                                                 "cutoff_ts": [t]}), params).row(0, named=True)
        for c in f_cols:
            a, b = r[c], one[c]
            same = (a is None and b is None) or (a is not None and b is not None and abs(float(a) - float(b)) < 1e-9)
            if not same:
                bad.append({"site_id": r["site_id"], "cutoff_ts": t, "feature": c, "full": a, "truncated": b})
    return pl.DataFrame(bad) if bad else pl.DataFrame(schema={"site_id": pl.Utf8, "cutoff_ts": pl.Datetime("us"),
                                                              "feature": pl.Utf8, "full": pl.Float64,
                                                              "truncated": pl.Float64})


# ----------------------------------------------------------------------------- stage
def build_feature_table(params: dict, paths, n_check: int = 200) -> pl.DataFrame:
    """Step 8: features for every labelled site-day (label_status ok) -> interim/features/."""
    from ..config import REPO_ROOT
    from ..eda.run import _md
    from ..io import write_artifact

    panel = pl.read_parquet(paths.hourly_dir / "site_hourly.parquet")
    events = pl.read_parquet(paths.events_dir / "site_events.parquet")
    labels = pl.read_parquet(paths.interim / f"labels{paths.suffix}" / "site_day_labels.parquet")
    rows = labels.filter(pl.col("label_status") == "ok").select("site_id", "district", "cutoff_ts", "y")
    print(f"  features for {rows.height:,} labelled site-days", file=sys.stderr)
    feats = build_features(panel, events, rows, params)
    print(f"  truncation check on {n_check} random rows", file=sys.stderr)
    bad = truncation_check(panel, events, rows, params, n=n_check, full=feats)

    out = paths.interim / f"features{paths.suffix}" / "features_unsplit.parquet"
    write_artifact(feats, out, params, extra={"rows": "label_status ok", "truncation_mismatches": bad.height})
    f_cols = [c for c in feats.columns if c.startswith("f_")]
    profile = pl.DataFrame([{"feature": c, "null_share": feats[c].null_count() / feats.height,
                             "mean": feats[c].cast(pl.Float64).mean(),
                             "mean_if_y1": feats.filter(pl.col("y") == 1)[c].cast(pl.Float64).mean(),
                             "mean_if_y0": feats.filter(pl.col("y") == 0)[c].cast(pl.Float64).mean()}
                            for c in f_cols])
    yr = pl.col("cutoff_ts").dt.year().cast(pl.Utf8).alias("year")
    persist = (feats.group_by(yr, "f_prev_day_long").agg(pl.len().alias("site_days"),
                                                         pl.col("y").mean().alias("p_outage_today"))
                    .sort("year", "f_prev_day_long"))
    with pl.Config(tbl_rows=-1, tbl_cols=-1, tbl_width_chars=200, float_precision=3):
        print(profile)
        print(persist)
    status = "PASS: no feature changed" if bad.height == 0 else f"FAIL: {bad.height} mismatches"
    print(f"truncation test ({n_check} rows): {status} | {feats.height:,} rows x {len(f_cols)} features -> {out}")
    if not paths.suffix:
        f = REPO_ROOT / "evidence" / "step08_features" / f"{date.today()}_features_v{params['artifacts']['features_version']}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n\n".join([
            "# Evidence: features (step 8), aggregates only",
            f"Command: `python -m outage.pipeline features`. {feats.height:,} labelled site-days x {len(f_cols)} features.",
            f"## Truncation (leakage) test on {n_check} random rows\n\n**{status}**. For each row, all data after "
            "its 06:00 cutoff was deleted (hours not yet ended, events cut at t) and its features recomputed.",
            ("" if bad.height == 0 else _md(bad.head(30))),
            "## Feature profile (null share; mean overall / on positive / on negative days)", _md(profile),
            "## Persistence, leakage-safe (yesterday's outage counted only if already >= X min at 06:00)",
            _md(persist)]) + "\n", encoding="utf-8")
        print(f"evidence -> {f.relative_to(REPO_ROOT)}", file=sys.stderr)
    if bad.height:
        raise SystemExit(f"Leakage check failed: {bad.height} feature values changed when future data was removed")
    return feats
