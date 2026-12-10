"""Data-quality checks on raw columns that ingest drops (owner: A; reviewers: B, D).

Three questions, answered from a SAMPLE of raw daily CSVs (every `--every`-th day):

  Q1 firmware   Does a firmware version change how devices report power loss?
                (explains 2018's 0.1 % unpowered share?  hidden cohorts in 2019-2023?)
  Q2 sd card    Do devices without an SD card lose data right after losing power?
                (gaps that coincide with outages = outages undercounted, censored events)
  Q3 signal     Do weak-signal sites have lower site coverage, so the 80 % coverage rule drops
                their days more often? (fairness: who is under-represented in the labels)

Reads only the columns it needs. Writes ONLY aggregates: no device ids, respondent ids or coordinates.
Device-day intermediate table goes to interim/quality/ (gitignored) for re-analysis.

    python -m outage.eda.quality_checks --raw <folder with 2018/ ... 2023/> [--every 7]
"""
from __future__ import annotations

import argparse
import time
from datetime import date, timedelta
from pathlib import Path

import polars as pl

from ..config import get_paths, load_params

COLS = ["time", "core_id", "site_id", "district", "experimental_group", "is_powered",
        "firmware_version", "particle_firmware_revision", "sd_present", "cellular_rssi"]
SLOTS_PER_DAY = 288          # 5-minute slots, as in the label definition
GAP_MIN = 10                 # params quality.offline_gap_minutes
SITE_MIN_DEVICES = 2         # params label.site_min_devices
COVERAGE_MIN = 0.8           # params quality.min_label_coverage


def sample_files(raw: Path, start: date, end: date, every: int) -> list[Path]:
    out, d = [], start
    while d <= end:
        f = raw / str(d.year) / f"{d.isoformat()}.csv"
        if f.exists():
            out.append(f)
        d += timedelta(days=every)
    return out


