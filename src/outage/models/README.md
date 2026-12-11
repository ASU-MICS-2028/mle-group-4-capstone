# `models/`: baselines, classical models, GRU

**Owner:** C (Modelling lead) · **Reviewer:** A · **Status:** 🟨 in progress

## Input → Output

- **Reads:** `processed/features_vN.parquet` from B (columns: see [features README](../features/README.md)).
  Model inputs = columns starting with `f_`. Use `split` for train/val/test, `site_fold` for grouped CV.
  **Available now:** `ics553/processed/features_v1.parquet` (53,445 site-days, 31 features; split dates provisional).
  Read [`docs/data_dictionary.md`](../../../docs/data_dictionary.md) first.
- **Writes (Drive `models/`):** model files and `predictions_vN.parquet` for D with columns
  `site_id, district, cutoff_ts, split, y, score, model, seed`.

## Files

| File | Purpose |
|---|---|
| `baselines.py` | Persistence baseline (recent outage activity as the score) |
| `classical.py` | Logistic regression, random forest, LightGBM |
| `sequence.py` | GRU (optional 1D-CNN) on windows of hourly features |
| `train.py` | Train by model name with fixed seeds |
| `predict.py` | Score val/test → predictions file |

Metrics and diagnostics live in [`../evaluation/`](../evaluation/README.md).

## Rules

- Same split, metrics and seeds for every model; one comparison table.
- Tune on **validation only**. The test set is used **once**, for final numbers.
- Scalers/encoders fit on train only. 3-5 seeds for deep models.
- Report honestly if the GRU does not beat LightGBM.

## Tasks (execution plan)

- [ ] Repo, shared Colab, seed utility, metrics skeleton (Sun)
- [x] Persistence baselines `prev_day` and `recent` (`baselines.py`, tests: `tests/test_baselines.py`)
- [x] Logistic regression tuned on val (`python -m outage.models.train logreg`, tests: `tests/test_models.py`): val PR-AUC 0.129 vs persistence 0.125, no clear difference
- [ ] Temporal split check; PR-AUC and recall@budget on val (Mon 18:00)
- [x] Random forest + LightGBM tuned on val (`python -m outage.models.train rf|lgbm`); all models in one table: `python -m outage.models.compare` → `report/tables/models/val_comparison_v1.csv`. No model clearly beats persistence on val
- [ ] GRU with weighted loss, early stopping (Tue 20:00)
- [ ] Decision tree (Gini) derivation; check A's logistic regression derivation (Tue 21:00)
- [ ] Wednesday 12:00 gate: foundation model go/no-go
- [ ] 3-5 seeds; final model files + predictions to D (Wed 16:00)
- [ ] Methods and Results sections; slide 3 (Thu)

## Definition of done

- One command or notebook regenerates every number in the results table.
- `predictions_vN.parquet` delivered to D on time.
