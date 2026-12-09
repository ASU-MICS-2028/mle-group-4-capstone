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

import sys
from datetime import date

import polars as pl

from ..config import REPO_ROOT, Paths
from ..io import write_artifact
from ..schemas import EVENTS, SITE_SLOTS
from .clean import clean_readings
from .ingest import ingested_day_files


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
    _, site, dist = build_slots(params, paths, limit)

    site_district = site.select("site_id", "district").unique(subset="site_id", keep="first")
    site_ev = runs(site, "site_id", slot_min, max_gap).join(site_district, on="site_id", how="left")
    site_ev = site_ev.select("site_id", "district", *[c for c in site_ev.columns if c not in ("site_id", "district")])
    area = dist.with_columns((pl.col("frac_off") >= float(lab["area_check_theta"])).alias("off"))
    area_ev = runs(area, "district", slot_min, max_gap)

    out = paths.events_dir
    extra = {"days": limit or "all", "definition": "D-006 site level"}
    write_artifact(site.select(list(SITE_SLOTS)), out / "site_slots.parquet", params, schema=SITE_SLOTS, extra=extra)
    write_artifact(site_ev, out / "site_events.parquet", params, schema=EVENTS, extra=extra)
    write_artifact(area_ev, out / "area_events.parquet", params, extra=extra)

    xs = [int(x) for x in lab["sensitivity_grid"]]
    rows = (summarise_events("site (D-006)", site, site_ev, "site_id", xs)
            + summarise_events(f"area check (>= {lab['area_check_theta']:.0%})", area, area_ev, "district", xs))
    summary = pl.DataFrame(rows, infer_schema_length=None)
    with pl.Config(tbl_rows=-1, tbl_cols=-1, tbl_width_chars=250, float_precision=3):
        print(summary)
    print(f"site slots: {site.height:,} | site events: {site_ev.height:,} | area events: {area_ev.height:,} -> {out}")
    if save_evidence and not limit and not paths.suffix:
        _save_evidence(summary, site, site_ev, params)
    return site_ev


def _save_evidence(summary: pl.DataFrame, site: pl.DataFrame, site_ev: pl.DataFrame, params: dict) -> None:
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
        f"Site slots: {site.height:,} · site events (all lengths): {site_ev.height:,}\n\n"
        "## Events and positive rate by year (must match the site row in the outage-definitions comparison)\n\n"
        + _table(summary.to_dicts())
        + f"\n\n## Events >= {x} min: share whose start or end touches a data gap (censored)\n\n"
        + _table(cens.to_dicts())
        + f"\n\n## Events >= {x} min by start hour (UTC = Accra time)\n\n"
        + _table(hours.to_dicts()) + "\n", encoding="utf-8")
    print(f"evidence -> {f.relative_to(REPO_ROOT)}", file=sys.stderr)