def one_day(f: Path) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Raw CSV -> (device_day, site_day) aggregates."""
    df = (pl.scan_csv(f, infer_schema=False)          # everything as string, cast explicitly
          .select(COLS)
          .filter(pl.col("core_id").is_not_null() & pl.col("time").is_not_null())
          .with_columns(
              ts=pl.col("time").str.slice(0, 19).str.to_datetime("%Y-%m-%dT%H:%M:%S", strict=False),
              powered=pl.col("is_powered").str.to_lowercase() == "true",
              sd=pl.col("sd_present").str.to_lowercase().fill_null("missing").replace("", "missing"),
              rssi=pl.col("cellular_rssi").cast(pl.Float64, strict=False),
              fw=pl.col("firmware_version").cast(pl.Float64, strict=False).cast(pl.Int64, strict=False)
                   .cast(pl.Utf8).fill_null("missing"),
              group=pl.col("experimental_group").fill_null("").replace("", "blank"))
          .filter(pl.col("ts").is_not_null())
          .unique(["core_id", "ts"])
          .sort(["core_id", "ts"])
          .with_columns(
              gap_min=(pl.col("ts").diff().over("core_id").dt.total_seconds() / 60),
              prev_powered=pl.col("powered").shift(1).over("core_id"),
              slot=pl.col("ts").dt.truncate("5m"))
          .with_columns(gap=pl.col("gap_min") > GAP_MIN)
          .collect())
    day = df["ts"].min().date()

    dev = (df.group_by("core_id").agg(
        site_id=pl.col("site_id").mode().first(),
        district=pl.col("district").mode().first(),
        group=pl.col("group").mode().first(),
        fw=pl.col("fw").mode().first(),
        sd=pl.col("sd").mode().first(),
        rssi=pl.col("rssi").median(),
        readings=pl.len(),
        off_share=1 - pl.col("powered").mean(),
        median_gap_s=(pl.col("gap_min").median() * 60),
        slot_cov=pl.col("slot").n_unique() / SLOTS_PER_DAY,
        n_gaps=pl.col("gap").sum(),
        n_after_off=(pl.col("prev_powered") == False).sum(),            # noqa: E712
        n_after_on=(pl.col("prev_powered") == True).sum(),              # noqa: E712
        gaps_after_off=(pl.col("gap") & (pl.col("prev_powered") == False)).sum(),  # noqa: E712
        gaps_after_on=(pl.col("gap") & (pl.col("prev_powered") == True)).sum(),    # noqa: E712
    ).with_columns(date=pl.lit(day)).drop("core_id"))

    site = (df.group_by(["site_id", "slot"]).agg(n=pl.col("core_id").n_unique())
            .group_by("site_id").agg(
                site_cov=(pl.col("n") >= SITE_MIN_DEVICES).sum() / SLOTS_PER_DAY,
                max_devices=pl.col("n").max()))
    site_meta = df.group_by("site_id").agg(
        district=pl.col("district").mode().first(),
        group=pl.col("group").mode().first(),
        rssi=pl.col("rssi").median())
    site = site.join(site_meta, on="site_id").with_columns(date=pl.lit(day))
    return dev, site


def spearman(a: pl.Series, b: pl.Series) -> float:
    m = a.is_not_null() & b.is_not_null()
    return pl.DataFrame({"a": a.filter(m).rank(), "b": b.filter(m).rank()}).select(pl.corr("a", "b")).item()


def summarise(dev: pl.DataFrame, site: pl.DataFrame) -> dict[str, pl.DataFrame]:
    dev = dev.with_columns(year=pl.col("date").dt.year(), month=pl.col("date").dt.strftime("%Y-%m"))
    site = site.with_columns(year=pl.col("date").dt.year())

    fw_year = (dev.group_by(["year", "fw"]).agg(
        device_days=pl.len(), readings=pl.col("readings").sum(),
        off_share_median=pl.col("off_share").median(),
        devdays_never_off=(pl.col("off_share") == 0).mean(),
        median_gap_s=pl.col("median_gap_s").median(),
        sd_true_share=(pl.col("sd") == "true").mean())
        .sort(["year", "device_days"], descending=[False, True]))
    fw_month = (dev.group_by(["month", "fw"]).agg(
        device_days=pl.len(), off_share_median=pl.col("off_share").median(),
        devdays_never_off=(pl.col("off_share") == 0).mean(),
        median_gap_s=pl.col("median_gap_s").median()).sort(["month", "fw"]))

    def sd_block(keys):
        return (dev.group_by(keys).agg(
            device_days=pl.len(),
            slot_coverage_mean=pl.col("slot_cov").mean(),
            gaps_per_day=pl.col("n_gaps").mean(),
            p_gap_after_off=pl.col("gaps_after_off").sum() / pl.col("n_after_off").sum(),
            p_gap_after_on=pl.col("gaps_after_on").sum() / pl.col("n_after_on").sum())
            .with_columns(ratio_off_vs_on=pl.col("p_gap_after_off") / pl.col("p_gap_after_on"))
            .sort(keys))
    sd_all = sd_block(["sd"])
    sd_year = sd_block(["year", "sd"])

    # Q3: only site-days where the site had >= 2 devices at some point (otherwise coverage is 0 by design)
    s = site.filter(pl.col("max_devices") >= SITE_MIN_DEVICES)
    per_site = (s.group_by("site_id").agg(
        district=pl.col("district").mode().first(), group=pl.col("group").mode().first(),
        days=pl.len(), rssi_median=pl.col("rssi").median(),
        coverage_mean=pl.col("site_cov").mean(),
        share_days_kept=(pl.col("site_cov") >= COVERAGE_MIN).mean()))
    per_site = per_site.with_columns(
        rssi_band=pl.col("rssi_median").qcut(4, labels=["Q1 weakest", "Q2", "Q3", "Q4 strongest"]))

    def site_block(key):
        return (per_site.group_by(key).agg(
            sites=pl.len(), site_days=pl.col("days").sum(),
            rssi_median=pl.col("rssi_median").median(),
            coverage_mean=pl.col("coverage_mean").mean(),
            share_days_kept=(pl.col("share_days_kept") * pl.col("days")).sum() / pl.col("days").sum())
            .sort(key))
    corr = pl.DataFrame({
        "scope": ["all sites"] + [f"year {y}" for y in sorted(s["year"].unique())],
        "spearman_rssi_vs_coverage": [spearman(per_site["rssi_median"], per_site["coverage_mean"])] + [
            spearman(g["rssi"], g["site_cov"]) for _, g in sorted(s.group_by("year"), key=lambda t: t[0])],
        "unit": ["site (medians over sampled days)"] + ["site-day"] * s["year"].n_unique(),
    })
    return {"q1_firmware_by_year": fw_year, "q1_firmware_by_month": fw_month,
            "q2_sd_present": sd_all, "q2_sd_present_by_year": sd_year,
            "q3_coverage_by_rssi_band": site_block("rssi_band"),
            "q3_coverage_by_district": site_block("district"),
            "q3_coverage_by_group": site_block("group"),
            "q3_rssi_coverage_correlation": corr}


def firmware_sites(raw: Path, start: date, end: date, fw: str) -> pl.DataFrame:
    """Every day in [start, end]: per site, how much of its data comes from devices on firmware `fw`.

    Output has site ids only (already in the team's shared files): no device or respondent ids.
    """
    rows = []
    for f in sample_files(raw, start, end, 1):
        dd = (pl.scan_csv(f, infer_schema=False)
              .select("core_id", "site_id", "district", "firmware_version", "is_powered")
              .filter(pl.col("core_id").is_not_null())
              .with_columns(fw=pl.col("firmware_version").cast(pl.Float64, strict=False)
                            .cast(pl.Int64, strict=False).cast(pl.Utf8))
              .group_by("core_id", "site_id").agg(
                  district=pl.col("district").mode().first(),
                  is_fw=(pl.col("fw") == fw).any())
              .collect())
        site_day = dd.group_by("site_id").agg(
            district=pl.col("district").mode().first(),
            devices=pl.len(), fw_devices=pl.col("is_fw").sum())
        rows.append(site_day.with_columns(date=pl.lit(date.fromisoformat(f.stem))))
    sd = pl.concat(rows)
    return (sd.group_by("site_id").agg(
        district=pl.col("district").mode().first(),
        site_days=pl.len(),
        site_days_with_fw=(pl.col("fw_devices") > 0).sum(),
        site_days_all_fw=(pl.col("fw_devices") == pl.col("devices")).sum(),
        device_days=pl.col("devices").sum(),
        fw_device_days=pl.col("fw_devices").sum(),
        first_day_with_fw=pl.col("date").filter(pl.col("fw_devices") > 0).min(),
        last_day_with_fw=pl.col("date").filter(pl.col("fw_devices") > 0).max())
        .filter(pl.col("site_days_with_fw") > 0)
        .with_columns(share_site_days_with_fw=pl.col("site_days_with_fw") / pl.col("site_days"),
                      share_device_days_fw=pl.col("fw_device_days") / pl.col("device_days"))
        .sort(["district", "site_id"]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--every", type=int, default=7)
    ap.add_argument("--start", default="2018-07-01")
    ap.add_argument("--end", default="2023-12-31")
    ap.add_argument("--firmware-sites", metavar="FW",
                    help="instead of the sampled checks: list sites with a device on firmware FW, every day "
                         "in --start..--end (e.g. --firmware-sites 26 --start 2019-01-01 --end 2020-12-31)")
    a = ap.parse_args()

    if a.firmware_sites:
        t0 = time.time()
        t = firmware_sites(a.raw, date.fromisoformat(a.start), date.fromisoformat(a.end), a.firmware_sites)
        out = Path(__file__).resolve().parents[3] / "report" / "tables" / "quality"
        out.mkdir(parents=True, exist_ok=True)
        name = f"q1_fw{a.firmware_sites}_sites_{a.start[:4]}_{a.end[:4]}.csv"
        t.write_csv(out / name)
        print(f"[quality] {t.height} sites with firmware {a.firmware_sites} -> report/tables/quality/{name} "
              f"({time.time() - t0:.0f}s)")
        return

    paths = get_paths(load_params())
    files = sample_files(a.raw, date.fromisoformat(a.start), date.fromisoformat(a.end), a.every)
    print(f"[quality] {len(files)} sampled days, {sum(f.stat().st_size for f in files) / 1e9:.1f} GB")
    devs, sites, t0 = [], [], time.time()
    for i, f in enumerate(files, 1):
        d, s = one_day(f)
        devs.append(d); sites.append(s)
        if i % 25 == 0 or i == len(files):
            print(f"  [{i}/{len(files)}] {f.stem}  {time.time() - t0:.0f}s")
    dev, site = pl.concat(devs, how="vertical_relaxed"), pl.concat(sites, how="vertical_relaxed")

    qdir = paths.interim / "quality"
    qdir.mkdir(parents=True, exist_ok=True)
    dev.write_parquet(qdir / "device_day_quality_sample.parquet")
    site.write_parquet(qdir / "site_day_quality_sample.parquet")

    out = Path(__file__).resolve().parents[3] / "report" / "tables" / "quality"
    out.mkdir(parents=True, exist_ok=True)
    for name, t in summarise(dev, site).items():
        t.write_csv(out / f"{name}.csv")
        print(f"  wrote report/tables/quality/{name}.csv ({t.height} rows)")


if __name__ == "__main__":
    main()
