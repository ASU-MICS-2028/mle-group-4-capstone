# Evidence: final 2023 test scoring, classical models (2026-12-11)

**Run by:** A (Henry), with Claude Code. **Record:** `test_scoring_record.json` (this folder): who, when, git
commit, params hash, features version, budget, and a hash of every predictions file.

## What was scored, and how

- **Models:** logistic regression, random forest and LightGBM as tuned in PR #12 (settings chosen on 2022
  validation only, seed 42), plus the two persistence rules. The models were refitted on this machine from
  `features_v2` with the same code and settings; the validation results match PR #12 exactly
  (`val_comparison_v2.csv` unchanged: e.g. RF PR-AUC 0.225, recall@10 0.110).
- **Test year:** 2023, 125,984 site-days, 8.0 % positive. Scored once with
  `python -m outage.models.predict --final`, then `python -m outage.models.compare --split test`.
- **Budget:** 10 alerts per day (D-013). Confidence intervals: 1,000 day-level bootstrap resamples.
- **Not included yet:** the neural networks (C, export pending; see #15).

## Result (`report/tables/models/test_comparison_v2.csv`)

| Model | PR-AUC [95 % CI] | vs persistence | Recall@10 [95 % CI] | vs persistence | Precision@10 | ECE |
|---|---|---|---|---|---|---|
| Random forest | 0.194 [0.181, 0.208] | +0.028 [+0.020, +0.036] | 0.113 [0.103, 0.126] | +0.013 [+0.007, +0.019] | 0.316 | 0.016 |
| LightGBM | 0.190 [0.179, 0.205] | +0.025 [+0.015, +0.035] | 0.110 [0.100, 0.122] | +0.010 [+0.004, +0.016] | 0.307 | 0.016 |
| Logistic regression | 0.181 [0.169, 0.196] | +0.015 [+0.007, +0.024] | 0.109 [0.098, 0.121] | +0.009 [+0.003, +0.015] | 0.304 | 0.009 |
| Persistence (7 days) | 0.166 [0.153, 0.181] | | 0.100 [0.090, 0.111] | | 0.280 | |
| Persistence (yesterday) | 0.099 [0.090, 0.109] | −0.067 | 0.072 [0.065, 0.079] | −0.029 | 0.200 | |

**Reading:**
- **All three models beat the 7-day persistence rule on 2023**, on both PR-AUC and recall@10; every paired
  interval excludes zero. The gain is real but modest: about 3 of every 10 alerts hit an outage (vs 2.8 for
  persistence), against an 8 % base rate.
- **The models are close to each other.** RF is highest, but its intervals overlap LightGBM's and logistic
  regression's, and RF/LightGBM reflect one seed: report them as tied.
- **Recall@10 is low by design:** 10 alerts against a median of 20 outages a day caps recall at about half.
- **Validation (2022) vs test (2023):** PR-AUC is lower on test for every model (RF 0.225 → 0.194;
  persistence 0.191 → 0.166), as expected after selection on validation; recall@10 holds (0.110 → 0.113).

## Cost (`report/tables/models/cost_sensitivity_test_v2.csv`, c_FP = 1, per day)

| Ratio c_FN : c_FP | Persistence (7 days) | RF | RF vs persistence |
|---|---|---|---|
| 5 : 1 | 132.7 | 130.5 | −2.1 [−3.1, −1.3] |
| 10 : 1 | 258.1 | 254.2 | −3.9 [−5.7, −2.3] |
| 20 : 1 | 509.1 | 501.6 | −7.5 [−10.8, −4.4] |

All three models are cheaper than persistence at every ratio (intervals exclude zero), so the conclusion does
not depend on the assumed cost ratio.

## Rerun guard

`outage.models.predict` now refuses a second `--final` run unless `--rescore-reason "..."` is given, and logs
every attempt in `test_scoring_record.json`. The one logged attempt (01:20:13 UTC, refused) was a deliberate
test of the guard by A, right after the scoring.
