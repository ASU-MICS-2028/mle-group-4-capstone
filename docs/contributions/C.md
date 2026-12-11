# Contribution statement: C (Modelling), Elise-Oyi

> *DRAFT prepared with AI assistance (Claude Code) from the PRs and the AI-use log. Rewrite in your own words
> and fill in the "What I learned" part yourself before submission. If the team settles roles differently
> (Henry's reviews address the modelling work to Michael), rename this file to match.*

## What I built

- **Evaluation code** used by every model (PR #2): PR-AUC, recall and precision at the daily alert budget
  (with a fair rule for ties), calibration error, the cost per day at 5:1 / 10:1 / 20:1, and confidence
  intervals that resample whole days, including paired model-vs-baseline differences.
- **Two persistence baselines** ("outage yesterday", "recent outages over 7 days"), the bar every model
  has to beat.
- **Logistic regression, random forest and LightGBM** (PRs #4, #5), each a single pipeline fitted on train
  only and tuned on validation only, retrained on `features_v2` (PR #12).
- **Diagnostics and figures** (PR #10): precision-recall curves, outages caught per alert budget,
  calibration, permutation importance, and errors by district and by month.
- **A learning-curve experiment** (PR #12): the same validation year with more or less training data, to
  test fairly whether more data was what helped.
- **Test-set tooling**: the locked final scoring script (`predict --final`) and one comparison table that
  any model, including the neural networks, can join (`docs/team_notes/2026-12-10_C_results_table.md`).
- **Report and slides**: Methods and Results (sections 4-5), Appendix C1 (decision-tree / Gini derivation
  with a worked example on our data), and slide 3.

## What I decided

- How models are compared: recall at the 10-alert budget as the decision metric, PR-AUC for the whole
  ranking, and day-level bootstrap intervals, because sites on the same day are not independent.
- To report the v1 result honestly as "no better than persistence", then explain the change on v2 with the
  learning curve rather than assume that more data was the reason.
- To keep the 2023 test set closed until the final model is agreed.

## What I reviewed and fixed

- Fixed all 14 items from A's reviews of PRs #4, #5 and #10. The most important was minimum-voltage columns
  wrongly log-transformed in logistic regression; another was the selection bias of comparing on the
  tuning year.
- Found and fixed two bugs of my own: the bootstrap merged a day drawn twice into one day; missing values
  broke the baseline. Each fix has a test (107 tests pass).
- Corrected wrong numbers and labels in my own draft and figures before they went to A.

## How I used AI

I used Claude Code to write and test the code and to draft the report text, from aggregate tables only
(details in the team's AI-use log (kept outside the repository)). I chose what to build and in which order. I asked for plain explanations
of every model and file and checked the results against the tables, and I posted the review replies myself.

## What I learned

*[Your own words, 3-5 sentences. For example: what surprised you in the results (the learning curve), what
you now understand about precision-recall vs accuracy, why a validation set used for tuning flatters the
model, or what you would do differently.]*
