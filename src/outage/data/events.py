"""Step 4. Site-level outage events (D-006) from the cleaned readings.

    python -m outage.pipeline events [--dev | --limit N]

Definition (params.yaml -> label, quality; evidence: evidence/step04_events/):
    1. clean readings on the fly (D-011) and drop power_conflict readings
    2. 5-min slots per device: "off" if ALL its readings in the slot are unpowered
    3. site slot: counted only if >= site_min_devices devices report; "off" if all of them are off
       (fewer reporting devices = unknown, the slot is missing)
    4. event = run of consecutive "off" slots on the full timeline (events may cross midnight);
       a gap of more than offline_gap_minutes between slots ends the run (offline = unknown)
    5. censored_start / censored_end: the event touches a gap or the edge of the data, so its
       true length is unknown (step 7 decides how to use these)
All events >= one slot are kept; X (label.min_outage_minutes) is applied in step 7.

Outputs (interim/events/, never committed):
    site_slots.parquet    site_id, district, slot, n, n_off, off    (coverage + features)
    site_events.parquet   EVENTS contract
    area_events.parquet   same, unit = district, off = share off >= label.area_check_theta (check only)
"""
from __future__ import annotations

import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import polars as pl

from ..config import REPO_ROOT, Paths
from ..io import write_artifact, write_meta
from ..schemas import EVENTS, SITE_SLOTS, validate
from .clean import clean_readings
from .ingest import ingested_day_files

SITE_BATCH = 60        # sites per batch when detecting events (memory vs. passes over the slot files)
DAYS_PER_WORKER = 100  # days per worker process before it is replaced (frees memory Polars holds on to)


# ----------------------------------------------------------------------------- slots
def device_slots_day(readings: pl.DataFrame, quality: dict, slot_min: int) -> pl.DataFrame:
    """One row per device per slot with data: device_id, site_id, slot, off."""
    clean, _ = clean_readings(readings, quality)
    return (clean.filter(~pl.col("power_conflict"))
                 .with_columns(pl.col("ts").dt.truncate(f"{slot_min}m").alias("slot"))
                 .group_by("device_id", "site_id", "slot")
                 .agg((~pl.col("is_powered").any()).alias("off")))


def site_slots(dev: pl.DataFrame, min_devices: int) -> pl.DataFrame:
    """Site slots with at least `min_devices` reporting; off = every reporting device is off."""
    return (dev.group_by("site_id", "district", "slot")
               .agg(pl.len().cast(pl.Int32).alias("n"), pl.col("off").sum().cast(pl.Int32).alias("n_off"))
               .filter(pl.col("n") >= min_devices)
               .with_columns((pl.col("n_off") == pl.col("n")).alias("off")))


def district_slots(dev: pl.DataFrame, min_devices: int) -> pl.DataFrame:
    """District slots with at least `min_devices` reporting; frac_off = share of devices off."""
    return (dev.group_by("district", "slot")
               .agg(pl.len().cast(pl.Int32).alias("n"), pl.col("off").sum().cast(pl.Int32).alias("n_off"))
               .filter(pl.col("n") >= min_devices)
               .with_columns((pl.col("n_off") / pl.col("n")).alias("frac_off")))


def build_slots(params: dict, paths: Paths, limit: int | None = None, keep_device: bool = False):
    """Loop over ingested days -> (device slots or None, site slots, district slots), districts attached."""
    lab, quality = params["label"], params["quality"]
    slot_min = int(lab["slot_minutes"])
    days = ingested_day_files(paths)
    days = days[:limit] if limit else days
    meta = (pl.concat([pl.read_parquet(f) for f in sorted(paths.interim.glob("device_days_*.parquet"))])
              .select(pl.col("date").dt.date().alias("day"), "device_id", "district"))
    dev_parts, site_parts, dist_parts = [], [], []
    for i, (day, _, f) in enumerate(days, 1):
        dev = device_slots_day(pl.read_parquet(f), quality, slot_min)
        dev = (dev.with_columns(pl.col("slot").dt.date().alias("day"))
                  .join(meta, on=["day", "device_id"], how="left").drop("day"))
        site_parts.append(site_slots(dev, int(lab["site_min_devices"])))
        dist_parts.append(district_slots(dev, int(lab["area_min_devices"])))
        if keep_device:
            dev_parts.append(dev)
        if i % 200 == 0:
            print(f"  slots: {i}/{len(days)} days", file=sys.stderr)
    cat = lambda df, cols: df.with_columns(pl.col(cols).cast(pl.Categorical))  # noqa: E731
    dev = cat(pl.concat(dev_parts), ["device_id", "site_id", "district"]) if keep_device else None
    site = cat(pl.concat(site_parts), ["site_id", "district"]).sort("site_id", "slot")
    dist = cat(pl.concat(dist_parts), ["district"]).sort("district", "slot")
    return dev, site, dist


