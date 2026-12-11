---
title: "Technical report: Problem framing, data acquisition and quality, evaluation, and reporting"
subtitle: "Outage risk forecasting for Accra using nLine GridWatch data (ICS553 capstone, Group 4)"
author: "Member A (Problem lead): Henry Olletey"
date: "11 December 2026 · DRAFT v1.0"
---

**Scope:** everything A delivered in the project: the problem formulation and decisions, the raw data and
its quality checks, the final test scoring, the literature, the reviews of teammates' work, and the report and
presentation material. **For:** the team's final combined technical report (sections from B, C and D follow
the same structure).

> Every number below comes from a file in the repository: `knowledge/dataset/quality_checks_log.md` (QC-01
> to QC-12), `knowledge/decisions/README.md` (D-006 to D-013), `evidence/`, and `report/tables/`. File names
> are given per section.

# 1. Summary

A framed the project as a concrete daily decision for the Electricity Company of Ghana (ECG): **each morning
at 06:00, which 10 transformer areas (GridWatch sites) should a maintenance planner inspect, given the risk of
a new outage of at least 60 minutes in the next 24 hours?** A set the evaluation around that decision (a fixed
budget of 10 alerts a day, a 10:1 cost matrix with stated assumptions, and the original temporal split: train
2019-2021, validate 2022, test 2023).

On the data side, A downloaded and verified the complete raw dataset (2,010 daily files, 2018-2023), filled
46 days missing from the team's shared copy, ran the 2021-2023 ingest that made the five-year dataset
possible, and ran twelve recorded data-quality checks. The most important finding was that **sensors on one
firmware version (26) went silent instead of reporting outages**; a sensitivity check showed this does not
change model results. A also showed that each site is a fixed, locatable place at transformer scale, so every
alert points a crew somewhere real.

A ran the **final, single scoring of the 2023 test year** for the classical models, behind a guard that
records the run and refuses any second attempt. All three models (random forest, LightGBM, logistic
regression) beat the persistence baseline: **about 3.2 of every 10 daily alerts hit a real outage, against 2.8
for the best simple rule and 0.8 for a random pick**, and they cost less at every cost ratio tested.

A also wrote the problem formulation, introduction, related work, limitations, conclusion, reproducibility
statement and the logistic regression derivation; verified every cited source; reviewed all modelling and app
pull requests; and contributed the framing, evaluation-explainer and contributions slides to the team deck.

# 2. Problem formulation (LO1)

## 2.1 Decision and decision-maker

- **Decision-maker:** an ECG maintenance planner.
- **Decision:** every morning at 06:00, which **10 sites** to inspect, or where to pre-position crews, for the
  next 24 hours (decision D-013, `params.yaml: decision.alert_budget_per_day = 10`).
- **Why 10:** a crew-capacity assumption. On a typical 2022-2023 day about **350 sites** have a usable label
  and a median of **20** have an outage, so 10 alerts cover about 3% of sites and at most half of a typical
  day's outages. The list must be selective. The earlier value of 20 exceeded the daily number of outages.
- **Why sites, not sensors or feeders:** a GridWatch site is 2-3 sensors under roughly one transformer
  (Klugman et al., 2021). A single sensor going dark is usually a customer unplugging it; the public data has
  no feeder or transformer identifiers, so feeders cannot be predicted or evaluated.

## 2.2 Label and task

- **Label (D-006, confirmed):** for each site and day at 06:00, *y* = 1 if an outage of at least 60 minutes
  **starts** in the next 24 hours, where a site is in outage when all of its reporting sensors (at least two)
  are unpowered. Site-days with less than 80% of the window observed are dropped.
- **Task:** supervised binary classification on time series, evaluated as a **ranking** under the fixed budget.
  The models output a probability for every site; each day the sites are sorted and the top 10 are alerted.
- **Split (D-007, decided by A, confirmed by the modelling side):** train 2019-2021, validate 2022, test 2023,
  24-hour gap between splits, no fallback. This replaced a provisional 2019-2020 split once 2021-2023 data was
  available.

## 2.3 Cost matrix and its assumptions

| | Outage | No outage |
|---|---|---|
| **Alerted** | crew nearby: cost 0 (assumed) | wasted visit: cost 1 |
| **Not alerted** | missed outage: cost 10 | nothing to do: cost 0 |

The 10:1 ratio is an **assumption**, not a measurement; no public source prices an ECG crew visit. The
assumptions, stated explicitly in the report and on slide 3:

