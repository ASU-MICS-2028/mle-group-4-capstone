"""Step 4 evidence: compare outage definitions (device / site / area) on the cleaned data.

    python -m outage.eda.outage_definitions [--save]

Why: when one device at a site is unpowered, the other is still powered ~94-98% of the
time (evidence/step02_ingest), so "one device unpowered" may mostly be unplugging, not
grid outages. This compares candidate definitions so the label meeting (A, B, C) can
choose the unit and the minimum outage length X from data.

Method (aggregates only):
    1. cleaned readings (D-011), excluding power_conflict readings
    2. 5-minute slots per device: unpowered if ALL readings in the slot are unpowered
    3. definitions, each on its own slot series:
         device       the device is unpowered
         site         >= 2 devices of the site report, and all are unpowered
         area θ       >= 5 devices of the district report, and a share >= θ is unpowered
    4. events = runs of unpowered slots; a gap up to 10 min continues the run (longer gap = offline)
    5. positive rate = share of unit-days with an event >= X minutes starting that day
"""
from __future__ import annotations

import argparse
import contextlib
import io
import sys
from datetime import date

import polars as pl

from ..config import REPO_ROOT, get_paths, load_params
from ..data.events import build_slots, runs as _runs, summarise_events

THETAS = [0.2, 0.3, 0.5]
X_GRID = [15, 30, 60, 120, 240]
# Slot length, gap and minimum devices come from params.yaml (label.*, quality.offline_gap_minutes),
# shared with step 4 (outage/data/events.py) so the comparison and the real label use the same code.


def summarise(name, slots, events, unit):
    return summarise_events(name, slots, events, unit, X_GRID)


def by_district(name: str, slots: pl.DataFrame, events: pl.DataFrame, unit: str, x: int) -> list[dict]:
    """Positive rate at X by district (units mapped to their district)."""
    keys = list(dict.fromkeys([unit, "district"]))  # just ["district"] when the unit is the district
    ud = (slots.select(*keys, pl.col("slot").dt.date().alias("day")).unique()
               .group_by("district").agg(pl.len().alias("unit_days")))
    pos = events.filter(pl.col("duration_min") >= x).with_columns(pl.col("start").dt.date().alias("day"))
    if unit != "district":
        unit_district = slots.select(unit, "district").unique(subset=unit)
        pos = pos.join(unit_district, on=unit, how="left")
    pos = pos.select(*keys, "day").unique().group_by("district").agg(pl.len().alias("pos"))
    t = ud.join(pos, on="district", how="left").fill_null(0).sort("district")
    return [{"definition": name, "district": r["district"], "unit_days": r["unit_days"],
             f"pos_rate_X{x}": r["pos"] / r["unit_days"]} for r in t.iter_rows(named=True)]


# ----------------------------------------------------------------------------- report
def _table(rows: list[dict]) -> str:
    cols = list(rows[0])

    def fmt(c, v):
        if v is None:
            return "-"
        if c == "year" or not isinstance(v, (int, float)):
            return str(v)
        return f"{v:.3f}" if isinstance(v, float) and v < 1 else f"{v:,.0f}"

    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
                     + ["| " + " | ".join(fmt(c, r[c]) for c in cols) + " |" for r in rows])


def compare(params: dict, paths, limit: int | None = None) -> str:
    dev, site, dist = build_slots(params, paths, limit, keep_device=True)
    slot_min, max_gap = int(params["label"]["slot_minutes"]), float(params["quality"]["offline_gap_minutes"])
    runs = lambda s, u: _runs(s, u, slot_min, max_gap)  # noqa: E731

    defs = [("device", dev, runs(dev, "device_id"), "device_id"),
            ("site (all >=2 devices off)", site, runs(site, "site_id"), "site_id")]
    for th in THETAS:
        s = dist.with_columns((pl.col("frac_off") >= th).alias("off"))
        defs.append((f"area: >= {int(th * 100)}% of district devices off", s, runs(s, "district"), "district"))

    summary = [r for name, s, e, u in defs for r in summarise(name, s, e, u)]
    district_rows = [r for name, s, e, u in defs for r in by_district(name, s, e, u, 60)]
    background = (dist.group_by(pl.col("slot").dt.year().alias("year"), "district")
                      .agg(pl.col("frac_off").median().alias("median_share_off"),
                           pl.col("frac_off").quantile(0.9).alias("p90_share_off"),
                           pl.col("frac_off").quantile(0.99).alias("p99_share_off"),
                           pl.col("n").median().alias("median_devices_reporting"))
                      .sort("year", "district"))
    site_cov = dev.group_by("site_id").agg(pl.col("device_id").n_unique().alias("devices"))

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        print(f"device-slots: {dev.height:,} | site-slots with >=2 devices: {site.height:,} | "
              f"district-slots with >=5 devices: {dist.height:,}")
        print(f"sites with only 1 device ever (cannot be used at site level): "
              f"{site_cov.filter(pl.col('devices') < 2).height} of {site_cov.height}\n")
        print("## Events and positive rate (share of unit-days with an outage >= X min starting that day)\n")
        print(_table(summary))
        print("\n## Positive rate at X = 60 min by district\n")
        print(_table(district_rows))
        print("\n## Background: share of a district's devices unpowered in a 5-min slot\n")
        print(_table(background.to_dicts()))
    return out.getvalue()


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=None, help="first N days only (quick trial)")
    ap.add_argument("--save", action="store_true")
    args = ap.parse_args(argv)
    params = load_params()
    text = compare(params, get_paths(params), args.limit)
    print(text)
    if args.save and not args.limit:
        f = REPO_ROOT / "evidence" / "step04_events" / f"{date.today()}_outage_definitions.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("# Evidence: outage definitions compared (aggregates only)\n\n"
                     "Command: `python -m outage.eda.outage_definitions --save`. Method: see module docstring "
                     f"(5-min slots, gap <= {params['quality']['offline_gap_minutes']} min continues an event, power_conflict readings excluded).\n\n"
                     + text, encoding="utf-8")
        print(f"saved -> {f.relative_to(REPO_ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
