# `models/`: baselines, classical models, GRU

**Owner:** C (Modelling lead) · **Reviewer:** A · **Status:** 🟨 in progress

## Input → Output

- **Reads:** `processed/features_vN.parquet` from B (columns: see [features README](../features/README.md)).
  Model inputs = columns starting with `f_`. Use `split` for train/val/test, `site_fold` for grouped CV.
  **Current:** `ics553/processed/features_v2.parquet` (414,865 site-days, 31 features; final split train
  2019-21 / val 2022 / test 2023).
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
| `predict.py` | Score the 2023 test split **once** with the saved models (locked: needs `--final`) |
| `compare.py` | Comparison, cost and train/val tables for every `predictions_*_vN.parquet` (`--split test` for the final table) |
| `learning_curve.py` | Same validation year, more or less training data |

Neural networks join the same table by saving their predictions in the schema above: see
[`docs/team_notes/2026-12-10_C_results_table.md`](../../../docs/team_notes/2026-12-10_C_results_table.md).

Metrics and diagnostics live in [`../evaluation/`](../evaluation/README.md).

## Rules

- Same split, metrics and seeds for every model; one comparison table.
- Tune on **validation only**. The test set is used **once**, for final numbers.
- Scalers/encoders fit on train only. 3-5 seeds for deep models.
- Report honestly if the GRU does not beat LightGBM.

## Tasks (execution plan)

- [ ] Repo, shared Colab, seed utility, metrics skeleton (Sun)
- [x] Persistence baselines `prev_day` and `recent` (`baselines.py`, tests: `tests/test_baselines.py`)
- [x] Logistic regression tuned on val (`python -m outage.models.train logreg`, tests: `tests/test_models.py`): v2 val PR-AUC 0.207 vs persistence 0.191, recall@10 +0.011 [+0.005, +0.018] (selection-biased; final claim on test)
- [ ] Temporal split check; PR-AUC and recall@budget on val (Mon 18:00)
- [x] Random forest + LightGBM tuned on val (`python -m outage.models.train rf|lgbm`); all models in one table: `python -m outage.models.compare` → `report/tables/models/val_comparison_v2.csv` (+ `cost_sensitivity_v2.csv`). All three beat persistence on val 2022 (RF PR-AUC 0.225, LightGBM 0.221); v1 results superseded
- [ ] GRU with weighted loss, early stopping (Tue 20:00)
- [ ] Decision tree (Gini) derivation; check A's logistic regression derivation (Tue 21:00)
- [ ] Wednesday 12:00 gate: foundation model go/no-go
- [ ] 3-5 seeds; final model files + predictions to D (Wed 16:00)
- [ ] Methods and Results sections; slide 3 (Thu)

## Definition of done

- One command or notebook regenerates every number in the results table.
- `predictions_vN.parquet` delivered to D on time.
