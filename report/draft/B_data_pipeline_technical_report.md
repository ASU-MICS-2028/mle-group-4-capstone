# Technical report (draft): Data, preprocessing, EDA and features

**Project:** Outage risk forecasting for Accra using nLine GridWatch data (ICS553 capstone)
**Author:** Member B (Data lead) · **Status:** DRAFT v0.3, 10 Dec 2026 (data version 2) · **For:** A (report assembly, "Data and Pipeline" section), C, D
**Scope:** everything B delivered up to the `features_v2` handoff (pipeline steps 1-9 on 2018-2023)

> Every number in this draft comes from a generated file in `evidence/`, `report/tables/eda/` or
> `docs/`. Links are given per section. Paragraphs marked *DRAFT, drafted with AI assistance* (end of section 4 and section 10) must be reviewed and rewritten by B before submission.
>
> **v0.1 → v0.2:** v0.1 described `features_v1` (2018-2020, provisional split). v0.2 describes `features_v2`
> (2018-2023, final split). The label, cleaning rules and feature list did not change; v1 is kept on Drive for
> reproducibility only.
>
> **v0.2 → v0.3:** added why building features before the split is leakage-free (section 6, control 5) and
> the rules that keep every model on the same rows for benchmarking (section 7.1).

---

## 1. Summary

B built a reproducible pipeline that turns 2,010 days of raw GridWatch readings (2018-07-01 to 2023-12-31,
**909 million readings** from 1,966 devices at 447 sites in 21 districts) into a leakage-tested table of
**414,865 site-day predictions with 31 features**, handed to the modelling (C) and fairness (D) leads as
`features_v2.parquet`, with a final temporal split: **train 2019-2021, validate 2022, test 2023**.

The main finding of the data work is that **a single device reporting "no power" is usually not a grid
outage**: two devices at the same site disagree 94-98 % of the time, and a device-level label would mark 23 %
of days as outage days. The project therefore predicts outages at **site level** (all devices at a site off),
which gives a realistic and stable 8.5 % positive rate (7.9-9.9 % in every year) and plausible outage lengths
(median 45 min).

| Deliverable | Where | Status |
|---|---|---|
| Pipeline code, 9 stages, one command each | `src/outage/`, `python -m outage.pipeline <stage>` | ✅ |
| 83 automated tests (incl. leakage tests) | `tests/` | ✅ all pass |
| Frozen label (definition v1) | `docs/label_definition.md` | ✅ (A, C to confirm) |
| EDA tables, figures, findings (v2) | `report/tables/eda/`, `report/figures/eda/`, `docs/eda_findings.md` | ✅ |
| `features_v2.parquet` + data dictionary | team Drive `ics553/processed/` (+ README), `docs/data_dictionary.md` | ✅ split final |
| Evidence for every step | `evidence/step00…step09/` | ✅ |
| Decisions D-006 to D-012 | `knowledge/decisions/` | ✅ (D-007 final) |

---

## 2. Data

### 2.1 Source and access

- **Dataset:** nLine GridWatch, Accra and surrounding towns. One CSV per day; each row is one reading from one
  device (power state, voltage, frequency, battery, timestamps, site and district metadata).
- **Licence:** CC BY-NC 4.0. Raw data is never committed to the repository; it is shared only through a Drive
  folder restricted to named teammates (D-004).
- **Two sources (D-008), whole years each, no overlapping dates:**
  - **2018-2020** on the team Drive, ingested by B (915 days). A compared Drive with a complete copy from
    nLine's bucket and found **46 missing days** (all of July 2018 and 15 days in 2019-2020); these were added
    and ingested.
  - **2021-2023** ingested by A on A's machine (1,095 days) with the same code and settings (same ingest
    fingerprint); only the compact, personal-data-free Parquet was shared and checked against its manifest
    (all 1,095 days, 758,346,668 rows).
- **Housekeeping:** 1,247 duplicate copies (`… (1).csv`) were removed from the Drive 2020 folder; one file that
  existed only under a duplicate name (`2020-12-21 (1).csv`) was renamed after checking it was identical to the
  local copy. Evidence: `evidence/step00_data_access/`, `knowledge/dataset/quality_checks_log.md` (QC-04, QC-05).

### 2.2 What the raw data looks like

