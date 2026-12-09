# `data/`: ingestion and preprocessing

**Owner:** B (Data lead) · **Reviewer:** D · **Status:** ✅ step 2 ingest done (2018-2020) · ✅ step 3 clean · ⬜ steps 4-5

Turns raw GridWatch CSVs, possibly held on different machines, into a trustworthy hourly panel.

## Flow

```
Source drive_2018_2020                        Source local_2021_2023
(My Drive/nlinedata/2018-2020, B)             (colleague's laptop, 2021-2023)
   │  ingest.py  step 2                          │  ingest.py  step 2 (run by the colleague)
   │  keep 11 columns + 3 metadata, drop         │  same code, same params
   │  personal fields, fix types, sort           │
   ▼                                             ▼
interim/readings/source=drive_2018_2020/     interim/readings/source=local_2021_2023/
  <YYYY-MM-DD>.parquet  (one per day)          <YYYY-MM-DD>.parquet  ── uploaded to Drive
+ device_days_<source>.parquet + ingest_manifest_<source>.json       ics553/ingested/
   └────────────────────────┬────────────────────────┘
                            │  all sources, in date order; clean.py (step 3) runs on the fly
                            │  events.py     step 4   site-level outage events (D-006) → interim/events/
                            │  aggregate.py  step 5   site × hour panel → interim/hourly/site_hourly.parquet
                            ▼
                hourly panel + outage events + quality report
```

Decisions: [D-008 multi-source](../../../knowledge/decisions/D-008-multi-source-ingest.md) ·
D-009 columns kept · D-010 one Parquet per day ([decision log](../../../knowledge/decisions/README.md)).
Evidence: [`evidence/step02_ingest/`](../../../evidence/step02_ingest/) · label/events: [D-006](../../../knowledge/decisions/D-006-label-definition.md), [`evidence/step04_events/`](../../../evidence/step04_events/).

### For the colleague holding 2021-2023

1. Set up the repo (root README, quick start) and in `.env` set `GRIDWATCH_RAW_2=<folder with 2021/, 2022/, 2023/>`.
2. `python -m outage.pipeline check`, then `python -m outage.pipeline ingest --source local_2021_2023`
   (interrupted? run the same command again: it resumes).
3. Upload `data/interim/readings/source=local_2021_2023/`, `device_days_local_2021_2023.parquet` and
   `ingest_manifest_local_2021_2023.json` to `My Drive/ics553/ingested/local_2021_2023/`.
   **Never upload the raw CSVs** (they contain personal/location columns).

### When 2021-2023 arrives: what is redone (for everyone)

Only the **new years** go through the slow ingest; 2018-2020 is **not** ingested again.

| Step | What happens | Time (approx.) |
|---|---|---|
| 2 Ingest | Per source and resumable: only `local_2021_2023` is read. `drive_2018_2020` (869 day files + manifest) is reused as is | the only slow part (~1,000 raw CSVs) |
| 3 Clean | Nothing: cleaning runs on the fly inside steps 4 and 5 | 0 |
| 4 Events | `python -m outage.pipeline events`: rebuilt over **all** years so an outage on 31 Dec 2020 → 1 Jan 2021 stays one event | ~1.5 min now → ~5 min for 6 years |
| 5 Panel | `python -m outage.pipeline process`: rebuilt over all years | ~2.5 min now → ~8 min for 6 years |
| 6-9 | Rerun **and re-read**: EDA, positive rates (D-006), coverage loss and the split (D-007) must be checked on the new years; the original split (train to 2021 / val 2022 / test 2023) becomes possible | - |

Two routes:
- **Raw copied to B's laptop:** set `GRIDWATCH_RAW_2` in `.env` and run `ingest --source local_2021_2023` there.
- **Raw stays on the colleague's laptop:** the colleague ingests and uploads the Parquet (steps above); B then
  needs `process.py` to read the uploaded folder (`ingest.extra_ingested_dirs`): a small piece still to build.

Watch: disk grows from 1.3 GB to ~3-4 GB ingested; step 4 holds all site slots in memory (~50-60M rows,
1-2 GB RAM). If that is too much, step 4 will be changed to process in chunks. New runs write new
dated evidence files, so the 2018-2020 results stay on record.

