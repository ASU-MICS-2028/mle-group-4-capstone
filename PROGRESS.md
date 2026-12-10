# Progress board

Update at every **20:00 checkpoint**. One line per task; tick it when its handoff is delivered, not
when the code "almost works". Legend: ⬜ not started · 🟨 in progress · ✅ done · ⛔ blocked (say why)

_Last updated: 2026-12-10 by B; A's rows updated 2026-12-10 by A_

## Blockers and decisions needed

| Date | Item | Who decides | Status |
|---|---|---|---|
| 2026-12-09 | Raw data layout on Drive inspected (G:/My Drive/nlinedata, one CSV per day) | B | ✅ |
| 2026-12-09 | 2021-2023 data upload to Drive still in progress; split dates wait for it | B | ✅ 10 Dec: A ingested 2021-2023 as `local_2021_2023` (same fingerprint `4c8c168c0ec3`) and uploaded it to `ics553/ingested_2021_2023/`; rebuild steps in docs/team_notes/2026-12-10_A_to_B.md |
| 2026-12-09 | Label definition D-006: **site** level, X = 60 min, 24 h from 06:00 (evidence/step04_events). A and C to confirm; 2018 handling decided in step 6 | A + B + C | 🟨 accepted by B |
| 2026-12-09 | Briefing for A, C, D: docs/team_notes/2026-12-09_B_to_A_C_D.md (answers needed before step 7) | A, C, D | 🟨 sent |
| | Alert budget for sites (~194 sites, ~15 positive/day): current 20/day is too generous | A | ✅ 10 Dec: **10/day** (D-013, params.yaml) |
| | Split (D-007): 2021-2023 has arrived, so confirm the original split (train ≤ 2021, validate 2022, test 2023) instead of the fallback | A + C | ✅ A 10 Dec: **original split, no fallback**; waits for features v2; C to confirm (params.yaml) |
| | Censored-outage rule for labels (step 7) | A + C | ⬜ |
| | Instructor approval of proposal | A | ⬜ |
| 2026-12-10 | Firmware-26 devices stop reporting during outages: 25 Achimota sites in 2019 (A, QC-09) → censored outages in train. Decide: flag, exclude, or limitation only | A + B + C | ⬜ |
| 2026-12-10 | Branches `a/quality-checks`, `c/models-baselines`, `d/streamlit-app` reviewed by B: tests pass, no conflicts between them; ready to merge | owners | 🟨 |

## Key handoffs (where plans break)

| From → To | What | Due | Status |
|---|---|---|---|
| B → C | Hourly table + frozen label | Mon 7 Dec 21:00 | ✅ 9 Dec (site × hour panel, labels v1) |
| B → C | `features_v1.parquet` + data dictionary | Tue 8 Dec 18:00 | ✅ 9 Dec (split provisional) |
| C → D | Baseline predictions (fairness code testing) | Tue 8 Dec 18:00 | 🟨 persistence baselines coded (`c/models-baselines`); predictions file not yet on Drive |
| C → D | Final model files + predictions | Wed 9 Dec 16:00 | ⬜ |
| C → A | Figures + results table | Wed 9 Dec 18:00 | ⬜ |
| B, C, D → A | Report sections for assembly | Thu 10 Dec 12:00 | ⬜ |
| All → D | Contribution statements + AI-log entries | Thu 10 Dec 16:00 | ⬜ |

## A · Problem lead → [report/README.md](report/README.md)

- ✅ Data quality checks on dropped columns (firmware, SD card, signal) + QC log; finding: firmware 26 hides outages (merged 10 Dec)
- ✅ Raw data 2018-2023 downloaded and size-checked against nLine's bucket (QC-03); 46 missing days copied to Drive (QC-04)
- ✅ 2021-2023 ingest run and uploaded to Drive (QC-05)
- ✅ Site geography (QC-10) and site location reference table (QC-11): `src/outage/site_locations.py`; output on Drive only, not in the pipeline, D-009 unchanged
- 🟨 Rebuild briefing for B: docs/team_notes/2026-12-10_A_to_B.md
- ⬜ Instructor email + approval record
- ⬜ Label meeting (with B, C) → `docs/label_definition.md`: confirm D-006 (site, X = 60) and the censored-outage rule
- ⬜ Problem statement + cost matrix + alert budget
- ⬜ Related work table (5 papers) → `knowledge/literature/related_work.md`
- ⬜ Intro, Related Work, Problem Formulation drafts
- ⬜ Logistic regression derivation (checked by C)
- ⬜ Results/Discussion/Limitations drafts
- ⬜ Full report assembly · slides 1 & 6 · dry run · submission
- ⬜ Limitations: firmware 26 (QC-06), gaps cluster at outages (QC-07), sites placed near planned transformers (QC-10)
- ⬜ README framing: "per site" instead of "per sensor"; no feeder IDs in the data
- ⬜ Tell D about the raw-row exposure noted in the AI-use log (declaration wording)
- ⬜ Rotate the nLine API key shared in an AI chat (not needed: the bucket is public)