def spill_slots(params: dict, paths: Paths, tmp: Path, limit: int | None = None) -> None:
    """Same slots as build_slots, but each day's site and district slots are written to tmp/site/ and
    tmp/district/ instead of kept in memory (2018-2023 has ~120M site slots: too large for RAM)."""
    lab = params["label"]
    days = ingested_day_files(paths)
    days = days[:limit] if limit else days
    for sub in ("site", "district"):
        (tmp / sub).mkdir(parents=True, exist_ok=True)
    tasks = [(day, str(f), str(tmp), params["quality"], int(lab["slot_minutes"]),
              int(lab["site_min_devices"]), int(lab["area_min_devices"])) for day, _, f in days]
    # Polars' allocator keeps memory it no longer uses (~20-50 MB per day on Windows), which ran the machine out
    # of RAM after ~1,600 days. Each worker process is replaced every DAYS_PER_WORKER days, which frees it all.
    # A fresh pool per chunk (max_tasks_per_child can deadlock on Python 3.12, gh-115634).
    for start in range(0, len(tasks), DAYS_PER_WORKER):
        with ProcessPoolExecutor(max_workers=1, initializer=_init_worker, initargs=(str(paths.interim),)) as ex:
            list(ex.map(_spill_day, tasks[start:start + DAYS_PER_WORKER]))
        print(f"  slots: {min(start + DAYS_PER_WORKER, len(tasks))}/{len(days)} days", file=sys.stderr)


_META: pl.DataFrame | None = None


def _device_meta(interim: Path) -> pl.DataFrame:
    return (pl.concat([pl.read_parquet(f) for f in sorted(interim.glob("device_days_*.parquet"))])
              .select(pl.col("date").dt.date().alias("day"), "device_id", "district"))


def _init_worker(interim: str) -> None:
    global _META
    _META = _device_meta(Path(interim))


def _spill_day(task: tuple) -> None:
    """One day -> tmp/site/<day>.parquet and tmp/district/<day>.parquet (runs in a worker process)."""
    day, f, tmp, quality, slot_min, site_min, area_min = task
    dev = device_slots_day(pl.read_parquet(f), quality, slot_min)
    dev = (dev.with_columns(pl.col("slot").dt.date().alias("day"))
              .join(_META, on=["day", "device_id"], how="left").drop("day")
              .with_columns(pl.col("site_id", "district").cast(pl.String)))
    site_slots(dev, site_min).write_parquet(Path(tmp) / "site" / f"{day}.parquet")
    district_slots(dev, area_min).write_parquet(Path(tmp) / "district" / f"{day}.parquet")


