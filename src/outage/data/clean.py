"""Step 3. Clean ingested readings (decision D-011).

Rules (thresholds in params.yaml -> quality; evidence: evidence/step03_clean/):
    R1  voltage outside voltage_valid_range            -> null   (never clipped)
    R2  low voltage (e.g. 150-200 V) is real            -> kept
    R3  powered: frequency outside frequency_valid_range -> null
    R4  unpowered: frequency                            -> null   (no supply, no grid frequency)
    R5  state_of_charge outside soc_valid_range         -> null
    R6  power_conflict = powered but voltage < conflict_powered_below_v,
        or unpowered but voltage > conflict_unpowered_above_v   (flagged; values unchanged)
    R7  duplicate (device_id, ts) removed; sorted by device_id, ts
    R8  no year-specific rules here (whether to use 2018 is decided in EDA, step 6)

Cleaning runs on the fly when a day is read (step 5); `python -m outage.pipeline clean`
only produces the report of how many values each rule changed.
"""
from __future__ import annotations

import time
from datetime import date

import polars as pl

from ..config import REPO_ROOT, Paths
from ..schemas import CLEAN_READINGS
from .ingest import ingested_day_files


def clean_readings(df: pl.DataFrame, quality: dict) -> tuple[pl.DataFrame, dict]:
    """Apply R1-R7 to one batch of READINGS. Returns (cleaned, counts per rule)."""
    vlo, vhi = quality["voltage_valid_range"]
    flo, fhi = quality["frequency_valid_range"]
    slo, shi = quality["soc_valid_range"]
    v, f, soc, on = pl.col("voltage"), pl.col("frequency"), pl.col("state_of_charge"), pl.col("is_powered")

    r1 = v.is_not_null() & ~v.is_between(vlo, vhi)
    r3 = on & f.is_not_null() & ~f.is_between(flo, fhi)
    r4 = ~on & f.is_not_null()
    r5 = soc.is_not_null() & ~soc.is_between(slo, shi)
    # R6 uses the voltage AFTER R1, so impossible voltages never count as conflicts
    v_clean = pl.when(r1).then(None).otherwise(v)
    r6 = (on & (v_clean < quality["conflict_powered_below_v"])) | (~on & (v_clean > quality["conflict_unpowered_above_v"]))

    counts_row = df.select(
        pl.len().alias("rows_in"),
        r1.sum().alias("R1_voltage_nulled"),
        r3.sum().alias("R3_freq_nulled_powered"),
        r4.sum().alias("R4_freq_nulled_unpowered"),
        r5.sum().alias("R5_soc_nulled"),
        r6.fill_null(False).sum().alias("R6_power_conflict"),
        (on & v_clean.is_between(150, 200, closed="left")).sum().alias("R2_low_voltage_kept"),
    ).row(0, named=True)

    out = (
        df.with_columns(
            v_clean.alias("voltage"),
            pl.when(r3 | r4).then(None).otherwise(f).alias("frequency"),
            pl.when(r5).then(None).otherwise(soc).alias("state_of_charge"),
            r6.fill_null(False).alias("power_conflict"),
        )
        .unique(subset=["device_id", "ts"], keep="first", maintain_order=True)
        .sort(["device_id", "ts"])
        .select(list(CLEAN_READINGS))
    )
    counts = {k: int(v) for k, v in counts_row.items()}
    counts["R7_duplicates_removed"] = counts["rows_in"] - out.height
    counts["rows_out"] = out.height
    return out, counts


# ----------------------------------------------------------------------------- report stage
def clean_report(params: dict, paths: Paths, limit: int | None = None, save: bool = True) -> pl.DataFrame:
    """Clean every ingested day (without storing it) and report how many values each rule changed."""
    days = ingested_day_files(paths)[:limit] if limit else ingested_day_files(paths)
    if not days:
        raise SystemExit("No ingested readings found. Run `python -m outage.pipeline ingest` first.")
    rows, t0 = [], time.time()
    for i, (day, source, f) in enumerate(days, 1):
        _, counts = clean_readings(pl.read_parquet(f), params["quality"])
        rows.append({"date": day, "source": source, **counts})
        if i % 100 == 0 or i == len(days):
            print(f"  [{i}/{len(days)}] {day}  ({time.time() - t0:.0f}s)")
    per_day = pl.DataFrame(rows)
    paths.interim.mkdir(parents=True, exist_ok=True)
    per_day.write_csv(paths.interim / f"clean_report_per_day{paths.suffix}.csv")

    rule_cols = [c for c in per_day.columns if c.startswith("R")]
    by_year = (per_day.with_columns(pl.col("date").str.slice(0, 4).alias("year"))
               .group_by("year").agg(pl.col(["rows_in", *rule_cols, "rows_out"]).sum()).sort("year"))
    total = per_day.select(pl.col(["rows_in", *rule_cols, "rows_out"]).sum()).with_columns(pl.lit("all").alias("year"))
    summary = pl.concat([by_year, total.select(by_year.columns)])
    print(summary)
    if save and not limit:
        _save_evidence(summary, rule_cols, len(days), params)
    return summary


def _save_evidence(summary: pl.DataFrame, rule_cols: list[str], n_days: int, params: dict) -> None:
    out = REPO_ROOT / "evidence" / "step03_clean" / f"{date.today()}_clean_report.md"
    lines = [
        "# Evidence: cleaning report (counts per rule, D-011)",
        "",
        f"Command: `python -m outage.pipeline clean` over {n_days} ingested days. "
        "Per-day numbers: `data/interim/clean_report_per_day.csv`.",
        f"Thresholds: `{params['quality']}`",
        "",
        "| year | readings | " + " | ".join(rule_cols) + " | rows out |",
        "|" + "---|" * (len(rule_cols) + 3),
    ]
    for r in summary.iter_rows(named=True):
        n = r["rows_in"]
        cells = [f"{r[c]:,} ({100 * r[c] / n:.3f}%)" for c in rule_cols]
        lines.append(f"| {r['year']} | {n:,} | " + " | ".join(cells) + f" | {r['rows_out']:,} |")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"saved -> {out.relative_to(REPO_ROOT)}")
