"""Command-line entry point for the data pipeline.

    python -m outage.pipeline <stage> [options]

Stages:
    check      show resolved paths, raw sources and files found, package versions   (step 1)
    ingest     raw daily CSVs -> one Parquet per day + device-day table + manifest  (step 2)
    clean      report how many values each cleaning rule changes (cleaning itself
               runs on the fly inside `process`)                                    (step 3)
    events     site-level outage events (D-006) -> interim/events/                  (step 4)
    process    site x hour panel -> interim/hourly/site_hourly.parquet              (step 5)
    eda        tables, figures, docs/eda_summary.md                                 (step 6)
    labels     frozen site-day labels -> interim/labels/site_day_labels.parquet     (step 7)
    features   past-only features + splits -> features_vN.parquet                   (steps 8-9)
    data       ingest -> clean -> events -> process -> eda -> labels -> features

Options:
    --source NAME  ingest only this raw source (e.g. local_2021_2023 on the colleague's laptop)
    --limit N      ingest only the first N days of each source (a trial run; resume later without it)
    --dev          same as --limit dev.n_days for ingest; later stages: small run with _dev outputs
    --force        rebuild a source from scratch instead of resuming
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import platform
import shutil
import sys
import time
from collections import Counter

from .config import get_paths, in_colab, load_params, params_hash
from .utils.seed import set_seed

STAGES = ["check", "ingest", "clean", "events", "process", "eda", "labels", "features", "data"]
NOT_BUILT: dict[str, int] = {}
PACKAGES = ["numpy", "pandas", "polars", "pyarrow", "pyyaml", "matplotlib", "pytest"]


def check(params: dict, paths) -> bool:
    """Print what the pipeline will use. Returns False if no raw source can be found."""
    from .data.ingest import available_sources, plan_files

    print(f"Python {platform.python_version()} on {platform.system()} | Colab: {in_colab()}")
    for pkg in PACKAGES:
        try:
            print(f"  {pkg:<11} {md.version(pkg)}")
        except md.PackageNotFoundError:
            print(f"  {pkg:<11} MISSING")
    print(f"params hash: {params_hash(params)}   seed: {params['seed']}")

    print("\nOutput folders:")
    for name in ("interim", "processed", "models"):
        p = getattr(paths, name)
        print(f"  {name:<10} {p}  [{'exists' if p.exists() else 'will be created'}]")

    print("\nRaw sources:")
    sources = available_sources(params)
    plan = plan_files(params, sources)
    for name, src in sources.items():
        used, excluded = plan[name]["used"], plan[name]["excluded"]
        size_gb = sum(f.stat().st_size for f in used) / 1e9
        print(f"  {name}: {src['path']}  years {src['years']}  -> {len(used)} files ({size_gb:.1f} GB)")
        for year, n in sorted(Counter(f.parent.name for f in used).items()):
            days = sorted(f.stem for f in used if f.parent.name == year)
            print(f"    {year}: {n:>4} files  {days[0]} .. {days[-1]}")
        for folder, n in sorted(Counter(f.parent.name for f in excluded).items()):
            print(f"    {folder}: {n:>4} files  EXCLUDED (not one of this source's years)")
        if plan[name]["overlap_skipped"]:
            print(f"    {len(plan[name]['overlap_skipped'])} files skipped: same date in a higher-priority source")

    usage = shutil.disk_usage(paths.interim if paths.interim.exists() else paths.interim.anchor)
    print(f"\nFree space for interim files: {usage.free / 1e9:.0f} GB")
    ok = any(plan[n]["used"] for n in plan)
    print("\nCHECK OK" if ok else "\nCHECK FAILED: no raw files found (set GRIDWATCH_RAW in .env)")
    return ok


def main(argv: list[str] | None = None) -> None:
    # Windows consoles default to cp1252, which cannot print polars tables (box-drawing characters).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="outage.pipeline", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=STAGES)
    ap.add_argument("--source", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--params", default=None, help="alternative params.yaml")
    args = ap.parse_args(argv)

    params = load_params(args.params)
    set_seed(int(params["seed"]))
    paths = get_paths(params, dev=args.dev)
    limit = args.limit or (int(params["dev"]["n_days"]) if args.dev else None)

    stages = ["ingest", "clean", "events", "process", "eda", "labels", "features"] if args.stage == "data" else [args.stage]
    for stage in stages:
        t0 = time.time()
        print(f"=== {stage} ===")
        if stage == "check":
            if not check(params, paths):
                raise SystemExit(1)
        elif stage == "ingest":
            from .data.ingest import ingest

            ingest(params, paths, only=args.source, limit=limit, force=args.force)
        elif stage == "clean":
            from .data.clean import clean_report

            clean_report(params, paths, limit=limit)
        elif stage == "events":
            from .data.events import detect_events

            detect_events(params, paths, limit=limit)
        elif stage == "process":
            from .data.aggregate import build_hourly

            build_hourly(params, paths, limit=limit)
        elif stage == "eda":
            from .eda.run import run_eda

            run_eda(params, paths)
        elif stage == "labels":
            from .features.labels import build_labels

            build_labels(params, paths)
        elif stage == "features":
            from .features.run import run_features

            run_features(params, paths)
        else:
            raise SystemExit(f"Stage '{stage}' is not built yet (step {NOT_BUILT[stage]}).")
        print(f"=== {stage} done in {time.time() - t0:.1f}s ===")


if __name__ == "__main__":
    main()
