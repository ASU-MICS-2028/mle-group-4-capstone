"""PR-AUC, recall at alert budget, F1 at threshold, calibration error.
"""
from __future__ import annotations


def pr_auc(y_true, scores) -> float:
    """Area under the precision-recall curve.

    TODO(C).
    """
    raise NotImplementedError


def recall_at_budget(df, alerts_per_day: int) -> float:
    """Recall when only the top-k scores per day are alerted.

    TODO(C).
    """
    raise NotImplementedError


def expected_calibration_error(y_true, probs, n_bins: int = 10) -> float:
    """Calibration error.

    TODO(C).
    """
    raise NotImplementedError
