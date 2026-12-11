"""Data layer for the Streamlit app: load C's predictions (or demo data) and
derive everything the page shows. No Streamlit imports here, so it is testable.

Contract with Member C (src/outage/models/README.md):
    predictions_vN.parquet columns: site_id, district, cutoff_ts, split, y, score, model, seed
One row = one site, one 06:00 cutoff, one model, one seed. `y` is the observed
label (outage >= X min in the next 24 h); `score` is the model's risk score.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.request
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
    "decision": {"alert_budget_per_day": 10},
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


PRED_FILE = re.compile(r"predictions_(?:(?P<name>[A-Za-z0-9_]+?)_)?v(?P<version>\d+)(?P<test>_test)?\.parquet")


def find_prediction_files(models_dir: Path | None) -> list[Path]:
    """Prediction files to show, combined into one table.

    OUTAGE_PREDICTIONS (one file) wins. Otherwise every file of the newest version N in the models
    folder: predictions_vN.parquet (all models in one file), predictions_<model>_vN.parquet (one per
    model, e.g. predictions_lgbm_v2), predictions_baseline_vN.parquet, and the 2023 test-set files
    C writes once at the end (predictions_<model>_vN_test.parquet). The all-in-one file comes first,
    so it wins if a model and split appear twice.
    """
    url = os.environ.get("OUTAGE_PREDICTIONS_URL", "").strip()
    if url:  # hosted app: the file lives online, its link is a secret (never in the public repo)
        return [download(url)]
    explicit = os.environ.get("OUTAGE_PREDICTIONS", "").strip()
    if explicit:
        p = Path(explicit)
        return [p] if p.is_file() else []
    if models_dir is None or not models_dir.is_dir():
        return []
    found = [(p, m) for p in models_dir.glob("predictions_*.parquet") if (m := PRED_FILE.fullmatch(p.name))]
    if not found:
        return []
    newest = max(int(m["version"]) for _, m in found)
    files = [(p, m["name"] or "", bool(m["test"])) for p, m in found if int(m["version"]) == newest]
    return [p for p, name, test in sorted(files, key=lambda t: (t[2], t[1] != "", t[1] == "baseline", t[1]))]


def download(url: str) -> Path:
    """Download a predictions file once per server (cached in the temp folder by URL)."""
    target = Path(tempfile.gettempdir()) / f"predictions_hosted_{hashlib.sha1(url.encode()).hexdigest()[:10]}.parquet"
    if not target.exists():
        part = target.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as f:
            f.write(r.read())
        with open(part, "rb") as f:
            if f.read(4) != b"PAR1":  # e.g. a Drive sign-in page instead of the file
                part.unlink()
                raise ValueError("the predictions link did not return a Parquet file; check it is shared "
                                 "as 'Anyone with the link' and uses the direct-download form")
        part.rename(target)
    return target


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
    frames, metas, names = [], {}, []
    for path in find_prediction_files(models_dir):
        try:
            raw = pd.read_parquet(path)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"`{path.name}` could not be read: {exc}")
            continue
        problems = validate(raw)
        if problems:
            warnings.append(f"`{path.name}` was found but cannot be used ({'; '.join(problems)}).")
            continue
        # drop (model, split) pairs already loaded from an earlier file; a test file adds new rows
        seen = set().union(*(set(zip(f["model"].astype(str), f["split"].astype(str))) for f in frames)) if frames else set()
        raw = raw[[(m, sp) not in seen for m, sp in zip(raw["model"].astype(str), raw["split"].astype(str))]]
        if raw.empty:
            continue
        frames.append(raw)
        names.append(path.name)
        meta_file = path.with_suffix(".meta.json")
        metas[path.name] = json.loads(meta_file.read_text()) if meta_file.exists() else {}
    if frames:
        df = normalise(pd.concat(frames, ignore_index=True))
        shown = visible_splits(df)
        hidden = tuple(sorted(set(df["split"]) - set(shown["split"])))
        is_baseline = bool(shown["model"].str.startswith("persistence").all())
        version = PRED_FILE.fullmatch(names[0])
        label = (f"predictions v{version['version']} ({len(names)} file{'s' * (len(names) > 1)})"
                 if version else names[0])
        commits = sorted({str(m.get("git_commit"))[:8] for m in metas.values() if m.get("git_commit")})
        meta = {"files": names, "git_commit": ", ".join(commits)} if commits else {"files": names}
        return shown, Source(False, label, None, meta, is_baseline, hidden), warnings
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
    dates = pd.date_range(start, periods=365, freq="D")   # one year of held-out days, whatever the split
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
BANDS = ("Normal", "Elevated", "High")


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


# --------------------------------------------------------------------------- how good is the model?
def evaluation_split(d: pd.DataFrame) -> str | None:
    """The fairest period to judge a model on: test (2023, never used for any choice) if present,
    else validation (2022, used to choose settings, so slightly optimistic)."""
    for split in ("test", "val"):
        if (d["split"] == split).any():
            return split
    return None


def performance(df: pd.DataFrame, model: str, budget: int) -> dict:
    """What the crew list achieved for one model over its evaluation period. Needs add_alerts() first.

    hits_per_10: of every 10 alerts, how many sites really had an outage (precision x 10)
    recall: share of all outages that were on the alert list
    random_per_10: what picking 10 sites at random would hit (outage rate x 10)
    calibration_gap: mean |predicted - observed| over 10 equal-size score bins (probability models only)
    """
    d = df[df["model"] == model]
    split = evaluation_split(d)
    if split is None:
        return {}
    d = d[d["split"] == split]
    alerts = d[d["alert"]]
    outages = int(d["y"].sum())
    out = {
        "split": split, "days": int(d["date"].nunique()), "outages": outages,
        "hits_per_10": 10 * float(alerts["y"].mean()) if len(alerts) else float("nan"),
        "recall": float(alerts["y"].sum()) / outages if outages else float("nan"),
        "random_per_10": 10 * float(d["y"].mean()),
        "calibration_gap": float("nan"),
    }
    if scores_are_probabilities(d) and len(d) >= 100:
        bins = pd.qcut(d["score"].rank(method="first"), 10, labels=False)
        g = d.groupby(bins).agg(pred=("score", "mean"), obs=("y", "mean"))
        out["calibration_gap"] = float((g["pred"] - g["obs"]).abs().mean())
    return out


MIN_DISTRICT_OUTAGES = 100   # below this, a district's recall is too noisy to describe


def district_reliability(df: pd.DataFrame, model: str, baseline: str = "persistence_recent") -> pd.DataFrame:
    """Per district, over the model's evaluation period: outages, and the share of them that were on the
    city-wide alert list for the model and for the simple rule. Needs add_alerts() first."""
    d = df[df["model"].isin([model, baseline])]
    split = evaluation_split(d[d["model"] == model])
    if split is None:
        return pd.DataFrame(columns=["district", "outages", "recall", "recall_baseline"])
    d = d[(d["split"] == split) & (d["y"] == 1)]
    g = d.groupby(["district", "model"])["alert"].agg(["sum", "size"]).reset_index()
    wide = g.pivot(index="district", columns="model", values=["sum", "size"])
    res = pd.DataFrame({"outages": wide[("size", model)]})
    res["recall"] = wide[("sum", model)] / res["outages"]
    res["recall_baseline"] = (wide[("sum", baseline)] / wide[("size", baseline)]
                              if ("sum", baseline) in wide.columns else float("nan"))
    return res.reset_index()


def district_note(rel: pd.DataFrame, district: str, overall_recall: float) -> str | None:
    """One sentence on how well the model serves this district, or None when there is nothing to say."""
    r = rel[rel["district"] == district]
    if r.empty:
        return None
    r = r.iloc[0]
    if r["outages"] < MIN_DISTRICT_OUTAGES:
        return (f"Only {int(r['outages'])} outages here in the period shown: too few to say how well the "
                "model works in this district.")
    if pd.notna(r["recall_baseline"]) and r["recall"] < r["recall_baseline"] - 0.01:
        return (f"Weak spot: in this district the model put **{r['recall']:.0%}** of outages on the alert "
                f"list, fewer than the simple *recent outages* rule (**{r['recall_baseline']:.0%}**). "
                "Lean on local knowledge here.")
    if pd.notna(r["recall_baseline"]) and r["recall_baseline"] > 0 and r["recall"] >= 1.5 * r["recall_baseline"]:
        return (f"Here the model helps most: it put **{r['recall']:.0%}** of outages on the alert list, against "
                f"**{r['recall_baseline']:.0%}** for the simple *recent outages* rule.")
    if r["recall"] >= 1.5 * overall_recall:
        return (f"Strong spot: the model put **{r['recall']:.0%}** of this district's outages on the alert "
                f"list, against {overall_recall:.0%} city-wide.")
    if r["recall"] < 0.5 * overall_recall:
        return (f"Few of this district's outages reach the city-wide alert list (**{r['recall']:.0%}**, "
                f"against {overall_recall:.0%} city-wide).")
    return None


MODEL_NAMES = {
    "lightgbm": "LightGBM",
    "lgbm": "LightGBM",
    "random_forest": "Random forest",
    "rf": "Random forest",
    "logreg": "Logistic regression",
    "logistic_regression": "Logistic regression",
    "gru": "GRU",
    "persistence": "Persistence baseline",
    "persistence_prev_day": "Persistence: outage yesterday (0/1)",
    "persistence_recent": "Persistence: recent outage history",
}


def model_label(model: str) -> str:
    return MODEL_NAMES.get(model, model.replace("_", " ").capitalize())


PREFERRED = ("lgbm", "lightgbm", "rf", "random_forest", "logreg", "logistic_regression")


def model_order(models) -> list[str]:
    """Trained models first: LightGBM, then random forest, logistic regression, any other; then baselines,
    the fuller 'recent' first. The three trained models are statistically tied on the 2023 test
    (test_comparison_v2.csv). LightGBM is the default because it was chosen before the test was opened
    (best calibrated on validation); on 2023 all three are within about one point of each other."""
    def key(m: str):
        rank = PREFERRED.index(m) if m in PREFERRED else len(PREFERRED)
        return (m.startswith("persistence"), rank, m != "persistence_recent", m)
    return sorted(models, key=key)
