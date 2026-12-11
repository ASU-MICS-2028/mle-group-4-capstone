# Datasheet: GridWatch Accra as used in this project

**Status:** ✅ final, 11 Dec 2026
Structure follows Gebru et al., *Datasheets for Datasets* (2021). It describes nLine's raw data and the
derived table we model (`features_v2`). Numbers come from the ingest manifests, the quality-check log
(`knowledge/dataset/quality_checks_log.md`, QC-01 to QC-12), the decisions log and `docs/data_dictionary.md`.

## 1. Motivation

- **Why the data were created, and by whom.** nLine Inc. collected the GridWatch data as part of the
  UC Berkeley and Mathematica Policy Research independent evaluations of the Millennium Challenge Corporation
  (MCC) Ghana Power Compact, which funded upgrades to the Accra distribution network (nLine's provenance note;
  Klugman et al., IPSN '21; MCC 2024). The aim was to measure power reliability and quality from the customer
  side, where the utility's own records rely mainly on customer calls.
- **Why we use them.** To test whether customer-side sensor data can tell an ECG maintenance planner each
  morning which 10 sites are most likely to have an outage of at least an hour in the next 24 hours
  (`docs/label_definition.md`, paper Section III). They are the only open, high-frequency, multi-year outage
  record we found for an African city.

## 2. Composition

- **Instance (raw).** One reading from one plug-in sensor: time, power state (`is_powered`), voltage,
  frequency, battery and device diagnostics, with site, district, region and study-group metadata. About every
  two minutes per sensor (about 1.5 minutes in 2019).
- **Size (raw).** 2,010 daily CSV files, 1 July 2018 to 31 December 2023, about 259 GB; 909 million readings
  from 1,966 sensors at 447 sites in 21 ECG districts. The network grows from 69 sites (2018) to 197 in 5
  districts (2020) and about 440 in 21 districts (2021-2023), including towns beyond Accra (Kasoa, Nsawam,
  Suhum, Koforidua, Swedru, Asamankese, Asesewa, Dodowa).
- **Columns.** 27 raw columns. We keep 14 (11 per reading, 3 per device-day), drop 13 (personal and location
  fields, duplicate device IDs, empty columns, device diagnostics) and use 7 to build features (decision D-009).
- **Instance (derived).** One site-day: standing at 06:00 on a day, will an outage of at least 60 minutes start
  at this site in the next 24 hours? A site is 2-3 sensors under roughly one transformer; it is in outage
  when all of its reporting sensors (at least two) are unpowered. `features_v2`: 414,865 labelled site-days
  (2019-2023), 31 past-only features, 8.5 % positive (7.9-9.9 % in every year).
- **Labels.** Derived by us from the power-state readings, not supplied by nLine (`docs/label_definition.md`).
- **Groups.** District (21) and nLine study group of the site (Control 69 sites, Treatment 71, no group 295 in
  2023). The study design behind the groups is not documented in the release. There is **no**
  household/business, income or asset column.
- **Missing data and known gaps.**
  - Site-days with less than 80 % of the 24-hour window observed are dropped (24 % of site-days from 2019;
    kept share 26-95 % by district); 0.1 % are dropped as censored by a data gap.
  - 2018 is excluded from labels: all 2018 sensors ran firmware that goes silent instead of reporting power loss.
  - Sensors are 2-2.5 times more likely to go silent right after an "off" reading (QC-07), and 7-15 % of hour-long
    outages end in a data gap, so outage counts are a **lower bound**.
  - Firmware 26 hid outages at 25 Achimota sites until March 2020 (QC-06, QC-09); removing those rows does not
    change validation results (QC-12).
  - A single sensor being off is mostly not a grid outage: some sensor at a site is off 14.9 % of the time, all
    of them 1.8 %; at device level 23.3 % of days would count as outage days, against 8.3 % at site level.
- **Personal and sensitive data.** The raw files contain `respondent_id` (one per participant) and site
  coordinates, which can point to participants' homes or businesses. Both are dropped at ingest and appear in
  no derived, shared or committed file; the site location table stays on the team Drive. On one occasion
  (7 Dec 2026) a few raw rows, including one with a respondent ID and coordinates, were shown to an AI tool
  while inspecting the file format; this is disclosed in the paper's AI-use declaration.

## 3. Collection process

- **How.** Plug-in sensors in homes and businesses report over the cellular network whether they have power,
  with voltage and frequency (Klugman et al. 2021). Sites were chosen near the planned locations of new
  transformers for the impact evaluation, not to sample the grid, and placed so that a site's sensors sit
  under roughly one transformer; in Accra's dense grid some sites may straddle two.
- **Who.** Participants who hosted sensors; deployment and maintenance were part of the nLine / UC Berkeley
  evaluation (Klugman et al. 2021).
- **When.** July 2018 to December 2023, with the network expanding over time.
- **Known collection issues.** Firmware 26 (above); weak cellular signal is not what explains dropped site-days
  (QC-08: Spearman 0.09; Treatment 87.3 % vs Control 87.9 % of site-days kept); sensor cadence changed from
  about 1.5 to 2 minutes; each site keeps one location and district throughout (QC-10, QC-11).

## 4. Preprocessing, cleaning and labelling

- **Integrity.** Every file checked against the size in nLine's bucket; the team copy completed (46 missing days
  restored); both ingest machines record the same fingerprint of the ingest rules (QC-03 to QC-05).
