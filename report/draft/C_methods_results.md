# Report sections (draft): Methods · Results and Diagnostics

**Author:** Member C (Modelling lead) · **Status:** DRAFT v0.3, 11 Dec 2026 · **For:** A (report assembly)
**Data version:** `features_v2` (2019-2023, final split D-007: train 2019-2021, validation 2022, test 2023).
The earlier run on `features_v1` (2019-2020) is kept in section 5.8 as a comparison, not as a result.

> *DRAFT, drafted with AI assistance (Claude Code) from the generated tables; C to review and rewrite in
> their own words before submission.* Every number comes from a file in `report/tables/models/` (named per
> section). The **test set (2023) has not been used yet**: section 5.9 is filled once, at the end.

---

## 4. Methods

### 4.1 Task

Each morning at 06:00, for every monitored site (a location with at least two GridWatch devices), the model
outputs a score for the event *"an outage of at least 60 minutes starts at this site in the next 24 hours"*
(label definition D-006, section 3). The planner then inspects the **k = 10 highest-scoring sites** that day
(alert budget D-013, set by A). The model is therefore used as a **ranking** tool under a daily alert budget,
and secondarily as a probability.

### 4.2 Data split and leakage control

We use a **temporal split** so that the model is always evaluated on days after those it learned from
(`docs/data_dictionary.md`; table `split_sizes_v2.csv`):

| Split | Period | Site-days | Outage rate | Sites |
|---|---|---|---|---|
| Train | 2019-01-02 → 2021-12-30 | 161,813 | 9.2 % | 441 |
| Validation | 2022-01-02 → 2022-12-30 | 127,068 | 7.9 % | 441 |
| Test | 2023-01-02 → 2023-12-30 | 125,984 | 8.0 % | 435 |

The sites lie in 21 districts. Six districts are very small in training (Swedru, Koforidua, Asesewa,
Asamankese, Suhum, Dodowa); following B, their results are grouped as "Other (small)".

A 24-hour embargo separates the splits, so no label window crosses a boundary. All 31 features use only data
recorded before the 06:00 cutoff (truncation test, section 3). **All preprocessing (median imputation, log
transform, scaling, one-hot encoding) is fitted on the training split only**, inside one scikit-learn
`Pipeline` per model. Hyperparameters are chosen on validation. The code that trains models removes the test
rows when it loads the data, and refuses to tune if any test row is present. Random seeds are fixed
(`params.yaml: seed = 42`).

### 4.3 Baselines

A model is only useful if it beats what a planner could do without it. We use two **persistence** rules,
which need no training:

- **Persistence (yesterday):** score 1 if the site had an outage of at least 60 minutes in the previous 24 h,
  else 0 (`f_prev_day_long`).
- **Persistence (7 days):** ranks sites by the same flag, then by the number of long outages in the past 7
  days, then by outage minutes in the past week. It is the same idea with more history and gives a full
  ranking. This is **the baseline to beat**.

### 4.4 Models

| Model | Why | Preprocessing |
|---|---|---|
| **Logistic regression** | Interpretable linear model; coefficients give direction and size of each feature's effect | Median imputation; log(1 + x) for minute counts, event counts and hours since the last outage; standardisation; one-hot month and weekday |
| **Random forest** | Averages many decision trees grown on bootstrap samples; captures interactions and non-linear effects with little tuning | Median imputation only (trees are scale-invariant) |
| **LightGBM** | Gradient-boosted trees: each tree corrects the errors of the previous ones; usually strongest on tabular data | None (handles missing values natively) |

The log transform is applied to a fixed list of columns (outage, district-outage and device-off minutes;
long outages in 7 days; hours since the last long outage). An earlier version matched any name containing
`_min_`, which also caught the **minimum-voltage** columns (`f_v_min_*`); A found this in review and it was
corrected before the results below were produced.

The logistic regression derivation (A, checked by C) is given in Appendix [A-LR]; the decision tree / Gini
impurity derivation (C), which underlies the random forest, is given in **Appendix C1**.

### 4.5 Hyperparameter selection

Each model was fitted on train for every combination in a small grid (`params.yaml → models`), and the
combination with the highest **validation PR-AUC** was kept. Tables: `logreg_tuning_v2.csv`,
`rf_tuning_v2.csv`, `lgbm_tuning_v2.csv`.

