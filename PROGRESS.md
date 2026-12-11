# Progress board

Update at every **20:00 checkpoint**. One line per task; tick it when its handoff is delivered, not
when the code "almost works". Legend: ⬜ not started · 🟨 in progress · ✅ done · ⛔ blocked (say why)

_Last updated: 2026-12-10 23:30 by C (C rows and C handoffs only)_

## Blockers and decisions needed

| Date | Item | Who decides | Status |
|---|---|---|---|
| 2026-12-09 | Raw data layout on Drive inspected (G:/My Drive/nlinedata, one CSV per day) | B | ✅ |
| 2026-12-09 | 2021-2023 data | A + B | ✅ A ingested 2021-2023 (1,095 days, same fingerprint) and added 46 missing 2018-2020 days to Drive; B rebuilt steps 4-9 → `features_v2` (10 Dec) |
| 2026-12-09 | Label definition D-006: **site** level, X = 60 min, 24 h from 06:00 (evidence/step04_events). A and C to confirm; 2018 handling decided in step 6 | A + B + C | 🟨 accepted by B; re-checked on 2018-2023 (8.5 % positive, stable by year); used in A's problem formulation |
| 2026-12-09 | Briefing for A, C, D: docs/team_notes/2026-12-09_B_to_A_C_D.md (answers needed before step 7) | A, C, D | 🟨 sent |
| | Alert budget for sites | A | ✅ **10/day** (D-013): `params.yaml decision.alert_budget_per_day` = 10 (PR #8) |
| 2026-12-10 | Split dates (D-007) | team | ✅ final: train 2019-2021, validate 2022, test 2023, 24 h embargo (`features_v2`) |
| | Censored-outage rule for labels (step 7) | A + C | ⬜ |
| | Instructor approval of proposal | A | ⬜ |
| 2026-12-10 | Firmware-26 devices stop reporting during outages: 25 Achimota sites in 2019 (A, QC-09) → censored outages in train. Decide: flag, exclude, or limitation only | A + B + C | ⬜ |
| 2026-12-10 | Branches `a/quality-checks`, `c/models-baselines`, `d/streamlit-app` reviewed by B | B | ✅ merged into `main` (`54a79cf`) |
| 2026-12-10 | All models must be retrained and re-tuned on `features_v2` (v1 results not comparable); 2023 test split untouched so far | C | ✅ classical models + baselines retrained on v2 (PR #12); test 2023 still untouched. DL notebooks still on v1 |
| 2026-12-10 | Six districts tiny in training (Swedru 13 rows … Dodowa 613); coverage rule drops 74 % of Swedru site-days | D | ⬜ group or flag in fairness results |

## Key handoffs (where plans break)

| From → To | What | Due | Status |
|---|---|---|---|
| B → C | Hourly table + frozen label | Mon 7 Dec 21:00 | ✅ 9 Dec (site × hour panel, labels v1) |
| B → C | `features_v1.parquet` + data dictionary | Tue 8 Dec 18:00 | ✅ 9 Dec (split provisional) |
| B → C, D | `features_v2.parquet` (2019-2023, final splits) + data dictionary | Thu 10 Dec | ✅ 10 Dec (414,865 rows; truncation test PASS) |
| C → D | Baseline predictions (fairness code testing) | Tue 8 Dec 18:00 | ✅ 10 Dec: `ics553/models/predictions_{baseline,logreg,rf,lgbm}_v2.parquet` (train + val; D's schema) |
| C → D | Final model files + predictions | Wed 9 Dec 16:00 | 🟨 v2 model files on Drive (`{logreg,rf,lgbm}_v2_seed42.joblib`); test predictions after the final model is chosen |
| C → A | Figures + results table | Wed 9 Dec 18:00 | 🟨 v2 validation figures + tables in PR #12 (`report/figures/models`, `report/tables/models`, incl. `cost_sensitivity_v2.csv`); test table at the final run |
| B, C, D → A | Report sections for assembly | Thu 10 Dec 12:00 | 🟨 C: `report/draft/C_methods_results.md` v0.2 (v2 numbers; PR #12); C to rewrite in own words |
| All → D | Contribution statements + AI-log entries | Thu 10 Dec 16:00 | ⬜ |

## A · Problem lead → [report/README.md](report/README.md)

- ✅ Data quality checks on dropped columns (firmware, SD card, signal) + QC log; finding: firmware 26 hides outages (merged 10 Dec)
- ✅ 2021-2023 ingest (1,095 days, 758M readings) + 46 missing 2018-2020 days added to Drive (10 Dec)
- 🟨 Problem formulation + cost matrix draft (`report/draft/A_problem_formulation.md`, alert budget 10/day); v2 numbers in PR #11
- ✅ Site geography (QC-10) + site location reference table (QC-11): `src/outage/site_locations.py`, output on Drive only, D-009 unchanged (PR #8)
- ✅ Firmware-26 sensitivity check (QC-12): no effect on validation performance; recommend keeping the rows (PR #11)
- 🟨 Related work (`knowledge/literature/related_work.md`)
- ⬜ Instructor email + approval record
- ⬜ Label meeting (with B, C) → `docs/label_definition.md`
- ⬜ Intro, Related Work, Problem Formulation drafts
- 🟨 Logistic regression derivation drafted (PR #11), C to check
- 🟨 Limitations drafted (PR #11); ⬜ Results/Discussion
- ⬜ Full report assembly · slides 1 & 6 · dry run · submission

## B · Data lead → [src/outage/data/README.md](src/outage/data/README.md)

- ✅ Step 1 Setup (config, paths, I/O, CLI): `python -m outage.pipeline check` passes
- ✅ Step 2 Ingest: 2018-2020 915/915 days (incl. 46 added 10 Dec), 150.6M readings; + A's 2021-2023 (1,095 days, 758M) copied and verified against its manifest
- ✅ Step 3 Clean: rules R1-R8 (D-011), 9 tests, report over 869 days (evidence/step03_clean/)
- ✅ Step 4 Outage events (v2): 99,009 events, 445 sites; memory-safe for 2018-2023 (evidence/step04_events/2026-12-10_site_events.md)
- ✅ Step 5 Site × hour panel (v2): 13.1M rows, 447 sites, 21 districts; matches step 4 exactly (evidence/step05_hourly/2026-12-10_site_hourly.md)
- ✅ Step 6 EDA (v2): tables, figures, eda_summary.md; eda_findings.md rewritten for v2 (D-012 re-checked; seasonality; voltage shift) → B to edit in own words
- ✅ Step 7 Labels (definition v1) on 2019-2023: 416,273 site-days, 8.5 % positive
- ✅ Step 8 Features: 31 `f_*` columns, 6 leakage tests + truncation check on 200 real rows PASS (evidence/step08_features/)
- ✅ Step 9 Splits **final** (train 2019-21 / val 2022 / test 2023) + **`features_v2.parquet`** on Drive (414,865 rows) + data dictionary; Drive README updated (`bb75632`)
- ✅ `features_v1.meta.json` restored on Drive (values unchanged) + `ics553/processed/README.md` (version history); `ics553/models/` created (10 Dec)
- ✅ Windows setup fixes + README troubleshooting (`cab4d39`, 10 Dec)
- ⬜ `data/README.md`, pinned `requirements.txt`, Datasheet, clean-machine test, README final, slide 2, v1.0 tag
- ⬜ B report section: update `report/draft/B_data_pipeline_technical_report.md` to v2 numbers

## C · Modelling lead → [src/outage/models/README.md](src/outage/models/README.md)

- ✅ Metrics (PR-AUC, recall/precision@budget, ECE), day-block bootstrap + paired diff, 2 persistence baselines, tests (merged 10 Dec)
- ✅ Persistence + logistic regression on validation (v2; PR #12): all 3 models beat 7-day persistence on val 2022 (recall@10 0.109-0.112 vs 0.098, paired CIs > 0; selection-biased, final claim on test)
- ✅ Random forest + LightGBM (tuned on validation only; v2; PR #12)
- ✅ Review fixes from A on #4/#5/#10 (voltage log-transform bug, select_by, NaN handling, RF importance names, …; PR #12)
- ✅ Cost sensitivity 5:1/10:1/20:1 (`cost_sensitivity_v2.csv`) + learning curve, little vs more data (`learning_curve_v2.csv`)
- 🟨 GRU / MLP / LSTM / 1D-CNN + Chronos: rerun on v2 by 1realMicheal (`GridWatch_V2_Master_Experiments (1).ipynb`, 10 Dec; budget 10 % of sites, test opened = exploratory); rerun on v2 and score with `outage.evaluation.metrics` for one table (note in `docs/team_notes/2026-12-10_C_results_table.md`)
- ✅ Decision tree derivation (Appendix C1) · 🟨 check A's LR derivation (PR #11)
- ⬜ Wednesday 12:00 gate: foundation model go/no-go (Chronos kept as exploratory extension?)
- 🟨 v2 predictions + model files on Drive for D; final test predictions after model choice
- ✅ Diagnostics (PR, calibration, CIs, error analysis by district/month, permutation importance) · Methods/Results v0.2 · slide 3 (v2) — all in PR #12; SHAP not done (permutation importance used instead)
- ⬜ Final run on test 2023, once, after the team agrees the final model

## D · Ethics & communication lead → [src/outage/fairness/README.md](src/outage/fairness/README.md) · [app/README.md](app/README.md)

- ⬜ Report skeleton, AI-use log, slide template
- ✅ Fairness plan (groups: district, study group, coverage band; metrics under the city-wide list) (A for D, 11 Dec)
- ✅ Streamlit app: district/date risk view, explanation, limitations, user explainer, demo script (merged 10 Dec); shows real predictions once `predictions_vN.parquet` is in `ics553/models`
- ✅ Fairness code (`python -m outage.fairness.run`, 8 tests) · Model Card draft v1 · regulatory mapping (paper VII-E) (A for D, 11 Dec; D to check)
- ✅ Proxy analysis (`report/tables/fairness/proxy_checks.csv`; income proxy not testable with these data)
- ✅ Disaggregated 2023 results + one mitigation (recent-outage district quota; not adopted, trade-off reported)
- ⬜ App connected to real model · Model Card final (draft v1 done)
- ⬜ Ethics section · user explainer · AI declaration · full deck · dry run
