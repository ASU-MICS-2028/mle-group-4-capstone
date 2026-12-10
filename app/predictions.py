"""Data layer for the Streamlit app: load C's predictions (or demo data) and
derive everything the page shows. No Streamlit imports here, so it is testable.

Contract with Member C (src/outage/models/README.md):
    predictions_vN.parquet columns: site_id, district, cutoff_ts, split, y, score, model, seed
One row = one site, one 06:00 cutoff, one model, one seed. `y` is the observed
label (outage >= X min in the next 24 h); `score` is the model's risk score.
"""
from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
REQUIRED_COLUMNS = ["site_id", "district", "cutoff_ts", "split", "y", "score", "model", "seed"]

# Sites per district and observed positive rates (report/tables/eda/group_counts.csv).
# Used only to make the demo data look like the real data.
DEMO_DISTRICTS = {
    "Achimota": (83, 0.081),
    "Dansoman": (38, 0.087),
    "Kaneshie": (28, 0.066),
    "Kwabenya": (1, 0.083),
    "Mampong": (44, 0.176),
}
DEFAULT_PARAMS = {
    "label": {"min_outage_minutes": 60, "horizon_hours": 24, "cutoff_hour": 6},
    "splits": {"train_end": "2020-05-01", "val_end": "2020-09-01", "status": "provisional"},
    "decision": {"alert_budget_per_day": 20},
    "seed": 42,
}


@dataclass(frozen=True)
class Source:
    is_demo: bool
    label: str          # human-readable description of where the data came from
    path: Path | None
    meta: dict
    is_baseline: bool = False   # only C's persistence baselines, no trained model yet
    hidden_splits: tuple = ()   # splits dropped from view (e.g. "train")


# --------------------------------------------------------------------------- params / paths
def load_settings() -> tuple[dict, Path | None]:
    """(params, models folder). Uses the project's config if the package is importable,
    otherwise falls back to defaults so the app still runs on a bare machine."""
    src = REPO_ROOT / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    try:
        from outage.config import get_paths, load_params

        params = load_params()
        return params, get_paths(params).models
    except Exception:  # noqa: BLE001 - any config problem -> safe defaults
        return DEFAULT_PARAMS, None


def find_predictions(models_dir: Path | None) -> Path | None:
    """Explicit OUTAGE_PREDICTIONS file wins; else the highest predictions_vN.parquet (final models);
    else the highest predictions_baseline_vN.parquet (C's persistence baselines)."""
    explicit = os.environ.get("OUTAGE_PREDICTIONS", "").strip()
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    if models_dir is None or not models_dir.is_dir():
        return None
    for pattern in (r"predictions_v(\d+)\.parquet", r"predictions_baseline_v(\d+)\.parquet"):
        versions = {p: int(m.group(1)) for p in models_dir.glob("predictions_*.parquet")
                    if (m := re.fullmatch(pattern, p.name))}
        if versions:
            return max(versions, key=versions.get)
    return None


def visible_splits(df: pd.DataFrame) -> pd.DataFrame:
    """Hide training rows when held-out rows exist: a trained model's scores on its own
    training data look better than anything a planner would see in practice."""
    held_out = df["split"].isin(["val", "test"])
    return df[held_out] if held_out.any() else df


