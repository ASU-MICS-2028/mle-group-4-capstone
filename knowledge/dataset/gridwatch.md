# Dataset notes: nLine GridWatch (Accra)

**Main contributor:** B

## What we know (from the execution plan)

| Item | Value |
|---|---|
| Period | Jul 2018 – Jul 2023 |
| Sensors | 1,300+ |
| Districts | 21 |
| Resolution | 2-minute voltage / frequency / outage data |
| Licence | CC BY-NC 4.0 (non-commercial, attribution; do not commit raw data) |
| Location | team Google Drive folder (shared with team members only) |
| Fallback dataset | nLine MetaFridge Kenya (Parquet) |

## Raw layout (step 2 evidence, 2026-12-09)

Evidence: `python -m outage.data.inspect <file>` on 2019-06-15 and 2020-10-14 (aggregates only).

- **Files:** one CSV per day, `nlinedata/<year>/<YYYY-MM-DD>.csv`; ~5-200 MB; 2018-2020 = 870 files, 37.8 GB.
- **Rows:** one per device reading; ~235k-260k rows/day (2019-2020 samples). No missing values in any column
  (blanks appear as empty strings instead).
- **Timestamp:** `time`, ISO with UTC offset (Accra = UTC+0). `receive_time` is empty in 2019 and epoch-ms in
  2020 (type changes between files → read with an explicit schema; not used).
- **Devices and sites:** `core_id` = one device (1:1 with `shield_id` and `respondent_id`, i.e. one participant).
  `site_id` = a location with usually **2 devices** (101/138 sites in 2019-06-15; 139/167 in 2020-10-14).
  A device belongs to one site per day; `was_moved` is True for ~2% of rows.
- **Cadence per device:** ~1.5 min in 2019 (~950 readings/day), 2.0 min in 2020 (720/day). It changes over time,
  so the offline-gap rule must not assume exactly 2 minutes.
- **Power state:** explicit `is_powered` flag (~8-9% of rows False). Median voltage 0.7 V when False and ~224 V
  when True, so the flag and voltage are consistent.
- **Devices at the same site often disagree:** in 2-min windows where at least one device at a site is unpowered,
  the other device is still powered in **~94-98%** of cases. So a single device's `is_powered = False` is
  usually *not* a grid outage on its own (unplugged, household-level, or single-phase/partial outage; to verify).
- **Geography:** 2019-06-15: 3 districts (Achimota, Dansoman, Kaneshie), region Accra West. 2020-10-14: 5 districts
  (+ Mampong, Kwabenya), regions Accra West/East. Far fewer than the "21 districts" in the plan for these dates.
- **experimental_group:** Control / Treatment / blank (~6-14% blank). Looks like a study design (treatment areas),
  **not** household vs business (to verify). There is **no household/business column**.
- **Value problems:** voltage min -1.4 V; frequency has NaN values and impossible values (32 Hz, 100 Hz).
- **Empty / unusable columns:** `roll`, `pitch` (empty), `receive_time` (empty or inconsistent).
- **Battery / uptime:** `state_of_charge` (0-92%), `millis`, `last_unplug_millis`, `last_plug_millis`, which may help
  separate "device offline" from "power lost".

## Quirks found (add as we go, with date)

| Date | Quirk | Impact | Handling |
|---|---|---|---|
| 2026-12-09 | `nlinedata/2020/` held 1,247 extra copies of 2018/2019 daily files, many dates uploaded several times (Drive allows same-name files; Drive for desktop shows one at a time) | Double-counted readings; 51 GB looked like data, ~38 GB is unique | Deleted copies whose original exists with identical size (moved to Drive Trash). Ingest still de-duplicates by (sensor, time) |
| 2026-12-09 | Hidden same-name duplicates may also exist inside other year folders (not visible from Drive for desktop) | Possible duplicate readings | Check in drive.google.com; `clean.py` removes duplicate (sensor, time) readings anyway |
| 2026-12-09 | Raw CSVs include `respondent_id`, `site_latitude`, `site_longitude` | Personal / location data (Act 843) | Drop at ingest; never commit or send to AI tools |
| 2026-12-09 | 2021-2023 held on a colleague's laptop; Drive has only 22 days of 2021 (same dates as the colleague's) | Partial year; overlapping copies | Drive's 2021 folder excluded (`ingest.years: [2018, 2019, 2020]`); 2021-2023 only from the colleague's full set (D-008). Split dates wait for it (D-007) |

## Open questions

- [ ] Does a sensor keep reporting during an outage (battery), or go silent? This decides the offline-vs-outage rule.
- [ ] Are there duplicate or out-of-order readings?
- [ ] How many sensors per district, and does coverage change over time?
