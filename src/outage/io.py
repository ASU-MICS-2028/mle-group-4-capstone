"""Versioned artefact I/O.

Every Parquet file the pipeline writes gets a sibling `.meta.json` saying
what produced it, so anyone can answer "which settings/code made this file?":

    features_v1.parquet
    features_v1.meta.json   {"rows": ..., "params_hash": ..., "git_commit": ..., ...}
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .config import REPO_ROOT, params_hash


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or "no-git"
    except Exception:
        return "no-git"


def write_parquet(df, path: Path) -> None:
    """Write a pandas or polars DataFrame, creating folders as needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if type(df).__module__.startswith("polars"):
        df.write_parquet(path)
    else:
        df.to_parquet(path, index=False)


def write_artifact(df, path: Path, params: dict, schema: Mapping[str, str] | None = None,
                   extra: dict[str, Any] | None = None) -> dict:
    """Validate against `schema` (if given), write Parquet and `.meta.json`; return the metadata."""
    path = Path(path)
    if schema is not None:
        from .schemas import validate

        validate(df, schema, path.stem)
    write_parquet(df, path)
    return write_meta(path, int(df.shape[0]), list(df.columns), params, extra)


def write_meta(path: Path, rows: int, columns: list[str], params: dict,
               extra: dict[str, Any] | None = None) -> dict:
    """Write the `.meta.json` sibling of `path` (used directly when the Parquet was streamed to disk)."""
    path = Path(path)
    meta = {
        "file": path.name,
        "rows": rows,
        "columns": columns,
        "params_hash": params_hash(params),
        "git_commit": git_commit(),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **(extra or {}),
    }
    path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
    return meta


def read_meta(path: Path) -> dict:
    return json.loads(Path(path).with_suffix(".meta.json").read_text(encoding="utf-8"))
