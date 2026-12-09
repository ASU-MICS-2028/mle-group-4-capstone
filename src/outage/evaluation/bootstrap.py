"""Bootstrap confidence intervals (resample days, not rows).
"""
from __future__ import annotations


def bootstrap_ci(df, metric_fn, n: int = 1000, seed: int = 42) -> tuple:
    """Return (point, low, high).

    TODO(C).
    """
    raise NotImplementedError
