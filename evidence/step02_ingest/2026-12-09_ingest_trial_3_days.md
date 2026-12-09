# Evidence: ingest trial on 3 days (2026-12-09)

Command: `python -m outage.pipeline ingest --limit 3` (source `drive_2018_2020`). Full numbers: `data/interim/ingest_manifest_drive_2018_2020.json`.

## Plan (from `python -m outage.pipeline check`)

| Year folder | Used | Excluded | Why excluded |
|---|---|---|---|
| 2018 | 153 | 0 | |
| 2019 | 355 | 0 | |
| 2020 | 361 | 1 | `2020-12-21 (1).csv`: identical copy (same size, 91,836,628 bytes) of `2020-12-21.csv`; name is not a date |
| 2021 | 0 | 22 | not one of this source's years (D-008) |
| **Total** | **869 (37.7 GB)** | 23 | |

## Trial results

| Day | Rows | Devices | CSV MB | Parquet MB | Seconds | Unparsed ts | Duplicates | Rows outside file date |
|---|---|---|---|---|---|---|---|---|
| 2018-08-01 | 34,503 | 54 | 7.3 | 0.3 | 8.6 | 0 | 0 | 0 |
| 2018-08-02 | 36,286 | 53 | 7.6 | 0.3 | 14.6 | 0 | 0 | 0 |
| 2018-08-03 | 35,152 | 51 | 7.4 | 0.3 | 7.3 | 0 | 0 | 0 |

- **Size reduction ≈ 25×** (11 of 27 columns kept + Parquet compression). Estimate for 2018-2020: 37.7 GB → ~1.5 GB.
  Relevant for D-008: the colleague's 2021-2023 upload would be roughly 25× smaller than the raw CSVs.
- **Speed:** a file already on disk reads in ~0.3 s (57 MB file); the ~8-15 s per file above is Google Drive
  downloading on first access (~1 MB/s). The full run is limited by the Drive download, not by the code.
