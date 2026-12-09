# Method: data leakage and temporal validation

**Main contributors:** B (features), C (models)

## What leakage looks like in this project

| Leak | Example | Guard |
|---|---|---|
| Future data in features | rolling window includes hours after t | windows end at t; truncation test |
| Final outcome used too early | "duration of the last outage" when it is still ongoing at t | use only what is observable at t |
| Label windows across splits | train label window (t, t+24h] reaches into the validation year | 24h embargo at boundaries |
| Preprocessing fit on all data | scaler fit on train+val+test | fit on train only (C) |
| Tuning on test | choosing hyperparameters by test score | tune on validation; test used once |

## The truncation test

Compute the feature table on all data, then again with all data after t deleted. If the row at t changes,
some feature used the future. This is stronger than checking each feature by hand (`tests/test_leakage.py`).

## Temporal split (proposed)

train 2018-2021 · validation 2022 · test 2023, with "grouped by sensor" so the same sensor's correlated
rows near a boundary don't leak across. Confirm in step 9.

## Warning sign

Scores that look too good (e.g. PR-AUC near 1) → check for leakage before celebrating (risk table in the plan).
