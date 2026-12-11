"""Persistence baselines: scores follow the documented rule and the predictions frame has D's schema."""
from datetime import datetime

import pandas as pd
import pytest

from outage.models.baselines import persistence_predictions, persistence_scores

T = datetime(2020, 5, 2, 6)


def feats():
    return pd.DataFrame({
        "site_id": ["a", "b", "c", "d"], "district": ["X"] * 4, "cutoff_ts": [T] * 4,
        "split": ["val"] * 4, "y": [1, 0, 1, 0],
        "f_prev_day_long": [1, 1, 0, 0],
        "f_n_long_7d":     [3, 1, 2, 0],
        "f_out_min_168h":  [500, 90, 300, 0],
    })


def test_prev_day_is_the_flag():
    assert list(persistence_scores(feats(), "prev_day")) == [1, 1, 0, 0]


def test_recent_is_lexicographic():
    s = persistence_scores(feats(), "recent")
    # prev_day first (a, b above c, d), then 7-day count (a > b, c > d)
    assert s[0] > s[1] > s[2] > s[3]
    # a huge minute count never outranks one more long outage in 7 days
    f = feats().assign(f_n_long_7d=[1, 2, 0, 0], f_out_min_168h=[10_080, 0, 0, 0])
    s = persistence_scores(f, "recent")
    assert s[1] > s[0]


def test_unknown_variant():
    with pytest.raises(ValueError):
        persistence_scores(feats(), "nope")


def test_predictions_schema():
    p = persistence_predictions(feats(), "recent")
    assert list(p.columns) == ["site_id", "district", "cutoff_ts", "split", "y", "score", "model", "seed"]
    assert (p["model"] == "persistence_recent").all() and len(p) == 4


def test_recent_handles_missing_history():
    f = feats().astype({"f_out_min_168h": "float"})
    f.loc[3, "f_out_min_168h"] = float("nan")       # 5 such rows in features_v1
    s = persistence_scores(f, "recent")
    assert not pd.isna(s).any() and s[3] == 0.0


def test_check_same_rows_flags_missing_site_days():
    import pandas as pd
    import pytest

    from outage.models.compare import check_same_rows
    days = pd.to_datetime(["2022-01-02", "2022-01-02", "2022-01-03", "2022-01-03"])
    base = pd.DataFrame({"site_id": [1, 2, 1, 2], "cutoff_ts": days, "y": [0, 1, 1, 0], "score": [.1, .2, .3, .4]})
    check_same_rows({"persistence_recent": base, "m": base.copy()})          # identical rows: fine
    with pytest.raises(ValueError, match="1 val site-days missing"):
        check_same_rows({"persistence_recent": base, "gru": base.iloc[1:]})   # dropped a first day
    with pytest.raises(ValueError, match="labels differ"):
        check_same_rows({"persistence_recent": base, "m": base.assign(y=[1, 1, 1, 0])})


def test_check_same_rows_flags_duplicate_seeds():
    import pandas as pd
    import pytest

    from outage.models.compare import check_same_rows
    days = pd.to_datetime(["2022-01-02", "2022-01-02"])
    base = pd.DataFrame({"site_id": [1, 2], "cutoff_ts": days, "y": [0, 1], "score": [.1, .2]})
    three_seeds = pd.concat([base] * 3, ignore_index=True)
    with pytest.raises(ValueError, match="duplicated site-days"):
        check_same_rows({"persistence_recent": base, "gru": three_seeds})


def test_check_same_rows_flags_incomplete_reference():
    import pandas as pd
    import pytest

    from outage.models.compare import check_same_rows
    days = pd.to_datetime(["2022-01-02", "2022-01-02", "2022-01-03"])
    base = pd.DataFrame({"site_id": [1, 2, 1], "cutoff_ts": days, "y": [0, 1, 1], "score": [.1, .2, .3]})
    check_same_rows({"persistence_recent": base, "m": base.copy()}, expected_rows=3)   # full split: fine
    with pytest.raises(ValueError, match="features has 4"):
        # every model (baseline included) misses the same site-day: only the expected count catches it
        check_same_rows({"persistence_recent": base, "m": base.copy()}, expected_rows=4)
