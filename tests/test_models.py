"""Logistic regression pipeline and tuning on small synthetic data (no Drive needed)."""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from outage.models.classical import feature_columns, logreg_coefficients, make_model
from outage.models.train import predictions_frame, tune

PARAMS = {"seed": 0, "decision": {"alert_budget_per_day": 2}, "evaluation": {"select_by": "pr_auc"},
          "models": {"logreg": {"C_grid": [0.01, 1.0], "class_weight_grid": [None, "balanced"],
                                "categorical": ["f_month"]}}}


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
    assert table["pr_auc"].max() == pytest.approx(table.loc[table["pr_auc"].idxmax(), "pr_auc"])
    with pytest.raises(ValueError):
        tune("logreg", PARAMS, 0, df.assign(split="test"))


def test_predictions_schema():
    df = synthetic()
    model, _, _ = tune("logreg", PARAMS, 0, df)
    p = predictions_frame(model, df, "logreg", 0)
    assert list(p.columns) == ["site_id", "district", "cutoff_ts", "split", "y", "score", "model", "seed"]


def test_unknown_model():
    with pytest.raises(ValueError):
        make_model("nope", PARAMS, 0, ["f_noise"])
