"""Logistic regression pipeline and tuning on small synthetic data (no Drive needed)."""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from outage.models.classical import feature_columns, logreg_coefficients, make_model, tree_importances
from outage.models.train import hp_grid, predictions_frame, tune

PARAMS = {"seed": 0, "decision": {"alert_budget_per_day": 2}, "evaluation": {"select_by": "pr_auc"},
          "models": {"logreg": {"categorical": ["f_month"],
                                "grid": {"C": [0.01, 1.0], "class_weight": [None, "balanced"]}},
                     "rf": {"fixed": {"n_estimators": 30}, "grid": {"max_depth": [3, None], "min_samples_leaf": [20]}},
                     "lgbm": {"fixed": {"learning_rate": 0.1}, "grid": {"n_estimators": [30], "num_leaves": [3, 7]}}}}


def synthetic(n_days=120, n_sites=10, seed=0):
    """f_out_min_24h drives the outage risk; f_noise does nothing."""
    rng = np.random.default_rng(seed)
    t0 = datetime(2019, 1, 1, 6)
    day = np.repeat(np.arange(n_days), n_sites)
    df = pd.DataFrame({
        "site_id": np.tile([f"s{i}" for i in range(n_sites)], n_days),
        "district": "X", "cutoff_ts": [t0 + timedelta(days=int(d)) for d in day],
        "split": np.where(day < 80, "train", "val"),
        "f_out_min_24h": rng.exponential(30, len(day)),
        "f_noise": rng.normal(size=len(day)),
        "f_month": (day // 30) % 12 + 1,
    })
    p = 1 / (1 + np.exp(-(-3 + 0.05 * df["f_out_min_24h"])))
    df["y"] = (rng.random(len(df)) < p).astype(int)
    return df


def test_logreg_learns_the_signal():
    df = synthetic()
    cols = feature_columns(df)
    tr = df[df.split == "train"]
    m = make_model("logreg", PARAMS, 0, cols).fit(tr[cols], tr["y"])
    p = m.predict_proba(df[cols])[:, 1]
    assert ((p >= 0) & (p <= 1)).all()
    coefs = dict(logreg_coefficients(m))
    assert coefs["skew__f_out_min_24h"] > 0                       # more past outage -> more risk
    assert abs(coefs["skew__f_out_min_24h"]) > abs(coefs["num__f_noise"])


def test_preprocessing_is_fitted_on_train_only():
    df = synthetic()
    cols = feature_columns(df)
    tr = df[df.split == "train"].copy()
    tr.loc[tr.index[:5], "f_noise"] = np.nan
    m = make_model("logreg", PARAMS, 0, cols).fit(tr[cols], tr["y"])
    imputer = m.named_steps["prep"].named_transformers_["num"].named_steps["impute"]
    assert imputer.statistics_[0] == pytest.approx(tr["f_noise"].median())   # train median, not all data


def test_missing_values_do_not_crash():
    df = synthetic()
    df.loc[df.index[:3], "f_out_min_24h"] = np.nan
    cols = feature_columns(df)
    m = make_model("logreg", PARAMS, 0, cols).fit(df[cols], df["y"])
    assert not np.isnan(m.predict_proba(df[cols])).any()


def test_tune_tries_every_setting_and_refuses_test_rows():
    df = synthetic()
    model, hp, table = tune("logreg", PARAMS, 0, df)
    assert len(table) == 4 and hp in [{"C": c, "class_weight": w} for c in (0.01, 1.0) for w in (None, "balanced")]
    best = table.loc[table["pr_auc"].idxmax()]            # the returned hp must be the best row's
    assert hp == {"C": best["C"], "class_weight": None if best["class_weight"] == "none" else best["class_weight"]}
    with pytest.raises(ValueError):
        tune("logreg", PARAMS, 0, df.assign(split="test"))


def test_predictions_schema():
    df = synthetic()
    model, _, _ = tune("logreg", PARAMS, 0, df)
    p = predictions_frame(model, df, "logreg", 0)
    assert list(p.columns) == ["site_id", "district", "cutoff_ts", "split", "y", "score", "model", "seed"]


@pytest.mark.parametrize("name", ["rf", "lgbm"])
def test_trees_learn_the_signal_and_tune(name):
    df = synthetic()
    model, hp, table = tune(name, PARAMS, 0, df)
    assert len(table) == 2
    imp = dict(tree_importances(model, feature_columns(df)))
    assert imp["f_out_min_24h"] > imp["f_noise"]                 # the planted signal is used most
    p = predictions_frame(model, df, name, 0)["score"]
    assert p.between(0, 1).all()


@pytest.mark.parametrize("name", ["rf", "lgbm"])
def test_trees_handle_missing_values_and_are_reproducible(name):
    df = synthetic()
    df.loc[df.index[:20], "f_out_min_24h"] = np.nan
    cols = feature_columns(df)
    fit = lambda: make_model(name, PARAMS, 7, cols, **hp_grid(name, PARAMS)[0]).fit(df[cols], df["y"])
    assert np.allclose(fit().predict_proba(df[cols]), fit().predict_proba(df[cols]))   # same seed, same model


def test_unknown_model():
    with pytest.raises(ValueError):
        make_model("nope", PARAMS, 0, ["f_noise"])


def test_train_window_keeps_last_years():
    import pandas as pd

    from outage.models.learning_curve import train_window
    days = pd.to_datetime(["2019-03-01", "2020-03-01", "2021-03-01", "2021-12-30"])
    tr = pd.DataFrame({"cutoff_ts": days, "y": [0, 1, 0, 1]})
    assert list(train_window(tr, 1)["cutoff_ts"].dt.year) == [2021, 2021]
    assert len(train_window(tr, 2)) == 3
    assert len(train_window(tr, 3)) == 4


def test_select_by_lower_is_better_and_nan_never_wins():
    from outage.models.train import _better
    assert _better(0.01, 0.30, "ece") and not _better(0.30, 0.01, "ece")
    assert _better(0.30, 0.01, "pr_auc")
    assert not _better(float("nan"), 0.1, "pr_auc") and _better(0.1, float("nan"), "pr_auc")


def test_skewed_columns_exclude_voltage_minimum():
    from outage.models.classical import _is_skewed
    assert _is_skewed("f_out_min_24h") and _is_skewed("f_dist_out_min_6h") and _is_skewed("f_hours_since_long")
    assert not _is_skewed("f_v_min_24h") and not _is_skewed("f_v_min_168h")


def test_tree_importance_names_survive_an_all_empty_column():
    from outage.models.classical import tree_importances
    df = synthetic()
    df["f_empty"] = np.nan                                   # imputer drops it: names must not shift
    cols = feature_columns(df)
    m = make_model("rf", {"models": {"rf": {"fixed": {"n_estimators": 10}}}}, 0, cols).fit(df[cols], df["y"])
    names = [n for n, _ in tree_importances(m, cols)]
    assert "f_empty" not in names and set(names) <= set(cols)


def test_site_sample_keeps_whole_sites():
    import pandas as pd

    from outage.models.learning_curve import site_sample
    tr = pd.DataFrame({"site_id": [1, 1, 2, 2, 3, 3, 4, 4], "y": 0})
    half = site_sample(tr, 0.5, seed=0)
    assert half["site_id"].nunique() == 2 and len(half) == 4
    assert site_sample(tr, 1.0, seed=0) is tr


def test_predict_refuses_without_final(monkeypatch):
    import sys

    from outage.models import predict
    monkeypatch.setattr(sys, "argv", ["predict"])
    with pytest.raises(SystemExit, match="without --final"):
        predict.main()


def test_compare_finds_test_files_separately(tmp_path, monkeypatch):
    import polars as pl

    from outage.models import compare
    rows = {"site_id": [1, 2], "district": ["A", "A"], "cutoff_ts": ["2023-01-02"] * 2, "split": ["test"] * 2,
            "y": [0, 1], "score": [.1, .9], "model": ["logreg"] * 2, "seed": [42] * 2}
    pl.DataFrame(rows).write_parquet(tmp_path / "predictions_logreg_v2_test.parquet")
    pl.DataFrame({**rows, "split": ["val"] * 2}).write_parquet(tmp_path / "predictions_logreg_v2.parquet")
    monkeypatch.setattr("outage.config.get_paths", lambda p: type("P", (), {"models": tmp_path})())
    params = {"artifacts": {"features_version": 2}}
    assert list(compare.load_predictions(params, "test")) == ["logreg"]
    assert compare.load_predictions(params, "test")["logreg"]["split"].eq("test").all()
    assert compare.load_predictions(params, "val")["logreg"]["split"].eq("val").all()