# ----------------------------------------------------------------------------- events
def runs(slots: pl.DataFrame, unit: str, slot_min: int, max_gap_min: float) -> pl.DataFrame:
    """Runs of consecutive "off" slots per unit -> events.

    A new run starts at the first slot of a unit, after a gap > max_gap_min, or when "off" changes.
    censored_start: the run starts at the first slot or right after a gap (no "on" slot seen before it).
    censored_end:   the run ends at the last slot or right before a gap (no "on" slot seen after it).
    """
    df = slots.select(unit, "slot", "off").sort(unit, "slot")
    gap_before = pl.col("slot").diff().over(unit).dt.total_minutes()
    gap_after = (pl.col("slot").shift(-1).over(unit) - pl.col("slot")).dt.total_minutes()
    df = df.with_columns(
        (gap_before.is_null() | (gap_before > max_gap_min)).alias("_cut_before"),
        (gap_after.is_null() | (gap_after > max_gap_min)).alias("_cut_after"),
    ).with_columns(
        (pl.col("_cut_before") | (pl.col("off") != pl.col("off").shift().over(unit))).cum_sum().alias("_run"))
    ev = (df.filter(pl.col("off")).group_by("_run")
            .agg(pl.col(unit).first(),
                 pl.col("slot").min().alias("start"),
                 (pl.col("slot").max() + pl.duration(minutes=slot_min)).alias("end"),
                 pl.col("_cut_before").first().alias("censored_start"),
                 pl.col("_cut_after").last().alias("censored_end"))
            .with_columns((pl.col("end") - pl.col("start")).dt.total_minutes().cast(pl.Int32).alias("duration_min"))
            .drop("_run").sort(unit, "start"))
    return ev.select(unit, "start", "end", "duration_min", "censored_start", "censored_end")


def summarise_events(name: str, slots: pl.DataFrame, events: pl.DataFrame, unit: str, xs: list[int]) -> list[dict]:
    """Per year + all: units, unit-days, events, duration quantiles, share of unit-days with an event >= X."""
    unit_days = (slots.select(unit, pl.col("slot").dt.date().alias("day")).unique()
                      .group_by(pl.col("day").dt.year().alias("year"))
                      .agg(pl.len().alias("unit_days"), pl.col(unit).n_unique().alias("units")))
    ev = events.with_columns(pl.col("start").dt.date().alias("day"), pl.col("start").dt.year().alias("year"))
    rows = []
    for year in sorted(unit_days["year"].to_list()) + ["all"]:
        e = ev if year == "all" else ev.filter(pl.col("year") == year)
        ud = unit_days if year == "all" else unit_days.filter(pl.col("year") == year)
        n_ud = int(ud["unit_days"].sum())
        r = {"definition": name, "year": str(year),
             "units": int(slots[unit].n_unique()) if year == "all" else int(ud["units"].sum()),
             "unit_days": n_ud, "events": e.height,
             "median_min": e["duration_min"].median(), "p90_min": e["duration_min"].quantile(0.9)}
        if "censored_start" in e.columns:
            r["censored_share"] = (e.filter(pl.col("censored_start") | pl.col("censored_end")).height / e.height
                                   if e.height else None)
        for x in xs:
            pos = e.filter(pl.col("duration_min") >= x).select(unit, "day").unique().height
            r[f"pos_rate_X{x}"] = pos / n_ud if n_ud else None
        rows.append(r)
    return rows


