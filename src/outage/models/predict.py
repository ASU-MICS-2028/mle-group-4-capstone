"""Write predictions_vN.parquet for D: sensor_id, district, cutoff_ts, split, y, score, model, seed.
"""
from __future__ import annotations


def predict(model_name: str, params: dict):
    """Score val and test rows and write the predictions file.

    TODO(C).
    """
    raise NotImplementedError
