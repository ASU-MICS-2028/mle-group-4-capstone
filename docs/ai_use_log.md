# AI-use log

Everyone appends a row **every time** an AI tool is used. D compiles this into the declaration
(report, slides, repo). Never paste GridWatch data or personal data into an AI tool.

| Date | Member | Tool | Purpose | What I checked / changed myself |
|---|---|---|---|---|
| 2026-12-10 | _member_ | Claude Code | App on C's real predictions v2: loader combines per-model files, LightGBM default, sparse districts faded, demo days and real numbers in the demo script; 13 tests. Claude Code read the v2 prediction files (site IDs, districts, scores; no personal columns) to choose demo days | _member to fill: what you reviewed/checked_ |
| 2026-12-10 | _member_ | Claude Code | Streamlit app (UI + data layer, demo predictions, baseline-file support), 10 tests, user explainer, slide-5 demo script. To test, Claude Code read features_v1.parquet locally (derived, no personal columns) and ran C's persistence baseline into a scratch file; nothing was written to Drive | _member to fill: what you reviewed/checked_ |
| 2026-12-10 | A | Claude Code | Searched nLine's site, the MCC learning note and the economics literature for outage-cost evidence; drafted report §3 Problem Formulation and Cost Matrix (`report/draft/A_problem_formulation.md`) and added papers to `knowledge/literature/related_work.md`. No data shared | Chose the decision framing, the 10/day budget and the original split; kept 10:1 as a stated assumption with sensitivity check; to verify the [verify] citations myself |
| 2026-12-10 | A | Claude Code | Quality checks on dropped columns (firmware, SD card, signal) on a 288-day sample: `src/outage/eda/quality_checks.py`, `report/tables/quality/`, `evidence/step03_clean/2026-12-10_quality_checks.md`. Data processed locally; aggregates only in outputs | Chose which checks to run and the sample; to review the findings and decide the proposed actions with B and D |
| 2026-12-10 | A | Claude Code | Ran step 2 ingest for 2021-2023 (`--source local_2021_2023`, 1,095 days, 5.15 GB Parquet) on A's machine; no code changes | Approved the run; checked the manifest (no dropped rows, same ingest fingerprint as B's run) |
| 2026-12-10 | A | Claude Code | Compared Drive's 2019/2020 file lists with A's complete copy to find 46 missing raw days | Copied the missing files to Drive myself |
| 2026-12-07 | A | Claude Code | Downloaded the raw GridWatch CSVs (2018-2023) from nLine's public bucket and verified every file size; a few raw rows (incl. one line with respondent id and coordinates) were shown to the tool while inspecting the format | Requested the API key and chose the years; noted the raw-row exposure for the declaration |
| 2026-12-09 | B | Claude Code | Drafted report/draft/B_data_pipeline_technical_report.md from existing evidence files | To review numbers and write the marked paragraphs (findings, contribution) myself |
| 2026-12-09 | B | Claude Code | Step 9: split + site_fold code, features_v1 writer, generated data dictionary, split tests | Approved the provisional split; checked no personal columns in the handoff file |
| 2026-12-10 | C | Claude Code | Logistic regression pipeline (impute/log/scale/one-hot fitted on train), tuning on val, comparison with persistence (paired bootstrap), 6 synthetic-data tests | Asked for and read a step-by-step explanation of the model and every code file; checked the result is reported honestly (no clear gain over persistence) and that test data was not used; A reviews the PR |
| 2026-12-10 | C | Claude Code | Evaluation metrics (PR-AUC, recall/precision at budget with tie handling, F1, ECE), day-level bootstrap CIs incl. paired model differences, persistence baselines, 16 hand-checked tests | Chose the scope (metrics + persistence first); reviewed the design choices in PR #2 (tie rule at the budget, day-level bootstrap); full test suite rerun on the Python 3.12 venv (78 passed); A reviews the PR |
| 2026-12-09 | B | Claude Code | Step 8: feature builder (31 features), truncation-based leakage check, 6 leakage tests, evidence | Approved the feature list and the safe persistence rule; checked the truncation test passes on real data |
| 2026-12-09 | B | Claude Code | Step 7: `labels` stage, LABELS schema, freeze record, label evidence; drafted docs/eda_findings.md for B to rewrite | Made the decisions (2018 out, coverage 80 %, feature list); approved the label freeze |
| 2026-12-09 | B | Claude Code | Step 6: label function (draft for step 7), EDA tables/figures/summary, 8 label tests | Chose the signal cut-off (before 2020-04-01) to avoid test-period peeking; reviewing tables and writing the Findings myself |
| 2026-12-09 | B | Claude Code | Step 5: site × hour panel (aggregate.py), `process` stage, 6 tests, evidence; briefing note for A, C, D | Approved the design (keep single-device hours); checked panel totals match step 4; reviewed the briefing |
| 2026-12-09 | B | Claude Code | Step 4: events.py (site-level events, censoring flags), `events` pipeline stage, 11 tests, evidence report | Approved the design and the censoring choice; checked the full run reproduces the comparison numbers |
| 2026-12-09 | B | Claude Code | Step 4: tool comparing outage definitions (device / site / area) on the cleaned data; aggregates-only evidence report; drafted D-006 | Chose site level and X = 60 from the evidence; A and C to confirm |
| 2026-12-09 | B | Claude Code | Proposed pipeline design and repository scaffold (folders, READMEs, function stubs) | Reviewed the design and structure; implementation to be done step by step |
| 2026-12-09 | B | Claude Code | Step 3: value profile of all readings (aggregates only), cleaning code, tests, per-rule report | Chose rules R1-R8 from the profile (keep low voltage, flag conflicts); reviewed report |
| 2026-12-09 | B | Claude Code | Step 1 setup and step 2 ingestion code + tests; raw-file inspection tool (aggregates only); 3-day ingest trial | Decided columns kept, both IDs, per-day storage, years per source; reviewed evidence files |
| 2026-12-09 | B | Claude Code | Inspected Drive data layout (file names, sizes, CSV header only, no data rows) and deleted duplicate 2018/2019 files from the 2020 folder at B's request | Deletion only where an identical-size original existed; files recoverable from Drive Trash for 30 days |

## Declaration text (final)

> We used Claude Code (Anthropic) to help write and test code for the data pipeline, exploratory analysis,
> labels, features, models, evaluation and the Streamlit app, and to draft documentation. All design
> decisions, analysis and writing were reviewed and owned by the team; every use is listed in the AI-use log.
> The data files we shared never contained personal data (respondent IDs and coordinates are removed at
> ingestion). On one occasion (7 Dec), while inspecting the raw file format, a few raw GridWatch rows,
> including one line with a respondent ID and location coordinates, were shown to the AI tool. This is
> recorded in the AI-use log; no other personal data was shared with any AI tool.
