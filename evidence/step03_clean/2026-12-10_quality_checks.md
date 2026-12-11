# Evidence: quality checks on columns that ingest drops (2026-12-10)

**Run by:** A (Henry), with Claude Code (log in the team's AI-use log (kept outside the repository)). **For review by:** B (data), D (fairness).
**Status:** findings for discussion; **no pipeline or label change has been made**.

Running log of all quality checks: `knowledge/dataset/quality_checks_log.md` (QC-06 to QC-08).

Command: `python -m outage.eda.quality_checks --raw <GridWatch_CSV> --every 7` (`src/outage/eda/quality_checks.py`).
Sample: every 7th day from 2018-07-01 to 2023-12-31 = **288 days, 36.1 GB raw CSV**, read from a complete local copy
(every file size-checked against nLine's bucket). Run time 1 min 50 s.
Outputs: `report/tables/quality/*.csv` (aggregates only: no device ids, respondent ids or coordinates).
Device-day intermediate: `data/interim/quality/` (gitignored).

Columns checked (all dropped at ingest, D-009): `firmware_version`, `sd_present`, `cellular_rssi`.
Definitions follow `params.yaml`: gap = more than 10 min between a device's readings; 5-min slots; a site slot is
observed when >= 2 devices report; a site-day is "kept" when >= 80 % of its slots are observed.
**Note:** Q3 coverage is over the calendar day (00:00-24:00) and only for site-days where the site had >= 2 devices,
so its "kept" shares are **not** comparable with step 7's label coverage numbers.

---

## Q1 Firmware: does a version change how power loss is reported? **Yes: firmware 26.**

| Year | Firmware | Device-days | Device-days never off | Mean unpowered share | P(gap after an *off* reading) | P(gap after an *on* reading) | Ratio |
|---|---|---|---|---|---|---|---|
| 2018 | 26 | 1,006 | 84 % | 1.0 % | 2.33 % | 0.26 % | **8.8×** |
| 2019 | 26 | 765 | 85 % | 0.7 % | 2.78 % | 0.37 % | **7.6×** |
| 2019 | 108 | 8,758 | 58 % | 13.7 % | 0.19 % | 0.14 % | 1.4× |
| 2020 | 26 | 75 | 91 % | 1.4 % | 28.6 % | 0.21 % | 135× (few days) |
| 2020 | 108 | 6,637 | 62 % | 13.3 % | 0.15 % | 0.04 % | 3.9× |
| 2020 | 210 | 9,888 | 63 % | 8.9 % | 0.08 % | 0.06 % | 1.5× |

Same district and year (rules out location as the cause): **Achimota 2019**, firmware 26 = 0.7 % unpowered,
firmware 108 = 12.7 % (`q1_fw26_vs_108_by_district_2019.csv`).

**Reading:** devices on firmware 26 rarely report `is_powered = false`; after their few "off" readings they go
silent 8× more often than after "on" readings. They appear to **stop reporting when power is lost** instead of
reporting the outage. Every 2018 device ran firmware 26, which explains step 2's flag (2018 unpowered share 0.1 %
vs ~9 % later) and supports D-012 (2018 excluded from labels).

**Open risk (2019):** 8 % of sampled 2019 device-days are firmware 26, at **25 of 147 sites, all in Achimota**.
Under D-006 a silent device is "not reporting", so at those sites outages most likely become **unobserved slots**
(low coverage, censored outages), not false negatives. Effect: Achimota 2019 outages undercounted and its days
dropped more often. Firmware 26 is almost gone by 2020 (75 device-days) and absent from 2021.

Newer versions (108, 210, 213, 218, 223, 237, 245) behave alike (58-71 % of device-days never off).

## Q2 SD card: do devices without one lose data at outages? **No difference by SD card; but all devices do.**

| SD card | Device-days | Slot coverage | Gaps per day | P(gap after *off*) | P(gap after *on*) | Ratio |
|---|---|---|---|---|---|---|
| true | 165,200 | 93.4 % | 0.44 | 0.13 % | 0.06 % | 2.2× |
| false | 17,810 | 92.0 % | 0.46 | 0.16 % | 0.06 % | 2.4× |
| missing | 1,746 | 38.4 % | 7.07 | 4.24 % | 2.78 % | 1.5× |

- Devices without an SD card (mostly firmware 245 and 237, introduced in 2023) behave the same as devices with one.
- **For every device, a gap is about 2-2.5× more likely right after an "off" reading than after an "on" reading.**
  Gaps are therefore **not random**: they cluster at outages (missing not at random). The absolute rate is low
  (0.13-0.16 % of off-readings), but it supports the censoring rule in step 7 and belongs in Limitations.
- Device-days with `sd_present` missing (1 %) are low-quality devices: 38 % coverage, 7 gaps a day.

## Q3 Signal strength: do weak-signal sites lose more labelled days? **Only slightly.**

| Signal quartile (site median RSSI) | Sites | Site-days | Median RSSI | Mean coverage | Days kept (>= 80 %) |
|---|---|---|---|---|---|
| Q1 weakest | 149 | 21,580 | -81 dBm | 90.3 % | 86.2 % |
| Q2 | 89 | 13,199 | -77 dBm | 91.0 % | 89.2 % |
| Q3 | 113 | 16,651 | -71 dBm | 92.8 % | 90.0 % |
| Q4 strongest | 93 | 13,664 | -61 dBm | 91.1 % | 88.0 % |

- Spearman correlation, signal vs coverage: **0.09** over sites; between -0.01 and 0.10 per year (0.20 in 2018).
  Signal strength is **not** a meaningful driver of coverage; the weakest quartile keeps 2-4 points fewer days.
- **Treatment vs Control:** 87.3 % vs 87.9 % of days kept, median RSSI -73 vs -75 dBm: no coverage imbalance
  between the evaluation groups.
- **By district** (`q3_coverage_by_district.csv`), larger districts range from **82 %** of days kept (Korle-Bu,
  Nsawam) to **92-96 %** (Kwabenya, Kasoa North/South). That spread does not follow signal strength, so it comes
  from elsewhere (devices per site, unplugging). Small districts (1-3 sites) are too small to interpret.

---

## Proposed actions (for the team to decide)

| # | Proposal | Owner | Effort |
|---|---|---|---|
| 1 | Datasheet + Limitations: firmware 26 silences outages; it explains 2018 and supports D-012 | B, A | text only |
| 2 | Measure the 2019 effect in the real labels: kept share and positive rate at the 25 Achimota sites with a firmware-26 device vs other Achimota sites | B | small (needs `firmware_version` per device-day) |
| 3 | If (2) shows a real gap: exclude firmware-26 device-days from the site rule, or report Achimota 2019 as a known bias | B, C | moderate |
| 4 | Limitations: gaps cluster at outages (2-2.5×) for all devices; outage counts are a lower bound | A | text only |
| 5 | Fairness section: coverage does not differ by Treatment/Control or by signal strength; report the district spread | D | text only |
