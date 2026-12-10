"""Build the single predictions file the hosted app downloads.

    python app/export_for_hosting.py OUT.parquet

Reads the newest predictions in the models folder (as the app does), keeps only what the app shows
(held-out rows; the 8 contract columns; scores rounded), and writes one small Parquet file.
Upload it, share it as "Anyone with the link", and put its direct-download link in the hosted
app's secrets as OUTAGE_PREDICTIONS_URL. Never commit the file: the repo is public (CC BY-NC data).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import predictions as P  # noqa: E402


def main(out: str) -> None:
    params, models_dir = P.load_settings()
    df, source, warnings = P.load(params, models_dir)
    if source.is_demo:
        sys.exit("No real predictions found (check OUTAGE_MODELS); refusing to export demo data.")
    for w in warnings:
        print("warning:", w)
    out_df = df[["site_id", "district", "cutoff_ts", "split", "y", "score", "model"]].copy()
    out_df["seed"] = 0                     # seeds were already averaged by the loader
    out_df["score"] = out_df["score"].round(4)
    out_df.to_parquet(out, index=False, compression="zstd")
    size = Path(out).stat().st_size / 1e6
    print(f"{len(out_df):,} rows, models {sorted(out_df['model'].unique())}, "
          f"{out_df['cutoff_ts'].min():%Y-%m-%d} to {out_df['cutoff_ts'].max():%Y-%m-%d}, {size:.1f} MB -> {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "app_predictions.parquet")