| Model | Grid | Selected | Validation PR-AUC across the grid |
|---|---|---|---|
| Logistic regression | C ∈ {0.0001, 0.0003, 0.001, 0.01, 0.1, 1}; class weight ∈ {none, balanced} | C = 0.0003, no class weight | 0.179-0.207 |
| Random forest (400 trees) | max depth ∈ {6, 12, none}; min samples per leaf ∈ {20, 100}; features per split ∈ {√p, 0.5p} | depth 6, 20 per leaf, √p | 0.202-0.225 |
| LightGBM (learning rate 0.03, 80 % row and column sampling) | trees ∈ {200, 600}; leaves ∈ {7, 15, 31}; min samples per leaf ∈ {50, 200} | 200 trees, 7 leaves, 50 per leaf | 0.202-0.221 |

Both tree models chose the **smallest trees offered** (random forest: depth 6; LightGBM: 200 trees of 7
leaves), so smaller trees might do slightly better and were not tried. Logistic regression chose the
second-strongest penalty. The choice matters little: the spread across each grid is about 0.02-0.03 PR-AUC.

**Selection bias.** The settings were chosen on the validation year, and the models are then compared with
the persistence rule (which has nothing to tune) on the same validation rows. This flatters the models
slightly, as a student who has seen the exam would score higher. **The validation comparison is therefore
used to choose between models; the claim that the chosen model beats persistence is made on the 2023 test
set, scored once (section 5.9).**

### 4.6 Metrics

Outages are rare (7.9 % of site-days in validation), so accuracy and ROC-AUC would look good even for a
useless model (`knowledge/methods/metrics.md`). We report:

- **PR-AUC** (average precision): quality of the whole ranking. The no-skill value equals the outage rate
  (0.079), not 0.5.
- **Recall at the alert budget k = 10:** each day the 10 highest-scoring sites are alerted; recall is the
  share of all outages that were alerted. This is the **decision metric**. Ties at the 10th score (common
  for the persistence rules) share the remaining alerts in expectation, so coarse scores are not favoured or
  penalised by an arbitrary tie-break.
- **Precision at k = 10:** the share of alerts that hit an outage.
- **Expected calibration error (ECE)** and reliability diagrams: whether a score of 0.10 means a 10 % chance.
  ECE is reported for the models only; the persistence rules are rankings, not probabilities.