# --------------------------------------------------------------------------- loading
def validate(df: pd.DataFrame) -> list[str]:
    """Problems with a predictions table; empty list = OK."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return [f"missing columns: {', '.join(missing)}"]
    problems = []
    if df.empty:
        problems.append("file has no rows")
    if df["score"].isna().any():
        problems.append(f"{int(df['score'].isna().sum())} rows have no score")
    return problems


def normalise(df: pd.DataFrame) -> pd.DataFrame:
    """Types, plus one row per site x cutoff x model (scores averaged over seeds)."""
    df = df[REQUIRED_COLUMNS].copy()
    df["cutoff_ts"] = pd.to_datetime(df["cutoff_ts"]).dt.tz_localize(None)
    df["date"] = df["cutoff_ts"].dt.normalize()
    df["site_id"] = df["site_id"].astype(str)
    df["district"] = df["district"].astype(str)
    df["model"] = df["model"].astype(str)
    keys = ["site_id", "district", "date", "cutoff_ts", "split", "model"]
    out = (
        df.groupby(keys, as_index=False, observed=True)
        .agg(score=("score", "mean"), y=("y", "max"), n_seeds=("seed", "nunique"))
    )
    return out


def load(params: dict, models_dir: Path | None) -> tuple[pd.DataFrame, Source, list[str]]:
    """(predictions, source, warnings). Falls back to demo data if no valid file exists."""
    warnings: list[str] = []
    path = find_predictions(models_dir)
    if path is not None:
        try:
            raw = pd.read_parquet(path)
            problems = validate(raw)
            if not problems:
                meta_file = path.with_suffix(".meta.json")
                meta = json.loads(meta_file.read_text()) if meta_file.exists() else {}
                df = normalise(raw)
                shown = visible_splits(df)
                hidden = tuple(sorted(set(df["split"]) - set(shown["split"])))
                is_baseline = bool(shown["model"].str.startswith("persistence").all())
                return shown, Source(False, path.name, path, meta, is_baseline, hidden), warnings
            warnings.append(f"`{path.name}` was found but cannot be used ({'; '.join(problems)}).")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"`{path.name}` could not be read: {exc}")
    demo = make_demo_predictions(params)
    return normalise(demo), Source(True, "demo data (synthetic)", None, {}), warnings


# --------------------------------------------------------------------------- demo data
def make_demo_predictions(params: dict) -> pd.DataFrame:
    """Synthetic predictions with C's exact schema, for building the app before
    real predictions exist. Deterministic (params seed). NOT real GridWatch data."""
    rng = np.random.default_rng(int(params.get("seed", 42)))
    splits = params.get("splits", DEFAULT_PARAMS["splits"])
    cutoff_hour = int(params.get("label", {}).get("cutoff_hour", 6))
    start = pd.Timestamp(splits["train_end"]) + pd.Timedelta(days=1)
    val_end = pd.Timestamp(splits["val_end"])
    dates = pd.date_range(start, "2020-12-31", freq="D")
    n_days = len(dates)
    month_effect = 0.35 * np.sin(2 * np.pi * (dates.month.to_numpy() - 3) / 12)  # seasonal load

    frames = []
    for district, (n_sites, base_rate) in DEMO_DISTRICTS.items():
        # District-wide shocks shared by every site on the same day (AR(1) process).
        shock = np.zeros(n_days)
        for t in range(1, n_days):
            shock[t] = 0.75 * shock[t - 1] + rng.normal(0, 0.55)
        for s in range(n_sites):
            site_id = f"{district[:3].upper()}-{s + 1:03d}"
            site_effect = rng.normal(0, 0.6)
            logit = np.log(base_rate / (1 - base_rate)) + site_effect + shock + month_effect
            p_true = 1 / (1 + np.exp(-logit))
            y = rng.random(n_days) < p_true
            reporting = rng.random(n_days) < rng.uniform(0.7, 0.95)  # sensor coverage gaps
            for model, noise, shrink in (("lightgbm", 0.45, 1.0), ("persistence", 0.9, 0.6)):
                s_logit = np.log(base_rate / (1 - base_rate)) + shrink * (logit - np.log(base_rate / (1 - base_rate)))
                score = 1 / (1 + np.exp(-(s_logit + rng.normal(0, noise, n_days))))
                frames.append(pd.DataFrame({
                    "site_id": site_id,
                    "district": district,
                    "cutoff_ts": dates + pd.Timedelta(hours=cutoff_hour),
                    "split": np.where(dates < val_end, "val", "test"),
                    "y": y.astype("int8"),
                    "score": score.round(4),
                    "model": model,
                    "seed": int(params.get("seed", 42)),
                })[reporting])
    return pd.concat(frames, ignore_index=True)


# --------------------------------------------------------------------------- derived views
BANDS = ("Typical", "Elevated", "High")


def add_alerts(df: pd.DataFrame, budget: int) -> pd.DataFrame:
    """Flag the `budget` highest-scoring sites per day and model (the crew alert list)."""
    df = df.copy()
    rank = df.groupby(["model", "date"])["score"].rank(method="first", ascending=False)
    df["citywide_rank"] = rank.astype(int)
    df["alert"] = rank <= budget
    return df


def district_day(df: pd.DataFrame) -> pd.DataFrame:
    """One row per model x district x day, with a risk band relative to that model's own history.
    Bands are percentile-based, so they work whether or not the scores are calibrated."""
    g = (
        df.groupby(["model", "district", "date"], as_index=False)
        .agg(mean_score=("score", "mean"), sites=("site_id", "nunique"),
             alerts=("alert", "sum"), observed_rate=("y", "mean"))
    )
    g["percentile"] = g.groupby("model")["mean_score"].rank(pct=True)
    g["band"] = pd.cut(g["percentile"], [0, 0.7, 0.9, 1.0], labels=BANDS, include_lowest=True).astype(str)
    return g


def site_band(df: pd.DataFrame) -> pd.Series:
    pct = df.groupby("model")["score"].rank(pct=True)
    return pd.cut(pct, [0, 0.7, 0.9, 1.0], labels=BANDS, include_lowest=True).astype(str)


def scores_are_probabilities(df: pd.DataFrame) -> bool:
    """True only for scores that can be read as a chance of outage: within [0, 1], more than
    two distinct values (a 0/1 rule is a flag, not a probability), and not a persistence rule."""
    if df.empty or df["model"].astype(str).str.startswith("persistence").any():
        return False
    return bool(df["score"].between(0, 1).all() and df["score"].nunique() > 2)


MODEL_NAMES = {
    "lightgbm": "LightGBM",
    "random_forest": "Random forest",
    "logreg": "Logistic regression",
    "logistic_regression": "Logistic regression",
    "gru": "GRU",
    "persistence": "Persistence baseline",
    "persistence_prev_day": "Persistence: outage yesterday (0/1)",
    "persistence_recent": "Persistence: recent outage history",
}


def model_label(model: str) -> str:
    return MODEL_NAMES.get(model, model.replace("_", " ").capitalize())


def model_order(models) -> list[str]:
    """Trained models first (LightGBM preferred), then baselines (the fuller 'recent' one first)."""
    return sorted(models, key=lambda m: (m.startswith("persistence"), m != "lightgbm",
                                         m != "persistence_recent", m))
