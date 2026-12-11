"""Score the TEST split (2023) once, for the final results table. Locked: needs --final.

    python -m outage.models.predict --final            # every saved model + the persistence rules
    python -m outage.models.predict --final logreg rf  # only these

Writes predictions_{model}_v{N}_test.parquet (D's schema: site_id, district, cutoff_ts, split, y, score,
model, seed) next to the validation predictions; then `python -m outage.models.compare --split test`
builds the test comparison and cost tables. The models are the ones train.py saved: nothing is refitted
or retuned here, so the test year cannot influence any choice. Run it once, after the team has agreed the
final model and budget (D-007: the test set is scored once).

The run is recorded in evidence/step10_test/test_scoring_record.json (committed). A second run is refused and
the attempt is logged there; `--rescore-reason "..."` allows it only to fix a scoring bug, and is also logged.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from outage.models.baselines import ID_COLS, persistence_scores
from outage.models.classical import feature_columns

MODELS = ("logreg", "rf", "lgbm")

# The single test scoring is recorded in a COMMITTED file. A second run is refused unless a reason is given,
# and every attempt (refused or not) is appended to the record, so any rerun shows up in git history and review.
RECORD_NAME = "test_scoring_record.json"


def record_path() -> Path:
    from outage.config import REPO_ROOT

    return REPO_ROOT / "evidence" / "step10_test" / RECORD_NAME


def _who() -> str:
    try:
        name = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.strip()
    except OSError:
        name = ""
    return name or getpass.getuser()


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def check_not_scored(record: Path, reason: str | None) -> dict | None:
    """Return the existing record (or None if the test year was never scored).

    If it was scored before: log the attempt in the record and refuse, unless `reason` explains why the
    test year must be scored again (e.g. a bug in the scoring code, not a model change). A rerun with a
    reason is also logged, and must be declared in the report.
    """
    if not record.exists():
        return None
    rec = json.loads(record.read_text(encoding="utf-8"))
    first = rec.get("first_scoring", {})
    attempt = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": _who(),
               "reason": reason, "allowed": bool(reason)}
    rec.setdefault("rerun_attempts", []).append(attempt)
    record.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    flag = (f"\n*** FLAG: the 2023 test year was already scored on {first.get('at')} by {first.get('by')} "
            f"(git {first.get('git_commit')}). This attempt by {attempt['by']} is logged in "
            f"{record.name}; commit that file so the team sees it. ***\n")
    if not reason:
        raise SystemExit(flag + "Refused. Test results must not be used to change a model. If the scoring "
                         "itself was wrong, rerun with --rescore-reason \"...\" and declare it in the report.")
    print(flag + f"Proceeding because a reason was given: {reason!r}. Declare this rerun in the report.")
    return rec


def write_record(record: Path, params: dict, written: list, rec: dict | None) -> None:
    from outage.config import params_hash
    from outage.io import git_commit

    entry = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": _who(),
             "git_commit": git_commit(), "params_hash": params_hash(params),
             "features_version": params["artifacts"]["features_version"],
             "alert_budget_per_day": params["decision"]["alert_budget_per_day"],
             "files": {Path(p).name: _sha256(p) for p in written}}
    record.parent.mkdir(parents=True, exist_ok=True)
    if rec is None:
        rec = {"note": "The 2023 test year is scored once (D-007). Do not delete or edit this file; a rerun "
                       "is refused unless a reason is given, and every attempt is appended below.",
               "first_scoring": entry, "rerun_attempts": []}
    else:
        rec["rerun_attempts"][-1]["completed"] = entry
    record.write_text(json.dumps(rec, indent=2), encoding="utf-8")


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
    ap.add_argument("--rescore-reason", default=None,
                    help="only if the test year was already scored: why it must be scored again (logged)")
    args = ap.parse_args()
    if not args.final:
        raise SystemExit("Refusing to score the test year without --final. It is scored once, after the team "
                         "has agreed the final model and budget. Validation results: outage.models.compare.")
    bad = [m for m in args.models if m not in MODELS]
    if bad:
        raise SystemExit(f"unknown model(s) {bad}: use {', '.join(MODELS)}")
    params = load_params()
    record = record_path()
    rec = check_not_scored(record, args.rescore_reason)
    written = predict(params, args.models or MODELS)
    for path in written:
        print(f"wrote {path}")
    write_record(record, params, written, rec)
    print(f"recorded in {record} (commit it)")
    print("next: python -m outage.models.compare --split test")


if __name__ == "__main__":
    main()