1. **A wasted visit = 1:** one crew trip is the unit.
2. **A missed outage = 10:** it hits about 230 customers at once (nLine: ~2 million customers, 8,535
   low-voltage transformers); households are willing to pay about GHS 67 (~US$17) a month, 7% of income,
   for reliable supply (Amoah et al., 2019); removing outages could raise small and medium manufacturers'
   productivity by about 10%, and generators do not insulate firms from the loss (Abeberese et al., 2021).
3. **A caught outage = 0:** optimistic; savings are an upper bound.
4. **Same cost for every site and every hour of outage:** a simplification. Weighting costs by outage
   duration is listed as future work.

The ratio does **not** change which sites are alerted (the list is always the top 10); it changes the
reported cost of each model. Results are reported at 5:1, 10:1 and 20:1.

# 3. Raw data acquisition and integrity

| Check | What A did | Result |
|---|---|---|
| **QC-03** raw copy | Downloaded every daily CSV (2018-07-01 to 2023-12-31) from nLine's public bucket with a resilient downloader; compared every file's size with the bucket listing | **2,010 files, every one matches** (2018: 184, 2019: 365, 2020: 366, 2021-2023: 365 each); no truncation |
| **QC-04** team copy | Compared the team Drive's 2018-2020 files with the verified copy | **46 days missing** (all of July 2018 and 15 days in 2019-2020) plus one duplicate file; A copied the missing days to Drive; B re-ingested them |
| **QC-05** 2021-2023 ingest | Ran B's ingest code on A's machine (`--source local_2021_2023`) | 1,095/1,095 days, **758,346,668 readings**, no rows dropped, ingest fingerprint `4c8c168c0ec3` identical to B's 2018-2020 run |

The 2021-2023 ingest output (4.8 GB Parquet) was shared through Drive, which made `features_v2` (2019-2023,
414,865 labelled site-days) and the original split possible. Personal fields (respondent IDs, coordinates)
are dropped at ingest (D-009) and appear in no shared file.

# 4. Data-quality investigations

A ran nine further checks, each recorded with its method, result and evidence in the QC log.

| Check | Question | Finding | Consequence |
|---|---|---|---|
| **QC-06** | Does a firmware version change how power loss is reported? | **Firmware 26 goes silent instead of reporting outages** (0.7% vs 12.7% of readings unpowered, same district and year; 8× more likely to go silent after an "off" reading). Every 2018 device ran it | Explains why 2018 shows almost no outages (supports D-012: 2018 excluded from labels) |
| **QC-07** | Do sensors without an SD card lose data at outages? | No SD effect, but **every sensor** is 2-2.5× more likely to go silent right after an "off" reading | Missing data are not random: **outage counts are a lower bound** |
| **QC-08** | Do weak-signal sites lose more labelled days? Any gap between evaluation groups? | Signal strength barely matters (Spearman 0.09); Treatment 87.3% vs Control 87.9% of days kept; districts 82-96% | No signal bias; district spread reported to the fairness review |
| **QC-09** | Which sites carry firmware-26 devices? | **25 sites, all in Achimota**, last seen 2 March 2020, so **training data only**; site list in `report/tables/quality/` | Validation and test years unaffected |
| **QC-10** | Can a site prediction be taken to an identifiable place? | Every sensor at a site shares **one recorded location**; 447 sites; median 452 m apart | A site is a transformer-area place a crew can reach |
| **QC-11** | Is each site's location stable? | Over all 2,010 days, **no site moved or changed district** | Built a site location reference table (kept off GitHub, Drive only) for a possible tool |
| **QC-12** | Does training on the firmware-26 rows change model results? | Labels there are undercounted (2.5% vs 8.6% positive), but removing the 1,896 rows changes validation PR-AUC by **+0.0002** (95% CI −0.0001 to +0.0003), no more than removing random rows | **Keep the rows**; report as a known limitation |

Two further checks corrected the team's numbers: the claim that two sensors at a site "disagree 94-98% of the
time" came from two single days and applies only to moments when some sensor is off; on the full 2019-2023
data, **when a sensor is off, another at the same site still has power about 88% of the time** (any sensor off
14.9% of the time, all off 1.8%). The deck was corrected. Of the 27 raw columns, 13 are dropped at ingest,
14 kept, and **7 feed the 31 model features** (time, device, site, power on/off, voltage, frequency,
district).

# 5. Final evaluation on the 2023 test year (LO4)

## 5.1 Procedure and the rerun guard

- The three classical models were refitted from `features_v2` with the settings chosen on 2022 in PR #12
  (seed 42); A first confirmed the **validation results reproduce PR #12 exactly**.
- The 2023 test year was then scored **once** (`python -m outage.models.predict --final`), and
  `python -m outage.models.compare --split test` built the comparison and cost tables.
