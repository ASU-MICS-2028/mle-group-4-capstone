"""Step 2 evidence: summarise ONE raw daily CSV without printing any data rows.

    python -m outage.data.inspect "G:/My Drive/nlinedata/2019/2019-06-15.csv"

Prints only aggregates: column types, missing-value rates, distinct counts,
relationships between ID columns, category value counts for non-personal
columns, time coverage and voltage/frequency ranges. IDs, coordinates and
respondent information are never printed, so the output is safe to share
(and to use with AI tools under the team's AI-use rule).
"""
from __future__ import annotations

import sys
from pathlib import Path

import polars as pl

PERSONAL = {"respondent_id", "site_latitude", "site_longitude"}   # never print values
ID_COLS = ["site_id", "core_id", "shield_id"]
CATEGORY_COLS = ["district", "region", "experimental_group", "is_powered", "was_moved", "sd_present"]
NUMERIC_COLS = ["voltage", "frequency", "state_of_charge", "cell_voltage"]


def _section(title: str) -> None:
    print(f"\n--- {title} ---")


def summarise(path: Path) -> None:
    df = pl.read_csv(path, infer_schema_length=50_000, try_parse_dates=True)
    print(f"file: {path.name}   rows: {df.height:,}   columns: {df.width}   size: {path.stat().st_size / 1e6:.0f} MB")

    _section("columns: type, % missing, distinct values")
    for c in df.columns:
        s = df[c]
        flag = "  (personal: values not shown)" if c in PERSONAL else ""
        print(f"  {c:<28} {str(s.dtype):<22} {100 * s.null_count() / df.height:5.1f}%  {s.n_unique():>8,}{flag}")

    _section("ID relationships (counts only)")
    ids = [c for c in ID_COLS if c in df.columns]
    for a in ids:
        for b in ids:
            if a != b:
                per = df.group_by(a).agg(pl.col(b).n_unique().alias("n"))
                print(f"  {a} with >1 {b}: {(per['n'] > 1).sum():>5} of {per.height}")
    if "respondent_id" in df.columns and "site_id" in df.columns:
        per = df.group_by("site_id").agg(pl.col("respondent_id").n_unique().alias("n"))
        print(f"  site_id with >1 respondent_id: {(per['n'] > 1).sum():>5} of {per.height}")

    _section("categories (value: rows)")
    for c in [c for c in CATEGORY_COLS if c in df.columns]:
        vc = df[c].value_counts(sort=True).head(25)
        print(f"  {c}: " + ", ".join(f"{v}: {n:,}" for v, n in vc.iter_rows()))
        if df[c].n_unique() > 25:
            print(f"    ... {df[c].n_unique()} distinct values in total")

    _section("time")
    for c in [c for c in ("time", "receive_time") if c in df.columns]:
        s = df[c]
        print(f"  {c}: dtype {s.dtype}, min {s.min()}, max {s.max()}")
    if {"time", "receive_time"} <= set(df.columns) and df["time"].dtype == df["receive_time"].dtype:
        lag = (df["receive_time"] - df["time"]).dt.total_seconds() / 60
        print(f"  receive_time - time (minutes): median {lag.median():.1f}, p95 {lag.quantile(0.95):.1f}, "
              f"negative: {(lag < 0).sum():,}")

    sid = "site_id" if "site_id" in df.columns else ids[0]
    _section(f"readings per {sid} on this day (2-min cadence = 720 expected)")
    per_site = df.group_by(sid).len()["len"]
    print(f"  sites: {per_site.len():,}  median {per_site.median():.0f}  p10 {per_site.quantile(0.1):.0f}  "
          f"p90 {per_site.quantile(0.9):.0f}  max {per_site.max():,}")
    if "time" in df.columns:
        gaps = (df.sort([sid, "time"])
                  .with_columns((pl.col("time").diff().over(sid).dt.total_seconds() / 60).alias("gap"))["gap"]
                  .drop_nulls())
        print(f"  gap between consecutive readings (minutes): median {gaps.median():.1f}, "
              f"p90 {gaps.quantile(0.9):.1f}, p99 {gaps.quantile(0.99):.1f}, zero (duplicates): {(gaps == 0).sum():,}")

    if {"core_id", "time"} <= set(df.columns):
        _section("per device (core_id)")
        per_dev = df.group_by("core_id").len()["len"]
        print(f"  devices: {per_dev.len():,}  readings/day median {per_dev.median():.0f}  p10 {per_dev.quantile(0.1):.0f}  "
              f"p90 {per_dev.quantile(0.9):.0f}  max {per_dev.max():,}")
        gaps = (df.sort(["core_id", "time"])
                  .with_columns((pl.col("time").diff().over("core_id").dt.total_seconds() / 60).alias("gap"))["gap"]
                  .drop_nulls())
        print(f"  gap between a device's readings (minutes): median {gaps.median():.2f}, p90 {gaps.quantile(0.9):.2f}, "
              f"p99 {gaps.quantile(0.99):.1f}, >10 min: {(gaps > 10).sum():,}, >60 min: {(gaps > 60).sum():,}")
        dup = df.height - df.unique(subset=["core_id", "time"]).height
        print(f"  exact duplicate (core_id, time) rows: {dup:,}")

    if {"site_id", "core_id", "time", "is_powered"} <= set(df.columns):
        _section("do devices at the same site agree on power state? (2-min windows)")
        w = (df.with_columns(pl.col("time").dt.truncate("2m").alias("w"))
               .group_by("site_id", "w", "core_id").agg(pl.col("is_powered").any().alias("on"))
               .group_by("site_id", "w").agg(pl.len().alias("n_dev"), pl.col("on").sum().alias("n_on")))
        multi = w.filter(pl.col("n_dev") > 1)
        all_on = (multi["n_on"] == multi["n_dev"]).sum()
        all_off = (multi["n_on"] == 0).sum()
        mixed = multi.height - all_on - all_off
        print(f"  site-windows with >1 device reporting: {multi.height:,}")
        print(f"    all powered {all_on:,} | all unpowered {all_off:,} | disagree {mixed:,} "
              f"({100 * mixed / max(1, multi.height - all_on):.1f}% of windows with any unpowered device)")

    _section("numeric ranges")
    for c in [c for c in NUMERIC_COLS if c in df.columns]:
        s = df[c].cast(pl.Float64, strict=False)
        print(f"  {c:<16} min {s.min()}, p1 {s.quantile(0.01)}, median {s.median()}, p99 {s.quantile(0.99)}, max {s.max()}")
    if {"is_powered", "voltage"} <= set(df.columns):
        by_state = df.group_by("is_powered").agg(pl.col("voltage").cast(pl.Float64, strict=False).median().alias("median_v"),
                                                 pl.len().alias("rows"))
        print("  median voltage by is_powered: " + ", ".join(f"{r[0]}: {r[1]} V ({r[2]:,} rows)" for r in by_state.iter_rows()))


def main(argv: list[str] | None = None) -> None:
    import argparse
    import contextlib
    import io
    from datetime import date

    from ..config import REPO_ROOT

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--save", action="store_true",
                    help="also write the output to evidence/step02_ingest/<today>_inspect_<file>.txt")
    args = ap.parse_args(argv)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        summarise(args.file)
    text = buf.getvalue()
    print(text, end="")
    if args.save:
        out = REPO_ROOT / "evidence" / "step02_ingest" / f"{date.today()}_inspect_{args.file.stem}.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        header = (f"# Evidence: raw file inspection (aggregates only, no data rows)\n"
                  f"# command: python -m outage.data.inspect \"{args.file.as_posix()}\" --save\n")
        out.write_text(header + text, encoding="utf-8")
        print(f"\nsaved -> {out.relative_to(REPO_ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
