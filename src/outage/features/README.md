# `features/`: labels, leakage-safe features, splits

**Owner:** B (Data lead) · **Reviewer:** D · **Consumers:** C (models), D (fairness, app) · **Status:** ✅ steps 7-9 done · `features_v1.parquet` on the team Drive (split dates provisional, D-007)

Produces the single table every model is trained on: `processed/features_vN.parquet`.

## One row = one prediction

A row is **(site, cutoff time t)**: "standing at 06:00, will this site have an outage of at least
60 minutes starting in the next 24 h?" (D-006). Full column list: [`docs/data_dictionary.md`](../../../docs/data_dictionary.md).

```
          past (features)                 │ future (label)
──────────────────────────────────────────┼──────────────────────────▶ time
   windows [t - w, t), outages known by t t        [t, t + 24h)
```

## Files

| File | Step | Purpose |
|---|---|---|
| `labels.py` | 7 | ✅ `site_day_labels` / `build_labels`: y = 1 if a site outage ≥ 60 min **starts** in [06:00, +24 h); `label_status` ok / low_coverage / censored (see `docs/label_definition.md`) |
| `build.py` | 8 | ✅ 31 `f_*` features (site outage history 6/24/168 h, long-outage history known at t, district context, grid quality, device noise, calendar, coverage) + `truncation_check` |
| `splits.py` | 9 | ✅ `split` (train/val/test, 24 h embargo), `site_fold` (stable md5) for grouped CV |
| `run.py` | 9 | ✅ `features` stage: features + splits → `processed/features_v1.parquet` + `.meta.json` + `docs/data_dictionary.md` |

## Contract for C and D: `features_vN.parquet`

| Column | Meaning |
|---|---|
| `site_id`, `district`, `experimental_group` | IDs and fairness groups (no household/business column exists) |
| `cutoff_ts` | prediction time t |
| `split` | `train` / `val` / `test` |
| `site_fold` | 0..4, stable per site, for grouped cross-validation |
| `coverage_frac` | past-7-day data coverage (fairness group: coverage band) |
| `y` | target |
| `f_*` | **model inputs**: everything starting with `f_` and nothing else |

## Leakage rules (tested in `tests/test_leakage.py`)

1. A feature at t uses only hourly rows that ended by t.
2. Outage history uses the moment an outage *became* long (start + X), which is known in real time, not
   its final end.
3. Scalers and encoders are fit on the train split only (C).
4. Label windows never cross a split boundary (24h embargo).
5. **Truncation test:** recompute features with all data after t deleted → the row at t must not change.

## How to run (once built)

```bash
python -m outage.pipeline labels     # step 7: frozen labels (1 s)
python -m outage.pipeline features   # steps 8-9: features, truncation check, splits → features_v1.parquet (~10 s)
```

## Design questions to settle together

- [x] Step 7: unit = site, X = 60, H = 24 h, 06:00 (D-006, frozen v1)
- [x] Step 7: coverage < 80 % dropped; censoring rule (D-012, docs/label_definition.md)
- [x] Step 8: 6 / 24 / 168 h; signals from EDA (docs/eda_findings.md)
- [~] Step 9: provisional split 2019-01→2020-04 / 2020-05→08 / 2020-09→12 (D-007, A + C to confirm)

## Tasks (execution plan)

- [ ] Frozen label column; class balance shared
- [ ] Features: lagged outage counts, rolling voltage mean/min, sag counts, frequency variance, hour/day/season, district
- [ ] Unit tests proving every feature at t uses only data up to t
- [ ] `features_v1.parquet` + data dictionary handed to C (tell C the path and version)

## Definition of done

- All leakage, label and split tests pass.
- `.meta.json` shows rows and positive rate per split.
- C can train a logistic regression from `features_v1.parquet` without asking B anything.
