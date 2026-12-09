"""Load params.yaml and resolve every path the pipeline uses.

All code gets settings from `load_params()` and folders from `get_paths()`,
so the same code runs on a laptop (values from .env) and on Colab (defaults).

    from outage.config import load_params, get_paths
    params = load_params()
    paths = get_paths(params)
    paths.raw, paths.interim, paths.processed
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
_ENV_PATTERN = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")  # ${NAME} or ${NAME:-default}


def in_colab() -> bool:
    return "google.colab" in sys.modules or "COLAB_RELEASE_TAG" in os.environ


def _load_dotenv() -> None:
    """Load REPO_ROOT/.env into os.environ (existing variables win)."""
    env_file = REPO_ROOT / ".env"
    if env_file.exists():
        from dotenv import load_dotenv

        load_dotenv(env_file, override=False)


def expand_env(value: Any) -> Any:
    """Replace ${NAME:-default} with the environment value (or the default), recursively."""
    if isinstance(value, str):
        return _ENV_PATTERN.sub(lambda m: os.environ.get(m.group(1), m.group(2) or ""), value)
    if isinstance(value, dict):
        return {k: expand_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [expand_env(v) for v in value]
    return value


def load_params(path: str | Path | None = None) -> dict:
    """Read params.yaml (or `path`) with environment-variable expansion."""
    _load_dotenv()
    path = Path(path) if path else REPO_ROOT / "params.yaml"
    with open(path, encoding="utf-8") as f:
        return expand_env(yaml.safe_load(f))


def params_hash(params: dict) -> str:
    """Short fingerprint of the params, stored in every artefact's metadata."""
    blob = json.dumps(params, sort_keys=True, default=str).encode()
    return hashlib.sha256(blob).hexdigest()[:12]


def _resolve(p: str | Path) -> Path:
    p = Path(p)
    return p if p.is_absolute() else REPO_ROOT / p


@dataclass(frozen=True)
class Paths:
    interim: Path    # B's large intermediate files
    processed: Path  # shared outputs (features)
    models: Path     # C's models and predictions
    figures: Path    # report/figures
    tables: Path     # report/tables
    docs: Path       # generated docs (data dictionary, EDA summary)
    suffix: str = "" # "_dev" in dev mode so dev outputs never overwrite full ones

    # --- B's stage folders/files ---
    @property
    def readings_root(self) -> Path:
        return self.interim / "readings"

    def readings_dir(self, source: str) -> Path:
        """Step 2 output: one Parquet per day for one raw source."""
        return self.readings_root / f"source={source}"

    def device_days_file(self, source: str) -> Path:
        return self.interim / f"device_days_{source}.parquet"

    def manifest_file(self, source: str) -> Path:
        return self.interim / f"ingest_manifest_{source}.json"

    @property
    def events_dir(self) -> Path:
        return self.interim / f"events{self.suffix}"

    @property
    def hourly_dir(self) -> Path:
        return self.interim / f"hourly{self.suffix}"

    def features_file(self, version: int) -> Path:
        return self.processed / f"features_v{version}{self.suffix}.parquet"


def raw_sources(params: dict) -> dict[str, dict]:
    """{name: {"path": Path | None, "years": [...]}} for every source in params.
    path is None when the source is not configured on this machine (empty value)."""
    out = {}
    for name, cfg in params["raw_sources"].items():
        path = str(cfg.get("path") or "").strip()
        out[name] = {"path": _resolve(path) if path else None, "years": [int(y) for y in cfg["years"]]}
    return out


def get_paths(params: dict, dev: bool = False) -> Paths:
    p = params["paths"]
    return Paths(
        interim=_resolve(p["interim"]),
        processed=_resolve(p["processed"]),
        models=_resolve(p["models"]),
        figures=REPO_ROOT / "report" / "figures",
        tables=REPO_ROOT / "report" / "tables",
        docs=REPO_ROOT / "docs",
        suffix="_dev" if dev else "",
    )
