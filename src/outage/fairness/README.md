# `fairness/`: disaggregated evaluation and mitigation

**Owner:** D (Ethics & communication lead) · **Reviewer:** B · **Status:** 🟡 built by A for D on 11 Dec 2026 (D to check)

Run: `python -m outage.fairness.run` (reads saved 2022/2023 predictions and the device-day tables; about 6 s).

## Input → Output

- **Reads:** `predictions_vN.parquet` (C) + group columns from `features_vN.parquet` (B):
  `district` (in the predictions); study group and coverage band from the device-day tables (2021-2022), since
  there is no household/business column.
- **Writes:** `report/tables/fairness/*.csv`, figures in `report/figures/fairness/`.

## Files

| File | Purpose |
|---|---|
| `groups.py` | Site groups: nLine study group, coverage (readings received / expected, 2021-2022), coverage band |
| `disaggregate.py` | Per-group numbers read off the one city-wide list: outage and alert shares, recall at the budget with day-bootstrap CI, precision, PR-AUC within group, mean score / outage rate |
| `mitigation.py` | Recent-outage district quota (r of k slots by districts' outages in the past 28 days), size chosen on 2022, trade-off on 2023 |
| `run.py` | Writes `report/tables/fairness/*.csv` (aggregates only, no site IDs) |

## Tasks (execution plan)

- [x] Fairness plan: groups, metrics, harm analysis outline (Mon 18:00)
- [x] Fairness code tested on baseline predictions (Tue 18:00)
- [x] Proxy analysis: does district / sensor density / participant type proxy for income? (Wed 12:00)
- [x] Disaggregated results on final models + one mitigation with trade-off (Wed 18:00)
- [x] Ethical and Fairness Review section (Thu 12:00)

## Definition of done

- Every fairness claim is backed by a numbers table.
- Model Card and Datasheet agree with each other and with the report.
