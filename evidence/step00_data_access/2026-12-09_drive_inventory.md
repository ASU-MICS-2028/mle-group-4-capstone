# Evidence: raw data inventory on Google Drive (2026-12-09)

Source: Google Drive for desktop, `G:/My Drive/nlinedata/` (shared folder). File listings only; no file contents read
except the CSV header line.

## Before cleanup

| Folder | Files | Size | Notes |
|---|---|---|---|
| 2018 | 153 | 0.7 GB | 2018-08-01 … 2018-12-31 |
| 2019 | 355 | 12.5 GB | 2019-01-01 … 2019-12-31 (10 days missing) |
| 2020 | 870 visible | 35.2 GB | 362 files dated 2020 **plus** copies of 2018/2019 files |
| 2021 | 16-22 | 2.7-3.0 GB | scattered days; count grew during the session (upload in progress) |

## Duplicate removal (at B's request)

- Rule: delete a file in `2020/` only if it is dated 2018 or 2019 **and** an original with the same name and the
  same size exists in `2018/` or `2019/`.
- Google Drive allows several files with the same name in one folder; Drive for desktop shows one at a time, so
  deletion ran in repeated passes until none remained.
- **Deleted: 1,247 files** (508 + 1 + 691 + 47 across passes). **Skipped (rule not met): 0.**
- Deleted files went to Drive Trash (recoverable for 30 days).

## After cleanup

| Folder | Files | Size | Dates |
|---|---|---|---|
| 2018 | 153 | 0.7 GB | 2018-08-01 … 2018-12-31 |
| 2019 | 355 | 12.5 GB | 2019-01-01 … 2019-12-31 |
| 2020 | 362 | 22.0 GB | 2020-01-01 … 2020-12-31 |
| 2021 | 22 | 3.0 GB | excluded from the pipeline (decision D-008: 2021-2023 come only from the colleague's full set) |

Used by the pipeline (`python -m outage.pipeline check`): **870 files, 37.8 GB** (2018-2020).

## CSV header (27 columns)

`time, respondent_id, core_id, shield_id, site_latitude, site_longitude, voltage, frequency, site_id, district,
region, experimental_group, receive_time, is_powered, was_moved, roll, pitch, state_of_charge, cell_voltage, millis,
last_unplug_millis, last_plug_millis, cellular_rssi, cellular_quality, sd_present, firmware_version,
particle_firmware_revision`
