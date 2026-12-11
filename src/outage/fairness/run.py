"""Fairness review: disaggregated results, proxy checks and one mitigation.

    python -m outage.fairness.run

Reads the saved validation (2022) and test (2023) predictions (models folder) and the device-day tables
(interim folder) for the site groups. Writes aggregate tables only (no site IDs) to report/tables/fairness/:

    by_district_test.csv, by_study_group_test.csv, by_coverage_band_test.csv
        per group and model: outages, outage and alert shares, recall at the budget [95 % day-bootstrap],
        precision, PR-AUC within the group, mean score / outage rate
    proxy_checks.csv      does coverage or district stand in for the study group or for outage risk?
    mitigation_val.csv    recent-outage district quota, every quota size, validation 2022 (chooses r)
    mitigation_test.csv   plain list vs the chosen quota, test 2023 (applied once)

The test predictions are read, not re-scored: the models are not refitted or re-run here.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, spearmanr

from outage.config import get_paths, load_params, params_hash
from outage.fairness.disaggregate import metrics_by_group
from outage.fairness.groups import UNASSIGNED, add_groups, site_groups
from outage.fairness.mitigation import choose_r, evaluate_grid, list_summary, recent_outage_quota
from outage.models.compare import load_predictions

MODELS = ["rf", "lgbm", "logreg", "persistence_recent"]
MITIGATED_MODEL = "rf"
RESERVED_GRID = [0, 2, 4, 6, 8, 10]


def load_device_days(paths) -> pd.DataFrame:
    files = sorted(paths.interim.glob("device_days_*.parquet"))
    if not files:
        raise FileNotFoundError(f"no device_days_*.parquet in {paths.interim}")
    cols = ["date", "device_id", "site_id", "experimental_group", "n_readings"]
    return pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)


def cramers_v(a: pd.Series, b: pd.Series) -> float:
    table = pd.crosstab(a, b)
    chi2 = chi2_contingency(table, correction=False)[0]
    return float(np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1))))


def proxy_checks(groups: pd.DataFrame, val: pd.DataFrame) -> pd.DataFrame:
    """Site-level checks on 2022 (validation) data, so they do not use the test year."""
    site = val.groupby("site_id").agg(outage_rate=("y", "mean"), mean_score=("score", "mean"),
                                      district=("district", "first"))
    site = site.join(groups.set_index("site_id")[["study_group", "coverage"]]).dropna(subset=["coverage"])
    assigned = site[site["study_group"] != UNASSIGNED]
    rows = []
    for name, x, y in [("coverage vs outage rate (sites)", site["coverage"], site["outage_rate"]),
                       ("coverage vs mean model score (sites)", site["coverage"], site["mean_score"])]:
        rho, pval = spearmanr(x, y)
        rows.append({"check": name, "statistic": "Spearman rho", "value": rho, "p_value": pval, "n": len(x)})
    rows.append({"check": "district vs study group (assigned sites)", "statistic": "Cramer's V",
                 "value": cramers_v(assigned["district"], assigned["study_group"]), "p_value": np.nan,
                 "n": len(assigned)})
    rows.append({"check": "districts with assigned sites", "statistic": "count",
                 "value": assigned["district"].nunique(), "p_value": np.nan, "n": len(assigned)})
    for g, d in site.groupby("study_group"):
        rows.append({"check": f"median coverage, {g}", "statistic": "median", "value": d["coverage"].median(),
                     "p_value": np.nan, "n": len(d)})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n-boot", type=int, default=None)
    args = ap.parse_args()
    params = load_params()
    paths = get_paths(params)
    k = params["decision"]["alert_budget_per_day"]
    n_boot = args.n_boot or params["evaluation"]["n_bootstrap"]
    out = paths.tables / "fairness"
    out.mkdir(parents=True, exist_ok=True)

    groups = site_groups(load_device_days(paths))
    test, val = load_predictions(params, "test"), load_predictions(params, "val")

    for col in ["district", "study_group", "coverage_band"]:
        tables = []
        for m in MODELS:
            t = metrics_by_group(add_groups(test[m], groups), col, k, n_boot=n_boot)
            tables.append(t.assign(model=m))
        pd.concat(tables).to_csv(out / f"by_{col}_test.csv", index=False, float_format="%.4f")

    proxy_checks(groups, val[MITIGATED_MODEL]).to_csv(out / "proxy_checks.csv", index=False, float_format="%.4f")

    grid = evaluate_grid(val[MITIGATED_MODEL], k, RESERVED_GRID)
    r = choose_r(grid)
    grid.assign(model=MITIGATED_MODEL, chosen=grid["reserved"] == r).to_csv(
        out / "mitigation_val.csv", index=False, float_format="%.4f")
    t = test[MITIGATED_MODEL]
    from outage.evaluation.metrics import alert_probability
    rows = [{"list": "plain top-10", "reserved": 0, **list_summary(t, alert_probability(t, k))},
            {"list": f"quota, {r} of {k} slots", "reserved": r, **list_summary(t, recent_outage_quota(t, k, r))}]
    pd.DataFrame(rows).assign(model=MITIGATED_MODEL).to_csv(out / "mitigation_test.csv", index=False,
                                                            float_format="%.4f")
    print(f"wrote {out} (params {params_hash(params)}, coverage median {groups.attrs['coverage_median']:.3f}, "
          f"quota r = {r} chosen on validation)")


if __name__ == "__main__":
    main()
