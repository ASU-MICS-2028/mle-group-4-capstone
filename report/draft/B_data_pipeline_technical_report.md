# Technical report (draft): Data, preprocessing, EDA and features

**Project:** Outage risk forecasting for Accra using nLine GridWatch data (ICS553 capstone)
**Author:** Member B (Data lead) · **Status:** DRAFT v0.1, 9 Dec 2026 · **For:** A (report assembly, "Data and Pipeline" section), C, D
**Scope:** everything B delivered up to the `features_v1` handoff (pipeline steps 1-9)

> Every number in this draft comes from a generated file in `evidence/`, `report/tables/eda/` or
> `docs/`. Links are given per section. Paragraphs marked *DRAFT, drafted with AI assistance* (end of section 4 and section 10) must be reviewed and rewritten by B before submission.

---

## 1. Summary

B built a reproducible pipeline that turns 869 days of raw GridWatch readings (2018-2020, 146.5 million
readings from 851 devices at 197 sites) into a leakage-tested table of **53,445 site-day predictions with 31
features**, handed to the modelling (C) and fairness (D) leads as `features_v1.parquet`.

The main finding of the data work is that **a single device reporting "no power" is usually not a grid
outage**: two devices at the same site disagree 94-98 % of the time, and a device-level label would mark 23 %
of days as outage days. The project therefore predicts outages at **site level** (all devices at a site off),
which gives a realistic 8.5 % positive rate and plausible outage lengths (median 40 min).

| Deliverable | Where | Status |
|---|---|---|
| Pipeline code, 9 stages, one command each | `src/outage/`, `python -m outage.pipeline <stage>` | ✅ |
| 56 automated tests (incl. leakage tests) | `tests/` | ✅ all pass |
| Frozen label v1 | `docs/label_definition.md` | ✅ (A, C to confirm) |
| EDA tables, figures, findings | `report/tables/eda/`, `report/figures/eda/`, `docs/eda_findings.md` | ✅ |
| `features_v1.parquet` + data dictionary | team Drive `ics553/processed/`, `docs/data_dictionary.md` | ✅ (split provisional) |
| Evidence for every step | `evidence/step00…step09/` | ✅ |
| Decisions D-006 to D-012 | `knowledge/decisions/` | ✅ / D-007 provisional |

---

## 2. Data

### 2.1 Source and access

- **Dataset:** nLine GridWatch, Accra. One CSV per day; each row is one reading from one device
  (power state, voltage, frequency, battery, timestamps, site and district metadata).
- **Licence:** CC BY-NC 4.0. Raw data is never committed to the repository or uploaded to AI tools; it is
  shared only through a Drive folder restricted to named teammates (D-004).
- **Holdings:** 2018-2020 on Google Drive (869 daily files used); 2021-2023 still on a teammate's laptop.
  The 22 files of 2021 that were partly on Drive are deliberately excluded so that each source supplies
  whole years (D-008).
- **Housekeeping:** 1,247 duplicate copies (`… (1).csv`) were removed from the Drive 2020 folder; one
  remaining duplicate name is excluded by the file rules. Evidence: `evidence/step00_data_access/`.

### 2.2 What the raw data looks like

| Property | Value | Evidence |
|---|---|---|
| Days / readings | 869 days, 146.5 M readings | `step02_ingest/…_ingest_full_run_2018_2020.md` |
| Devices / sites / districts | 851 / 197 / 5 (Achimota, Dansoman, Kaneshie, Mampong, Kwabenya) | same |
| Reporting interval | ≈1.5 min (2019), ≈2 min (2020) | `step02_ingest/…_inspect_*.txt` |
| Site structure | usually 2 devices per site | same |
| Agreement of devices at a site | disagree on power state 94-98 % of the time | same |
| Network growth | few devices in 2018; most sites from 2019; Mampong only from Oct 2020 | `sites_usable_monthly.png` |
| Fairness metadata | district, experimental group (Control / Treatment / blank); **no household vs business column** | `group_counts.csv` |

**Privacy.** The raw files contain a respondent ID and site coordinates. These are dropped at ingestion and
never stored, printed or shared (a test fails if a personal column is mapped).

---

## 3. Pipeline

### 3.1 Design

