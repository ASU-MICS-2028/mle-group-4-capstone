# `evidence/`: the proof behind our decisions and claims

Every decision in [`knowledge/decisions/`](../knowledge/decisions/) and every data claim in the report should point
to a file here. Evidence = the **saved output of a command**, with the command that produced it, so anyone can
re-run it and get the same numbers.

## Rules

1. **Aggregates only:** counts, rates, ranges, distributions, figures. **Never** data rows, device/respondent IDs or
   coordinates (licence + privacy). Everything here is therefore safe to commit and to show in slides.
2. **Record the command** at the top of each file (the `--save` options do this automatically).
3. **Never edit evidence by hand.** If something changes, re-run and save a new dated file; keep the old one.
4. **Name files** `YYYY-MM-DD_<what>_<detail>.<ext>` inside the folder of the step that produced them.
5. **Add a line to the index below** and link the evidence from the decision or note it supports.

## Folders

| Folder | Produced by |
|---|---|
| `step00_data_access/` | Data inventory and housekeeping on Drive |
| `step02_ingest/` | `python -m outage.data.inspect FILE --save`, ingest manifests |
| `step03_clean/` … `step09_splits/` | Quality reports, EDA tables/figures, label sensitivity, leakage tests (created as we go) |

## Index

| Date | File | What it shows | Supports |
|---|---|---|---|
| 2026-12-09 | [step00_data_access/2026-12-09_drive_inventory.md](step00_data_access/2026-12-09_drive_inventory.md) | Raw file counts/sizes per year; 1,247 duplicate copies removed from `2020/`; Drive's 2021 folder partial | D-004, D-008 |
| 2026-12-09 | [step02_ingest/2026-12-09_inspect_2019-06-15.txt](step02_ingest/2026-12-09_inspect_2019-06-15.txt) | Columns, types, IDs (2 devices per site), cadence ~1.5 min, value ranges, devices at a site disagree on power in ~98% of unpowered windows | D-009, D-010, label meeting (D-006) |
| 2026-12-09 | [step02_ingest/2026-12-09_inspect_2020-10-14.txt](step02_ingest/2026-12-09_inspect_2020-10-14.txt) | Same checks on a 2020 day: cadence 2.0 min, 5 districts, `receive_time` type changes, ~94% disagreement | D-009, D-010, D-006 |
| 2026-12-09 | [step02_ingest/2026-12-09_ingest_trial_3_days.md](step02_ingest/2026-12-09_ingest_trial_3_days.md) | 869 files planned; `(1)` duplicate excluded; ~25× size reduction; Drive download is the bottleneck | D-008, D-010 |
| 2026-12-09 | [step03_clean/2026-12-09_clean_report.md](step03_clean/2026-12-09_clean_report.md) | Values changed by each cleaning rule, per year: 0.011 % voltages nulled, 0.25 % frequencies nulled, 0.08 % power conflicts flagged (1.9 % in 2018), no duplicates | D-011 |
| 2026-12-09 | [step09_splits/2026-12-09_features_v1.md](step09_splits/2026-12-09_features_v1.md) | features_v1 handoff: 53,445 rows (train 25,482 / val 12,869 / test 15,094; 9.3 / 7.5 / 8.1 % positive), provisional split, per-district counts | D-007 (provisional), handoff to C and D |
| 2026-12-09 | [step08_features/2026-12-09_features_v1.md](step08_features/2026-12-09_features_v1.md) | 31 features for 53,771 site-days; **truncation test PASS on 200 random rows** (no value changes when future data is deleted); feature means on positive vs negative days; leakage-safe persistence 17.6 % vs 7.7 % | Leakage rules, step 8 done, C's feature list |
| 2026-12-09 | [step07_labels/2026-12-09_labels_v1.md](step07_labels/2026-12-09_labels_v1.md) | Frozen labels v1: 53,771 labelled site-days, 4,564 positives (9.8 % in 2019, 7.9 % in 2020); share kept by district 54-77 %; 0.1 % dropped as censored | Label freeze (docs/label_definition.md), D's dropped-rows check |
| 2026-12-09 | [step06_eda/2026-12-09_eda_summary.md](step06_eda/2026-12-09_eda_summary.md) | EDA on the real label: 2018 has 134 labelled site-days and 0 outages; coverage rule keeps 44 % (2019) / 67 % (2020) of site-days; X = 60 → 9.8 % / 7.9 % positive; lockdown halves the rate; yesterday's outage doubles today's risk (17 % vs 7.5 %); district outage activity and frequency variability are the strongest past-24 h signals (lift ~1.8) | 2018 decision, coverage threshold, X (D-006), step 8 features, D's groups |
| 2026-12-09 | [step05_hourly/2026-12-09_site_hourly.md](step05_hourly/2026-12-09_site_hourly.md) | Site × hour panel: 2.23M rows, 197 sites; matches step 4 slot counts exactly; 26 % of 2020 site-hours (44 % in 2019) have unknown outage state (< 2 devices); site off 1.9 % of the time vs any device off 15 % | Step 5; step 7 coverage rule |
| 2026-12-09 | [step04_events/2026-12-09_site_events.md](step04_events/2026-12-09_site_events.md) | Step 4 full run: 14,727 site events from 16.8M site-slots; reproduces the comparison (8.3 % positive at X = 60); 13-15 % of events >= 60 min end at a data gap (censored); outages peak 09-11 h and 18-20 h | D-006, step 7 censoring rule |
| 2026-12-09 | [step04_events/2026-12-09_outage_definitions.md](step04_events/2026-12-09_outage_definitions.md) | Device vs site vs area outage definitions over 2018–2020: events, durations, positive rate for X = 15–240 min, by year and district; background share of devices unpowered | D-006 (label definition) |
| 2026-12-09 | [step03_clean/2026-12-09_profile_all.txt](step03_clean/2026-12-09_profile_all.txt) | Voltage/frequency/battery ranges for powered vs unpowered readings over all 146.5M readings; flag-vs-voltage contradictions by year | Step 3 cleaning rules (D-011) |
| 2026-12-09 | [step02_ingest/2026-12-09_ingest_full_run_2018_2020.md](step02_ingest/2026-12-09_ingest_full_run_2018_2020.md) | 869/869 days, 146.5M readings, 1.3 GB; no parse/duplicate issues; 851 devices, 197 sites, 5 districts; 2018 unpowered share only 0.1%; network grows over time | Step 2 done; D-006, D-007, fairness groups |