# ----------------------------------------------------------------------------- stage
def detect_events(params: dict, paths: Paths, limit: int | None = None, save_evidence: bool = True) -> pl.DataFrame:
    """Build site slots and site/area events for all ingested days; write them to interim/events/."""
    lab = params["label"]
    slot_min, max_gap = int(lab["slot_minutes"]), float(params["quality"]["offline_gap_minutes"])
    out = paths.events_dir
    tmp = out / "_slots_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    spill_slots(params, paths, tmp, limit)
    site_lf = pl.scan_parquet(tmp / "site" / "*.parquet")

    # Events are runs within one site, so sites can be processed in batches with identical results.
    sites = site_lf.select(pl.col("site_id").unique()).collect()["site_id"].drop_nulls().sort().to_list()
    parts = [runs(site_lf.filter(pl.col("site_id").is_in(sites[b:b + SITE_BATCH])).select("site_id", "slot", "off")
                  .collect(), "site_id", slot_min, max_gap)
             for b in range(0, len(sites), SITE_BATCH)]
    site_ev = pl.concat(parts) if parts else runs(site_lf.head(0).collect(), "site_id", slot_min, max_gap)
    site_district = (site_lf.group_by("site_id").agg(pl.col("district").sort_by("slot").first()).collect())
    site_ev = (site_ev.join(site_district, on="site_id", how="left")
                      .with_columns(pl.col("site_id", "district").cast(pl.Categorical))
                      .sort("site_id", "start"))
    site_ev = site_ev.select("site_id", "district", *[c for c in site_ev.columns if c not in ("site_id", "district")])

    dist = (pl.scan_parquet(tmp / "district" / "*.parquet").collect()
              .with_columns(pl.col("district").cast(pl.Categorical)).sort("district", "slot"))
    area = dist.with_columns((pl.col("frac_off") >= float(lab["area_check_theta"])).alias("off"))
    area_ev = runs(area, "district", slot_min, max_gap)

    extra = {"days": limit or "all", "definition": "D-006 site level"}
    slots_file = out / "site_slots.parquet"
    validate(site_lf.select(list(SITE_SLOTS)).head(1000).collect(), SITE_SLOTS, "site_slots")
    out.mkdir(parents=True, exist_ok=True)
    site_lf.select(list(SITE_SLOTS)).sink_parquet(slots_file)          # streamed: never fully in memory
    n_slots = pl.scan_parquet(slots_file).select(pl.len()).collect().item()
    write_meta(slots_file, n_slots, list(SITE_SLOTS), params, extra)
    write_artifact(site_ev, out / "site_events.parquet", params, schema=EVENTS, extra=extra)
    write_artifact(area_ev, out / "area_events.parquet", params, extra=extra)

    # summarise_events only needs which units were observed on which days: pass one row per site-day.
    site_days = (site_lf.select("site_id", pl.col("slot").dt.truncate("1d")).unique().collect())
    xs = [int(x) for x in lab["sensitivity_grid"]]
    rows = (summarise_events("site (D-006)", site_days, site_ev, "site_id", xs)
            + summarise_events(f"area check (>= {lab['area_check_theta']:.0%})", area, area_ev, "district", xs))
    shutil.rmtree(tmp, ignore_errors=True)
    summary = pl.DataFrame(rows, infer_schema_length=None)
    with pl.Config(tbl_rows=-1, tbl_cols=-1, tbl_width_chars=250, float_precision=3):
        print(summary)
    print(f"site slots: {n_slots:,} | site events: {site_ev.height:,} | area events: {area_ev.height:,} -> {out}")
    if save_evidence and not limit and not paths.suffix:
        _save_evidence(summary, n_slots, site_ev, params)
    return site_ev


def _save_evidence(summary: pl.DataFrame, n_slots: int, site_ev: pl.DataFrame, params: dict) -> None:
    from ..eda.outage_definitions import _table

    x = int(params["label"]["min_outage_minutes"])
    long_ev = site_ev.filter(pl.col("duration_min") >= x)
    cens = (long_ev.group_by(pl.col("start").dt.year().alias("year"))
                   .agg(pl.len().alias(f"events_ge_{x}"),
                        pl.col("censored_start").mean().alias("share_censored_start"),
                        pl.col("censored_end").mean().alias("share_censored_end"))
                   .sort("year"))
    hours = (long_ev.group_by(pl.col("start").dt.hour().alias("start_hour_utc")).agg(pl.len().alias("events"))
                    .sort("start_hour_utc"))
    f = REPO_ROOT / "evidence" / "step04_events" / f"{date.today()}_site_events.md"
    f.write_text(
        "# Evidence: site-level outage events (D-006), aggregates only\n\n"
        "Command: `python -m outage.pipeline events`. Site slot off = all (>= "
        f"{params['label']['site_min_devices']}) reporting devices unpowered; gap > "
        f"{params['quality']['offline_gap_minutes']} min ends an event.\n\n"
        f"Site slots: {n_slots:,} · site events (all lengths): {site_ev.height:,}\n\n"
        "## Events and positive rate by year (must match the site row in the outage-definitions comparison)\n\n"
        + _table(summary.to_dicts())
        + f"\n\n## Events >= {x} min: share whose start or end touches a data gap (censored)\n\n"
        + _table(cens.to_dicts())
        + f"\n\n## Events >= {x} min by start hour (UTC = Accra time)\n\n"
        + _table(hours.to_dicts()) + "\n", encoding="utf-8")
    print(f"evidence -> {f.relative_to(REPO_ROOT)}", file=sys.stderr)
