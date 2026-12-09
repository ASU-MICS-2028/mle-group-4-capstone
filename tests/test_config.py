"""Step 1: settings and paths resolve the same way on every machine."""
from pathlib import Path

from outage.config import REPO_ROOT, expand_env, get_paths, load_params, params_hash, raw_sources

PATHS = {"interim": "data/interim", "processed": "data/processed", "models": "data/models"}


def test_expand_env_uses_variable_then_default(monkeypatch):
    monkeypatch.setenv("OUTAGE_TEST_VAR", "from-env")
    assert expand_env("${OUTAGE_TEST_VAR:-fallback}") == "from-env"
    monkeypatch.delenv("OUTAGE_TEST_VAR")
    assert expand_env("${OUTAGE_TEST_VAR:-fallback}") == "fallback"
    assert expand_env({"a": ["${OUTAGE_TEST_VAR:-x}", 3]}) == {"a": ["x", 3]}


def test_params_have_required_sections():
    params = load_params()
    for section in ("seed", "paths", "raw_sources", "ingest", "quality", "label", "features", "splits"):
        assert section in params


def test_relative_paths_resolve_inside_repo():
    absolute = Path(REPO_ROOT.anchor) / "abs" / "processed"  # C:\abs\... on Windows, /abs/... elsewhere
    paths = get_paths({"paths": {**PATHS, "processed": str(absolute)}})
    assert paths.interim == REPO_ROOT / "data" / "interim"
    assert paths.processed == absolute


def test_raw_sources_empty_path_means_not_on_this_machine():
    params = {"raw_sources": {"a": {"path": "data/raw_a", "years": ["2019"]},
                              "b": {"path": "", "years": [2021]}}}
    src = raw_sources(params)
    assert src["a"] == {"path": REPO_ROOT / "data" / "raw_a", "years": [2019]}
    assert src["b"]["path"] is None


def test_dev_mode_never_overwrites_full_outputs():
    full, dev = get_paths({"paths": PATHS}), get_paths({"paths": PATHS}, dev=True)
    assert full.features_file(1) != dev.features_file(1)
    assert full.hourly_dir != dev.hourly_dir


def test_params_hash_is_stable_and_sensitive():
    assert params_hash({"a": 1, "b": 2}) == params_hash({"b": 2, "a": 1})
    assert params_hash({"a": 1}) != params_hash({"a": 2})
