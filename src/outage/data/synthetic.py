"""Optional: fake GridWatch-shaped data so C and D can build before the real
data is ready. Never report results computed on synthetic data.
"""
from __future__ import annotations


def generate(params: dict, paths) -> dict:
    """Write synthetic raw files with the real raw column names.

    TODO(B, optional).
    """
    raise NotImplementedError
