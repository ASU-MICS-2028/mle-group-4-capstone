# `evaluation/`: metrics, uncertainty, diagnostics

**Owner:** C (Modelling lead) · **Reviewer:** A · **Also used by:** D (fairness metrics per group) · **Status:** 🟨 in progress

| File | Purpose |
|---|---|
| `metrics.py` | PR-AUC, recall at alert budget (`params.yaml → decision.alert_budget_per_day`), F1 at threshold, calibration error |
| `bootstrap.py` | Confidence intervals; resample **days** (rows on the same day are correlated) |
| `diagnostics.py` | PR and calibration curves, confusion matrix, error analysis, SHAP / permutation importance |

Figures go to `report/figures/models/` so A can use them directly.

## Tasks (execution plan)

- [x] Metrics: PR-AUC, recall/precision at budget, F1, ECE, `summary()` (tests: `tests/test_metrics.py`)
- [x] Day-level bootstrap CI + paired bootstrap for model differences
- [ ] PR curves, calibration (temperature scaling if needed), confusion matrix at chosen threshold
- [ ] Bootstrap CIs; error analysis (when does the model fail?); SHAP or permutation importance for LightGBM (Wed 20:00)

## Definition of done

- Every metric used in the report is a function here, tested on a tiny hand-checked example.
- D's fairness code calls these same functions per group.
