"""Labels (D-006): one row per site per day, cutoff t = 06:00.

y = 1 if a site outage of >= X minutes STARTS in the window [t, t + 24 h), otherwise 0.
An outage already running at t (it started before t) does not count: the model is asked about
new outages; an ongoing outage is visible in the past data used by the features.

Rules, in order (label_status):
    low_coverage  the window has < min_coverage of its 5-min site slots observed (>= 2 devices reporting)
                  -> y = null. Applied to every row, positive or not, so it does not bias the rate.
    ok (y = 1)    an outage >= X starts in the window (censored or not: it lasted AT LEAST that long)
    censored      no outage >= X, but an outage shorter than X that touches a data gap starts in the
                  window: its true length is unknown -> y = null
    ok (y = 0)    otherwise

Used by step 6 (EDA, any X / coverage) and step 7 (frozen values from params.yaml).
Inputs: the site x hour panel (coverage) and site events (step 4).
"""
from __future__ import annotations

import polars as pl

LABEL_COLUMNS = ["site_id", "district", "cutoff_ts", "coverage", "n_outages_ge_x", "label_status", "y"]


def _cutoff(col: str, cutoff_hour: int) -> pl.Expr:
    """The cutoff whose window [t, t + 24h) contains this timestamp."""
    shift = pl.duration(hours=cutoff_hour)
    return ((pl.col(col) - shift).dt.truncate("1d") + shift).alias("cutoff_ts")


def site_day_labels(panel: pl.DataFrame, events: pl.DataFrame, params: dict,
                    x: int | None = None, min_coverage: float | None = None) -> pl.DataFrame:
    """Site-day label rows. `x` and `min_coverage` default to params (label.min_outage_minutes,
    quality.min_label_coverage); EDA passes other values to compare them."""
    lab = params["label"]
    x = int(lab["min_outage_minutes"] if x is None else x)
    thr = float(params["quality"]["min_label_coverage"] if min_coverage is None else min_coverage)
    if int(lab["horizon_hours"]) != 24:
        raise ValueError("site_day_labels assumes one 24 h window per day (label.horizon_hours = 24)")
    c = int(lab["cutoff_hour"])
    slots_per_window = 24 * 60 // int(lab["slot_minutes"])

    rows = (panel.with_columns(pl.col("site_id", "district").cast(pl.Utf8))
                 .group_by("site_id", _cutoff("hour", c))
                 .agg(pl.col("district").first(),
                      (pl.col("slots_observed").sum() / slots_per_window).alias("coverage")))
    dur = pl.col("duration_min")
    ev = (events.with_columns(pl.col("site_id").cast(pl.Utf8))
                .group_by("site_id", _cutoff("start", c))
                .agg((dur >= x).sum().cast(pl.Int32).alias("n_outages_ge_x"),
                     ((dur < x) & (pl.col("censored_start") | pl.col("censored_end"))).any().alias("_ambiguous")))
    out = (rows.join(ev, on=["site_id", "cutoff_ts"], how="left")
               .with_columns(pl.col("n_outages_ge_x").fill_null(0), pl.col("_ambiguous").fill_null(False)))
    status = (pl.when(pl.col("coverage") < thr).then(pl.lit("low_coverage"))
                .when(pl.col("n_outages_ge_x") > 0).then(pl.lit("ok"))
                .when(pl.col("_ambiguous")).then(pl.lit("censored"))
                .otherwise(pl.lit("ok")))
    out = out.with_columns(status.alias("label_status")).with_columns(
        pl.when(pl.col("label_status") == "ok").then((pl.col("n_outages_ge_x") > 0).cast(pl.Int8))
          .otherwise(None).alias("y"))
    return out.select(LABEL_COLUMNS).sort("site_id", "cutoff_ts")


def build_labels(params: dict, paths, save_evidence: bool = True) -> pl.DataFrame:
    """Step 7: frozen label table from the step 5 panel and step 4 events (values from params.yaml).
    Keeps dropped rows (label_status) so D can check who is dropped."""
    import sys
    from datetime import date, datetime

    from ..config import REPO_ROOT
    from ..io import write_artifact
    from ..schemas import LABELS

    panel = pl.read_parquet(paths.hourly_dir / "site_hourly.parquet")
    events = pl.read_parquet(paths.events_dir / "site_events.parquet")
    first = datetime.fromisoformat(str(params["label"]["first_label_date"]))
    lab = site_day_labels(panel, events, params).filter(pl.col("cutoff_ts") >= first)
    lab = lab.with_columns(pl.col("site_id", "district").cast(pl.Categorical))
    out = paths.interim / f"labels{paths.suffix}" / "site_day_labels.parquet"
    write_artifact(lab, out, params, schema=LABELS,
                   extra={"definition": "D-006 site level; D-012 first_label_date", "version": "v1"})

    yr = pl.col("cutoff_ts").dt.year().cast(pl.Utf8).alias("year")
    by_status = (lab.group_by(yr, "label_status").agg(pl.len().alias("site_days")).sort("year", "label_status"))
    balance = (lab.filter(pl.col("label_status") == "ok")
                  .group_by(yr).agg(pl.len().alias("rows"), pl.col("y").sum().alias("positives"),
                                    pl.col("y").mean().alias("pos_rate"), pl.col("site_id").n_unique().alias("sites"))
                  .sort("year"))
    dist = (lab.with_columns(pl.col("district").cast(pl.Utf8))
               .group_by("district")
               .agg(pl.len().alias("site_days"), (pl.col("label_status") == "ok").mean().alias("share_ok"),
                    (pl.col("label_status") == "low_coverage").mean().alias("share_low_coverage"),
                    (pl.col("label_status") == "censored").mean().alias("share_censored"),
                    pl.col("y").mean().alias("pos_rate"))
               .sort("district"))
    with pl.Config(tbl_rows=-1, tbl_cols=-1, tbl_width_chars=200, float_precision=3):
        print(balance)
        print(dist)
    print(f"label rows: {lab.height:,} (ok: {lab.filter(pl.col('label_status') == 'ok').height:,}) -> {out}")
    if save_evidence and not paths.suffix:
        from ..eda.run import _md

        f = REPO_ROOT / "evidence" / "step07_labels" / f"{date.today()}_labels_v1.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        text = "\n\n".join([
            "# Evidence: frozen labels v1 (D-006, D-012), aggregates only",
            "Command: `python -m outage.pipeline labels`. Site level, X = "
            f"{params['label']['min_outage_minutes']} min, window [06:00, +24 h), coverage >= "
            f"{params['quality']['min_label_coverage']:.0%}, from {first.date()}.",
            "## Class balance (labelled rows)", _md(balance),
            "## Rows by status", _md(by_status),
            "## By district: who is dropped (fairness check for D)", _md(dist)]) + "\n"
        f.write_text(text, encoding="utf-8")
        print(f"evidence -> {f.relative_to(REPO_ROOT)}", file=sys.stderr)
    return lab
