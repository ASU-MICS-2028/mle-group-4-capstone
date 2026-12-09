# `tests/`

Run: `python -m pytest`. Tests use small hand-built tables (fixtures in `conftest.py`), **never real data**,
so they run anywhere in seconds.

| Test file | Owner | Step | What it proves |
|---|---|---|---|
| `test_config.py` | B | 1 | Env-variable expansion, path resolution, dev outputs never overwrite full ones |
| `test_io.py` | B | 1 | Artefacts are written with `.meta.json` (rows, params hash, git commit) |
| `test_ingest.py` | B | 2 | Only own-year, date-named files used; one source per date; personal columns never kept; types fixed; resumable; manifest written |
| `test_clean.py` | B | 3 | One test per cleaning rule R1-R7: impossible values nulled not clipped, low voltage kept, conflicts flagged not changed, duplicates removed |
| `test_events.py` | B | 4 | An outage crossing an hour boundary is one event; an offline gap is not an outage |
| `test_labels.py` | B | 7 | Outage starting in (t, t+H] → 1; exactly at t → 0; shorter than X → 0 |
| `test_leakage.py` | B | 8 | **Truncation test:** features at t are unchanged when all data after t is deleted |
| `test_splits.py` | B | 9 | No label window crosses a split boundary; embargo respected |
| `test_metrics.py` | C | | Metrics match hand-computed values |
| `test_fairness.py` | D | | Per-group metrics add up to overall counts |

Placeholders are marked `@pytest.mark.skip(reason="TODO(...)")`. Remove the skip when the step is built.
