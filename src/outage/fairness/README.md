# `fairness/`: disaggregated evaluation and mitigation

**Owner:** D (Ethics & communication lead) · **Reviewer:** B · **Status:** ⬜ not started

## Input → Output

- **Reads:** `predictions_vN.parquet` (C) + group columns from `features_vN.parquet` (B):
  `district`, `participant_type`, `coverage_frac` (→ coverage band). Coverage tables from B's EDA.
- **Writes:** `report/tables/fairness/*.csv`, figures in `report/figures/fairness/`.

## Files

| File | Purpose |
|---|---|
| `groups.py` | Attach groups: district, household vs business, high vs low coverage |
| `disaggregate.py` | Per-group PR-AUC, recall at alert budget, false-positive rate, calibration (uses `evaluation/metrics.py`) |
| `mitigation.py` | One concrete mitigation (e.g. per-district thresholds, coverage-aware reweighting) + trade-off |

## Tasks (execution plan)

- [ ] Fairness plan: groups, metrics, harm analysis outline (Mon 18:00)
- [ ] Fairness code tested on baseline predictions (Tue 18:00)
- [ ] Proxy analysis: does district / sensor density / participant type proxy for income? (Wed 12:00)
- [ ] Disaggregated results on final models + one mitigation with trade-off (Wed 18:00)
- [ ] Ethical and Fairness Review section (Thu 12:00)

## Definition of done

- Every fairness claim is backed by a numbers table.
- Model Card and Datasheet agree with each other and with the report.
