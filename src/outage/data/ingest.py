"""Step 2. Raw GridWatch daily CSVs (one or more sources) -> canonical Parquet, one file per day.

Decisions: D-008 (multi-source, whole years per source), D-009 (columns kept),
D-010 (one Parquet per day instead of sensor buckets). Evidence: evidence/step02_ingest/.

    raw:     <source path>/<year>/<YYYY-MM-DD>.csv            (27 columns, ~250k rows/day)
    output:  interim/readings/source=<name>/<YYYY-MM-DD>.parquet   (READINGS contract, 11 columns)
             interim/device_days_<name>.parquet                    (DEVICE_DAYS: site, district, group per device-day)
             interim/ingest_manifest_<name>.json                    (what was used/excluded, totals, fingerprints)

Privacy: only columns listed in params `ingest.column_map` are read; anything in
`ingest.never_keep` (respondent_id, coordinates) may never be mapped.

Resumable: a day already ingested with the same settings is skipped, so an
interrupted run continues where it stopped. `--force` rebuilds a source.
"""
from __future__ import annotations

import json
import re
import shutil
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import polars as pl

from ..config import Paths, params_hash, raw_sources
from ..io import git_commit
from ..schemas import DEVICE_DAYS, READINGS, validate

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
META_COLS = ["district", "region", "experimental_group"]
_TRUE = ["true", "1", "t", "yes"]


# ----------------------------------------------------------------------------- planning
def list_source_files(root: Path, years: list[int], file_glob: str) -> tuple[list[Path], list[Path]]:
    """(used, excluded) files under root/<year>/. A file is used only if its folder is one of `years`
    and its name is a date of that same year (2019/2019-06-15.csv)."""
    wanted = {str(y) for y in years}
    used, excluded = [], []
    for f in sorted(root.glob(f"*/{file_glob}")):
        ok = f.parent.name in wanted and DATE_RE.match(f.stem) and f.stem[:4] == f.parent.name
        (used if ok else excluded).append(f)
    return used, excluded


def available_sources(params: dict) -> dict[str, dict]:
    """Sources configured AND present on this machine: {name: {"path", "years"}}."""
    out = {}
    for name, src in raw_sources(params).items():
        if src["path"] is None:
            print(f"[ingest] source {name}: not configured on this machine, skipped")
        elif not src["path"].exists():
            print(f"[ingest] source {name}: folder not found ({src['path']}), skipped")
        else:
            out[name] = src
    return out


def plan_files(params: dict, sources: dict[str, dict]) -> dict[str, dict]:
    """Decide which file to use for every date. Returns per source:
    {"used": [...], "excluded": [...], "overlap_skipped": [(file, winning_source)]}.
    If two sources share a date (should not happen: whole years per source), the one
    earlier in ingest.source_priority wins."""
    priority = [s for s in params["ingest"]["source_priority"] if s in sources]
    order = priority + [s for s in sources if s not in priority]
    owner: dict[str, str] = {}
    plan = {}
    for name in order:
        used, excluded = list_source_files(sources[name]["path"], sources[name]["years"],
                                           params["ingest"]["file_glob"])
        keep, skipped = [], []
        for f in used:
            if f.stem in owner:
                skipped.append((f, owner[f.stem]))
            else:
                owner[f.stem] = name
                keep.append(f)
        plan[name] = {"used": keep, "excluded": excluded, "overlap_skipped": skipped}
    return plan


def ingest_fingerprint(params: dict) -> str:
    """Fingerprint of the settings that change ingest output. Sources ingested on different
    machines can only be combined if their fingerprints match."""
    cfg = params["ingest"]
    return params_hash({"column_map": cfg["column_map"], "never_keep": cfg["never_keep"],
                        "schema": READINGS, "device_days": DEVICE_DAYS})


# ----------------------------------------------------------------------------- one file
def _str(c: str) -> pl.Expr:
    s = pl.col(c).str.strip_chars()
    return pl.when(s == "").then(None).otherwise(s).alias(c)


def _bool(c: str) -> pl.Expr:
    s = pl.col(c).str.strip_chars().str.to_lowercase()
    return pl.when(s.is_null() | (s == "")).then(None).otherwise(s.is_in(_TRUE)).alias(c)


def _float(c: str) -> pl.Expr:
    return pl.col(c).str.strip_chars().cast(pl.Float64, strict=False).fill_nan(None).alias(c)


def _ts(c: str) -> pl.Expr:
    # raw format: 2019-06-15T06:06:09.000Z  (UTC). Stored as UTC without timezone.
    return (pl.col(c).str.strip_chars().str.strip_chars_end("Z")
            .str.to_datetime("%Y-%m-%dT%H:%M:%S%.f", time_unit="us", strict=False).alias(c))


_PARSERS = {"datetime": _ts, "bool": _bool, "float": _float, "str": _str}
_META_KINDS = {c: "str" for c in META_COLS}


