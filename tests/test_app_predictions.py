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


def _names(files):
    return [f.name for f in files]


def test_newest_version_wins_and_all_its_files_are_used(tmp_path, monkeypatch):
    monkeypatch.delenv("OUTAGE_PREDICTIONS", raising=False)
    for name in ("predictions_baseline_v1", "predictions_lgbm_v1", "predictions_lgbm_v2",
                 "predictions_rf_v2", "predictions_baseline_v2", "predictions_lgbm_v10", "other_v99"):
        (tmp_path / f"{name}.parquet").touch()
    assert _names(P.find_prediction_files(tmp_path)) == ["predictions_lgbm_v10.parquet"]
    (tmp_path / "predictions_lgbm_v10.parquet").unlink()
    assert _names(P.find_prediction_files(tmp_path)) == [
        "predictions_lgbm_v2.parquet", "predictions_rf_v2.parquet", "predictions_baseline_v2.parquet"]
    (tmp_path / "predictions_v2.parquet").touch()          # all-in-one file is read first
    assert _names(P.find_prediction_files(tmp_path))[0] == "predictions_v2.parquet"
    assert P.find_prediction_files(tmp_path / "missing") == []


def test_explicit_file_overrides_folder(tmp_path, monkeypatch):
    f = tmp_path / "mine.parquet"
    f.touch()
    monkeypatch.setenv("OUTAGE_PREDICTIONS", str(f))
    assert P.find_prediction_files(tmp_path) == [f]


def _write(path, model, split="val", score=0.3):
    pd.DataFrame({
        "site_id": ["1", "2"], "district": ["Achimota", "Legon"], "cutoff_ts": ["2022-03-01 06:00"] * 2,
        "split": [split, split], "y": [0, 1], "score": [score, score + 0.2], "model": [model] * 2, "seed": [42, 42],
    }).to_parquet(path)


def test_load_combines_per_model_files(tmp_path, monkeypatch):
    monkeypatch.delenv("OUTAGE_PREDICTIONS", raising=False)
    _write(tmp_path / "predictions_lgbm_v2.parquet", "lgbm")
    _write(tmp_path / "predictions_rf_v2.parquet", "rf")
    _write(tmp_path / "predictions_baseline_v2.parquet", "persistence_recent")
    _write(tmp_path / "predictions_v2.parquet", "lgbm", score=0.1)     # wins over predictions_lgbm_v2
    df, src, warnings = P.load(P.DEFAULT_PARAMS, tmp_path)
    assert not src.is_demo and not src.is_baseline and warnings == []
    assert set(df["model"]) == {"lgbm", "rf", "persistence_recent"}
    assert df.loc[df["model"] == "lgbm", "score"].min() == 0.1
    assert src.meta["files"] == ["predictions_v2.parquet", "predictions_rf_v2.parquet",
                                 "predictions_baseline_v2.parquet"]   # lgbm file fully superseded


def test_load_skips_bad_file_with_warning(tmp_path, monkeypatch):
    monkeypatch.delenv("OUTAGE_PREDICTIONS", raising=False)
    _write(tmp_path / "predictions_lgbm_v2.parquet", "lgbm")
    pd.DataFrame({"site_id": [1]}).to_parquet(tmp_path / "predictions_rf_v2.parquet")
    df, src, warnings = P.load(P.DEFAULT_PARAMS, tmp_path)
    assert set(df["model"]) == {"lgbm"} and len(warnings) == 1 and "missing columns" in warnings[0]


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
    assert P.model_order(["persistence_prev_day", "persistence_recent", "logreg", "rf", "lgbm", "gru"]) == [
        "lgbm", "rf", "logreg", "gru", "persistence_recent", "persistence_prev_day"]


def test_demo_data_follows_any_split():
    params = {**P.DEFAULT_PARAMS, "splits": {"train_end": "2022-01-01", "val_end": "2023-01-01"}}
    demo = P.make_demo_predictions(params)
    assert len(demo) > 0 and demo["cutoff_ts"].min() >= pd.Timestamp("2022-01-02")
    assert set(demo["split"]) == {"val", "test"}


def test_hosted_url_is_downloaded_and_checked(tmp_path, monkeypatch):
    good = tmp_path / "good.parquet"
    _write(good, "lgbm")
    monkeypatch.setenv("OUTAGE_PREDICTIONS_URL", good.as_uri())
    monkeypatch.setattr(P.tempfile, "gettempdir", lambda: str(tmp_path / "cache"))
    (tmp_path / "cache").mkdir()
    df, src, warnings = P.load(P.DEFAULT_PARAMS, None)
    assert not src.is_demo and set(df["model"]) == {"lgbm"}

    bad = tmp_path / "signin.html"
    bad.write_text("<html>Sign in</html>")
    monkeypatch.setenv("OUTAGE_PREDICTIONS_URL", bad.as_uri())
    try:
        P.find_prediction_files(None)
        raise AssertionError("expected ValueError")
    except ValueError as e:
        assert "did not return a Parquet file" in str(e)


def test_test_set_files_add_rows(tmp_path, monkeypatch):
    monkeypatch.delenv("OUTAGE_PREDICTIONS", raising=False)
    monkeypatch.delenv("OUTAGE_PREDICTIONS_URL", raising=False)
    _write(tmp_path / "predictions_lgbm_v2.parquet", "lgbm", split="val")
    _write(tmp_path / "predictions_lgbm_v2_test.parquet", "lgbm", split="test")
    assert _names(P.find_prediction_files(tmp_path)) == ["predictions_lgbm_v2.parquet",
                                                         "predictions_lgbm_v2_test.parquet"]
    df, src, _ = P.load(P.DEFAULT_PARAMS, tmp_path)
    assert set(df["split"]) == {"val", "test"} and len(src.meta["files"]) == 2


def _scored():
    """Two days, 4 sites, a model and the baseline; budget 1 alert a day."""
    rows = []
    for day in ("2023-01-02", "2023-01-03"):
        for site, dist, y, s_m, s_b in [("a", "North", 1, .9, .1), ("b", "North", 0, .2, .9),
                                        ("c", "South", 1, .1, .2), ("d", "South", 0, .05, .05)]:
            rows += [{"site_id": site, "district": dist, "cutoff_ts": f"{day} 06:00", "split": "test",
                      "y": y, "score": s_m, "model": "m", "seed": 0},
                     {"site_id": site, "district": dist, "cutoff_ts": f"{day} 06:00", "split": "test",
                      "y": y, "score": s_b, "model": "persistence_recent", "seed": 0}]
    return P.add_alerts(P.normalise(pd.DataFrame(rows)), budget=1)


def test_performance_counts_hits_and_recall():
    p = P.performance(_scored(), "m", 1)
    # each day the model alerts site a (an outage): 10 in 10 hits; 2 of 4 outages caught
    assert p["split"] == "test" and p["hits_per_10"] == 10 and p["recall"] == 0.5 and p["random_per_10"] == 5


def test_district_reliability_and_note():
    rel = P.district_reliability(_scored(), "m").set_index("district")
    assert rel.loc["North", "recall"] == 1.0 and rel.loc["North", "recall_baseline"] == 0.0
    assert rel.loc["South", "recall"] == 0.0
    note = P.district_note(rel.reset_index(), "North", 0.5)
    assert note.startswith("Only 2 outages")          # too few outages to judge
