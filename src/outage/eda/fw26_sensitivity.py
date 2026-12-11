# Owner: A. Needs C's logistic regression (PR #4). Run:
#   python src/outage/eda/fw26_sensitivity.py <repo-with-c-logreg> <features_v2.parquet> report/tables/quality/q1_fw26_sites_2019_2020.csv <out.csv>
"""QC-12: does removing firmware-26 site-days from TRAIN change validation performance?

Uses C's logistic regression (branch c/logreg) unchanged, features_v2, train + val only (test never loaded).
Variants, each tuned on the same C x class_weight grid, scored on val (2022):
  A  all training rows
  B  training rows of the 25 firmware-26 sites dropped from their first fw-26 day to last fw-26 day + 7 days
     (+7 because features look back up to 168 h)
  P  placebo: the same number of rows dropped at random from OTHER Achimota site-days of 2019-2020 (10 draws,
     A's best hyperparameters), to separate "less data" from "firmware-26 data".
Prints aggregates only.
"""
import sys, time
import numpy as np, pandas as pd, polars as pl, yaml
from pathlib import Path

WT, FEAT, FW, OUT = map(Path, sys.argv[1:5])
sys.path.insert(0, str(WT / "src"))
from outage.models.classical import make_model, feature_columns
from outage.evaluation.metrics import pr_auc, recall_at_budget, expected_calibration_error
from outage.evaluation.bootstrap import paired_bootstrap_diff

params = yaml.safe_load(open(WT / "params.yaml"))
params["decision"]["alert_budget_per_day"] = 10            # D-013
K, SEED = 10, 0
grid = [{"C": c, "class_weight": w} for c in params["models"]["logreg"]["C_grid"]
        for w in params["models"]["logreg"]["class_weight_grid"]]

df = pl.read_parquet(FEAT).filter(pl.col("split") != "test").to_pandas()
df["day"] = pd.to_datetime(df["cutoff_ts"]).dt.normalize()
cols = feature_columns(df)
train, val = df[df.split == "train"].copy(), df[df.split == "val"].sort_values(["cutoff_ts", "site_id"]).copy()

fw = pd.read_csv(FW, dtype={"site_id": str})
train["site_id"] = train["site_id"].astype(str)
m = train.merge(fw[["site_id", "first_day_with_fw", "last_day_with_fw"]], on="site_id", how="left")
first = pd.to_datetime(m["first_day_with_fw"]); last = pd.to_datetime(m["last_day_with_fw"]) + pd.Timedelta(days=7)
fw_mask = ((m["day"] >= first) & (m["day"] <= last)).fillna(False).to_numpy()
n_drop = int(fw_mask.sum())

ach_other = (train["district"].eq("Achimota") & (train["day"] < "2021-01-01")).to_numpy() & ~fw_mask
print(f"train rows {len(train):,}; firmware-26 rows dropped {n_drop:,} ({n_drop/len(train):.1%}); "
      f"val rows {len(val):,} (test not loaded)")
print(f"positive rate: fw-26 rows {train.y[fw_mask].mean():.3f} | other Achimota 2019-20 rows "
      f"{train.y[ach_other].mean():.3f} | all train {train.y.mean():.3f}")

def fit_score(tr, hp):
    mdl = make_model("logreg", params, SEED, cols, **hp).fit(tr[cols], tr["y"])
    s = mdl.predict_proba(val[cols])[:, 1]
    d = val[["cutoff_ts", "y"]].assign(score=s)
    return d, {"pr_auc": pr_auc(d.y, d.score), "recall_at_10": recall_at_budget(d, K),
               "ece": expected_calibration_error(d.y, d.score)}

def tune(tr, label):
    best = None
    for hp in grid:
        d, met = fit_score(tr, hp)
        if best is None or met["pr_auc"] > best[2]["pr_auc"]:
            best = (d, hp, met)
    print(f"{label}: best C={best[1]['C']}, class_weight={best[1]['class_weight']} | "
          f"PR-AUC {best[2]['pr_auc']:.4f}, recall@10 {best[2]['recall_at_10']:.4f}, ECE {best[2]['ece']:.4f}")
    return best

t = time.time()
A = tune(train, "A all train rows      ")
B = tune(train[~fw_mask], "B without firmware-26 ")

rng = np.random.default_rng(SEED); pl_rows = []
idx_other = np.flatnonzero(ach_other)
for r in range(10):
    drop = rng.choice(idx_other, size=min(n_drop, len(idx_other)), replace=False)
    keep = np.ones(len(train), bool); keep[drop] = False
    pl_rows.append(fit_score(train[keep], A[1])[1])
P = pd.DataFrame(pl_rows)
print(f"P placebo (10 random draws of {min(n_drop, len(idx_other)):,} other Achimota rows, A's hp): "
      f"PR-AUC {P.pr_auc.mean():.4f} (range {P.pr_auc.min():.4f}-{P.pr_auc.max():.4f}), "
      f"recall@10 {P.recall_at_10.mean():.4f} (range {P.recall_at_10.min():.4f}-{P.recall_at_10.max():.4f})")

rows = []
for name, fn in [("pr_auc", lambda d: pr_auc(d.y, d.score)), ("recall_at_10", lambda d: recall_at_budget(d, K))]:
    pt, lo, hi = paired_bootstrap_diff(B[0], A[0], fn, n=500, seed=SEED)
    print(f"B - A {name}: {pt:+.4f}  95% CI [{lo:+.4f}, {hi:+.4f}]  (day-block bootstrap, 500 draws)")
    rows.append({"metric": name, "A_all": A[2][name], "B_without_fw26": B[2][name], "diff_B_minus_A": pt,
                 "ci_low": lo, "ci_high": hi, "placebo_mean": P[name].mean(),
                 "placebo_min": P[name].min(), "placebo_max": P[name].max()})
pd.DataFrame(rows).assign(rows_dropped=n_drop, train_rows=len(train), val_rows=len(val),
                          A_hp=str(A[1]), B_hp=str(B[1])).to_csv(OUT, index=False)
print(f"wrote {OUT}  ({time.time()-t:.0f} s)")
