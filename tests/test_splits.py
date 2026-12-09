"""Step 9: no label window crosses a split boundary; embargo respected; site folds stable."""
from datetime import datetime, timedelta

import polars as pl

from outage.features.splits import assign_splits, site_fold

PARAMS = {"label": {"horizon_hours": 24},
          "splits": {"train_end": "2020-05-01", "val_end": "2020-09-01", "embargo_hours": 24, "n_site_folds": 5}}


def days(start, end):
    t, out = start, []
    while t <= end:
        out.append(t)
        t += timedelta(days=1)
    return out


def test_boundaries_and_embargo():
    ts = days(datetime(2020, 4, 27, 6), datetime(2020, 9, 4, 6))
    df = assign_splits(pl.DataFrame({"site_id": ["s1"] * len(ts), "cutoff_ts": ts}), PARAMS)
    h, emb = timedelta(hours=24), timedelta(hours=24)
    train, val, test = (df.filter(pl.col("split") == s)["cutoff_ts"] for s in ("train", "val", "test"))
    assert train.max() + h <= datetime(2020, 5, 1)                       # train windows end before the boundary
    assert val.min() >= train.max() + h + emb                            # >= 24 h gap after the last train window
    assert val.max() + h <= datetime(2020, 9, 1)
    assert test.min() >= val.max() + h + emb
    assert train.max() == datetime(2020, 4, 29, 6) and val.min() == datetime(2020, 5, 2, 6)
    assert df.filter(pl.col("split").is_null()).height == 4               # two cutoffs dropped per boundary


def test_site_fold_is_stable_and_in_range():
    assert site_fold("site-abc", 5) == site_fold("site-abc", 5)
    df = assign_splits(pl.DataFrame({"site_id": [f"s{i}" for i in range(50)],
                                     "cutoff_ts": [datetime(2020, 1, 1, 6)] * 50}), PARAMS)
    assert set(df["site_fold"].to_list()) <= set(range(5)) and df["site_fold"].n_unique() == 5
