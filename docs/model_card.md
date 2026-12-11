# Model Card: 24-hour outage-risk model

**Owner:** D · **Reviewer:** C · **Status:** 🟡 draft v1, 11 Dec 2026 (filled from the 2023 test and fairness
tables with AI assistance; D and C to check)
Structure follows Mitchell et al., *Model Cards for Model Reporting* (2019).

## Model details
- **Models:** logistic regression (L2, $C = 3\times10^{-4}$, no class weight), random forest (400 trees, depth
  6, at least 20 site-days per leaf, $\sqrt{p}$ features per split) and LightGBM (200 trees of 7 leaves,
  learning rate 0.03). The three are tied on the decision metric; logistic regression is the most explainable.
- **Version:** `features_v2` (31 past-only features), trained on 2019-2021, settings chosen on 2022, one fixed
  seed (42). Code: `src/outage/models/`; settings: `params.yaml → models`.
- **Output:** for each monitored site at 06:00, a score for "an outage of at least 60 minutes starts at this
  site in the next 24 hours". Scores are calibrated probabilities (test ECE 0.009-0.016).
- **Developed by:** ICS553 Group 4 (Ashesi University), December 2026. Not a production system.

## Intended use
- **Primary use:** rank monitored sites each morning so a maintenance planner can choose where to send or
  pre-position up to 10 crews in the next 24 hours.
- **Primary users:** utility maintenance planners, with the list as one input among others.
- **Out of scope:** individual household or business decisions; tariff, credit or compensation decisions;
  real-time protection; sites without GridWatch sensors; treating an unlisted site as safe.

## Factors
- **Groups evaluated:** district (21), nLine study group of the site (Control, Treatment, unassigned) and
  sensor-coverage band (share of expected readings received in 2021-2022, split at the median site).
- **Not available:** household vs business, income, customer type, network assets. The study groups are not
  documented in the data release.

## Metrics
- Decision metric: recall at 10 alerts a day (share of all outages that are on the daily list), with precision
  at 10. Ranking: PR-AUC. Calibration: expected calibration error (10 bins). Cost per day at
  c_FN : c_FP = 5, 10, 20 : 1. All with 95 % intervals from a day-level bootstrap (1,000 resamples).
- Accuracy is not used: a model that never alerts is 92 % accurate.

## Evaluation data
- Test year 2023: 125,984 site-days at 435 sites, 8.0 % with an outage, scored once (`predict --final`,
  record in `evidence/step10_test/`). Same features and preprocessing as training. See `docs/datasheet.md`.

## Training data
- 2019-2021: 161,813 site-days at 441 sites, 9.2 % positive. Validation 2022: 127,068 site-days, 7.9 %.
  24-hour embargo between splits. Label and coverage rules: `docs/label_definition.md`.

## Quantitative analyses
- **Overall (2023):** random forest recall@10 0.113 [0.103, 0.126], precision@10 0.316, PR-AUC 0.194; LightGBM
  0.110 / 0.307 / 0.190; logistic regression 0.109 / 0.304 / 0.181; persistence (recent outages) 0.100 / 0.280
  / 0.166. Every model beats persistence on PR-AUC, recall and cost (paired intervals above zero). Random
  forest saves 3.9 [2.3, 5.7] cost units a day at 10:1. Tables: `report/tables/models/test_comparison_v2.csv`,
  `cost_sensitivity_test_v2.csv`.
- **Per group (2023, random forest):** `report/tables/fairness/by_{district,study_group,coverage_band}_test.csv`.
  - Control and Treatment sites: recall 0.072 each; unassigned sites 0.128. Study-group sites hold 26 % of
    outages and receive 16 % of alerts.
  - Districts: Achimota 22 % of outages, 11 % of alerts, recall 0.051; Makola recall 0.576; Nsawam 0.212.
  - Lower-coverage sites: recall 0.141; higher-coverage sites 0.088.
  - The persistence rule shows the same gaps; the model's recall is at least the rule's in every study group
    and coverage band and in all but four districts (largest gaps: Kasoa South, Legon).
  - Within-group calibration: scores overstate study-group sites' risk (mean score / outage rate 1.34-1.41,
    against 1.09 for unassigned sites).

## Ethical considerations
- **Who is missed:** about 9 in 10 outages are not on the list, and more so in Achimota, Kaneshie, Kwabenya,
  Kasoa South and Legon and at study-group sites.
- **Proxy analysis (2022, `report/tables/fairness/proxy_checks.csv`):** coverage is unrelated to a site's
  outage rate (Spearman ρ = -0.06) and mean score (ρ = -0.03); district is only weakly associated with study
  group (Cramér's V = 0.13); median coverage is similar across groups (0.82-0.85). Whether district or sensor
  density stands in for income or network investment cannot be tested with these data.
- **Mitigation:** a recent-outage district quota (6 of 10 slots shared by districts' outages in the past 28
  days; size chosen on 2022). On 2023 it cut the alert-vs-outage imbalance across districts from 21 % to 14 %
  of alerts, but lost a point of recall (0.113 → 0.103) and 3.1 cost units a day, about 80 % of the gain over
  persistence. Not applied by default; a policy choice for the utility
  (`src/outage/fairness/mitigation.py`, `report/tables/fairness/mitigation_*.csv`).
- **Data protection:** no personal data are used (respondent IDs and coordinates dropped at ingest); Ghana's
  Data Protection Act, 2012 (Act 843) would apply if the list were linked to customer records.

## Caveats and recommendations
- Use the list as a prioritisation aid with human review; show its hit rate and miss rate with it (the app
  does).
- Monitor recall and calibration by district and month after any deployment: performance varies by season
  (and, in the neural experiments, by month from 0.12 to 0.24 average precision).
- Outage counts are a lower bound (sensors go silent at outages), and one firmware version hid outages at some
  Achimota sites until March 2020 (training years only).
- Data licence CC BY-NC 4.0: operational use needs nLine's permission.
