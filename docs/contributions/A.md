# Contribution statement: A (Problem lead), Henry Olletey

> *DRAFT prepared with AI assistance (Claude Code) from the PRs, the quality log and the AI-use log. Rewrite in
> your own words and write "What I learned" yourself before submission (brief §9: deliverables must be your
> own, critically evaluated work).*

## What I built

- **The complete raw dataset.** Downloaded all 2,010 daily GridWatch files (2018-2023, ~246 GB) from nLine's
  public bucket and checked every file against the bucket's listed size (QC-03). Found 46 days missing from
  the team Drive and filled them (QC-04).
- **The 2021-2023 ingest** (1,095 days, 758 M readings) with B's pipeline, with an ingest fingerprint matching
  B's run (QC-05). This made the five-year features_v2 and the original split possible.
- **Data-quality checks QC-06 to QC-12**, including the finding that firmware-26 sensors hide outages, a
  sensitivity check showing it does not change model results, and the analysis showing each site is a fixed,
  transformer-area location (QC-10, QC-11, site reference table).
- **The locked final test scoring**: a guard that records the single 2023 scoring and flags any rerun.

## What I decided

- **The decision framing**: an ECG planner ranks **10 sites a day** (D-013), with the site, not the sensor or
  feeder, as the unit.
- **The original split** (train ≤ 2021, validate 2022, test 2023), with no fallback (D-007).
- **The cost matrix**: a missed outage costed at 10× a wasted crew visit, stated as an assumption backed by
  verified sources and tested at 5:1 and 20:1.
- To keep the firmware-26 rows in training, and the wording on project scope (Accra and nearby towns).

## What I wrote

Report §1 Introduction, §3 Problem Formulation and Cost Matrix, the logistic regression derivation (§5),
§8 Limitations, §9 Reproducibility, the related-work table (citations verified against the sources), the
README framing, and the presentation story with speaker notes and defence answers.

## What I reviewed

The app (#3), all modelling PRs (#4, #5, #10, #12; approved and merged #12 after checking the fixes and
running the full test suite), and the neural-network notebooks, including the alert-budget mismatch.

## What I learned

On this project, I learned the improtance of framing a decision before modeling. It is usually beneficial to have a contextual understanding of the research problem to make these crucial decisions. Fundamentally, the quality of the research hinges on our knowledge of not only how the built systems function but also how the users interact and are affected by it.

The data quality checks I conducted highlighted the importance of understanding these systems in detail beyond what is required to run machine learning models. It is how I discovered some limitations to the scope and validity of our findings, communicating the caveats. This will definitely be at the forefront of my mind on future research work I conduct.