## Files

| File | Step | Purpose | Status |
|---|---|---|---|
| `inspect.py` | 2 | Summarise one raw CSV (aggregates only); `--save` writes evidence | ✅ |
| `ingest.py` | 2 | Plan files per source, keep mapped columns, fix types, one Parquet per day, manifest | ✅ |
| `clean.py` | 3 | Cleaning rules R1-R8 (D-011), applied on the fly; `clean` stage writes the per-rule report | ✅ |
| `profile.py` | 3 | Value ranges over all ingested readings (aggregates only); `--save` writes evidence | ✅ |
| `events.py` | 4 | Site-level outage events (D-006): 5-min slots, site off = all >= 2 reporting devices off, gap > 10 min ends an event, censored flags; `events` stage | ✅ |
| `aggregate.py` | 5 | Site × hour panel: coverage, site outage minutes, device-off minutes, voltage/frequency stats; `process` stage | ✅ |
| `process.py` | later | Read a colleague's uploaded source (`extra_ingested_dirs`); built when 2021-2023 exists | ⬜ |
| `synthetic.py` | optional | Fake data with the real columns | ⬜ |

## Output contracts (`src/outage/schemas.py`)

| Table | Columns | Status |
|---|---|---|
| readings (per day) | `ts, device_id, site_id, is_powered, voltage, frequency, state_of_charge, was_moved, millis, last_unplug_millis, last_plug_millis` | ✅ confirmed (D-009) |
| device_days | `date, device_id, site_id, district, region, experimental_group, n_readings, first_ts, last_ts` (+ `n_site_ids`) | ✅ confirmed (D-009) |
| site_slots | `site_id, district, slot, n, n_off, off` (one row per site per 5-min slot with >= 2 devices reporting) | ✅ (D-006) |
| events | `site_id, district, start, end, duration_min, censored_start, censored_end` (all lengths; X applied in step 7) | ✅ (D-006) |
| hourly | `site_id, district, hour, n_readings, n_devices, slots_observed, coverage_frac, mean_devices_reporting, outage_min, device_off_min, v_mean, v_min, v_std, sag_share, low_v_share, f_mean, f_std, f_maxdev` | ✅ (step 5) |

## How to run

```bash
python -m outage.data.inspect "<raw csv>" --save   # evidence on one day's file
python -m outage.pipeline check                     # which files each source will use
python -m outage.pipeline ingest --limit 3          # trial on 3 days
python -m outage.pipeline ingest                    # full run (resumes if interrupted; --force rebuilds)
```

## Design questions

- [x] Raw layout: one CSV per day in year folders, 27 columns (`knowledge/dataset/gridwatch.md`)
- [x] Columns kept, timestamp = `time` (UTC), both `device_id` and `site_id` kept (D-009)
- [x] Multi-source: whole years per source; Drive's 2021 excluded (D-008)
- [x] Storage: one Parquet per day (D-010)
- [ ] **Label meeting:** a single device's "unpowered" is usually not a grid outage (devices at a site disagree
      ~94-98% of the time). What counts as an outage: device, site (all devices), or area (several sites)?
- [x] Step 3: cleaning rules R1-R8 (D-011): invalid values nulled, low voltage kept, conflicts flagged
- [ ] Step 4: gap that means "device offline" (cadence 1.5 min in 2019, 2 min in 2020)
- [ ] Household vs business: no column exists; `experimental_group` is Control/Treatment → tell D

## Tasks (execution plan)

- [x] Load data, document schema (step 2)
- [ ] Missingness and device-dropout report; counts by district (step 6)
- [x] Data access documented in `data/README.md` (source, licence, access); citation still to fill in
- [ ] `requirements.txt` pinned after the clean-machine test

## Definition of done

- `python -m outage.pipeline process` runs end-to-end from a fresh session.
- `tests/test_ingest.py`, `tests/test_clean.py` and `tests/test_events.py` pass.
- Quality report shows rows in and out, duplicates, nulled values and censored events.