- A added a **guard** to `predict.py`: the run is recorded in `evidence/step10_test/test_scoring_record.json`
  (who, when, git commit, settings hash, a hash of every predictions file). A second run is refused and the
  attempt logged; a rerun is allowed only with a stated reason (e.g. a scoring bug), which is also logged. A
  deliberate test attempt was refused as designed (3 automated tests).

## 5.2 Results (2023, 363 days, 125,984 site-days, 10 alerts a day)

| Model | PR-AUC [95% CI] | Recall@10 | Precision@10 (hits per 10) | Calibration error |
|---|---|---|---|---|
| Random forest | 0.194 [0.181, 0.208] | 11.3% | 0.316 (3.2) | 0.016 |
| LightGBM | 0.190 [0.179, 0.205] | 11.0% | 0.307 (3.1) | 0.016 |
| Logistic regression | 0.181 [0.169, 0.196] | 10.9% | 0.304 (3.0) | 0.009 |
| Persistence, 7 days (baseline) | 0.166 [0.153, 0.181] | 10.0% | 0.280 (2.8) | n/a |
| Persistence, yesterday | 0.099 [0.090, 0.109] | 7.2% | 0.200 (2.0) | n/a |
| Random 10 sites | 0.080 | 2.9% | 0.080 (0.8) | n/a |

- **All three models beat persistence** on PR-AUC and recall@10; every paired 95% interval (day-level
  bootstrap) excludes zero. The models are close to one another and should be reported as tied.
- **Cost per day (c_FP = 1):** the models are cheaper than persistence at 5:1, 10:1 and 20:1. At 10:1, random
  forest saves 3.9 units a day [2.3, 5.7].
- **The final models are well calibrated** (unweighted, calibration error 0.009-0.016), so a site's score can
  be read as its chance of an outage. A corrected earlier report wording that had said otherwise.

## 5.3 How the metrics should be read

A worked through the metrics with the predictions so that every member can explain them:

- **Precision@10** = correct alerts ÷ alerts sent = 1,146 ÷ 3,630 = 0.316: about 3 in 10 alerts are real.
- **Recall@10** = correct alerts ÷ outages = 1,146 ÷ 10,125 = 0.113. With about 28 outages a day and 10
  crews, **even a perfect list reaches only 33%**, so most missed outages are a crew-capacity limit, not a
  model failure.
- **A typical day:** 3.2 true positives, 6.8 false positives, 24.7 false negatives, ~312 true negatives; at
  10:1 that costs about 254 units, matching the cost table. Each extra correct alert is worth 11 units (it
  removes a wasted visit and a missed outage), which is where the saving over persistence comes from.
- **Why not accuracy:** a model that always says "no outage" is 92% accurate and catches nothing; our model
  is 90.9% accurate and catches 3.2 outages a day. Accuracy prefers the useless model.
- **Why ranking, not a 0.5 cut-off:** logistic regression never exceeds a probability of 0.5 on the 2023 data,
  because outages are rare and its probabilities are honest. The default rule would alert no one; ranking by
  probability alerts sites whose risk (around 0.2) is still about 2.5 times the average.

# 6. Literature (LO7)

A found and verified (against the publisher record, abstract or full text) every source used for the
problem formulation and methods choices, and recorded each in `knowledge/literature/related_work.md` and
`report/paper/references.bib`.

