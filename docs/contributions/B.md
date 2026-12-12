# Contribution statement: B (Data lead), Isaac Amoah

The signed statement is [`Contribution Statement B - Isaac Amoah.pdf`](Contribution%20Statement%20B%20-%20Isaac%20Amoah.pdf) in this folder; the text is below.

## What I built, decided and wrote

I was responsible for the data, preprocessing, exploratory analysis and features. I organised access to the
GridWatch data, removed duplicate files, and set the rule that each source supplies whole years, which let
A ingest 2021-2023 on another machine without re-processing 2018-2020. I built the nine-stage pipeline
(ingest, cleaning, outage events, hourly panel, EDA, labels, features and splits), with a metadata file on
every output and automated tests, including a truncation test for leakage. When the full 2018-2023 data arrived I verified A's ingest,
added the 46 missing days, made the pipeline memory-safe for five years of data and delivered `features_v2`
(414,865 site-days, 31 features) with the final split. The data decisions were mine: which columns to keep
and which personal columns to drop, the cleaning rules (keeping low voltage as a real signal), measuring
outages at site level, the 60-minute threshold, the 80 % coverage rule, excluding 2018, the feature list,
and restricting the signal analysis to training years. I wrote the data and pipeline section of the report
(Section IV), the data README and the evidence files for each step.

## What I reviewed

I reviewed and merged the team's branches, ran the clean-machine test that reproduced the validation results
table from a fresh copy of the repository, and added a check that every model is scored on every row of the
split (PR #18), so model comparisons are like for like.

## What I learned

- **What a sensor measures is not always what you want to predict.** A device reporting "no power" is
  usually not a grid outage; choosing the site as the unit was the most important decision I made.
- **Decide what you may look at before you look.** Leakage can come from the analyst, not only from code,
  so feature choice stayed inside the training years.
- **"Unusual" is not "wrong".** Low voltage looks like an outlier but is real and informative.
- **Code that works on two years may not scale to five.** Writing intermediate results to disk fixed the
  memory problems without changing any result.

*AI use:* I used Claude Code for code, tests, running the pipeline and drafting, under my direction; I
reviewed its outputs and made the decisions. Uses are listed in the team's AI-use declaration.

*Signed:* ______________________ · *Date:* __________