```
raw daily CSVs (Drive / local copy, per source)
   │ 2 ingest   keep 11 columns + metadata, fix types, drop personal columns → one Parquet per day
   │ 3 clean    rules R1-R8, applied on the fly (no second copy)
   │ 4 events   5-min site slots → site-level outage events
   │ 5 process  site × hour panel (coverage, outage minutes, voltage/frequency statistics)
   │ 6 eda      tables, figures, summary
   │ 7 labels   frozen site-day labels
   │ 8-9 features  31 past-only features, truncation test, splits → features_v1.parquet
```

- **One settings file** (`params.yaml`) holds every threshold; each output has a `.meta.json` with the
  settings hash, so any file can be traced to the settings that made it.
- **Multi-source:** each machine ingests the years it holds; only the compact, personal-data-free Parquet is
  shared (≈25× smaller than the CSVs). When 2021-2023 arrives, only the new years are ingested; steps 4-9
  rebuild in about 15 minutes (`src/outage/data/README.md`).
- **Resumable ingest** with a fingerprint check, atomic writes and a manifest per source.
- **Run times on a laptop** (2018-2020): ingest is the slow step (hours, I/O bound); events 1.5 min,
  panel 2.5 min, EDA 3 s, labels 1 s, features + splits 10 s.

### 3.2 Cleaning (step 3, D-011)

Rule of thumb adopted: **"unusual" is not "wrong"**. Impossible values become null; nothing is clipped and no
row is deleted.

| Rule | Action | Share affected |
|---|---|---|
| Voltage outside 0-300 V | null | 0.011 % |
| Frequency outside 45-55 Hz (powered) / any frequency while unpowered | null | 0.25 % |
| Battery outside 0-100 % | null | small |
| Power flag contradicts voltage (powered < 50 V, unpowered > 150 V) | flagged `power_conflict`, excluded from outage detection | 0.08 % (1.9 % in 2018) |
| Low voltage 150-200 V | **kept**: a real grid condition and a candidate warning signal | 11.6 % of powered readings |
| Duplicate (device, time) | removed | none found |

Evidence: `evidence/step03_clean/`.

### 3.3 Outage definition (step 4, D-006)

Three candidate definitions were compared on all cleaned data (5-minute slots; a gap > 10 min means "offline",
not "outage"):

| Definition | Units | Unit-days | Positive at X = 60 min | Median event |
|---|---|---|---|---|
| Device: the device is unpowered | 850 | 191,629 | 23.3 % | 80 min (p90 ≈ 12 h) |
| **Site: all (≥ 2) reporting devices unpowered** | **195** | **65,301** | **8.3 %** | **40 min** |
| Area: ≥ 30 % of a district's devices unpowered | 4 | 2,269 | 7.3 % | 30 min |

In a typical 5-minute slot 6-9 % of a district's devices are unpowered for reasons unrelated to the grid
(unplugging). The **site** definition removes most of this noise and keeps enough rows to train on; the
area definition is kept as a check. Result: **14,727 site outage events**. Events that touch a data gap
are flagged as censored (13-15 % of events ≥ 60 min). Evidence: `evidence/step04_events/`.

### 3.4 Site × hour panel (step 5)

2.23 M rows (site × hour). It reproduces step 4 exactly (16,836,727 observed site slots, 311,582 off).
A site is fully off **1.9 %** of the time, while *some* device is off **15 %** of the time, which confirms the
unit choice. The outage state is unknown in 44 % (2019) and 26 % (2020) of site-hours, because fewer than
two devices reported. Evidence: `evidence/step05_hourly/`.

---

## 4. Exploratory data analysis (step 6)

Full numbers: `docs/eda_summary.md`; interpretation: `docs/eda_findings.md`; figures: `report/figures/eda/`.

1. **2018 cannot be labelled.** Only 134 site-days have enough coverage, with zero outages (sites had a
   single device). 2018 is excluded from labels (D-012).
2. **The coverage rule is costly but necessary.** Requiring 80 % of the 24 h window to be observed keeps
   44 % of 2019 and 67 % of 2020 site-days; lowering it to 50 % adds only ≈ 6 % rows of lower quality.
