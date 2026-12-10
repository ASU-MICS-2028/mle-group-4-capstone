"""Data layer of the Streamlit app (app/predictions.py)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import predictions as P  # noqa: E402


def _demo():
    return P.normalise(P.make_demo_predictions(P.DEFAULT_PARAMS))


def test_demo_matches_contract_and_is_deterministic():
    raw = P.make_demo_predictions(P.DEFAULT_PARAMS)
    assert P.validate(raw) == []
    assert list(raw.columns) == P.REQUIRED_COLUMNS
    pd.testing.assert_frame_equal(raw, P.make_demo_predictions(P.DEFAULT_PARAMS))


def test_validate_reports_missing_columns():
    assert P.validate(pd.DataFrame({"site_id": [1]}))[0].startswith("missing columns")


def test_seeds_are_averaged():
    raw = pd.DataFrame({
        "site_id": ["a", "a"], "district": ["D", "D"], "cutoff_ts": ["2020-06-01 06:00"] * 2,
        "split": ["val", "val"], "y": [1, 1], "score": [0.2, 0.4], "model": ["m", "m"], "seed": [1, 2],
    })
    out = P.normalise(raw)
    assert len(out) == 1 and abs(out["score"].iloc[0] - 0.3) < 1e-9 and out["n_seeds"].iloc[0] == 2


def test_alert_budget_per_day_and_model():
    df = P.add_alerts(_demo(), budget=20)
    per_day = df.groupby(["model", "date"])["alert"].sum()
    assert (per_day <= 20).all() and (per_day == 20).any()


def test_district_bands_are_percentile_based():
    df = P.add_alerts(_demo(), budget=20)
    dd = P.district_day(df)
    assert set(dd["band"]) == set(P.BANDS)
    share_high = (dd["band"] == "High").groupby(dd["model"]).mean()
    assert ((share_high > 0.08) & (share_high < 0.12)).all()


def test_find_predictions_picks_highest_version(tmp_path, monkeypatch):
    monkeypatch.delenv("OUTAGE_PREDICTIONS", raising=False)
    for v in (1, 2, 10):
        (tmp_path / f"predictions_v{v}.parquet").touch()
    assert P.find_predictions(tmp_path).name == "predictions_v10.parquet"
    assert P.find_predictions(tmp_path / "missing") is None


def test_baseline_file_is_a_fallback_after_final_predictions(tmp_path, monkeypatch):
    monkeypatch.delenv("OUTAGE_PREDICTIONS", raising=False)
    (tmp_path / "predictions_baseline_v1.parquet").touch()
    (tmp_path / "predictions_baseline_v2.parquet").touch()
    assert P.find_predictions(tmp_path).name == "predictions_baseline_v2.parquet"
    (tmp_path / "predictions_v1.parquet").touch()
    assert P.find_predictions(tmp_path).name == "predictions_v1.parquet"


def test_train_rows_hidden_only_when_held_out_rows_exist():
    df = pd.DataFrame({"split": ["train", "val", "test"]})
    assert list(P.visible_splits(df)["split"]) == ["val", "test"]
    only_train = pd.DataFrame({"split": ["train", "train"]})
    assert len(P.visible_splits(only_train)) == 2


def test_probability_detection():
    def frame(model, scores):
        return pd.DataFrame({"model": model, "score": scores})
    assert P.scores_are_probabilities(frame("lightgbm", [0.1, 0.2, 0.7]))
    assert not P.scores_are_probabilities(frame("lightgbm", [0.0, 1.0, 1.0]))        # 0/1 flag
    assert not P.scores_are_probabilities(frame("lightgbm", [0.1, 1.3, 0.2]))        # outside [0, 1]
    assert not P.scores_are_probabilities(frame("persistence_recent", [0.1, 0.2, 0.3]))


def test_model_order_prefers_trained_models_then_recent_baseline():
    assert P.model_order(["persistence_prev_day", "persistence_recent", "logreg", "lightgbm"]) == [
        "lightgbm", "logreg", "persistence_recent", "persistence_prev_day"]
