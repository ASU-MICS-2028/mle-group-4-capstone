"""Step 9. Temporal train / val / test with an embargo, and site_fold for grouped CV (D-007).

    train  label window [t, t + H) ends by train_end
    val    t >= train_end + embargo, and the window ends by val_end
    test   t >= val_end + embargo
Rows in an embargo gap get split = null and are not written to features_vN.

site_fold: a stable hash of site_id (md5, not Python's per-process hash) mod n_site_folds, so the same site
always lands in the same fold on every machine and run.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta

import polars as pl


def site_fold(site_id: str, k: int) -> int:
    return int(hashlib.md5(site_id.encode("utf-8")).hexdigest(), 16) % k


def assign_splits(df: pl.DataFrame, params: dict) -> pl.DataFrame:
    """Add `split` (train / val / test / null) and `site_fold` (0..k-1)."""
    s = params["splits"]
    h = timedelta(hours=int(params["label"]["horizon_hours"]))
    emb = timedelta(hours=int(s["embargo_hours"]))
    train_end, val_end = datetime.fromisoformat(s["train_end"]), datetime.fromisoformat(s["val_end"])
    t, end = pl.col("cutoff_ts"), pl.col("cutoff_ts") + h
    split = (pl.when(end <= train_end).then(pl.lit("train"))
               .when((t >= train_end + emb) & (end <= val_end)).then(pl.lit("val"))
               .when(t >= val_end + emb).then(pl.lit("test"))
               .otherwise(None))
    k = int(s["n_site_folds"])
    folds = {sid: site_fold(sid, k) for sid in df["site_id"].cast(pl.Utf8).unique().to_list()}
    return df.with_columns(split.alias("split"),
                           pl.col("site_id").cast(pl.Utf8).replace_strict(folds, return_dtype=pl.Int8).alias("site_fold"))
