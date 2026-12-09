# D-008 · Multi-source ingestion

**Status:** accepted (storage detail updated by D-010: one Parquet per day, no sensor buckets) · **Date:** 2026-12-09 · **Owner:** B · **Affects:** `src/outage/data/ingest.py`, `process.py`, `params.yaml`, `.env`

## Context

- 2018-2020 raw CSVs (~36 GB) are on the team Drive (`My Drive/nlinedata`).
- 2021-2023 raw CSVs are on a colleague's laptop. At ~200 MB per day they are probably larger than the
  free Drive space (~158 GB), so uploading them is slow or impossible.
- Raw CSVs contain personal/location columns (`respondent_id`, `site_latitude`, `site_longitude`).

## Options

| Option | For | Against |
|---|---|---|
| A. Upload raw CSVs to Drive | One place for everything | Very large; may not fit; uploads personal columns |
| B. Physical copy (external drive) to B | Simple; B runs everything | Needs to meet; B's disk holds everything |
| C. **Each machine ingests its own source; share the ingested Parquet** | ~10× smaller upload (to be measured); personal columns dropped before upload; one command for the colleague | Both machines must run the same code version and settings |

## Proposed choice: C (B as fallback)

1. `params.yaml` lists named `raw_sources`; each machine fills in the folders it has via `.env`.
2. Ingest writes `interim/readings/source=<name>/bucket=NNN/<date>.parquet` (separated per source, named by date).
3. **No overlapping dates by design (decided by B, 2026-12-09):** each source contributes whole years only.
   - Drive source: **2018, 2019, 2020** only. Drive's partial `2021/` folder (22 days, the same dates the
     colleague also has) is **excluded**.
   - Colleague's source, if added: the **full 2021-2023** set.
   Settings: `params.yaml → raw_sources.<name>.years`. `ingest.source_priority` stays only as a
   safety net: if two sources ever do share a date, the first listed wins and the other is recorded in the manifest.
4. The colleague uploads only `readings/source=<name>/` (one Parquet per day), `device_days_<name>.parquet` and
   `ingest_manifest_<name>.json` to `My Drive/ics553/ingested/<name>/`.
5. `process.py` reads all sources day by day; it refuses a source whose manifest shows a different
   `ingest_fingerprint` (different ingest settings).

## Consequences

- The colleague needs Python 3.12 + the repo, and runs `python -m outage.pipeline ingest --source local_2021_2023`.
- Changing ingest settings (`column_map`, `never_keep`, the READINGS contract) after the colleague's run changes the
  fingerprint, so they must re-run.

## To confirm

- [x] Overlap: the colleague's 2021 files include the 22 days on Drive → Drive's 2021 folder excluded (see point 3)
- [ ] Size and layout of the 2021-2023 files; colleague's OS
- [x] Measured size reduction: ~25× on a 3-day trial (`evidence/step02_ingest/2026-12-09_ingest_trial_3_days.md`)