- **Cleaning (D-011, rules R1-R8).** Physically impossible values set to missing, never clipped and no rows
  deleted: voltage outside 0-300 V (0.011 %), frequency outside 45-55 Hz or any frequency while unpowered
  (0.25 %), battery outside 0-100 %. Power-flag/voltage contradictions (0.08 %) are flagged and excluded from
  outage detection. Low voltage (150-200 V, 11.6 % of powered readings) is kept as a real grid condition.
  Duplicate (device, time) readings removed.
- **Outage events.** Readings placed in 5-minute slots; a gap of more than 10 minutes is "offline", not
  "outage"; consecutive slots with all reporting sensors off form one event; events touching a gap are flagged
  censored. 99,009 events at 445 sites, median 45 minutes.
- **Labels and features.** Label as above with the 80 % coverage rule. 31 features computed per site-day from
  that site's or district's data before 06:00 only (outage history, persistence, district activity, voltage and
  frequency quality, device-off minutes, coverage, calendar); a truncation test on 200 site-days found no
  value that uses later data.
- **Split.** Train 2019-2021 (161,813), validation 2022 (127,068), test 2023 (125,984), with a 24-hour embargo
  between splits.
- **Raw data kept?** Yes, unchanged on the team Drive and the data lead's machine; every derived file records
  the settings hash and git commit that produced it.

## 5. Uses

- **Used for.** Research on next-day outage-risk ranking for maintenance planning (this project); descriptive
  reliability analysis.
- **Suitable for.** Non-commercial research and teaching on outage forecasting, reliability measurement and
  sensor-data quality, at site or district level.
- **Not suitable for.**
  - Commercial or operational use without nLine's permission (licence).
  - Decisions about individual households or businesses, tariffs, credit or compensation.
  - Inferring household income or socio-economic status (no such data; sites are not a random sample).
  - City-wide reliability statistics without reweighting: sites cover about 5 % of Accra's low-voltage
    transformers and were placed for an impact evaluation.
- **Fairness note.** Coverage and predictability differ by district: in 2023, Achimota had 22 % of outages but
  received 11 % of a 10-a-day alert list, and study-group sites were served less well than others
  (`report/tables/fairness/`, paper Section VII).

## 6. Distribution

- Published by nLine under **CC BY-NC 4.0** (non-commercial, attribution) at
  <https://nline.io/public-data/gridwatch>; accessed 7-9 December 2026. No version number is published.
- We do not redistribute raw or derived data: nothing under `data/` except its README is committed. Derived
  tables are shared with named team members on Google Drive (no public links). Committed outputs are aggregates
  without site IDs, device IDs, respondent IDs or coordinates.

## 7. Maintenance

- nLine maintains the original data; the release has no version number, and its page states coverage to July
  2023 although the bucket holds files to December 2023.
- Our derived tables are versioned (`features_v2`); any change to settings or source files is recorded in the
  `.meta.json` next to each output (settings hash, git commit, row counts), and a change to features or splits
  bumps the version. Results in the paper are tied to `features_v2`.

## Known biases and limitations

- Sites were placed for an impact evaluation, not to represent Accra; small districts outside Accra have very
  little training data (13 to 613 site-days).
- Outages are under-recorded where sensors go silent, more so on older firmware and at poorly covered sites.
- The site is a proxy for a transformer area; outages caused upstream cannot be separated from local ones, and
  there are no feeder or transformer identifiers.
- The grid changes over time (2020 lockdown, a voltage shift after 2020, network growth), so results from one
  period may not hold in another.