| Choice | Source |
|---|---|
| Site as the prediction unit; how sites were placed | Klugman et al., *IPSN* 2021 |
| PR-AUC and precision/recall instead of accuracy or ROC | Saito & Rehmsmeier, *PLoS ONE* 2015 |
| Temporal holdout instead of random cross-validation | Cerqueira, Torgo & Mozetič, *Machine Learning* 2020 |
| Tree models as core models, neural networks as comparison | Grinsztajn, Oyallon & Varoquaux, *NeurIPS* 2022 |
| Cost of outages to households | Amoah, Ferrini & Schaafsma, *Energy Policy* 2019 (contingent valuation; the authors' validity tests support the estimate) |
| Cost of outages to firms | Abeberese, Ackah & Asuming, *World Bank Econ. Rev.* 2021 |
| Value of reliable power | World Bank (2024), cited in Crispolti, IMF SIP/2026/086 |
| Documentation | Gebru et al. 2021 (Datasheets); Mitchell et al. 2019 (Model Cards) |

Verification corrected three earlier citations: "Accra households" became "Ghanaian households" (the
household study is national), the IMF figure was re-attributed to the World Bank document it cites, and the
firm-productivity paper is cited in its published form.

# 7. Derivation: logistic regression (LO3)

A derived the logistic regression used by the team (report Appendix A): linear log-odds and the sigmoid;
the Bernoulli likelihood and cross-entropy loss; the gradient **X**ᵀ(**p** − **y**) and why there is no closed
form; convexity from the Hessian **X**ᵀ**SX**; the L2 penalty as a Gaussian prior (the hyperparameter *C*);
balanced class weights, whose ratio on the training years (146,862 ÷ 14,951 ≈ 9.8) is close to the 10:1 cost
ratio; and the cost-optimal threshold 1/(1 + 10) ≈ 0.09. The modelling lead's decision-tree derivation is the
second required derivation.

# 8. Reviews, coordination and decisions

**Reviews of teammates' work** (findings posted on the pull requests):

- **App (#3):** demo mode produced no data after the split changed (confirmed: 0 rows), plus caching, silent
  fallback, risk bands using future data, tie-breaking and wording issues. D fixed the demo-data bug and the
  budget and wording issues in later app PRs; the caching issue remains open.
- **Models (#4, #5, #10):** voltage minimums wrongly log-transformed; model selection biased by tuning on
  the comparison year; seeds overwriting each other's predictions; mislabelled importances; a test that could
  not fail; a district chart hard-coded to the old five districts. All fixed in #12.
- **v2 rerun (#12):** three further bugs (unchecked missing scores, duplicate rows passing the row check, a
  slow cost table); after the fixes A ran the full test suite (114 passed) and **approved and merged** it.
- **Neural-network notebooks:** flagged that they used an alert budget of 10% of sites (~35 a day) instead of
  10 sites, used the earlier data version, and were uploaded without review; asked for an export so the
  neural models can join the same test table.

**Coordination:** a team task list mapped to the brief's deliverables; a rebuild briefing for B when the
2021-2023 data arrived; and decision records D-007 (split) and D-013 (budget) in the decisions log.

**Pull requests by A (all merged):** #1, #8, #9, #11, #15, #16, #17, #19, #22, #23, #24.

# 9. Report and presentation contributions (LO6)

- **Report text:** abstract, introduction, related work, problem formulation and cost matrix, limitations,
  conclusion (including future work on duration-weighted costs), reproducibility statement, and Appendix A.
- **Presentation (team deck, Ashesi theme):** A presents slides 1-4 and 15-19. A added the "Who did what"
  slide (the brief's slot 6), the "What 10 alerts a day look like" slide explaining false positives and false
  negatives, the cost-matrix assumptions with references on slide 3, and the corrected 88% figure on slide 5;
  untouched slides were verified identical after each rebuild. A also prepared the presentation story
  (speaker notes and defence answers) and a standalone slide on the 27 raw columns.

# 10. Limitations and open issues

- **Outage counts are a lower bound** (QC-06, QC-07); recall describes the outages the sensors can see.
- **The sites are not a random sample:** placed near planned transformers for an impact evaluation; about 5%
  of Accra's low-voltage transformers; small districts have little data.
- **Decision assumptions were not tested with ECG:** the 10-site budget and the 10:1 ratio are assumptions;
  no planner trial.
- **One test year:** a single temporal holdout.
- **Open:** the neural networks are not yet in the final test table (export pending from C).

# 11. Reproducibility

Raw data: nLine's public bucket, accessed 7-9 December 2026 (size-checked). Code: `src/outage/` and the
pipeline commands in the README. Quality checks: `src/outage/eda/quality_checks.py`,
`src/outage/eda/site_geography.py`, `src/outage/eda/fw26_sensitivity.py`, `src/outage/site_locations.py`.
Test scoring: `src/outage/models/predict.py --final` (guarded). Tables: `report/tables/quality/`,
`report/tables/models/test_comparison_v2.csv`, `cost_sensitivity_test_v2.csv`.

# 12. Process and use of AI tools

A used **Claude Code (Anthropic)** throughout, for downloading and verifying data, running analyses, writing
and testing code, reviewing pull requests, and drafting report text and slides. Every use is recorded in
the team's AI-use log (kept outside the repository). A made the decisions (framing, budget, split, cost ratio, which checks to run, keeping
the firmware-26 rows, scoring the test year once) and reviewed every output; AI-drafted text is marked for
the author's own revision. Only aggregate results were shown to the tool, with one exception recorded in the
log: on 7 December a few raw rows, including one respondent ID and location, were displayed while inspecting
the file format.

> *AI-use declaration: I used Claude Code for code, data verification, analysis support and drafting. All
> design decisions, analysis and writing were reviewed and owned by me. No private or personal data were
> uploaded to any AI tool beyond the one logged exposure described above.*
