"""Logistic regression, random forest, LightGBM (tuned on validation only).

Every model is a scikit-learn Pipeline: preprocessing + classifier in one object. Fitting the pipeline on
the train split fits the imputer, scaler and encoder on train only, so validation/test values never leak
into the preprocessing.
"""
from __future__ import annotations

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

FEATURE_PREFIX = "f_"


def feature_columns(df) -> list[str]:
    """Model inputs = every column starting with f_ (data dictionary rule)."""
    return [c for c in df.columns if c.startswith(FEATURE_PREFIX)]


SKEWED_PREFIXES = ("f_out_min_", "f_dist_out_min_", "f_dev_off_min_")   # minute counts (not f_v_min_ = volts)
SKEWED_COLUMNS = ("f_n_long_7d", "f_hours_since_long")


def _is_skewed(col: str) -> bool:
    """Minute counts, event counts and 'hours since' are >= 0 with a long right tail (most days 0).
    Listed explicitly: a loose "_min_" match also caught the minimum-voltage columns (f_v_min_*)."""
    return col.startswith(SKEWED_PREFIXES) or col in SKEWED_COLUMNS


def _log1p(x):
    return np.log1p(np.clip(x, 0, None))


def _logreg_preprocessor(feature_cols: list[str], categorical: list[str]) -> ColumnTransformer:
    """Turn the f_ columns into the numbers logistic regression needs.

    - categorical (month, weekday): one column per value (0/1), so "month 12" is not "12 x month 1"
    - skewed counts/minutes: fill missing with the train median, log(1 + x) to tame long tails, standardise
    - other numbers: fill missing with the train median, standardise (mean 0, sd 1) so coefficients compare
    """
    cat = [c for c in categorical if c in feature_cols]
    skew = [c for c in feature_cols if c not in cat and _is_skewed(c)]
    num = [c for c in feature_cols if c not in cat and c not in skew]
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
        ("skew", Pipeline([("impute", SimpleImputer(strategy="median")),
                           ("log1p", FunctionTransformer(_log1p, feature_names_out="one-to-one")),
                           ("scale", StandardScaler())]), skew),
        ("num", Pipeline([("impute", SimpleImputer(strategy="median")),
                          ("scale", StandardScaler())]), num),
    ])


def make_model(name: str, params: dict, seed: int, feature_cols: list[str], **hp) -> Pipeline:
    """Return an unfitted pipeline by name. `hp` = hyperparameters chosen on validation, added to the
    model's `fixed` settings from params.yaml.

    logreg: impute + log + scale + one-hot, then LogisticRegression
    rf:     impute (train median), then RandomForestClassifier. Trees need no scaling.
    lgbm:   LGBMClassifier directly: it handles missing values itself and needs no scaling.
    """
    cfg = params.get("models", {}).get(name, {})
    hp = {**cfg.get("fixed", {}), **hp}
    if name == "logreg":
        return Pipeline([
            ("prep", _logreg_preprocessor(feature_cols, cfg.get("categorical", []))),
            ("clf", LogisticRegression(C=hp.get("C", 1.0), class_weight=hp.get("class_weight"),
                                       max_iter=5000, random_state=seed)),
        ])
    if name == "rf":
        return Pipeline([
            ("prep", ColumnTransformer([("impute", SimpleImputer(strategy="median"), feature_cols)])),
            ("clf", RandomForestClassifier(**hp, n_jobs=-1, random_state=seed)),
        ])
    if name == "lgbm":
        from lightgbm import LGBMClassifier

        return Pipeline([
            ("prep", ColumnTransformer([("pass", "passthrough", feature_cols)])),
            ("clf", LGBMClassifier(**hp, random_state=seed, n_jobs=-1, verbose=-1)),
        ])
    raise ValueError(f"unknown model {name!r}: use logreg | rf | lgbm")


def logreg_coefficients(model: Pipeline) -> list[tuple[str, float]]:
    """(feature, coefficient) sorted by |coefficient|: the size of each feature's effect on the log-odds,
    per 1 standard deviation (or for one-hot columns: that value vs the others)."""
    names = model.named_steps["prep"].get_feature_names_out()
    coefs = model.named_steps["clf"].coef_[0]
    return sorted(zip(names, coefs.round(4).tolist()), key=lambda t: -abs(t[1]))


def tree_importances(model: Pipeline, feature_cols: list[str] | None = None) -> list[tuple[str, float]]:
    """(feature, share of total importance) for rf / lgbm, largest first.

    rf: mean decrease in impurity; lgbm: split counts. Both are rough and favour features with many
    distinct values: use permutation importance (evaluation/diagnostics) for the report.
    """
    # names from the fitted preprocessing, not the input list: an imputer that drops an all-empty column
    # would otherwise shift every name by one without an error
    names = [n.split("__", 1)[-1] for n in model.named_steps["prep"].get_feature_names_out()]
    imp = np.asarray(model.named_steps["clf"].feature_importances_, dtype=float)
    if len(names) != len(imp):
        raise ValueError(f"{len(names)} feature names for {len(imp)} importances")
    imp = imp / imp.sum() if imp.sum() else imp
    return sorted(zip(names, imp.round(4).tolist()), key=lambda t: -t[1])