| Property | Value | Evidence |
|---|---|---|
| Days / readings | 2,010 days, 909.0 M readings (259 GB CSV → 6.5 GB Parquet) | ingest manifests (`data/interim/ingest_manifest_*.json`) |
| Devices / sites / districts | 1,966 / 447 / **21** | device-day tables |
| Network growth | 80 devices at 69 sites (2018) → 751 at 197 (2020) → ~1,300-1,600 at ~440 sites (2021-2023) | same |
| Districts | 2 (2018), 5 (2020), 21 from 2021, incl. towns outside Accra (Kasoa, Nsawam, Koforidua, Swedru …) | `group_counts.csv` |
| Reporting interval | ≈1.5 min (2019), ≈2 min (2020-2023; median 720 readings per device-day) | `step02_ingest/…_inspect_*.txt` |
| Site structure | usually 2 devices per site | same |
| Agreement of devices at a site | disagree on power state 94-98 % of the time | same |
| Data quality | 0 unparsed timestamps, 0 rows outside their file's date, 39 duplicate (device, time) readings in 909 M | ingest manifests |
| Fairness metadata | district, experimental group (Control / Treatment / blank); **no household vs business column** | `group_counts.csv` |

**Privacy.** The raw files contain a respondent ID and site coordinates. These are dropped at ingestion and
never stored or shared (a test fails if a personal column is mapped).

---

## 3. Pipeline

### 3.1 Design

```
raw daily CSVs (one source per machine)
   │ 2 ingest   keep 11 columns + metadata, fix types, drop personal columns → one Parquet per day
   │ 3 clean    rules R1-R8, applied on the fly (no second copy)
   │ 4 events   5-min site slots → site-level outage events
   │ 5 process  site × hour panel (coverage, outage minutes, voltage/frequency statistics)
   │ 6 eda      tables, figures, summary
   │ 7 labels   frozen site-day labels
   │ 8-9 features  31 past-only features, truncation test, splits → features_v2.parquet
```

- **One settings file** (`params.yaml`) holds every threshold and the split dates; each output has a
  `.meta.json` with the settings hash and git commit, so any file can be traced to the code and settings
  that made it (`features_v2`: params `078c1bbc277a`, commit `72addee`).
- **Multi-source:** each machine ingests the years it holds; only the Parquet is shared (≈40× smaller than the
  CSVs). Adding 2021-2023 needed no re-ingest of 2018-2020, only a rebuild of steps 4-9.
- **Resumable ingest** with a fingerprint check, atomic writes and a manifest per source.
- **Scaling to 2018-2023.** The first full rebuild ran out of memory (16 GB laptop): step 4 now handles
  ~125 M five-minute site slots (v1: 17 M). Three changes made steps 4, 5 and 8 memory-safe without changing
  any result: per-day work is written to disk instead of kept in memory; it runs in worker processes that are
  replaced every 100 days (the data library kept freed memory on Windows, ~20-50 MB per day); and per-site
  calculations run in batches of 60 sites. Step 4 was checked against the old version on 420 days (identical
  events and slots).
- **Run times on a laptop (2018-2023):** events 14 min, panel 23 min, EDA 13 s, labels 3 s, features + splits
  28 s (ingest is the slow, I/O-bound step and runs once per source).

### 3.2 Cleaning (step 3, D-011)

Rule of thumb adopted: **"unusual" is not "wrong"**. Impossible values become null; nothing is clipped and no
row is deleted. Shares below were measured on 2018-2020 (the rules are fixed physical limits, so they apply
unchanged to 2021-2023).

| Rule | Action | Share affected |
|---|---|---|
| Voltage outside 0-300 V | null | 0.011 % |
| Frequency outside 45-55 Hz (powered) / any frequency while unpowered | null | 0.25 % |
| Battery outside 0-100 % | null | small |
| Power flag contradicts voltage (powered < 50 V, unpowered > 150 V) | flagged `power_conflict`, excluded from outage detection | 0.08 % (1.9 % in 2018) |
| Low voltage 150-200 V | **kept**: a real grid condition and a candidate warning signal | 11.6 % of powered readings |
| Duplicate (device, time) | removed | 39 in 909 M readings |

Evidence: `evidence/step03_clean/`.

### 3.3 Outage definition (step 4, D-006)

Three candidate definitions were compared on the cleaned 2018-2020 data (5-minute slots; a gap > 10 min means
"offline", not "outage"):

