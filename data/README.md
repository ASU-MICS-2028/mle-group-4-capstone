# Data: source, licence, access

**Owner:** B (Data lead)

> Nothing in this folder except this README is committed. Raw data, Parquet files and outputs stay
> on Google Drive (or a local copy), never in git.

## Source

- **Dataset:** nLine GridWatch, Accra, Ghana (Jul 2018 – Jul 2023; 1,300+ sensors; 21 districts;
  2-minute voltage / frequency / outage data).
- **Provider:** nLine Inc.
- **Licence:** Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0): non-commercial use, attribution required.
- **Date accessed:** 2026-12-07 to 2026-12-09 (download of every daily CSV from nLine's public bucket and size check, QC-03).
- **Version / files received:** no version number is published. Received 2,010 daily CSV files, 2018-07-01 to
  2023-12-31 (`nline-public-data/ghana/gridwatch_data/csv/<date>.csv`, about 259 GB); every file matched the
  bucket listing (QC-03). nLine's page states coverage July 2018 - July 2023, but the bucket holds files to
  the end of 2023. Row counts per day are in the ingest manifests (`ingest_manifest_<source>.json`).
- **Citation:** nLine does not publish a citation format; the licence requires attribution. We cite:
  - Dataset: nLine Inc. (2026). *GridWatch Accra dataset* [Data set]. Licensed under CC BY-NC 4.0.
    https://nline.io/public-data/gridwatch (accessed 7-9 December 2026).
  - Paper describing the data: Odero, Wall, Goode, Flaspohler, Abrokwah, Adkins & Klugman (2025). Mobilizing power
    quality and reliability measurements for electricity equity and justice in Africa. *Nature Energy* 10,
    395-403. https://doi.org/10.1038/s41560-025-01717-9
  - Provenance (nLine's wording): collected as part of the UC Berkeley and Mathematica Policy Research
    independent evaluations of the Millennium Challenge Corporation Ghana Power Compact.

## Access for team members

1. B shares `nlinedata` (raw) and `ics553` (shared outputs) **with named teammates only** (no public link; licence and privacy).
2. In Google Drive: *Shared with me* → right-click each folder → **Organize → Add shortcut → My Drive**.
3. Colab: `from google.colab import drive; drive.mount("/content/drive")`.
   Raw data path: `/content/drive/MyDrive/nlinedata`.
4. Laptop: install Google Drive for desktop, copy `.env.example` to `.env`, and set the paths:
   - Windows: `G:/My Drive/nlinedata`
   - macOS: `/Users/<you>/Library/CloudStorage/GoogleDrive-<account>/My Drive/nlinedata`
5. Run `python -m outage.pipeline check` to confirm.

Only B needs the raw data; C and D only need `ics553/processed` and `ics553/models`.

## Raw layout (fill in during step 2)

| Item | Value |
|---|---|
| File format | |
| Files organised by | (sensor? month? district?) |
| Total size | |
| Columns | |
| Timestamp format / timezone | |
| Where district and participant type come from | |

## Local folder layout (gitignored)

```
data/
├── raw/          # optional local copy of raw files
├── interim/      # readings buckets, events, hourly panel
├── processed/    # features_vN.parquet (+ .meta.json)
└── synthetic/    # fake data for development (never report results from it)
```

## Known limitations (feed the Datasheet)

- Sensors were placed in selected focus districts; participants are not representative of all of Accra.
- A sensor going offline (battery, connectivity) looks like missing data, not an outage, so it must be handled explicitly.
- _Add more as found in EDA._
