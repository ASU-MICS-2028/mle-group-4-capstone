"""Site location reference table (owner: A). Standalone: not part of the pipeline and does not change the
columns kept at ingest (D-009 stands). Purpose: if the project ships a tool, tell users where a site is.

Reads only site_id, core_id, district, region, experimental_group and the site coordinates from every raw
daily CSV and writes ONE row per site to a gitignored folder:

    data/reference/site_locations.parquet  and  .csv

Columns: site_id, district, region, experimental_group, lat, lon (exact, as recorded by nLine),
lat_approx, lon_approx (rounded to 3 decimals, about 110 m), maps_link (built from the rounded point),
n_points (distinct coordinates ever recorded for the site), max_shift_m (largest distance between them),
n_devices, n_days, first_seen, last_seen.

Privacy: a site point may be a participant's home. Never commit the output, never paste it into an AI tool,
share only through the team Drive. Whether a tool shows the exact or rounded point is D's call.
The script prints aggregate checks only, never coordinates.

    python -m outage.site_locations --raw <folder with 2018/ ... 2023/> [--out data/reference]
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import polars as pl

COLS = ["site_id", "core_id", "district", "region", "experimental_group", "site_latitude", "site_longitude"]


def one_day(f: Path) -> pl.DataFrame:
    return (
        pl.scan_csv(f, infer_schema=False)
        .select(COLS)
        .with_columns(
            lat=pl.col("site_latitude").cast(pl.Float64, strict=False),
            lon=pl.col("site_longitude").cast(pl.Float64, strict=False),
        )
        .drop_nulls(["site_id", "lat", "lon"])
        .group_by("site_id", "lat", "lon")
        .agg(
            district=pl.col("district").mode().first(),
            region=pl.col("region").mode().first(),
            experimental_group=pl.col("experimental_group").mode().first(),
            devices=pl.col("core_id").unique(),
        )
        .with_columns(day=pl.lit(f.stem).str.to_date())
        .collect()
    )


def metres(lat1, lon1, lat2, lon2) -> float:
    la1, la2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(a))


def build(raw: Path) -> pl.DataFrame:
    files = sorted(p for p in raw.glob("20*/*.csv") if "(" not in p.name)
    print(f"raw days read: {len(files)}")
    obs = pl.concat([one_day(f) for f in files])  # one row per site x coordinate x day

    # every distinct point a site has ever had, and how far apart they are
    pts = obs.group_by("site_id", "lat", "lon").agg(days=pl.len())
    shift = {}
    for sid, g in pts.group_by("site_id"):
        r = g.rows(named=True)
        shift[sid[0]] = max((metres(a["lat"], a["lon"], b["lat"], b["lon"]) for a in r for b in r), default=0.0)
    main = pts.sort("days", descending=True).group_by("site_id").first().select("site_id", "lat", "lon")

    site = (
        obs.group_by("site_id")
        .agg(
            district=pl.col("district").mode().first(),
            n_districts=pl.col("district").n_unique(),
            region=pl.col("region").mode().first(),
            experimental_group=pl.col("experimental_group").mode().first(),
            n_points=pl.struct("lat", "lon").n_unique(),
            n_devices=pl.col("devices").flatten().n_unique(),
            n_days=pl.col("day").n_unique(),
            first_seen=pl.col("day").min(),
            last_seen=pl.col("day").max(),
        )
        .join(main, on="site_id")
        .with_columns(
            max_shift_m=pl.col("site_id").replace_strict(shift, return_dtype=pl.Float64).round(0),
            lat_approx=pl.col("lat").round(3),
            lon_approx=pl.col("lon").round(3),
        )
        .with_columns(
            maps_link=pl.format(
                "https://www.google.com/maps/search/?api=1&query={},{}", pl.col("lat_approx"), pl.col("lon_approx")
            )
        )
    )
    return site


def report(site: pl.DataFrame) -> None:
    """Aggregate checks only. No coordinates are printed."""
    n = site.height
    print(f"sites: {n}")
    print(f"sites with one point ever recorded: {(site['n_points'] == 1).sum()} / {n}")
    moved = site.filter(pl.col("n_points") > 1)
    if moved.height:
        q = [round(moved["max_shift_m"].quantile(x)) for x in (0.5, 0.9, 1.0)]
        print(f"sites with >1 point: {moved.height}; largest shift p50/p90/max (m): {q}")
    print(f"sites in >1 district: {(site['n_districts'] > 1).sum()}")
    dup = site.group_by("lat_approx", "lon_approx").agg(k=pl.len()).filter(pl.col("k") > 1)
    print(f"rounded points shared by >1 site: {dup.height} points covering {int(dup['k'].sum() or 0)} sites")
    print("sites by district:", site.group_by("district").agg(pl.len()).sort("len", descending=True).rows())
    print("sites by group:", site.group_by("experimental_group").agg(pl.len()).sort("len", descending=True).rows())
    print(f"first seen {site['first_seen'].min()}, last seen {site['last_seen'].max()}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--out", default=Path("data/reference"), type=Path)
    a = ap.parse_args()
    site = build(a.raw)
    report(site)
    out = site.drop("n_districts").sort("site_id")
    a.out.mkdir(parents=True, exist_ok=True)
    out.write_parquet(a.out / "site_locations.parquet")
    out.write_csv(a.out / "site_locations.csv")
    print(f"wrote {out.height} rows to {a.out}/site_locations.parquet and .csv (gitignored)")


if __name__ == "__main__":
    main()