| Definition | Units | Unit-days | Positive at X = 60 min | Median event |
|---|---|---|---|---|
| Device: the device is unpowered | 850 | 191,629 | 23.3 % | 80 min (p90 ≈ 12 h) |
| **Site: all (≥ 2) reporting devices unpowered** | **195** | **65,301** | **8.3 %** | **40 min** |
| Area: ≥ 30 % of a district's devices unpowered | 4 | 2,269 | 7.3 % | 30 min |

In a typical 5-minute slot 6-9 % of a district's devices are unpowered for reasons unrelated to the grid
(unplugging). The **site** definition removes most of this noise and keeps enough rows to train on; the area
definition is kept as a check.

**On 2018-2023 (v2):** **99,009 site outage events** at 445 sites (465,226 site-days), median 45 min. The
positive rate at X = 60 min is stable: 9.2 / 7.9 / 9.2 / 7.8 / 8.0 % (2019-2023), and the 2019-2020 values
match v1. Events that touch a data gap are flagged as censored: 18 % of all events in 2019, 9-11 % in
2021-2023. Evidence: `evidence/step04_events/2026-12-10_site_events.md`.

### 3.4 Site × hour panel (step 5)

**13.1 M rows** (site × hour; v1: 2.2 M). It reproduces step 4 exactly (124,636,505 observed site slots,
2,270,877 off). A site is fully off **1.8 %** of the time, while *some* device is off **15 %** of the time,
which confirms the unit choice. Data quality improves over time: mean coverage rises from 54 % (2019) to 84 %
(2023), and the share of site-hours with unknown outage state (fewer than two devices reporting) falls from
44 % to 15 %. Mean voltage rises from ≈ 220 V (2019-2020) to ≈ 230 V (2021-2023) and the share of sagging
readings falls from ≈ 21 % to 7-10 %. Evidence: `evidence/step05_hourly/2026-12-10_site_hourly.md`.

---

## 4. Exploratory data analysis (step 6)

Full numbers: `docs/eda_summary.md`; interpretation: `docs/eda_findings.md`; figures: `report/figures/eda/`.

1. **2018 cannot be labelled.** Only 216 of 6,660 site-days have enough coverage, with zero outages. A's
   quality check explains it: 2018 devices ran firmware 26, which stops reporting when the power goes. 2018 is
   excluded from labels (D-012).
2. **The coverage rule is affordable.** Requiring 80 % of the 24 h window to be observed keeps 47 % of 2019
   site-days but **78-80 % in 2021-2023**; the positive rate of kept rows is the same at 50, 60 and 80 %.
3. **X = 60 min is workable and stable:** 9.9 / 7.9 / 9.6 / 7.9 / 8.0 % of labelled site-days are positive in
   2019-2023; the rate declines smoothly with X (`label_sensitivity.png`).
4. **Timing:** outage starts peak at 09-12 h and around 18 h (`outage_starts_by_hour.png`); weekends have
   ≈ 20 % fewer outages; there is a **season**, with peaks every March-May (`monthly_pos_rate_by_district.png`);
   the **2020 lockdown halved** the rate (11.7 % → 4.9 % → 8.3 % before / during / after).
5. **Outages cluster:** after an outage day the next day is positive 19.0 % of the time vs 7.3 % otherwise
   (2.6×), in every year, so persistence is a strong baseline for C.
6. **Signals (training period only, before 2022-01-01):** the site's own recent outage minutes (1.71× in the
   top fifth), district outage activity (1.40×) and frequency variability (1.32×) raise the positive rate;
   voltage level and sags are weak (1.0-1.09×) (`signal_lift.png`). The voltage shift after 2020 (section 3.4)
   therefore matters little for the model, but C should confirm with feature importance.
7. **Groups:** district positive rates range from 2.2 % (Koforidua) to 17.5 % (Suhum); Mampong is high (14.1 %)
   with many rows. Sites with no experimental group have a higher rate (9.3 %) than Control and Treatment
   (7.3 % each).

**Method note.** Descriptive EDA used all data. The signal analysis, which chooses features, used only data
before the training end (2022-01-01), so feature choice did not look at validation or test years.

**What surprised me and why it matters** *(DRAFT, drafted with AI assistance; B to review and rewrite in own words)*

