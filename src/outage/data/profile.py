"""Step 3 evidence: profile value ranges across ALL ingested readings (aggregates only).

    python -m outage.data.profile [--source NAME] [--save]

Answers the cleaning questions: which voltage/frequency/battery values are
impossible, how often does the power flag contradict the voltage, and does
any of this differ by year. Prints counts and percentiles only.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import sys
from datetime import date

import polars as pl

from ..config import REPO_ROOT, get_paths, load_params

Q = [0.0, 0.001, 0.01, 0.05, 0.5, 0.95, 0.99, 0.999, 1.0]


def _pct(n: int, total: int) -> str:
    return f"{n:,} ({100 * n / max(total, 1):.3f}%)"


def _quantiles(lf: pl.LazyFrame, col: str) -> str:
    row = lf.select([pl.col(col).quantile(q).alias(str(q)) for q in Q]).collect().row(0)
    return "  ".join(f"p{q * 100:g}={v:.2f}" if v is not None else f"p{q * 100:g}=null" for q, v in zip(Q, row))


def _bands(lf: pl.LazyFrame, col: str, edges: list[float]) -> None:
    exprs = [pl.col(col).is_null().sum().alias("null")]
    bounds = [float("-inf"), *edges, float("inf")]
    for lo, hi in zip(bounds[:-1], bounds[1:]):
        exprs.append(((pl.col(col) >= lo) & (pl.col(col) < hi)).sum().alias(f"[{lo:g}, {hi:g})"))
    row = lf.select(exprs).collect()
    total = lf.select(pl.len()).collect().item()
    print("    " + " | ".join(f"{c}: {_pct(row[c].item(), total)}" for c in row.columns))


def profile(lf: pl.LazyFrame) -> None:
    total = lf.select(pl.len()).collect().item()
    print(f"readings: {total:,}")
    lf = lf.with_columns(pl.col("ts").dt.year().alias("year"))

    print("\n--- missing values per column ---")
    nulls = lf.select([pl.col(c).is_null().sum() for c in lf.collect_schema().names() if c != "year"]).collect()
    print("  " + " | ".join(f"{c}: {_pct(nulls[c].item(), total)}" for c in nulls.columns))

    for state, label in ((True, "POWERED"), (False, "UNPOWERED")):
        sub = lf.filter(pl.col("is_powered") == state)
        n = sub.select(pl.len()).collect().item()
        print(f"\n=== {label} readings: {_pct(n, total)} ===")
        print("  voltage quantiles:   " + _quantiles(sub, "voltage"))
        print("  voltage bands:")
        _bands(sub, "voltage", [-5, 0, 5, 50, 100, 150, 180, 200, 250, 260, 300])
        print("  frequency quantiles: " + _quantiles(sub, "frequency"))
        print("  frequency bands:")
        _bands(sub, "frequency", [1, 40, 45, 48, 49, 51, 52, 55, 60, 99])
        print("  exact values: " + ", ".join(
            f"freq==0: {_pct(sub.filter(pl.col('frequency') == 0).select(pl.len()).collect().item(), n)}"
            for _ in [0]) + ", " + f"freq==100: {_pct(sub.filter(pl.col('frequency') == 100).select(pl.len()).collect().item(), n)}")

    print("\n--- battery (state_of_charge, %) ---")
    print("  quantiles: " + _quantiles(lf, "state_of_charge"))
    _bands(lf, "state_of_charge", [0, 1, 10, 50, 100, 101])

    print("\n--- by year: unpowered share, contradictions, out-of-range ---")
    by_year = (
        lf.group_by("year").agg(
            pl.len().alias("readings"),
            (~pl.col("is_powered")).mean().alias("unpowered_share"),
            (pl.col("is_powered") & (pl.col("voltage") < 50)).mean().alias("powered_but_v<50"),
            (~pl.col("is_powered") & (pl.col("voltage") > 150)).mean().alias("unpowered_but_v>150"),
            ((pl.col("voltage") < 0) | (pl.col("voltage") > 300)).mean().alias("v_outside_0_300"),
            (pl.col("is_powered") & ~pl.col("frequency").is_between(45, 55)).mean().alias("powered_f_outside_45_55"),
            pl.col("was_moved").mean().alias("was_moved_share"),
        ).sort("year").collect()
    )
    for r in by_year.iter_rows(named=True):
        print("  " + " | ".join(f"{k}: {v:,}" if isinstance(v, int) else f"{k}: {v:.4%}" if isinstance(v, float)
                                else f"{k}: {v}" for k, v in r.items()))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default=None, help="one ingested source (default: all)")
    ap.add_argument("--save", action="store_true", help="also write evidence/step03_clean/<today>_profile.txt")
    args = ap.parse_args(argv)

    paths = get_paths(load_params())
    pattern = f"source={args.source}" if args.source else "source=*"
    files = sorted(paths.readings_root.glob(f"{pattern}/*.parquet"))
    if not files:
        raise SystemExit(f"No ingested readings under {paths.readings_root}/{pattern}. Run ingest first.")

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        print(f"sources: {sorted({f.parent.name for f in files})}   days: {len(files)}")
        profile(pl.scan_parquet(files))
    text = buf.getvalue()
    print(text, end="")
    if args.save:
        out = REPO_ROOT / "evidence" / "step03_clean" / f"{date.today()}_profile_{args.source or 'all'}.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = "python -m outage.data.profile" + (f" --source {args.source}" if args.source else "") + " --save"
        out.write_text(f"# Evidence: value profile of ingested readings (aggregates only)\n# command: {cmd}\n" + text,
                       encoding="utf-8")
        print(f"\nsaved -> {out.relative_to(REPO_ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
