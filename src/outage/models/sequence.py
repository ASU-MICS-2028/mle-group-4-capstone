"""GRU (optional 1D-CNN) over windows of hourly features; scalers fit on train only.
"""
from __future__ import annotations


def build_sequences(hourly, cutoffs, window_hours: int):
    """Return (X_seq, y) arrays for the sequence model.

    TODO(C).
    """
    raise NotImplementedError


def train_gru(X_train, y_train, X_val, y_val, params: dict, seed: int):
    """Weighted loss, early stopping on validation.

    TODO(C).
    """
    raise NotImplementedError