I expected the hard part of this project to be the model. It turned out to be deciding what an "outage" is.
The obvious label, a device reporting no power, would have taught the model to predict when people unplug
their monitors: almost one device-day in four looked like an outage, with "outages" lasting half a day.
Only when I asked whether the two devices at a site agree did it become clear that most of these events are
local, not grid failures. The second surprise was how much the data itself changes over time: 2018 had
almost no usable sites, the network grew from 5 to 21 districts in 2021, and voltage levels shifted with it.
Adding 2021-2023 was reassuring in one important way: the outage rate stayed between 8 and 10 % in every year,
so training on 2019-2021 and testing on 2023 is a fair test rather than a test on a different world. The
finding that yesterday's outages and outages in the same district are the strongest signals, while voltage
adds little, also sets a clear bar: a model is only useful if it beats the simple rule "expect an outage where
there was one yesterday".

---

## 5. Label (step 7, definition v1)

> For each **site** and day, at **t = 06:00**, **y = 1** if a site outage of **≥ 60 minutes starts in
> [t, t + 24 h)**, otherwise 0. Rows with < 80 % of the window observed are dropped; a short outage cut off
> by a data gap makes the day unknown; labels start on 2019-01-01.

- 547,790 site-days from 2019 → **416,273 labelled**, **35,209 positive (8.5 %)**; 24 % dropped for low
  coverage, 0.1 % as censored.
- Share kept by district: from **26 % (Swedru)** and 61-63 % (Koforidua, Nsawam, Dodowa) to 95 % (Kasoa North).
  Districts with fewer working devices are under-represented (input for D).
- An outage already in progress at 06:00 does not count; the label is about new outages.
- The definition is unchanged from v1. Details and change log: `docs/label_definition.md`; tests in
  `tests/test_labels.py`. Evidence: `evidence/step07_labels/2026-12-10_labels_v1.md`.

---

## 6. Features and leakage control (step 8)

31 model inputs (`f_*`), all computed from data **before** 06:00 on the prediction day (unchanged from v1):

| Family | Examples |
|---|---|
| Site outage history | outage minutes in past 6 / 24 / 168 h; long outages in past 7 days; hours since last long outage |
| Persistence | yesterday's long outage (counted only if already ≥ 60 min at 06:00) |
| District context | district outage minutes per site, past 6 / 24 / 168 h |
| Grid quality | voltage mean / min / sag share / low-voltage share; frequency spread and max deviation (24 / 168 h) |
| Device noise, data quality | device-off minutes; coverage; devices reporting |
| Calendar | weekday, weekend, month |

**Leakage controls**

1. Panel hours are used only if they ended by t.
2. An outage counts as "long" only from the moment it became long (start + 60 min), never by its final length.
   A subtle case caught at design time: an outage starting at 05:30 is *not* yet long at 06:00.
3. **Truncation test:** for 200 random real site-days, all data after the cutoff was deleted and the features
   recomputed. **No value changed** (PASS on v2). The check runs on every build.
4. Six unit tests in `tests/test_leakage.py` cover the edge cases above.
5. **No statistic is learned across rows before the split.** Features such as means, minima and shares are
   computed for one site-day from that site's (or district's) own past readings; nothing is fitted on the
   dataset as a whole (no global mean, mode, scaler or imputer). Each row's values are therefore the same
   whichever split it lands in, so splitting after the features are built causes no leakage. Cleaning
   (section 3.2) works the same way: fixed physical limits, nothing estimated from the data. Anything that
   *is* fitted (scaling, imputation, tuning, thresholds) is the modelling step's job and uses train only.

