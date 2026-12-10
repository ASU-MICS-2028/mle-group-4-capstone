"""Step 5. Site x hour panel: what happened at each site in each hour (HOURLY contract).

    python -m outage.pipeline process [--dev | --limit N]

One row per site per hour with at least one reading. Built day by day; each row describes only
its own hour (features in step 8 look strictly before the cutoff).

    coverage   slots_observed (5-min site slots with >= site_min_devices reporting, of 12),
               coverage_frac, mean_devices_reporting
    outage     outage_min       minutes the SITE was off (D-006: all reporting devices off)
               device_off_min   minutes at least one device was off (unplugging noise + outages)
    voltage    v_mean, v_min, v_std, sag_share (< sag_fraction x nominal), low_v_share (150-200 V)
               -- powered, non-conflict readings only
    frequency  f_mean, f_std, f_maxdev (max |f - 50|)
    readings   n_readings, n_devices

Hours where only one device reports are kept: voltage/frequency are still informative, while
coverage_frac = 0 tells the label (step 7) that the outage state is unknown.
"""
from __future__ import annotations

import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import polars as pl

from ..config import REPO_ROOT, Paths
from ..io import write_artifact
from ..schemas import HOURLY
from .clean import clean_readings
from .events import DAYS_PER_WORKER, _device_meta, site_slots
from .ingest import ingested_day_files

SLOTS_PER_HOUR_MIN = 60