3. **X = 60 min is workable:** 9.8 % (2019) and 7.9 % (2020) of labelled site-days are positive; the rate
   declines smoothly with X (`label_sensitivity.png`).
4. **Timing:** outage starts peak at 09-11 h and 18-20 h (`outage_starts_by_hour.png`); weekends have ≈ 40 %
   fewer outages; the **2020 lockdown halved** the rate (11.7 % → 4.9 % → 8.3 % before / during / after).
5. **Outages cluster:** after an outage day the next day is positive 17.6 % of the time vs 7.7 % otherwise
   (leakage-safe version), so persistence is a strong baseline for C.
6. **Signals (training period only, before 2020-04-01):** district outage activity, the site's own recent
   outage minutes and frequency variability raise the positive rate ≈ 1.8× in their top fifth; voltage
   level and sags are weak (≈ 1.2×) (`signal_lift.png`).
7. **Groups:** Mampong has the highest rate (17.6 %) but appears only from October 2020; Kwabenya is a single
   site; sites with no experimental group have a higher rate (11.9 %).

**Method note.** Descriptive EDA used all data. The signal analysis, which chooses features, used only data
before the provisional training end, so feature choice did not look at validation or test months.

**What surprised me and why it matters** *(DRAFT, drafted with AI assistance; B to review and rewrite in own words)*

I expected the hard part of this project to be the model. It turned out to be deciding what an "outage" is.
The obvious label, a device reporting no power, would have taught the model to predict when people unplug
their monitors: almost one device-day in four looked like an outage, with "outages" lasting half a day.
Only when I asked whether the two devices at a site agree did it become clear that most of these events are
local, not grid failures. The second surprise was how much the data itself changes over time: 2018 had
almost no usable sites, Achimota more than doubled its sites in early 2020, Mampong appears only in the last
three months, and the lockdown cut outages in half. For the model this means two things. First, the label
now describes shared grid events, so anything the model learns is about the grid, not about household
behaviour. Second, results will depend strongly on which months fall in train, validation and test, so the
split is a modelling decision in its own right and must be reported together with the scores. The finding
that yesterday's outages and outages in the same district are the strongest signals, while voltage adds
little, also sets a clear bar: a model is only useful if it beats the simple rule "expect an outage where
there was one yesterday".

---

## 5. Label (step 7, frozen v1)

> For each **site** and day, at **t = 06:00**, **y = 1** if a site outage of **≥ 60 minutes starts in
> [t, t + 24 h)**, otherwise 0. Rows with < 80 % of the window observed are dropped; a short outage cut off
> by a data gap makes the day unknown; labels start on 2019-01-01.

- 93,318 site-days from 2019 → **53,771 labelled**, **4,564 positive (8.5 %)**; 42 % dropped for low coverage,
  0.1 % as censored. Share kept by district: 54 % (Achimota) to 77 % (Mampong).
- An outage already in progress at 06:00 does not count; the label is about new outages.
- Details and change log: `docs/label_definition.md`; 10 tests in `tests/test_labels.py`.

---

## 6. Features and leakage control (step 8)

31 model inputs (`f_*`), all computed from data **before** 06:00 on the prediction day:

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
   recomputed. **No value changed** (PASS). The check runs on every build and stops the pipeline on failure.
4. Six unit tests in `tests/test_leakage.py` cover the edge cases above.

Feature means differ clearly between outage and normal days for outage history (e.g. outage minutes in the
past 6 h: 13.3 vs 3.2) and district activity (42.7 vs 24.5 in the past 24 h). Evidence: `evidence/step08_features/`.

---

## 7. Splits and handoff (step 9)

| Split | Period | Rows | Positive rate | Sites |
|---|---|---|---|---|
| train | 2019-01-02 → 2020-04-29 | 25,482 | 9.3 % | 149 |
| val | 2020-05-02 → 2020-08-29 | 12,869 | 7.5 % | 141 |
| test | 2020-09-02 → 2020-12-30 | 15,094 | 8.1 % | 187 |

- Temporal split with a 24 h embargo at each boundary (326 rows dropped), so no label window crosses into
  the next split. `site_fold` (stable hash, 5 folds) supports grouped cross-validation inside train.
