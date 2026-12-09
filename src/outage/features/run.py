"""Features stage runner (steps 8-9): features + splits -> processed/features_vN.parquet + docs/data_dictionary.md.

    python -m outage.pipeline features

Writes (processed = team Drive folder from .env OUTAGE_PROCESSED; aggregates per site-day, no personal data):
    features_vN.parquet + .meta.json      for C (models) and D (fairness, app)
    docs/data_dictionary.md               every column, its meaning and null share
    evidence/step09_splits/<date>_features_vN.md
"""
from __future__ import annotations

import sys
from datetime import date

import polars as pl

from ..config import REPO_ROOT
from ..eda.coverage import site_groups_from_device_days
from ..io import write_artifact
from .build import build_feature_table
from .splits import assign_splits

KEY_COLUMNS = ["site_id", "district", "experimental_group", "cutoff_ts", "split", "site_fold", "coverage_frac", "y"]

DESCRIPTIONS = {
    "site_id": "GridWatch site (a location with 2+ monitors). Prediction unit (D-006)",
    "district": "Accra district of the site (fairness group)",
    "experimental_group": "nLine study arm of the site: Control / Treatment / null (fairness group)",
    "cutoff_ts": "Prediction time t = 06:00 (Accra time = UTC). The label window is [t, t + 24 h)",
    "split": "train / val / test (D-007, provisional). Tune on val only; use test once",
    "site_fold": "0..k-1, stable per site, for grouped cross-validation inside train",
    "coverage_frac": "Share of the past 7 days observed at site level (same as f_cov_168h): fairness band",
    "y": "TARGET. 1 if a site outage >= 60 min starts in [t, t + 24 h), else 0 (docs/label_definition.md)",
    "f_out_min_{w}h": "Minutes the site was in outage (all devices off) in the past {w} h",
    "f_dist_out_min_{w}h": "District site-outage minutes per reporting site in the past {w} h",
    "f_cov_{w}h": "Share of the past {w} h observed at site level (>= 2 devices reporting); 0 = no data",
    "f_dev_off_min_{w}h": "Minutes at least one device of the site was unpowered in the past {w} h (unplugging + outages)",
    "f_n_devices_{w}h": "Mean devices reporting per hour in the past {w} h",
    "f_v_mean_{w}h": "Mean voltage of powered readings in the past {w} h (V)",
    "f_v_min_{w}h": "Lowest voltage of powered readings in the past {w} h (V)",
    "f_sag_share_{w}h": "Mean hourly share of powered readings below 207 V (0.9 x 230) in the past {w} h",
    "f_low_v_share_{w}h": "Mean hourly share of powered readings at 150-200 V in the past {w} h",
    "f_f_std_{w}h": "Mean hourly standard deviation of frequency in the past {w} h (Hz)",
    "f_f_maxdev_{w}h": "Largest |frequency - 50 Hz| in the past {w} h",
    "f_n_long_7d": "Outages >= 60 min that had BECOME long by t within the past 7 days",
    "f_hours_since_long": "Hours since the start of the last outage that was >= 60 min by t (capped at 720)",
    "f_prev_day_long": "1 if an outage started in [t - 24 h, t) and had already lasted >= 60 min by t (persistence)",
    "f_weekday": "Day of week of t (1 = Monday ... 7 = Sunday)",
    "f_weekend": "1 if t is a Saturday or Sunday",
    "f_month": "Month of t (1-12)",
}


def _describe(col: str) -> str:
    if col in DESCRIPTIONS:
        return DESCRIPTIONS[col]
    for pattern, text in DESCRIPTIONS.items():
        if "{w}" in pattern:
            pre, post = pattern.split("{w}")
            if col.startswith(pre) and col.endswith(post):
                return text.replace("{w}", col[len(pre):-len(post)])
    return ""