- **Expected cost per day** (A's cost matrix, section 3.5): for a day with *P* outage sites and *TP* of them
  among the 10 alerts, cost = c_FN · (P − TP) + c_FP · (10 − TP), with c_FP = 1 and c_FN = 5, 10 or 20.

### 4.7 Uncertainty

Sites in the same district share outages on the same day, so rows are **not independent**. Confidence
intervals therefore use a **day-level (block) bootstrap**: whole days are resampled with replacement
(1,000 resamples), and a day drawn twice counts as two days. Model differences use a **paired** bootstrap
(the same resampled days for both models, checked to hold the same sites and labels); a difference is
reported as real only if its 95 % interval excludes 0.

### 4.8 Reproducibility

```
python -m outage.models.baselines         # persistence baselines
python -m outage.models.train logreg      # also: rf, lgbm
python -m outage.models.compare           # comparison, train/val gap, split sizes, cost sensitivity
python -m outage.evaluation.diagnostics   # figures and error analysis
python -m outage.models.learning_curve    # more vs less training data (section 5.8)
# final run, once (section 5.9):
python -m outage.models.predict --final   # scores 2023 with the saved models; refuses without --final
python -m outage.models.compare --split test
```

Any other model (the neural networks) enters the same tables by saving its predictions in the shared
format; `compare` checks that every model was scored on exactly the same site-days before pairing them.

Code: `src/outage/models/`, `src/outage/evaluation/`; tests: `tests/test_metrics.py`, `test_baselines.py`,
`test_models.py` (107 tests, all passing).

---

## 5. Results and Diagnostics

All results are on the **validation year 2022** unless stated otherwise. On an average day there are
**350 monitored sites, of which 27.7 have an outage**; the planner may alert 10.

> **In plain words.** If the planner picked 10 sites at random each day, about 1 in 13 alerts would hit an
> outage. The 7-day persistence rule hits 2.7 in 10. All three models hit about 3 in 10, and over the year
> they alert about 1,100 of the 10,068 outages, roughly 120-135 more than the rule. The gain is small but
> consistent, and the models reach it on data the rule cannot use well (section 5.5).

### 5.1 Main comparison

Table 5.1 (`val_comparison_v2.csv`). 95 % day-bootstrap intervals in brackets; "vs baseline" is the paired
difference from Persistence (7 days). Selection-biased (section 4.5).

| Model | PR-AUC | vs baseline | Recall at k = 10 | vs baseline | Precision at k = 10 | ECE |
|---|---|---|---|---|---|---|
| Random forest | 0.225 [0.209, 0.245] | +0.035 [+0.026, +0.044] | 0.110 [0.101, 0.120] | +0.012 [+0.007, +0.019] | 0.306 | 0.014 |
| LightGBM | 0.221 [0.205, 0.240] | +0.030 [+0.020, +0.040] | 0.112 [0.102, 0.122] | +0.013 [+0.008, +0.019] | 0.310 | 0.010 |
| Logistic regression | 0.207 [0.190, 0.228] | +0.017 [+0.007, +0.026] | 0.109 [0.099, 0.119] | +0.011 [+0.005, +0.018] | 0.303 | 0.011 |
| Persistence (7 days) | 0.191 [0.175, 0.210] | | 0.098 [0.089, 0.108] | | 0.272 | |
| Persistence (yesterday) | 0.106 [0.094, 0.120] | −0.084 [−0.096, −0.074] | 0.072 [0.066, 0.078] | −0.026 [−0.032, −0.021] | 0.199 | |

**Finding 1: all three models beat the 7-day persistence rule on validation**, on both PR-AUC and recall at
10 alerts a day; every paired interval excludes 0. The gain in recall is about 1.1-1.3 percentage points:
from 9.8 % to about 11 % of outages alerted, or from 2.7 to about 3.0 correct alerts out of 10 each day.

**Finding 2: the three models are practically tied on the decision metric.** Random forest ranks best
overall (PR-AUC), but at 10 alerts a day the three recalls lie within 0.003 of each other, well inside
their intervals. The simplest model, logistic regression, gives almost all of the gain.

### 5.2 Outages caught per alert budget

Figure 5.1 (`recall_by_budget_val.png`, table `recall_by_budget_val.csv`) shows recall for every budget from 1
to 40 alerts per day.

| Alerts per day (k) | 5 | 10 | 20 | 40 |
|---|---|---|---|---|
| Logistic regression | 0.072 | 0.109 | 0.164 | 0.265 |
| Random forest | 0.077 | 0.110 | 0.165 | 0.264 |
| LightGBM | 0.074 | 0.112 | 0.165 | 0.265 |
| Persistence (7 days) | 0.065 | 0.098 | 0.154 | 0.244 |
| Persistence (yesterday) | 0.037 | 0.072 | 0.123 | 0.193 |

The three model curves lie on top of each other and above both rules at every budget; the gap to 7-day
persistence widens from 1 point at k = 10 to 2 points at k = 40. Even 40 alerts a day reach only about a
quarter of outages: with 27.7 outages a day spread across 350 sites, most outages come without a warning
sign in the data.

### 5.3 Cost of the alert policy

Table 5.2 (`cost_sensitivity_v2.csv`): mean cost per day with 10 alerts, c_FP = 1, lower is better. "No
alerts" sends no crews, so every outage is missed.

| Cost of a missed outage (c_FN) | No alerts | Persistence (7 days) | Logistic regression | Random forest | LightGBM | Best model vs persistence |
|---|---|---|---|---|---|---|
| 5 | 138.7 | 132.4 | 130.5 | 130.3 | 130.1 | −2.2 [−3.2, −1.3] (LightGBM) |
| 10 (A's choice) | 277.4 | 257.4 | 253.9 | 253.7 | 253.3 | −4.1 [−5.9, −2.4] (LightGBM) |
| 20 | 554.7 | 507.6 | 500.9 | 500.4 | 499.7 | −7.8 [−11.3, −4.6] (LightGBM) |

At every cost ratio all three models are cheaper than the persistence rule (each paired interval excludes
0), and the ranking of the models does not change. At 10:1 the models save about 8.5 % of the no-alert cost,
against 7.2 % for persistence. **The conclusion does not depend on the assumed cost ratio.** Because the
budget is fixed, the ratio changes the size of the cost, not which sites are alerted (section 3.5).

### 5.4 Overfitting: the train-validation gap

Table 5.3 (`train_val_gap_v2.csv`):

| Model | PR-AUC train | PR-AUC validation | Drop |
|---|---|---|---|
| LightGBM | 0.253 | 0.221 | 0.032 |
| Random forest | 0.243 | 0.225 | 0.018 |
| Logistic regression | 0.173 | 0.207 | −0.034 |
| Persistence (7 days) | 0.152 | 0.191 | −0.039 |

The tree models lose little from train to validation (compare a drop of 0.35-0.39 on `features_v1`, section
5.8): with three years and 441 sites, what they learn carries over to the next year. Logistic regression and
the persistence rule score *higher* on 2022 than on their training years, so 2022 is somewhat easier to
predict from recent outage history than 2019-2021. PR-AUC also depends on the outage rate (9.2 % in train,
7.9 % in validation), so these columns are compared within a row, not across rows.

### 5.5 Calibration

Figure 5.2 (`calibration_val.png`, table `calibration_val.csv`). All three models are well calibrated: ECE is
0.010-0.014. In the highest-risk tenth of site-days the models predict 0.19-0.20 and 22 % have an outage; in
the lowest tenth they predict 0.03-0.04 and about 2 % do. **Scores can be shown to planners as
probabilities** without rescaling, with the caveat that the models slightly overstate the lowest risks.

### 5.6 What the models rely on

Figure 5.3 (`permutation_importance_val.png`; tables `permutation_importance_{logreg,lgbm}_val.csv`) shows
the drop in validation PR-AUC when one feature is randomly shuffled.

| Feature | LightGBM | Logistic regression |
|---|---|---|
| Outage minutes, past 7 days | 0.050 | 0.022 |
| Hours since the last long outage | 0.021 | 0.008 |
| Outage minutes, past 24 h | 0.010 | 0.013 |
| Long outages, past 7 days | 0.009 | 0.012 |
| Sensor coverage, past 7 days | 0.008 | 0.008 |
| Frequency variability, past 7 days | 0.006 | 0.002 |

Both models rely mainly on **the site's own outage history**, as the persistence rule does, but they weigh
several measures of it together (minutes, counts, recency, over 6 h, 24 h and 7 days) instead of in a fixed
order. That combination is where the gain in section 5.1 comes from. **Sensor coverage** (the share of the
past week with data) also matters. It may describe the grid, or only how well a site is measured; A and B
should check whether low coverage marks a real risk or a measurement artefact before this is read as a
finding. Voltage features contribute very little once outage history is known.

### 5.7 Error analysis: where outages are missed

**By district** (Figure 5.4, `recall_by_district_val.png`, table `error_by_district_val.csv`). Alerts are still
ranked across all sites each day (k = 10), then counted per district.

| District | Outages | Logistic regression | LightGBM | Persistence (7 days) |
|---|---|---|---|---|
| Mampong | 1,878 | 0.121 | 0.113 | 0.060 |
| Achimota | 1,714 | 0.143 | 0.157 | 0.139 |
| Dansoman | 876 | 0.039 | 0.041 | 0.041 |
| Legon | 870 | 0.025 | 0.029 | 0.057 |
| Bortianor | 760 | 0.051 | 0.054 | 0.057 |
| Kaneshie | 739 | 0.035 | 0.049 | 0.044 |
| Makola | 465 | 0.508 | 0.512 | 0.445 |
| Kasoa South | 450 | 0.062 | 0.062 | 0.090 |
| Kwabenya | 364 | 0.017 | 0.028 | 0.069 |
| Other (small) | 300 | 0.223 | 0.207 | 0.143 |

- The models' gain comes mostly from **Mampong** (the district with the most outages), where they alert
  twice as many outages as persistence, and from Makola and the small districts.
- In **Legon, Kwabenya and Kasoa South** the models alert *fewer* outages than persistence, and in Dansoman,
  Bortianor and Kaneshie fewer than 6 % of outages are alerted by any method.
- With one city-wide list of 10, districts with few outages or less regular patterns rarely reach the top
  10. This is an **unequal service across districts**, and the input to D's fairness analysis (section 7).
  Districts not listed here (Kasoa North, Teshie, Nsawam, Korle-Bu, Ablekuma, Roman Ridge) are in the table
  file; Figure 5.4 shows the 12 with the most outages.

**By month** (`error_by_month_val.csv`). The outage rate peaks in April and May 2022 (about 16 % of
site-days) and is lowest in July (4.2 %). With a fixed budget of 10, recall is lowest in the busy months
(LightGBM: 0.063 in April) and highest in quiet ones (0.18 in July), because 10 alerts cover a smaller share
when there are more outages. The models' advantage over persistence is largest in the busy months (April:
0.063 vs 0.043), which is when alerts matter most.

### 5.8 Little data vs more data: `features_v1` against `features_v2`

The project first ran on `features_v1`: 2019-2020 only, 149 sites, with validation May-August 2020 and a
budget of 20. There, **no model beat the persistence rule** (Table 5.4). On `features_v2` all three do. Two
things changed at once, the amount of training data and the validation period, so the comparison needs care.

Table 5.4: the earlier run (`val_comparison_v1.csv`, `train_val_gap_v1.csv`; validation May-Aug 2020,
k = 20). *Not comparable number for number with Table 5.1: a different validation period and budget.*

| | `features_v1` | `features_v2` |
|---|---|---|
| Training rows · sites | 25,482 · 149 | 161,813 · 441 |
| Validation rows (the "exam") | 12,869 (4 months) | 127,068 (12 months) |
| Best model vs persistence, PR-AUC | +0.004 [−0.015, +0.022] (logistic regression): no difference | +0.035 [+0.026, +0.044] (random forest): better |
| Tree models, PR-AUC train → validation | 0.51 → 0.13 (LightGBM): heavy overfitting | 0.25 → 0.22: little overfitting |

**A fair test of the amount of data.** To separate the two changes we kept the validation year fixed (2022)
and trained the same models, with the same settings, on less or more data: the last training year (2021)
with a random 25 %, 50 % or all of its sites, then the last two and three years (table
`learning_curve_v2.csv`, Figure 5.5 `learning_curve_val.png`). The 25 % point (26,431 rows, 110 sites) is
about the size of the whole `features_v1` training set.

| Training data | Rows | Logistic regression | Random forest | LightGBM | Persistence (no training) |
|---|---|---|---|---|---|
| 2021, 25 % of sites | 26,431 | 0.202 | 0.206 | 0.188 | 0.191 |
| 2021, 50 % of sites | 51,995 | 0.203 | 0.217 | 0.203 | 0.191 |
| 2021, all sites | 105,988 | 0.209 | 0.219 | 0.207 | 0.191 |
| 2020-2021 | 144,206 | 0.211 | 0.223 | 0.213 | 0.191 |
| 2019-2021 | 161,813 | 0.207 | 0.225 | 0.221 | 0.191 |

*Validation PR-AUC. Recall at 10 stays between 0.104 and 0.112 for every model and every amount of data.*

What this shows:

1. **The amount of training data was not the main reason `features_v1` failed.** Trained on only v1's amount
   of data, logistic regression and random forest already beat persistence on 2022 (paired differences in
   PR-AUC: +0.012 [+0.004, +0.019] and +0.016 [+0.007, +0.024]; in recall at 10: +0.012 for both, intervals
   above 0).
2. **The bigger "exam" mattered most.** The v1 validation had 12,869 rows from four months; the 2022
   validation has 127,068 from a full year. Its paired intervals are about half as wide (v1: −0.015 to
   +0.022; v2: +0.007 to +0.026), so a real gain of about 0.02 can now be told apart from chance. With the v1
   validation it could not. The v1 period was also unusual (it began just after the COVID-19 lockdown in
   Accra, 30 March-20 April 2020).
3. **The flexible model needs more data.** LightGBM is the only model that does *not* beat persistence on
   v1-sized data (−0.002 [−0.014, +0.010]); it improves steadily with more rows (0.188 → 0.221), and random
   forest gains too (0.206 → 0.225). Logistic regression is flat: a simple model learns what it can from
   26,000 rows. This matches the heavy overfitting of the tree models on `features_v1`.
4. **More data improves the ranking, not the alert list.** At 10 alerts a day recall hardly moves with more
   data, so for the planner's decision the gain from extra years is small.

### 5.9 Test set: 2023, scored once

The settings chosen on 2022 were frozen, the models were refit on 2019-2021, and the 2023 test set was scored
**once** (`python -m outage.models.predict --final`, run by A on 11 Dec 2026, with a guard that refuses a second
run; record in `evidence/step10_test/`). Then `python -m outage.models.compare --split test` built the tables
below, with the same metrics and the same day-block bootstrap as on validation. 2023 has 125,984 site-days,
8.0 % with an outage, at 435 sites.

**Table 5.9. Final test results, 2023** (`test_comparison_v2.csv`). The difference column is against the 7-day
persistence rule, paired by day.

| Model | PR-AUC [95 % CI] | vs persistence | Recall@10 | vs persistence | Correct alerts out of 10 | ECE |
|---|---|---|---|---|---|---|
| Random forest | 0.194 [0.181, 0.208] | +0.028 [+0.020, +0.036] | 0.113 | +0.013 [+0.007, +0.019] | 3.2 | 0.016 |
| LightGBM | 0.190 [0.179, 0.205] | +0.025 [+0.015, +0.035] | 0.110 | +0.010 [+0.004, +0.016] | 3.1 | 0.016 |
| Logistic regression | 0.181 [0.169, 0.196] | +0.015 [+0.007, +0.024] | 0.109 | +0.009 [+0.003, +0.015] | 3.0 | 0.009 |
| Persistence, 7 days | 0.166 [0.153, 0.181] | | 0.100 | | 2.8 | |
| Persistence, yesterday | 0.099 [0.090, 0.109] | −0.067 | 0.072 | −0.029 | 2.0 | |

Random pick: 0.8 correct alerts out of 10.

**Cost** (`cost_sensitivity_test_v2.csv`, cost per day with c_FP = 1). At 10:1, no alerts costs 278.9 a day
and the 7-day rule 258.1. The models save a further 2.6 (logistic regression) to 3.9 (random forest) a day
against the rule, and every interval excludes zero. The same holds at 5:1 (−1.4 to −2.1) and 20:1 (−5.0 to
−7.5).

**What the test says.**

1. **The validation result holds on an unseen year.** All three models beat the persistence rule on PR-AUC,
   on recall at 10 alerts a day, and on cost at every ratio. Every interval is above zero. This is the claim
   section 4.5 reserved for the test set.
2. **The models are still tied.** Their intervals overlap; random forest is highest on every ranking measure but not
   clearly. The validation choice (LightGBM, best calibrated on 2022) is not overturned.
3. **Scores drop a little from 2022 to 2023** (random forest PR-AUC 0.225 → 0.194). That is partly the
   selection bias of section 4.5 and partly a harder year; the rule drops too (0.191 → 0.166), so the
   *gap* to the rule is about the same.
4. **Calibration holds.** ECE is 0.009-0.016, so a 5 % score still means about a 5 % chance on 2023, for
   monitored sites.
5. **The limit is unchanged:** about 89 % of outages are not on the list of 10 a day.

The district breakdown on 2023 was not recomputed; section 5.7 (validation) is the district evidence.

### 5.10 Agreement with the neural-network experiments

Micheal Boadi ran a separate set of experiments on the same `features_v2` table and the same years
(*GridWatch_V2_Experiments_Team_Handover_Report.pdf* in `report/draft/`): an MLP, GRU, LSTM and 1D-CNN
(3 seeds each), ablations, and two pretrained time-series models (Chronos). **His numbers are not in Table
5.9**, for three reasons:

- he scored a different set of rows: sequence models need 3 or more consecutive days, so 116,153 of the
  125,984 test rows;
- he used a different alert budget (10 % of sites a day, about 35 alerts, not 10);
- his archive records that the 2023 test was opened before selection was frozen.

So his 2023 results are **exploratory**. The direction of his findings still matches ours, which makes both
stronger:

| Question | Neural-network experiments | Classical models (this section) |
|---|---|---|
| Do learned models beat a naive rule? | Yes: MLP test AP 0.169 vs 0.094 for yesterday's outage | Yes: 0.181-0.194 vs 0.166 for the 7-day rule (0.099 for yesterday) |
| Does more complexity help? | No: MLP, GRU, LSTM, CNN and weighted logistic regression all within about 0.01 (0.166-0.174) | No: logistic regression, random forest and LightGBM tied |
| Does more training history help? | Yes: 2019-21 beats 2019-20 by +0.014 AP [+0.006, +0.023] | Yes: learning curve, section 5.8 |
| Which features matter? | Outage history alone (8 features) is as good as all 31; voltage adds nothing reliable | Outage history dominates the importances (5.6) |
| Does class weighting help? | No: it does not improve AP and makes probabilities much worse (Brier 0.069 → 0.21) | No: `balanced` logreg had ECE ≈ 0.36 vs 0.008-0.015 (4.4) |
| Do pretrained time-series models help? | No: Chronos does no better than a simple historical average | Not tested |

Two of his findings add to ours:

- **Coverage.** Sequence models must skip site-days without enough consecutive history. They keep 99 % of
  rows at well-covered sites but only 79 % at poorly covered ones; with a 14-day window, 89 % vs 37 %. Our
  classical models score **every** reporting site-day, so they do not quietly drop the sites with patchy
  sensors. This is a fairness argument for the classical models (input to section 7).
- **Drift by month.** His 2023 AP ranges from about 0.12 (November) to 0.24 (February). Performance
  depends on the season, so a deployed model would need monitoring.

### 5.11 Summary for the Discussion (handoff to A)

1. On the 2023 test, scored once, logistic regression, random forest and LightGBM all beat the 7-day
   persistence rule: about 3.0-3.2 vs 2.8 correct alerts out of 10 a day, or 11 % vs 10 % of outages
   alerted, with every interval above zero and lower cost at 5:1, 10:1 and 20:1. Validation 2022 showed the
   same (3.0 vs 2.7).
2. The three models are practically tied. Logistic regression is the simplest and most explainable, and
   gives most of the gain. Separate neural-network experiments (5.10) reach the same conclusion: more
   complexity does not help.
3. The models mainly re-use the site's recent outage history, combined better than the fixed rule does.
   Sensor coverage also carries signal and needs checking.
4. Scores are well calibrated on both 2022 and 2023 and can be shown as probabilities, for monitored sites.
5. Service is uneven: the gain comes mostly from Mampong and Makola, and in Legon, Kwabenya and Kasoa South
   the models alert fewer outages than the rule (input to section 7). Classical models score every site,
   including poorly covered ones that sequence models skip.
6. Moving from `features_v1` to `features_v2` turned "no better than the rule" into "better than the rule".
   The learning curve shows this was mostly a bigger and more reliable validation year, plus enough data for
   the tree models; the neural-network history ablation agrees that more years help.
7. The honest limit: about 9 in 10 outages are not on a list of 10 alerts a day, because most outages give no
   warning sign in these data.

---

## Appendix C1. Decision trees: the Gini impurity criterion

A decision tree recursively splits the training data with yes/no questions of the form *"is feature j
greater than threshold t?"*. At every step it chooses the question that makes the two resulting groups as
**pure** as possible, i.e. as close as possible to all-outage or all-normal. This appendix derives the
impurity measure, the splitting rule, and why splitting never increases impurity. The random forest (section
4.4) averages 400 such trees.

### C1.1 Gini impurity

Consider a node holding *n* site-days, of which a share *p* had an outage (y = 1). With class shares
p_k, the Gini impurity is

$$G = 1 - \sum_k p_k^2 .$$

For our two classes (p and 1 − p):

$$G(p) = 1 - p^2 - (1-p)^2 = 1 - p^2 - 1 + 2p - p^2 = 2p(1-p).$$

**Interpretation.** Draw two site-days from the node at random, with replacement. They have different labels
with probability p(1 − p) + (1 − p)p = 2p(1 − p) = G. Equivalently, G is the error rate of guessing each label
at random in the node's proportions. G = 0 for a pure node (p = 0 or 1) and reaches its maximum of 0.5 at
p = 0.5. Our training split has n = 161,813 and 14,951 outages, so p = 0.0924 and G = 0.1677
(`gini_worked_example_v2.csv`).

### C1.2 Splitting rule: Gini gain

A question (j, t) divides a node into a "yes" child L (x_j > t) and a "no" child R, with sizes n_L, n_R and
outage shares p_L, p_R. The impurity after the split is the size-weighted average

$$G_{\text{split}}(j,t) = \frac{n_L}{n}\,G(p_L) + \frac{n_R}{n}\,G(p_R),$$

and the **Gini gain** is

$$\Delta G(j,t) = G(p) - G_{\text{split}}(j,t).$$

The tree chooses $(j^*, t^*) = \arg\max_{j,t} \Delta G(j,t)$. For each feature, only the midpoints between
consecutive sorted distinct values need to be checked as thresholds, because any threshold between two
neighbouring values produces the same partition.

### C1.3 Splitting never increases impurity

**Claim.** ΔG(j, t) ≥ 0 for every split, with equality only when p_L = p_R.

**Proof.** Let w_L = n_L/n and w_R = n_R/n (w_L + w_R = 1). The parent's share is the weighted mean of the
children's shares: $p = w_L p_L + w_R p_R$. Since G''(p) = −4 < 0, G is strictly concave on [0, 1], so by
Jensen's inequality

$$G(w_L p_L + w_R p_R) \;\ge\; w_L\,G(p_L) + w_R\,G(p_R),$$

i.e. G(p) ≥ G_split, so ΔG ≥ 0. Strict concavity gives equality only if p_L = p_R, a split that separates
nothing. ∎

A consequence: an unrestricted tree keeps finding splits with positive gain until every leaf is pure,
which memorises the training data. This is why the tree size is limited: depth 6 and at least 20 site-days
per leaf were selected (section 4.5). With little data the limit is not enough: on `features_v1` the random
forest still dropped from 0.47 PR-AUC on train to 0.12 on validation (section 5.8).

### C1.4 Leaf prediction

A leaf predicts its training outage share, $\hat p = \frac{1}{n_\ell}\sum_{i \in \ell} y_i$. This is the
maximum-likelihood estimate of a Bernoulli probability and the constant that minimises squared error within
the leaf. Trees therefore output **probabilities**, which is consistent with the good calibration in section 5.5.

### C1.5 Worked example: the first split on our training data

Table C1 (`report/tables/models/gini_worked_example_v2.csv`) evaluates three candidate first questions on
the training split (parent: n = 161,813, p = 0.0924, G = 0.16772).

| Question | Yes: n, outage share, G | No: n, outage share, G | G_split | Gain ΔG |
|---|---|---|---|---|
| Outage minutes in past week > 60 | 69,900 · 0.132 · 0.228 | 91,913 · 0.063 · 0.117 | 0.16539 | **0.00233** |
| Hours since last long outage > 48 | 136,167 · 0.078 · 0.144 | 25,646 · 0.168 · 0.280 | 0.16556 | 0.00216 |
| Long outage in past 24 h | 13,915 · 0.177 · 0.291 | 147,898 · 0.084 · 0.155 | 0.16639 | 0.00133 |

Check for the best question: (69,900 / 161,813) × 0.22842 + (91,913 / 161,813) × 0.11746 = 0.09867 + 0.06672 =
0.16539, and ΔG = 0.16772 − 0.16539 = 0.00233. Of these three, the tree would first ask whether the site had
more than an hour of outages in the past week: sites that did have an outage rate of 13.2 %, against 6.3 % for
the rest. This agrees with the permutation importance in section 5.6, where outage minutes in the past week
is the most important feature for both models. (On `features_v1` the best of the three was "hours since last
long outage > 48", with gain 0.00382; with more sites and years, total recent outage time became the
stronger first question.)

**Note on LightGBM.** LightGBM also grows trees by greedy splitting, but scores a split by the reduction in
the model's loss (log-loss, using its first and second derivatives), not by Gini. The recursive procedure and
the leaf-size limits are the same.