def hourly_day(readings: pl.DataFrame, meta: pl.DataFrame, params: dict) -> pl.DataFrame:
    """One day of readings -> site-hour rows. `meta`: device_id, district for this day."""
    q, lab = params["quality"], params["label"]
    slot_min = int(lab["slot_minutes"])
    clean, _ = clean_readings(readings, q)
    ok = (clean.filter(~pl.col("power_conflict"))
               .join(meta, on="device_id", how="left")
               .with_columns(pl.col("ts").dt.truncate(f"{slot_min}m").alias("slot"),
                             pl.col("ts").dt.truncate("1h").alias("hour")))

    # readings, voltage, frequency (powered readings only for v/f)
    sag_v = float(q["sag_fraction"]) * float(q["nominal_voltage"])
    v, f = pl.col("voltage"), pl.col("frequency")
    pw = pl.col("is_powered")
    base = ok.group_by("site_id", "hour").agg(
        pl.col("district").drop_nulls().mode().first().alias("district"),
        pl.len().cast(pl.Int32).alias("n_readings"),
        pl.col("device_id").n_unique().cast(pl.Int32).alias("n_devices"),
        v.filter(pw).mean().alias("v_mean"),
        v.filter(pw).min().alias("v_min"),
        v.filter(pw).std().alias("v_std"),
        (v.filter(pw) < sag_v).mean().alias("sag_share"),
        ((v.filter(pw) >= 150) & (v.filter(pw) < 200)).mean().alias("low_v_share"),
        f.filter(pw).mean().alias("f_mean"),
        f.filter(pw).std().alias("f_std"),
        (f.filter(pw) - 50).abs().max().alias("f_maxdev"),
    )

    # device slots -> site slots (same rule as step 4) and "any device off"
    dev = ok.group_by("device_id", "site_id", "district", "slot").agg((~pw.any()).alias("off"))
    site = (site_slots(dev, int(lab["site_min_devices"]))
            .group_by("site_id", pl.col("slot").dt.truncate("1h").alias("hour"))
            .agg(pl.len().cast(pl.Int32).alias("slots_observed"),
                 (pl.col("off").sum() * slot_min).cast(pl.Int32).alias("outage_min"),
                 pl.col("n").mean().alias("mean_devices_reporting")))
    any_off = (dev.group_by("site_id", "slot").agg(pl.col("off").any())
                  .group_by("site_id", pl.col("slot").dt.truncate("1h").alias("hour"))
                  .agg((pl.col("off").sum() * slot_min).cast(pl.Int32).alias("device_off_min")))

    out = (base.join(site, on=["site_id", "hour"], how="left")
               .join(any_off, on=["site_id", "hour"], how="left")
               .with_columns(pl.col("slots_observed", "outage_min", "device_off_min").fill_null(0),
                             pl.col("mean_devices_reporting").fill_null(0.0)))
    return out.with_columns((pl.col("slots_observed") / (SLOTS_PER_HOUR_MIN // slot_min)).alias("coverage_frac"))


def build_hourly(params: dict, paths: Paths, limit: int | None = None, save_evidence: bool = True) -> pl.DataFrame:
    """All ingested days -> interim/hourly/site_hourly.parquet (+ evidence on a full run)."""
    days = ingested_day_files(paths)
    days = days[:limit] if limit else days
    # Same memory-safe pattern as step 4: each day is written to tmp/ by a worker process that is replaced
    # every DAYS_PER_WORKER days (Polars keeps freed memory on Windows), then the days are combined once.
    tmp = paths.hourly_dir / "_days_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    tasks = [(day, str(f), str(tmp), params) for day, _, f in days]
    for start in range(0, len(tasks), DAYS_PER_WORKER):
        with ProcessPoolExecutor(max_workers=1, initializer=_init_worker, initargs=(str(paths.interim),)) as ex:
            list(ex.map(_hourly_task, tasks[start:start + DAYS_PER_WORKER]))
        print(f"  hourly: {min(start + DAYS_PER_WORKER, len(tasks))}/{len(days)} days", file=sys.stderr)
    panel = (pl.scan_parquet(tmp / "*.parquet")
               .with_columns(pl.col("site_id", "district").cast(pl.Categorical))
               .select(list(HOURLY)).collect().sort("site_id", "hour"))
    shutil.rmtree(tmp, ignore_errors=True)
    out = paths.hourly_dir / "site_hourly.parquet"
    write_artifact(panel, out, params, schema=HOURLY, extra={"days": limit or "all", "unit": "site x hour"})
    summary = summarise_panel(panel)
    with pl.Config(tbl_rows=-1, tbl_cols=-1, tbl_width_chars=250, float_precision=3):
        print(summary)
    print(f"site-hours: {panel.height:,} -> {out}")
    if save_evidence and not limit and not paths.suffix:
        _save_evidence(panel, summary, paths)
    return panel


_META: pl.DataFrame | None = None


def _init_worker(interim: str) -> None:
    global _META
    _META = _device_meta(Path(interim))


def _hourly_task(task: tuple) -> None:
    """One day -> tmp/<day>.parquet (runs in a worker process)."""
    day, f, tmp, params = task
    m = _META.filter(pl.col("day") == date.fromisoformat(day)).drop("day")
    (hourly_day(pl.read_parquet(f), m, params)
     .with_columns(pl.col("site_id", "district").cast(pl.String))
     .write_parquet(Path(tmp) / f"{day}.parquet"))


def summarise_panel(panel: pl.DataFrame) -> pl.DataFrame:
    by = [pl.col("hour").dt.year().cast(pl.Utf8).alias("year")]
    agg = [pl.len().alias("site_hours"), pl.col("site_id").n_unique().alias("sites"),
           pl.col("coverage_frac").mean().alias("mean_coverage"),
           (pl.col("coverage_frac") == 0).mean().alias("share_hours_unknown"),
           (pl.col("outage_min").sum() / pl.col("slots_observed").sum() / 5).alias("share_time_site_off"),
           (pl.col("device_off_min").sum() / (pl.col("n_readings") > 0).sum() / 60).alias("share_time_any_device_off"),
           pl.col("v_mean").mean().alias("v_mean"), pl.col("sag_share").mean().alias("sag_share"),
           pl.col("low_v_share").mean().alias("low_v_share"), pl.col("f_std").mean().alias("f_std")]
    per_year = panel.group_by(by).agg(agg).sort("year")
    total = panel.select(pl.lit("all").alias("year"), *agg)
    return pl.concat([per_year, total], how="vertical_relaxed")


def _save_evidence(panel: pl.DataFrame, summary: pl.DataFrame, paths: Paths) -> None:
    from ..eda.outage_definitions import _table

    check = ""
    slots_file = paths.events_dir / "site_slots.parquet"
    if slots_file.exists():
        s = pl.read_parquet(slots_file, columns=["off"])
        a, b = int(panel["outage_min"].sum()) // 5, int(s["off"].sum())
        c, d = int(panel["slots_observed"].sum()), s.height
        check = (f"\n\n## Consistency with step 4 (`interim/events/site_slots.parquet`)\n\n"
                 f"| | panel | step 4 | match |\n|---|---|---|---|\n"
                 f"| site slots observed | {c:,} | {d:,} | {'yes' if c == d else 'NO'} |\n"
                 f"| site slots off | {a:,} | {b:,} | {'yes' if a == b else 'NO'} |\n")
    nulls = panel.select(pl.col("v_mean", "f_mean", "district").null_count()).to_dicts()[0]
    f = REPO_ROOT / "evidence" / "step05_hourly" / f"{date.today()}_site_hourly.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(
        "# Evidence: site x hour panel (step 5), aggregates only\n\n"
        "Command: `python -m outage.pipeline process`. One row per site per hour with any reading; "
        "voltage/frequency from powered, non-conflict readings.\n\n"
        f"Rows: {panel.height:,} · sites: {panel['site_id'].n_unique()} · "
        f"hours with no powered reading (v_mean null): {nulls['v_mean']:,} · rows without district: {nulls['district']:,}\n\n"
        "## By year\n\n" + _table(summary.to_dicts()) + check, encoding="utf-8")
    print(f"evidence -> {f.relative_to(REPO_ROOT)}", file=sys.stderr)