## B · Data lead → [src/outage/data/README.md](src/outage/data/README.md)

- ✅ Step 1 Setup (config, paths, I/O, CLI): `python -m outage.pipeline check` passes
- ✅ Step 2 Ingest: 869/869 days, 146.5M readings, 1.3 GB Parquet (evidence/step02_ingest/2026-12-09_ingest_full_run_2018_2020.md)
- ✅ Step 3 Clean: rules R1-R8 (D-011), 9 tests, report over 869 days (evidence/step03_clean/)
- ✅ Step 4 Outage events: D-006 site level; 14,727 events in `interim/events/`, 11 tests (evidence/step04_events/)
- ✅ Step 5 Site × hour panel: 2.23M rows in `interim/hourly/site_hourly.parquet`, 6 tests, matches step 4 (evidence/step05_hourly/)
- ✅ Step 6 EDA: 13 tables, 5 figures, docs/eda_summary.md + eda_findings.md; D-012 (2018 out of labels, coverage 80 %, feature list)
- ✅ Step 7 Labels frozen v1: 53,771 rows, 8.5 % positive (`labels` stage, 10 tests, evidence/step07_labels/)
- ✅ Step 8 Features: 31 `f_*` columns, 6 leakage tests + truncation check on 200 real rows PASS (evidence/step08_features/)
- ✅ Step 9 Splits (provisional, D-007) + `features_v1.parquet` on Drive + `docs/data_dictionary.md` (evidence/step09_splits/)
- ✅ `features_v1.meta.json` restored on Drive (values unchanged) + `ics553/processed/README.md` (version history); `ics553/models/` created (10 Dec)
- ✅ Windows setup fixes + README troubleshooting (`cab4d39`, 10 Dec)
- 🟨 2021-2023 ingest: shareable prompt written; waiting for the data holder
- ⬜ `data/README.md`, pinned `requirements.txt`, Datasheet, clean-machine test, README final, slide 2, v1.0 tag

## C · Modelling lead → [src/outage/models/README.md](src/outage/models/README.md)

- 🟨 Metrics (PR-AUC, recall/precision@budget with fair tie-breaking, ECE), day-block bootstrap + paired diff, 2 persistence baselines, tests (`c/models-baselines`, 10 Dec, not merged). Val check by B: persistence PR-AUC 0.083 (`prev_day`) / 0.125 (`recent`) vs 0.075 base rate; recall@10 = 0.14 / 0.20
- ⬜ Persistence + logistic regression on validation
- ⬜ Random forest + LightGBM (tune on validation only)
- ⬜ GRU (weighted loss, early stopping) · 3-5 seeds
- ⬜ Decision tree derivation; check LR derivation
- ⬜ Wednesday 12:00 gate: foundation model go/no-go
- ⬜ Final models + `predictions_v1.parquet` to D
- ⬜ Diagnostics (PR, calibration, CIs, error analysis, SHAP) · Methods/Results · slide 3

## D · Ethics & communication lead → [src/outage/fairness/README.md](src/outage/fairness/README.md) · [app/README.md](app/README.md)

- ⬜ Report skeleton, AI-use log, slide template
- ⬜ Fairness plan (groups, metrics, harms)
- 🟨 Streamlit app: district/date risk view, explanation, limitations; runs on labelled demo data until `predictions_vN.parquet` appears in `ics553/models` (`d/streamlit-app`, 10 Dec, not merged)
- ⬜ Fairness code on baseline predictions · Model Card draft · regulatory notes
- ⬜ Proxy analysis
- ⬜ Disaggregated results + one mitigation
- ⬜ App connected to real model · Model Card final
- ⬜ Ethics section · user explainer · AI declaration · full deck · dry run
