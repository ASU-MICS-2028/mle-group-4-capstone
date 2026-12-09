# Label definition

**Status:** ✅ **frozen v1** by B on 2026-12-09 (D-006, D-012); A and C to confirm (briefing note). Any change
after this point bumps `artifacts.features_version` and is logged below.
**Code:** `src/outage/features/labels.py` (`site_day_labels`, 10 tests) · **Table:** `interim/labels/site_day_labels.parquet`
(`python -m outage.pipeline labels`) · **Evidence:** `evidence/step07_labels/`

## Definition

> For each **site** and each day, at prediction time **t = 06:00** (Accra time = UTC),
> **y = 1** if a site outage lasting at least **X = 60 minutes** **starts** in the window **[t, t + 24 h)**, otherwise 0.
> A site is in outage when **all of its reporting devices (at least 2) are unpowered**.
> Days where less than **80 %** of the window's 5-minute site slots were observed are **dropped**
> (we cannot tell whether an outage happened). Labels start on **2019-01-01**.

## Rules (in order; `label_status`)

| Status | Rule | y |
|---|---|---|
| `low_coverage` | < 80 % of the 288 five-minute slots observed (fewer than 2 devices reporting = unobserved). Applied to every row, positive or not, so it does not bias the rate | null (dropped) |
| `ok` | an outage >= 60 min starts in the window, even if it touches a data gap (it lasted **at least** 60 min) | 1 |
| `censored` | no outage >= 60 min, but a shorter outage touching a data gap starts in the window: its true length is unknown | null (dropped) |
| `ok` | otherwise | 0 |

Outage already running at 06:00 (started before t): **does not count** for that day. The label asks about
**new** outages; an ongoing outage is visible to the model through its past-hours features.

## Parameters (`params.yaml → label`, `quality`)

| Parameter | Value | Why (evidence) |
|---|---|---|
| Unit | site (all >= 2 reporting devices unpowered) | Device level is mostly unplugging: 23 % positive, 6-9 % of devices off in a typical slot (D-006, step 4) |
| Minimum outage length X | 60 min | 9.8 % / 7.9 % positive in 2019 / 2020; smooth sensitivity curve (step 6) |
| Horizon H | 24 h, window [06:00, 06:00 next day) | Next-day crew planning |
| Prediction time | 06:00 daily | Before crews are dispatched; outage starts peak later (09-11 h, 18-20 h) |
| Offline rule | gap > 10 min between slots = offline (unknown), not outage | `quality.offline_gap_minutes` |
| Coverage | >= 80 % of the window observed | 50 % would add only ~6 % rows, less reliable (D-012) |
| First label date | 2019-01-01 | 2018: 134 labelled site-days, 0 outages (D-012) |

## Resulting class balance (v1)

| Year | Labelled rows | Positives | Positive rate | Sites |
|---|---|---|---|---|
| 2019 | 16,539 | 1,619 | 9.8 % | 127 |
| 2020 | 37,232 | 2,945 | 7.9 % | 193 |
| **Total** | **53,771** | **4,564** | **8.5 %** | |

Of 93,318 site-days from 2019, 42 % are dropped for low coverage and 0.1 % as censored. Share kept by
district: Achimota 54 %, Kaneshie 58 %, Dansoman 62 %, Kwabenya 74 %, Mampong 77 %.
Per split (`features_v1`, D-007 provisional; 326 rows in embargo gaps dropped):

| Split | Period | Rows | Positives | Positive rate |
|---|---|---|---|---|
| train | 2019-01-02 → 2020-04-29 | 25,482 | 2,368 | 9.3 % |
| val | 2020-05-02 → 2020-08-29 | 12,869 | 964 | 7.5 % |
| test | 2020-09-02 → 2020-12-30 | 15,094 | 1,224 | 8.1 % |

## Change log

| Date | Change | Reason | Feature version |
|---|---|---|---|
| 2026-12-09 | Unit = site, X = 60 min (D-006) | Definitions compared in evidence/step04_events | - |
| 2026-12-09 | Frozen v1: window [06:00, +24 h), coverage 80 %, censoring rule, labels from 2019 (D-012) | EDA (step 6) | v1 |
