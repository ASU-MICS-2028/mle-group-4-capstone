# Data quality checks: running log

Every check that tests whether the data (and therefore the project's results) can be trusted. **Append a row each
time a check is run**, newest first; put the detail in an evidence file and link it. Feeds the report's
Data & pipeline, Limitations and Ethics sections, and the Datasheet.

**Status:** ✅ passed / no action · ⚠️ finding, action proposed · 🔧 fixed · ⬜ open

| ID | Date | Who | Question | Method | Result | Status / action | Evidence |
|---|---|---|---|---|---|---|---|
| QC-08 | 2026-12-10 | A | Do weak-signal sites lose more labelled days (coverage rule)? Any coverage gap between fairness groups? | 288-day sample (every 7th day 2018-23); site-day coverage vs median `cellular_rssi`; by district and experimental group | Spearman 0.09; weakest quartile keeps 2-4 pts fewer days. Treatment 87.3 % vs Control 87.9 % kept. Districts 82-96 %, not explained by signal | ✅ No signal bias. D: report district spread in fairness section | [evidence](../../evidence/step03_clean/2026-12-10_quality_checks.md) · `report/tables/quality/q3_*` |
| QC-07 | 2026-12-10 | A | Do devices without an SD card lose data at outages (missing not at random)? | Same sample; per device-day: slot coverage, gaps > 10 min, P(gap after off reading) vs P(gap after on reading), by `sd_present` | No SD effect (true vs false alike). **All devices** are 2-2.5× more likely to go silent right after an off reading | ⚠️ A: Limitations (outage counts are a lower bound); supports step 7 censoring rule | [evidence](../../evidence/step03_clean/2026-12-10_quality_checks.md) · `report/tables/quality/q2_*` |
| QC-06 | 2026-12-10 | A | Does a firmware version change how power loss is reported? | Same sample; by year × `firmware_version`: unpowered share, never-off device-days, gap-after-off ratio; same-district comparison | **Firmware 26 goes silent instead of reporting outages** (0.7 % vs 12.7 % unpowered, Achimota 2019; 8× gap ratio). All 2018 devices = fw 26 → explains 2018 anomaly. 2019: 25/147 sites (Achimota) have a fw-26 device | ⚠️ B: measure effect on 2019 Achimota labels; then exclude fw-26 device-days or report as known bias. B/A: Datasheet + Limitations | [evidence](../../evidence/step03_clean/2026-12-10_quality_checks.md) · `report/tables/quality/q1_*` |
| QC-05 | 2026-12-10 | A | Did the 2021-2023 ingest keep every reading, with the same rules as B's 2018-2020 run? | `ingest --source local_2021_2023`; read manifest | 1,095/1,095 days, 758,346,668 rows in = out, 0 unparsed timestamps, 0 outside file date, 39 duplicate (device, time) readings; fingerprint `4c8c168c0ec3` = B's | ✅ Compatible with 2018-2020 | `data/interim/ingest_manifest_local_2021_2023.json` (A's machine; Drive copy) |
| QC-04 | 2026-12-10 | A | Is the team Drive copy of 2018-2020 complete? | Compared Drive file lists with A's verified local copy | 46 days missing (2018-07 all 31; 2019: 03-24, 03-27, 03-28, 05-22, 07-22, 08-05, 08-16, 09-02, 09-15, 11-08; 2020: 01-07, 05-14, 08-31, 09-23, 09-24) + duplicate `2020-12-21 (1).csv` | 🔧 A copied the 46 files to Drive. ⬜ B: re-ingest `drive_2018_2020`, rebuild events → features (v2); delete the duplicate | this row |
| QC-03 | 2026-12-07/09 | A | Is the local raw copy complete and uncorrupted? | Downloaded every daily CSV from nLine's public bucket; compared each file's size with the bucket listing; spot-checked header and last row of first/middle/last days | 2018 (184 files, from 07-01), 2019 (365), 2020 (366), 2021-2023 (365 each): **every file matches the bucket**; no truncation | ✅ Reference copy for the project | this row |
| QC-02 | 2026-12-09 | B | Do the cleaning rules catch invalid values? | Value profile of all 2018-2020 readings; rules R1-R8 | e.g. voltages −162 V / 214,748 V, frequency 30/99 Hz, battery 255 % → null; low voltage kept | ✅ D-011 | [clean report](../../evidence/step03_clean/2026-12-09_clean_report.md) |
| QC-01 | 2026-12-09 | B | Does 2018 behave like later years? | Ingest summary by year | 2018 unpowered share 0.1 % vs ~9 % later | ✅ 2018 excluded from labels (D-012); cause found in QC-06 | [ingest evidence](../../evidence/step02_ingest/2026-12-09_ingest_full_run_2018_2020.md) |

## Open items

- QC-04: B re-ingests the 46 added days and rebuilds features (bump `artifacts.features_version`).
- QC-06: B measures the firmware-26 effect on 2019 Achimota labels; team decides exclude vs report.
- Not yet checked: whether the 2021-2023 years change the label positive rate and coverage (rerun step 6 EDA after
  the combined rebuild).