def normalise(df: pl.DataFrame, column_map: dict, never_keep: list[str] | None = None) -> pl.DataFrame:
    """All-string raw frame -> canonical names and types (READINGS columns + metadata columns).
    Columns not in column_map are dropped; mapped columns missing from the file become null."""
    leaked = set(never_keep or []) & set(column_map)
    if leaked:
        raise ValueError(f"column_map must not include personal/location columns: {sorted(leaked)}")
    df = df.select([c for c in column_map if c in df.columns]).rename(
        {k: v for k, v in column_map.items() if k in df.columns})
    kinds = {**READINGS, **_META_KINDS}
    for canonical in column_map.values():
        if canonical not in df.columns:
            df = df.with_columns(pl.lit(None, pl.String).alias(canonical))
    return df.with_columns([_PARSERS[kinds[c]](c) for c in df.columns if c in kinds])


def read_raw_csv(path: Path, column_map: dict) -> pl.DataFrame:
    """Read only the mapped columns, all as text (types are fixed in normalise; raw types drift between files)."""
    # infer_schema=False: never guess types, not even for the header read (a column such as respondent_id can
    # look numeric in early rows and contain letters later, which made type guessing fail on 2018 files).
    header = pl.read_csv(path, n_rows=0, infer_schema=False).columns
    return pl.read_csv(path, columns=[c for c in column_map if c in header], infer_schema=False)


def ingest_file(path: Path, params: dict) -> tuple[pl.DataFrame, pl.DataFrame, dict]:
    """One raw daily CSV -> (readings, device_days, stats)."""
    t0 = time.time()
    cfg = params["ingest"]
    raw = read_raw_csv(path, cfg["column_map"])
    df = normalise(raw, cfg["column_map"], cfg["never_keep"])
    n_in = df.height
    unparsed_ts = int(df["ts"].is_null().sum() - raw["time"].is_null().sum()) if "time" in raw.columns else 0
    df = df.drop_nulls(["ts", "device_id"]).sort(["device_id", "ts"])
    day = datetime.strptime(path.stem, "%Y-%m-%d").date()

    readings = df.select(list(READINGS))
    device_days = (
        df.group_by("device_id")
        .agg(
            pl.col("site_id").drop_nulls().mode().first().alias("site_id"),
            pl.col("site_id").n_unique().alias("n_site_ids"),
            *[pl.col(c).drop_nulls().mode().first().alias(c) for c in META_COLS],
            pl.len().cast(pl.Int64).alias("n_readings"),
            pl.col("ts").min().alias("first_ts"),
            pl.col("ts").max().alias("last_ts"),
        )
        .with_columns(pl.lit(day).cast(pl.Datetime("us")).alias("date"))
        .select([*DEVICE_DAYS, "n_site_ids"])
        .sort("device_id")
    )
    stats = {
        "date": path.stem,
        "file": path.name,
        "size_mb": round(path.stat().st_size / 1e6, 1),
        "rows_in": n_in,
        "rows_out": readings.height,
        "dropped_missing_ts_or_device": n_in - readings.height,
        "unparsed_timestamps": unparsed_ts,
        "rows_outside_file_date": int((readings["ts"].dt.date() != day).sum()),
        "duplicate_device_ts": readings.height - readings.unique(["device_id", "ts"]).height,
        "devices": device_days.height,
        "sites": readings["site_id"].n_unique(),
        "devices_with_several_sites": int((device_days["n_site_ids"] > 1).sum()),
        "unpowered_share": round(float(1 - readings["is_powered"].mean()), 4) if readings.height else None,
        "seconds": round(time.time() - t0, 1),
    }
    return readings, device_days, stats