Feature means differ clearly between outage and normal days for outage history (outage minutes in the past 6 h:
15 vs 3.0; past 24 h: 59 vs 19), persistence (yesterday's long outage: 17.7 % vs 6.9 % of days) and district
activity (38 vs 24 in the past 24 h). Missing values are rare (at most 177 of 414,865 rows per feature).
Evidence: `evidence/step08_features/2026-12-10_features_v2.md`.

---

## 7. Splits and handoff (step 9)

| Split | Period | Rows | Positive rate | Sites |
|---|---|---|---|---|
| train | 2019-01-02 → 2021-12-30 | 161,813 | 9.2 % | 441 |
| val | 2022-01-02 → 2022-12-30 | 127,068 | 7.9 % | 441 |
| test | 2023-01-02 → 2023-12-30 | 125,984 | 8.0 % | 435 |

- **Final (D-007):** the split planned before the data arrived (train to 2021, validate 2022, test 2023). Each
  split holds whole years, so every season appears in training three times and once in validation and test.
- Temporal split with a 24 h embargo at each boundary (1,408 rows dropped), so no label window crosses into the
  next split. `site_fold` (stable hash, 5 folds) supports grouped cross-validation inside train.
- **All 21 districts appear in every split**, but six are very small in training: Swedru (13 rows), Koforidua
  (160), Asesewa (220), Asamankese (245), Suhum (473), Dodowa (613).
- The 2020 lockdown lies in train, so validation and test reflect normal operation.
- Handoff: `ics553/processed/features_v2.parquet` + `.meta.json` + a README with the version history;
  `docs/data_dictionary.md` lists every column, its meaning and null share, plus rules for C and D (fit on train
  only, test once, bootstrap by day). v1 results cannot be compared with v2 results; every model is retrained.

### 7.1 One split for every model (fair benchmarking)

A claim that one model beats another holds only if both were trained, tuned and scored on the **same rows**.
The split is therefore part of the data, not of the modelling code:

| Guarantee | How |
|---|---|
| One fixed split | the `split` column (`train` / `val` / `test`) is written once in `features_v2`; models read it and never re-split |
| No overlap between splits | whole calendar years, 24 h embargo at each boundary |
| One row per site-day | 0 duplicate (`site_id`, `cutoff_ts`) keys in 414,865 rows |
| Same folds inside train | `site_fold` (0-4) is stored, so grouped cross-validation uses identical folds for every model |
| Same file for every model | the version comes from `params.yaml` (`features_version: 2`); the `.meta.json` hash and commit identify the exact build |
| Deterministic | rebuilding gives the same rows and the same split |

The split cannot drift, but a model's **scored rows** still can. Risks and the agreed rules:

1. **Missing values.** 181 rows have at least one null feature (train 53, val 58, test 70). A model that cannot
   take nulls (e.g. logistic regression) must **impute, fitted on train, not drop rows**; otherwise it is scored on
   fewer rows than a model that handles nulls (e.g. LightGBM). C's pipelines do this (median imputer fitted on
   train, `src/outage/models/classical.py`).
2. **Sequence models.** A GRU built from the hourly panel must map its predictions back to the exact
   `features_v2` (`site_id`, `cutoff_ts`) keys.
3. **Versions.** Results from `features_v1` (earlier baseline and logistic regression runs) must not be put in
   the same table as `features_v2` results.
4. **Test once.** Tuning and threshold choice use `val`; `test` is scored once, for all models together.
5. **Same comparison method.** All models are compared with the same day-block paired bootstrap, which itself
   requires identical rows.

**Automatic guard (built by C):** before the results table is built, `check_same_rows` in
`src/outage/models/compare.py` confirms that every model has exactly one score per site-day, for the same
(`site_id`, `cutoff_ts`) keys and the same labels as the reference model, and refuses to build the table
otherwise. Only prediction files of the current features version are loaded, so v1 and v2 results cannot mix.
One possible addition: the check compares models with each other, so it would not notice rows that *every*
model missed; comparing the keys with `features_v2` itself would close that gap.

---

## 8. Limitations and open issues

