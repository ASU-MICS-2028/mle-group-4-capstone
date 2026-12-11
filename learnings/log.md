# Learnings log

Newest first. Use [TEMPLATE.md](TEMPLATE.md).

---

### 2026-12-09 · B · Step 6: decide what you may look at before you look

- **Context:** EDA to choose features for step 8.
- **What happened:** the signal analysis (which past-24 h signals predict an outage) is itself a model-selection
  step. Running it on all of 2019-2020 would have used the months that later become validation/test. We fixed
  a cut-off (`eda.signals_end` = 2020-04-01, the fallback training end) before running it. The EDA also
  showed things no one had planned for: Mampong appears only in the last 3 months, and the lockdown halves
  the outage rate right where the fallback validation period starts.
- **Why:** feature choice that has seen the test period makes test scores look better than they will be.
- **What we changed / will do:** descriptive EDA uses all data; anything that selects features or settings
  uses training-period data only. EDA findings that affect the split go straight to A and C (briefing note).
- **Links:** `docs/eda_findings.md`, D-012, `docs/team_notes/2026-12-09_B_to_A_C_D.md`
- **Tags:** leakage · evaluation · process

### 2026-12-09 · B · Step 4: what the sensor measures is not always what we want to predict

- **Context:** choosing the outage label (D-006) before writing the event detector.
- **What happened:** "device unpowered" looked like the obvious label, but it would make 23 % of device-days
  positive, with events up to 12 h long: mostly unplugged devices, not grid outages. In any 5-min slot, 6-9 % of
  a district's devices are unpowered for no grid reason. Requiring *all* devices at a site to be off cut the rate
  to 8.3 % with plausible 40-min events. A one-off trial on 20 days (all from early 2018) showed almost nothing,
  so the decision needed the full run.
- **Why:** the device reports power at its own plug; a grid outage is a shared event. Agreement between
  independent devices separates the two.
- **What we changed / will do:** label at site level with X = 60 min; keep the area definition as a check;
  decide 2018 in EDA. Always compare candidate label definitions on the full data before freezing.
- **Links:** `knowledge/decisions/D-006-label-definition.md`, `evidence/step04_events/`
- **Tags:** data · labels

### 2026-12-09 · B · Step 3: "unusual" is not the same as "wrong"

- **Context:** choosing cleaning rules from a profile of all 146.5M readings.
- **What happened:** 11.6 % of powered readings are between 150 and 200 V, far below the 230 V nominal. A generic
  "remove outliers" rule would have deleted them, but low voltage is a real grid condition and probably one of the
  best signals before an outage. Only clearly impossible values (negative, > 300 V, 99 Hz, 255 % battery) are errors.
- **What we changed / will do:** invalid values → null (never clipped); low voltage kept; contradictions between the
  power flag and voltage are flagged (`power_conflict`), not "fixed", so the decision stays visible (D-011).
- **Links:** `evidence/step03_clean/`, `src/outage/data/clean.py`
- **Tags:** data · features

### 2026-12-09 · B · Step 2: the full run found what the 3-day trial could not

- **Context:** full ingestion of 869 days (local copy).
- **What happened:** the run stopped at day 62: reading a file's header still guessed column types, and
  `respondent_id` looked numeric in early rows then contained letters. The library's error message also quoted one
  ID value into the local log.
- **Why:** type guessing was switched off for reading the data but not for reading the header.
- **What we changed / will do:** never guess types anywhere in ingest (`infer_schema=False`); added a test for a
  column whose type changes inside a file; overwrote the log. Because ingest is resumable, the 61 finished days
  were not redone. Lesson: a short trial checks the logic, but only the full run checks the data's variety.
- **Links:** `src/outage/data/ingest.py::read_raw_csv`, `tests/test_ingest.py`
- **Tags:** data · tooling · privacy

### 2026-12-09 · B · Step 2: look at the data before freezing the design

- **Context:** step 2, inspecting two raw days before writing ingestion.
- **What happened:** three planned design assumptions were wrong: (1) data size: ~200M rows, not billions;
  (2) unit: each site has ~2 devices, and when one is unpowered the other is still powered ~94-98% of the time,
  so a single device's "unpowered" is usually not a grid outage; (3) the household/business column does not exist.
- **What we changed / will do:** dropped sensor buckets for one Parquet per day (D-010); kept both device and site
  IDs (D-009); the outage definition goes to the label meeting; told D there is no household/business group.
- **Links:** `evidence/step02_ingest/`, D-009, D-010
- **Tags:** data · process

### 2026-12-09 · B · Step 2: Drive copies hide behind "(1)" names and Drive is the bottleneck

- **Context:** 3-day ingest trial.
- **What happened:** a file `2020-12-21 (1).csv` (identical copy) was found; the "file name must be a date" rule
  excluded it automatically. Reading a cached file takes 0.3 s, but Drive downloads each file on first use at ~1 MB/s.
- **What we changed / will do:** keep strict file-name rules; record exclusions in the manifest; make the raw folder
  available offline (or run on Colab) before the full run; ingestion is resumable so interruptions cost nothing.
- **Links:** `evidence/step02_ingest/2026-12-09_ingest_trial_3_days.md`
- **Tags:** data · tooling

### 2026-12-09 · B · Step 1: paths behave differently on Windows

- **Context:** step 1 setup; testing path resolution.
- **What happened:** a test using `/abs/raw` failed on Windows: without a drive letter it is *not* an absolute
  path there, so it was treated as relative to the repo.
- **What we changed / will do:** tests build absolute paths from the current drive (`REPO_ROOT.anchor`).
  Teammates on Colab/Linux and Windows laptops must both be able to run the tests, so avoid hard-coded OS paths.
- **Links:** `tests/test_config.py`
- **Tags:** tooling

### 2026-12-09 · B · Split outputs by size: large local, small shared

- **Context:** step 1, deciding where pipeline outputs go.
- **What happened:** interim files (bucketed readings, hourly panel) will be several GB and only B needs them;
  the feature table is small and C and D need it.
- **What we changed / will do:** interim → local disk (`data/interim`); processed and models →
  `G:/My Drive/ics553/` so Drive syncs them to the team. Set in `.env`.
- **Links:** `params.yaml → paths`, `.env.example`
- **Tags:** data · tooling

### 2026-12-09 · B · Scaffold first, then build each step together

- **Context:** setting up the data pipeline with an AI coding assistant.
- **What happened:** the assistant produced a full pipeline implementation when only a scaffold had been
  requested. That much code at once would have been hard to review and to explain at the defence.
- **Why:** the scope of "scaffold" was not pinned down before work started.
- **What we changed / will do:** the implementation was moved to `_drafts/` (gitignored, reference only).
  We now build one stage at a time: explain the design, decide open questions, write, test, then log here.
- **Links:** `PROGRESS.md`, the team's AI-use log (kept outside the repository)
- **Tags:** process · tooling

### 2026-12-09 · B · Raw data is too large for the laptop, so plan around Drive

- **Context:** GridWatch (5 years × 1,300+ sensors × 2-min readings) is stored on Google Drive.
- **What happened:** the data can't be held locally or in memory all at once.
- **What we changed / will do:** read in batches; split sensors into buckets so each bucket holds full
  histories; share only the processed outputs (`features_vN.parquet`) with C and D through Drive.
- **Links:** `src/outage/data/README.md`, decision D-004
- **Tags:** data · tooling
