# AI-use log

Everyone appends a row **every time** an AI tool is used. D compiles this into the declaration
(report, slides, repo). Never paste GridWatch data or personal data into an AI tool.

| Date | Member | Tool | Purpose | What I checked / changed myself |
|---|---|---|---|---|
| 2026-12-09 | B | Claude Code | Drafted report/draft/B_data_pipeline_technical_report.md from existing evidence files | To review numbers and write the marked paragraphs (findings, contribution) myself |
| 2026-12-09 | B | Claude Code | Step 9: split + site_fold code, features_v1 writer, generated data dictionary, split tests | Approved the provisional split; checked no personal columns in the handoff file |
| 2026-12-10 | C | Claude Code | Explained the decision tree / Gini derivation step by step; drafted Appendix C1 with a worked example from training data (`gini_worked_example_v1.csv`, `gini_split_table` + hand-checked test) | Followed the explanation; to re-derive G = 2p(1-p) and the Jensen proof by hand and rewrite the appendix before submission |
| 2026-12-10 | C | Claude Code | Drafted report sections Methods + Results and Diagnostics (`report/draft/C_methods_results.md`) from the generated tables; added train/val gap table | Draft marked as AI-assisted; C to check every number against `report/tables/models/` and rewrite in own words before submission |
| 2026-12-10 | C | Claude Code | Diagnostics on validation: PR curves, recall vs alerts/day, calibration, recall by district and month, permutation importance; per-row alert helper; 2 tests. Claude viewed the generated figures (aggregates only) to fix layout | Asked for the diagnostics and a beginner explanation of the findings; to confirm before merge |
| 2026-12-10 | C | Claude Code | Random forest + LightGBM (shared grid format in params.yaml), validation comparison table with paired bootstrap vs persistence, overfitting check (train vs val PR-AUC), 4 synthetic-data tests | Asked for the models; was told the result (no model beats persistence; LightGBM 0.51 train vs 0.13 val) and why; to confirm the explanation before the PR is merged |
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

> We used [tool(s)] for [purpose(s)]. All design decisions, analysis and writing were reviewed and owned by
> the team. No private or personal data were uploaded to any AI tool.