- The lockdown lies in train, so validation reflects normal operation.
- **Provisional (D-007):** chosen because 2021-2023 is not yet available. Changing it is a one-line edit in
  `params.yaml` and a 10-second re-run (published as `features_v2`).
- Handoff: `ics553/processed/features_v1.parquet` + `.meta.json`; `docs/data_dictionary.md` lists every
  column, its meaning and null share, plus rules for C and D (fit on train only, test once, bootstrap by day).

---

## 8. Limitations and open issues

| Issue | Effect | Status / owner |
|---|---|---|
| Only 2018-2020 available | short history; provisional split; only one year of each season in training | waiting for 2021-2023 (A) |
| Mampong only in the test period | model never trained on it; tested on a "new area" | report as limitation or move test start (A, C) |
| Coverage rule drops 42 % of site-days | fewer rows; sites with fewer working devices are under-represented | documented per district for D |
| Dansoman / Kaneshie ≈ 3 % positive in test | noisy per-district results | wide CIs expected (C, D) |
| Rows not independent (shared district outages) | naïve CIs too narrow | bootstrap by day (C) |
| Site definition needs ≥ 2 devices | single-device sites cannot be labelled | inherent to the data |
| Alert budget (20/day) set for sensors | too generous for ≈ 194 sites | A to revise |
| Label confirmation, censoring rule | label could still change | A, C to confirm (briefing note) |

---

## 9. Reproducibility

```bash
pip install -e .                       # Python 3.12; see README quick start (Windows / macOS / Colab)
python -m outage.pipeline check        # paths, sources, versions
python -m outage.pipeline ingest       # slow, resumable
python -m outage.pipeline events && python -m outage.pipeline process
python -m outage.pipeline eda && python -m outage.pipeline labels && python -m outage.pipeline features
pytest                                 # 56 tests
```

Still to do (B): pinned `requirements.txt`, Datasheet, clean-machine test, data README, slide 2, `v1.0` tag.

---

## 10. Process and use of AI tools

- **Way of working:** each step was designed first, open questions were decided by B, then the step was
  written, tested, run on the full data, and recorded (evidence file, decision, learning, progress board).
- **Decisions owned by B:** columns kept, storage layout, cleaning rules, site-level label, X, coverage
  threshold, 2018 exclusion, feature list, signal cut-off, provisional split.
- **AI use:** Claude Code assisted with code, tests and drafting; every use is in `docs/ai_use_log.md`. No raw
  or personal data was given to the tool; only aggregate outputs were read.
- **Lessons** (`learnings/log.md`): look at the data before freezing a design; "unusual" is not "wrong"; what a
  sensor measures is not always what you want to predict; decide what you may look at before you look.

**Contribution statement (Member B, Data lead)** *(DRAFT, drafted with AI assistance; B to review, correct and sign)*

*What I did.* I was responsible for the data, preprocessing, exploratory analysis and features. I organised
access to the GridWatch data (Drive and a local copy), cleaned up duplicate files, and set the rule that each
source supplies whole years so the 2021-2023 data can be added later without re-processing 2018-2020. I
planned the pipeline as nine steps and took each one through the same cycle: agree the design, decide the
open questions, build and test, run on the full data, and record the evidence. The decisions in this section
are mine: which columns to keep and which personal columns to drop, the cleaning rules (including keeping
low voltage as a real signal), measuring outages at site level, X = 60 minutes, the 80 % coverage rule,
excluding 2018 from labels, the feature list, restricting the signal analysis to training-period data, and
the provisional split. I briefed A, C and D on every point that affects their work
(`docs/team_notes/2026-12-09_B_to_A_C_D.md`) and delivered `features_v1` with a data dictionary.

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
- **Leave evidence behind.** Every number I report can be traced to a file and a command.

*Signed:* ______________________ (Member B) · *Date:* __________

---

### Appendix: figures

![Sites usable per month](../figures/eda/sites_usable_monthly.png)
![Label sensitivity](../figures/eda/label_sensitivity.png)
![Outage starts by hour](../figures/eda/outage_starts_by_hour.png)
![Monthly positive rate by district](../figures/eda/monthly_pos_rate_by_district.png)
![Past-24 h signals](../figures/eda/signal_lift.png)
