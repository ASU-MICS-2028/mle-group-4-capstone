# Method: metrics for a rare-event, budget-limited decision

**Main contributor:** C

| Metric | Why we use it |
|---|---|
| **PR-AUC** | Positives are rare; ROC-AUC looks good even when alerts are mostly wrong |
| **Recall at alert budget** | Crews can act on only k alerts per day: of real outages, how many fall in the top k? |
| **F1 at chosen threshold** | Single operating point for the confusion matrix |
| **Calibration (reliability curve, ECE)** | Planners read the score as a probability |
| **Bootstrap 95% CI** | Resample days, because rows on the same day are correlated; differences without CIs are not claims |

Baseline to beat: **persistence** (recent outage activity predicts tomorrow).