# ----------------------------------------------------------------------------- one source
def _write_atomic(df: pl.DataFrame, path: Path) -> None:
    """Write to a temp file then rename, so an interrupted run never leaves a half-written day."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.write_parquet(tmp)
    tmp.replace(path)


def ingest_source(name: str, source: dict, plan: dict, params: dict, paths: Paths,
                  limit: int | None = None, force: bool = False) -> dict:
    """Ingest one source following its plan. Resumable unless force=True. Returns the manifest."""
    out_dir = paths.readings_dir(name)
    dd_dir = paths.interim / "device_days" / f"source={name}"
    log_file = paths.interim / f"ingest_log_{name}.jsonl"
    fp = ingest_fingerprint(params)

    if force:
        for p in (out_dir, dd_dir):
            shutil.rmtree(p, ignore_errors=True)
        for p in (log_file, paths.device_days_file(name), paths.manifest_file(name)):
            p.unlink(missing_ok=True)

    done: dict[str, dict] = {}
    if log_file.exists():
        for line in log_file.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            if entry.get("fingerprint") != fp:
                raise SystemExit(f"[ingest] {name}: existing output was made with different ingest settings. "
                                 f"Re-run with --force to rebuild this source.")
            done[entry["date"]] = entry

    files = plan["used"][:limit] if limit else plan["used"]
    todo = [f for f in files
            if not (f.stem in done and (out_dir / f"{f.stem}.parquet").exists()
                    and (dd_dir / f"{f.stem}.parquet").exists())]
    print(f"[ingest] source {name}: {len(files)} files planned, {len(files) - len(todo)} already done, "
          f"{len(todo)} to ingest")

    t0 = time.time()
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as log:
        for i, f in enumerate(todo, 1):
            readings, device_days, stats = ingest_file(f, params)
            if i == 1:
                validate(readings, READINGS, "readings")
                validate(device_days, DEVICE_DAYS, "device_days")
            _write_atomic(readings, out_dir / f"{f.stem}.parquet")
            _write_atomic(device_days, dd_dir / f"{f.stem}.parquet")
            stats["out_mb"] = round((out_dir / f"{f.stem}.parquet").stat().st_size / 1e6, 1)
            stats["fingerprint"] = fp
            log.write(json.dumps(stats) + "\n")
            log.flush()
            done[stats["date"]] = stats
            elapsed = time.time() - t0
            print(f"  [{i}/{len(todo)}] {f.stem}: {stats['rows_out']:,} rows, {stats['devices']} devices, "
                  f"{stats['size_mb']} MB -> {stats['out_mb']} MB  "
                  f"(eta {elapsed / i * (len(todo) - i) / 60:.0f} min)")

    dd_files = sorted(dd_dir.glob("*.parquet"))
    if dd_files:
        pl.read_parquet(dd_files).write_parquet(paths.device_days_file(name))

    entries = [done[f.stem] for f in plan["used"] if f.stem in done]
    manifest = {
        "source": name,
        "raw_path": str(source["path"]),
        "years": source["years"],
        "ingest_fingerprint": fp,
        "params_hash": params_hash(params),
        "git_commit": git_commit(),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "complete": len(entries) == len(plan["used"]),
        "files_planned": len(plan["used"]),
        "files_ingested": len(entries),
        "files_excluded": [str(p.relative_to(source["path"])) for p in plan["excluded"]],
        "files_overlap_skipped": [{"file": p.name, "used_from": s} for p, s in plan["overlap_skipped"]],
        "totals": _totals(entries),
        "per_file": entries,
    }
    paths.manifest_file(name).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def _totals(entries: list[dict]) -> dict:
    if not entries:
        return {}
    s = lambda k: sum(e[k] for e in entries)  # noqa: E731
    return {
        "date_range": [entries[0]["date"], entries[-1]["date"]],
        "rows_in": s("rows_in"),
        "rows_out": s("rows_out"),
        "dropped_missing_ts_or_device": s("dropped_missing_ts_or_device"),
        "unparsed_timestamps": s("unparsed_timestamps"),
        "rows_outside_file_date": s("rows_outside_file_date"),
        "duplicate_device_ts": s("duplicate_device_ts"),
        "raw_gb": round(s("size_mb") / 1e3, 2),
        "parquet_gb": round(s("out_mb") / 1e3, 2),
        "max_devices_per_day": max(e["devices"] for e in entries),
        "max_sites_per_day": max(e["sites"] for e in entries),
    }


# ----------------------------------------------------------------------------- reading back
def ingested_day_files(paths: Paths) -> list[tuple[str, str, Path]]:
    """Every ingested day on this machine as (date, source, file), in date order.
    Raises if one date was ingested by two sources (D-008: each date comes from one source)."""
    days = []
    for d in sorted(paths.readings_root.glob("source=*")):
        source = d.name.split("=", 1)[1]
        days += [(f.stem, source, f) for f in d.glob("*.parquet") if DATE_RE.match(f.stem)]
    days.sort()
    counts = Counter(d for d, _, _ in days)
    dupes = sorted(d for d, n in counts.items() if n > 1)
    if dupes:
        raise SystemExit(f"Dates ingested by more than one source: {dupes[:5]} ... Fix raw_sources years.")
    return days


# ----------------------------------------------------------------------------- entry point
def ingest(params: dict, paths: Paths, only: str | None = None, limit: int | None = None,
           force: bool = False) -> dict[str, dict]:
    """Ingest every source available on this machine (or only `only`)."""
    sources = available_sources(params)
    if only:
        if only not in sources:
            raise SystemExit(f"[ingest] source '{only}' is not available here. Available: {list(sources)}")
    plan = plan_files(params, sources)
    manifests = {}
    for name in ([only] if only else list(plan)):
        manifests[name] = ingest_source(name, sources[name], plan[name], params, paths, limit, force)
        t = manifests[name]["totals"]
        print(f"[ingest] source {name}: {manifests[name]['files_ingested']}/{manifests[name]['files_planned']} "
              f"files, {t.get('rows_out', 0):,} rows, {t.get('raw_gb')} GB csv -> {t.get('parquet_gb')} GB parquet")
    return manifests