def run_features(params: dict, paths) -> pl.DataFrame:
    version = int(params["artifacts"]["features_version"])
    feats = build_feature_table(params, paths)                       # step 8 (+ truncation check)
    device_days = pl.concat([pl.read_parquet(f) for f in sorted(paths.interim.glob("device_days_*.parquet"))])
    groups = site_groups_from_device_days(device_days).with_columns(pl.col("site_id").cast(pl.Utf8))
    df = (assign_splits(feats, params)
          .join(groups, on="site_id", how="left")
          .with_columns(pl.col("f_cov_168h").alias("coverage_frac")))
    gap = df.filter(pl.col("split").is_null()).height
    df = df.filter(pl.col("split").is_not_null())
    f_cols = sorted(c for c in df.columns if c.startswith("f_"))
    df = df.select(KEY_COLUMNS + f_cols).sort("cutoff_ts", "site_id")

    per_split = (df.group_by("split").agg(pl.len().alias("rows"), pl.col("y").sum().alias("positives"),
                                          pl.col("y").mean().alias("pos_rate"), pl.col("site_id").n_unique().alias("sites"),
                                          pl.col("cutoff_ts").min().dt.date().cast(pl.Utf8).alias("from"),
                                          pl.col("cutoff_ts").max().dt.date().cast(pl.Utf8).alias("to"))
                   .sort(pl.col("split").replace_strict({"train": 0, "val": 1, "test": 2})))
    per_district = (df.group_by("district", "split").agg(pl.len().alias("rows"), pl.col("y").mean().alias("pos_rate"))
                      .sort("district", "split"))
    out = paths.features_file(version)
    s = params["splits"]
    meta = write_artifact(df, out, params, extra={
        "version": version, "label": "v1 (docs/label_definition.md)",
        "splits": {"status": s.get("status", "final"), "train_end": s["train_end"], "val_end": s["val_end"],
                   "embargo_hours": s["embargo_hours"], "rows_dropped_in_embargo": gap},
        "per_split": per_split.to_dicts(), "features": f_cols, "target": "y"})
    _data_dictionary(df, f_cols, version, meta, per_split)
    with pl.Config(tbl_rows=-1, tbl_cols=-1, tbl_width_chars=200, float_precision=3):
        print(per_split)
    print(f"features_v{version}: {df.height:,} rows x {len(f_cols)} features ({gap} rows in embargo gaps dropped) -> {out}")
    if not paths.suffix:
        from ..eda.run import _md

        f = REPO_ROOT / "evidence" / "step09_splits" / f"{date.today()}_features_v{version}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n\n".join([
            f"# Evidence: features_v{version} handoff (steps 8-9), aggregates only",
            f"Command: `python -m outage.pipeline features`. Split status: **{s.get('status', 'final')}** "
            f"(train window ends by {s['train_end']}, val by {s['val_end']}, embargo {s['embargo_hours']} h; "
            f"{gap} rows in embargo gaps dropped).",
            "## Per split", _md(per_split), "## Per district and split", _md(per_district)]) + "\n",
            encoding="utf-8")
        print(f"evidence -> {f.relative_to(REPO_ROOT)}", file=sys.stderr)
    return df


def _data_dictionary(df: pl.DataFrame, f_cols: list[str], version: int, meta: dict, per_split: pl.DataFrame) -> None:
    from ..eda.run import _md

    rows = [{"column": c, "type": str(df[c].dtype), "null_share": df[c].null_count() / df.height,
             "model_input": "yes" if c.startswith("f_") else ("TARGET" if c == "y" else "no"),
             "meaning": _describe(c)} for c in KEY_COLUMNS + f_cols]
    text = f"""# Data dictionary: features_v{version}.parquet

Generated by `python -m outage.pipeline features` (do not edit by hand). File on the team Drive:
`ics553/processed/features_v{version}.parquet` (+ `.meta.json`: params hash, split dates, per-split counts).

**One row = one site-day prediction:** standing at 06:00 on `cutoff_ts`, will site `site_id` have an outage
of at least 60 minutes starting in the next 24 h? Only rows with a known label (`docs/label_definition.md`).

**Rules for C and D**
- Model inputs = columns starting with `f_` (and nothing else). Target = `y`.
- Use `split`: fit on `train`, tune on `val`, report `test` once. Use `site_fold` for grouped CV inside `train`.
- Every `f_` value uses only data from before `cutoff_ts` (truncation test: evidence/step08_features/).
- Fit imputers/scalers/encoders on `train` only. Nulls are rare (see null_share), never filled with 0 by B.
- Rows are not independent: sites in a district share outages on the same day -> bootstrap CIs by day.
- Split dates are **{meta['splits']['status']}** (D-007); if they change, B re-runs and bumps the version.

## Rows per split

{_md(per_split)}

## Columns

{_md(pl.DataFrame(rows))}
"""
    (REPO_ROOT / "docs" / "data_dictionary.md").write_text(text, encoding="utf-8")
