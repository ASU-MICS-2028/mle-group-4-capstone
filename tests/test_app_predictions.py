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