| Issue | Effect | Status / owner |
|---|---|---|
| Six districts tiny in training (Swedru 13 rows … Dodowa 613) | per-district results noisy; model learns little about them | group or flag in fairness results (D) |
| Coverage rule drops 24 % of site-days, unevenly (Swedru 74 %, Nsawam / Koforidua / Dodowa 37-39 %) | under-represents districts with fewer working devices | documented per district for D |
| Firmware 26 hides outages at 25 Achimota sites (2019-early 2020) | outages undercounted in part of the training data | limitation (A's QC-09) |
| Voltage levels shift after 2020 (≈ 220 → 230 V) | voltage features differ between train and test | weak signal; C to check feature importance |
| Network grows during 2021 (fewer site-days than 2022-2023) | training rows weighted towards older, smaller network | reported, no action |
| 344 devices change site at some point | device history is not used; site-level label unaffected | inherent to the data |
| Rows not independent (shared district outages) | naïve CIs too narrow | bootstrap by day (C) |
| Site definition needs ≥ 2 devices | single-device sites cannot be labelled | inherent to the data |
| Label confirmation, censoring rule | label could still change | A, C to confirm |
| Models could be scored on different rows (dropped null rows, GRU key mapping, v1 results mixed in) | unfair model comparison | handled: rules in section 7.1, checked by C's `check_same_rows` |

---

## 9. Reproducibility

```bash
pip install -e .                       # Python 3.12; see README quick start (Windows / macOS / Colab)
python -m outage.pipeline check        # paths, sources, versions
python -m outage.pipeline ingest       # slow, resumable; one source per machine (--source NAME)
python -m outage.pipeline events && python -m outage.pipeline process
python -m outage.pipeline eda && python -m outage.pipeline labels && python -m outage.pipeline features
pytest                                 # 83 tests
```

Still to do (B): pinned `requirements.txt` check, Datasheet, clean-machine test, data README, slide 2, `v1.0` tag.

---

## 10. Process and use of AI tools

- **Way of working:** each step was designed first, open questions were decided by B, then the step was
  written, tested, run on the full data, and recorded (evidence file, decision, learning, progress board). The
  v2 rebuild followed the same cycle one step at a time, with a check after each step.
- **Decisions owned by B:** columns kept, storage layout, cleaning rules, site-level label, X, coverage
  threshold, 2018 exclusion, feature list, signal cut-off, split (with the team), moving to v2.
- **AI use:** Claude Code assisted with code, tests, running the pipeline and drafting; every use is in
  `docs/ai_use_log.md`. No raw or personal data was given to the tool by B; only aggregate outputs were read.
- **Lessons** (`learnings/log.md`): look at the data before freezing a design; "unusual" is not "wrong"; what a
  sensor measures is not always what you want to predict; decide what you may look at before you look. New in
  v2 (not yet in the log): code that works on two years may not scale to five.

**Contribution statement (Member B, Data lead)** *(DRAFT, drafted with AI assistance; B to review, correct and sign)*

*What I did.* I was responsible for the data, preprocessing, exploratory analysis and features. I organised
access to the GridWatch data (Drive and a local copy), cleaned up duplicate files, and set the rule that each
source supplies whole years, which let A ingest 2021-2023 on another machine and let me add it without
re-processing 2018-2020. I planned the pipeline as nine steps and took each one through the same cycle: agree
the design, decide the open questions, build and test, run on the full data, and record the evidence. The
decisions in this section are mine: which columns to keep and which personal columns to drop, the cleaning
rules (including keeping low voltage as a real signal), measuring outages at site level, X = 60 minutes, the
80 % coverage rule, excluding 2018 from labels, the feature list, and restricting the signal analysis to
training-period data. When the full 2018-2023 data arrived I verified A's ingest against its manifest, added
the 46 missing days, rebuilt steps 4-9 step by step, made the pipeline memory-safe for five years of data, and
delivered `features_v2` with the final split. I briefed A, C and D on every point that affects their work and
reviewed and merged the team's branches.

*How I used AI.* I used Claude Code to write and test code, run the pipeline and draft documents, under my
direction. I reviewed its outputs, checked the numbers against the evidence files, and made the decisions
myself. Every use is logged in `docs/ai_use_log.md`. No raw or personal data was given to the tool.

*What I learned.*
- **Look at the data before freezing a design.** Inspecting two raw days changed the storage layout and
  exposed the device-disagreement problem.
- **What a sensor measures is not always what you want to predict.** Choosing the label unit was the most
  important modelling decision I made.
- **"Unusual" is not "wrong".** Low voltage looks like an outlier but is real and informative.
- **Decide what you may look at before you look.** Leakage can come from the analyst, not only from code.
  Feature selection must stay inside the training period.
- **Code that works on one year may not scale to five.** Seven times more data exposed memory problems that
  never appeared on 2018-2020; writing intermediate results to disk fixed them without changing any result.
- **Leave evidence behind.** Every number I report can be traced to a file and a command.

*Signed:* ______________________ (Member B) · *Date:* __________

---

### Appendix: figures

![Sites usable per month](../figures/eda/sites_usable_monthly.png)
![Label sensitivity](../figures/eda/label_sensitivity.png)
![Outage starts by hour](../figures/eda/outage_starts_by_hour.png)
![Monthly positive rate by district](../figures/eda/monthly_pos_rate_by_district.png)
![Past-24 h signals](../figures/eda/signal_lift.png)
