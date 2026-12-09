"""Step 1: every artefact is written with metadata describing how it was made."""
import pandas as pd

from outage.io import read_meta, write_artifact


def test_write_artifact_writes_parquet_and_meta(tmp_path):
    df = pd.DataFrame({"sensor_id": ["a", "b"], "y": [0, 1]})
    path = tmp_path / "sub" / "toy_v1.parquet"
    meta = write_artifact(df, path, params={"seed": 42}, extra={"positive_rate": 0.5})

    assert path.exists()
    assert pd.read_parquet(path).equals(df)
    assert read_meta(path) == meta
    assert meta["rows"] == 2 and meta["positive_rate"] == 0.5
    assert {"params_hash", "git_commit", "created_at"} <= meta.keys()
