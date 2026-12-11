"""Score the TEST split (2023) once, for the final results table. Locked: needs --final.

    python -m outage.models.predict --final            # every saved model + the persistence rules
    python -m outage.models.predict --final logreg rf  # only these

Writes predictions_{model}_v{N}_test.parquet (D's schema: site_id, district, cutoff_ts, split, y, score,
model, seed) next to the validation predictions; then `python -m outage.models.compare --split test`
builds the test comparison and cost tables. The models are the ones train.py saved: nothing is refitted
or retuned here, so the test year cannot influence any choice. Run it once, after the team has agreed the
final model and budget (D-007: the test set is scored once).
"""
from __future__ import annotations

import argparse

import pandas as pd

from outage.models.baselines import ID_COLS, persistence_scores
from outage.models.classical import feature_columns

MODELS = ("logreg", "rf", "lgbm")


def load_test_features(params: dict) -> pd.DataFrame:
    """Only the test rows of features_v{N}.parquet (the one place in the code that reads them)."""
    import polars as pl

    from outage.config import get_paths

    version = params["artifacts"]["features_version"]
    path = get_paths(params).processed / f"features_v{version}.parquet"
    return pl.read_parquet(path).filter(pl.col("split") == "test").to_pandas()


def score_frame(test: pd.DataFrame, scores, model_name: str, seed: int) -> pd.DataFrame:
    out = test[ID_COLS].copy()
    out["score"] = scores
    out["model"] = model_name
    out["seed"] = seed
    return out


def predict(params: dict, models=MODELS) -> list:
    """Score the test rows with each saved model and both persistence rules; write one file per model."""
    import joblib

    from outage.config import get_paths
    from outage.io import write_artifact

    paths = get_paths(params)
    version, seed = params["artifacts"]["features_version"], params["seed"]
    test = load_test_features(params)
    if test.empty:
        raise ValueError("no test rows in the features file")
    cols = feature_columns(test)
    written = []

    base = pd.concat([score_frame(test, persistence_scores(test, v), f"persistence_{v}", 0)
                      for v in ("prev_day", "recent")])
    out = paths.models / f"predictions_baseline_v{version}_test.parquet"
    write_artifact(base, out, params, extra={"splits": ["test"]})
    written.append(out)

    for m in models:
        model_path = paths.models / f"{m}_v{version}_seed{seed}.joblib"
        if not model_path.exists():
            print(f"  skip {m}: {model_path.name} not found (run outage.models.train {m} first)")
            continue
        model = joblib.load(model_path)
        preds = score_frame(test, model.predict_proba(test[cols])[:, 1], m, seed)
        out = paths.models / f"predictions_{m}_v{version}_test.parquet"
        write_artifact(preds, out, params, extra={"splits": ["test"], "model_file": model_path.name})
        written.append(out)
    return written


def main() -> None:
    from outage.config import load_params

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="*", help=f"any of {', '.join(MODELS)} (default: all)")
    ap.add_argument("--final", action="store_true",
                    help="confirm this is the single, final scoring of the test year (required)")
    args = ap.parse_args()
    if not args.final:
        raise SystemExit("Refusing to score the test year without --final. It is scored once, after the team "
                         "has agreed the final model and budget. Validation results: outage.models.compare.")
    bad = [m for m in args.models if m not in MODELS]
    if bad:
        raise SystemExit(f"unknown model(s) {bad}: use {', '.join(MODELS)}")
    params = load_params()
    for path in predict(params, args.models or MODELS):
        print(f"wrote {path}")
    print("next: python -m outage.models.compare --split test")


if __name__ == "__main__":
    main()
