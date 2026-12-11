# Problem Formulation and Cost Matrix (draft)

**Owner:** A · **Reviewer:** C · **Status:** draft 1, 2026-12-10 · Report section 3 (LO1, rubric A)

> Class-balance and per-day numbers come from **features v2** (2019-2023, original split, D-007;
> `ics553/processed/features_v2.meta.json`, built 2026-12-10). Model results are still to come from C. All citations were checked
> against the original sources on 2026-12-11 (see `knowledge/literature/related_work.md`).

## 3.1 Decision and decision-maker

The decision-maker is a **maintenance planner at the Electricity Company of Ghana (ECG)** responsible for
part of Accra's low-voltage distribution network. Every morning the planner decides **which local
transformer areas to inspect, or where to pre-position repair crews, for the next 24 hours**. Crews are
limited, so this is a ranking decision under a fixed budget: we assume the planner can act on **10 sites per
day** (D-013). In the validation and test years (2022-2023) about **350 sites** have a usable label on a
typical day and a median of **20** of them have an outage, so 10 alerts cover about 3 % of sites and at most
half of a typical day's outages: the list must be selective. The app also groups the 10 alerted sites by ECG district, as a summary for planners who
allocate crews by district; the decision and every metric stay at site level. We do not frame the decision
at feeder level: the public data carry no feeder or transformer identifiers, so a feeder cannot be
predicted or evaluated.

Today that decision is made largely after the fact. Low-voltage outage information in Accra has come from
customers calling the utility, *"a source known to be fraught with inconsistencies"* (nLine, 2024), and
many utilities in low- and middle-income countries do not compute standard reliability indices at all
(Bariya et al., 2023). The MCC evaluation that funded the GridWatch deployment concluded that
high-resolution sensor data can *"pinpoint the weakest performing portions of the grid"* and help
*"prioritize investments … by targeting the areas with highest needs"* (MCC, 2024). Our model moves that
prioritisation from investment planning (years) to daily operations (24 hours).

## 3.2 Unit of prediction: the site

A GridWatch **site** is a fixed location with two or three plug-in sensors in nearby homes or businesses,
placed so that they are *"typically … under common grid infrastructure, e.g. a transformer"* (Klugman et
al., 2021). We verified that every device at a site carries the same recorded location, that no site ever
moved or changed district between 2018 and 2023, and that sites are a median 452 m apart (QC-10, QC-11).
A site is therefore a **transformer-area-scale place a crew can be sent to**. We predict per site, not per
sensor, because a single sensor going dark is mostly someone unplugging it: at device level 23 % of
device-days would be "positive", against 8.3 % at site level (D-006).

## 3.3 Target (label)

For each site and day, at prediction time **t = 06:00** (Accra time):

> **y = 1** if a site outage lasting **at least 60 minutes starts** in **[t, t + 24 h)**, otherwise 0.
> A site is in outage when **all of its reporting devices (at least 2) are unpowered.**

- **06:00** is before crews are dispatched; outage starts peak later, at 09-11 h and 18-20 h.
- **60 minutes** separates outages that matter to customers and crews from brief flickers, and gives a
  stable positive rate (8-10 % every year: 9.9 % in 2019, 7.9 % in 2020, 9.6 % in 2021, 7.9 % in 2022,
  8.0 % in 2023).
- Site-days with **less than 80 % of the window observed** are dropped, because we cannot tell whether an
  outage happened. A shorter outage that runs into a data gap makes the day unknown (dropped); an outage
  already ≥ 60 min when the data stop counts as positive.
- An outage already running at 06:00 does not count: the label asks about **new** outages.

Full definition and rules: `docs/label_definition.md` (frozen v1, D-006, D-012).

## 3.4 ML task

**Supervised binary classification on time series** (equivalently, next-day risk forecasting). It is
supervised because the outcome is observed for every labelled site-day; it is a forecasting problem because
every feature at 06:00 uses only data from before 06:00, and models are validated on later periods than
they are trained on.

- **Split (D-007):** train ≤ 2021, validate 2022, test 2023, with a 24 h gap between splits. Sites appear
  in every split, so we also report results grouped by site (`site_fold`).
- **Class balance:** 8.5 % positive (414,865 labelled site-days; train 9.2 %, validation 7.9 %, test 8.0 %),
  so accuracy is uninformative. We report **PR-AUC**,
  **recall and precision at the alert budget (10 per day)**, and **calibration error**, with day-block
  bootstrap confidence intervals.
- **Baseline to beat:** *persistence*, which ranks sites by their recent outages. A model is only useful
  if it beats this rule.

## 3.5 Cost matrix

| | **Outage happens (y = 1)** | **No outage (y = 0)** |
|---|---|---|
| **Site alerted** | True positive: crew is near; outage shortened or prevented | False positive: **one wasted crew visit** (cost 1) |
| **Site not alerted** | False negative: **unplanned outage for everyone under the transformer** (cost 10) | True negative: no cost |

`params.yaml: decision.cost_false_negative = 10`, `cost_false_positive = 1`.

### Why a missed outage is costed at 10× a wasted visit

The 10:1 ratio is an **assumption grounded in the evidence below, not a measured value**. No source we
found prices an ECG crew visit, and the GridWatch publisher reports no monetary outage costs.

1. **A missed outage hits many customers at once.** nLine reports 1,258 sensors covering 441 of Accra's
   8,535 low-voltage transformers (Bariya et al., 2023) and an estimated 2 million grid-connected customers
   (nLine, 2024): of the order of **~230 customers per transformer** (2,000,000 / 8,535; the two figures
   come from different posts, so this is an order of magnitude). A false alarm costs one crew trip.
2. **Customers value reliability highly.** Ghanaian households were willing to pay about **GHS 67
   (~US$17) per month, ~7 % of income,** for reliable supply (Amoah, Ferrini & Schaafsma, 2019). The
   estimate comes from contingent valuation, a survey method that is *"under wide scrutiny"*; the authors
   test their estimates for hypothetical bias, the gap between willingness to pay and willingness to
   accept, and income effects, and conclude they are *"robust"*. At the national level, a World Bank
   programme appraisal puts willingness to pay for reliable grid power at **US$0.15/kWh** against an
   average production cost of US$0.10/kWh (World Bank, 2024, cited in Crispolti, 2026).
3. **Firms lose output that backup power does not recover.** For Ghanaian small and medium manufacturers,
   cutting outage days from about ten a month to zero could raise productivity by about **10 %**, and
   generators did not insulate firms from the loss (Abeberese, Ackah & Asuming, 2021; 885 firms in Accra,
   Tema, Kumasi and Sekondi-Takoradi, 2012-2015 rationing).

### What the ratio changes, and what it does not

- **It does not change the alert list.** With a fixed budget, the planner always receives the 10
  highest-risk sites, whatever the ratio. The model is judged on how well it **ranks** sites.
- **It changes the reported expected cost**, and so which model looks best when one catches more outages
  but raises more false alarms. With a threshold rule instead of a budget, a 10:1 ratio implies alerting
  any site with risk above **1 / (1 + 10) ≈ 0.09**, close to the base rate: almost any site with
  above-average risk would be worth a visit, and the budget, not the cost ratio, is the binding constraint.
- **Sensitivity check:** results are reported at **5:1, 10:1 and 20:1**. For a day with *P* positive sites
  and *TP* of them inside the 10 alerts, the cost is `c_FN · (P − TP) + c_FP · (10 − TP)`. Table:
  `report/tables/models/cost_sensitivity_v2.csv` (C, to produce from the final predictions).

## 3.6 Why this matters in Accra

Accra's distribution grid serves about 2 million customers, and outages affect both households and the
small firms that make up most of the city's economy. A ranked daily list of at-risk transformer areas gives
ECG a way to use limited crews where outages are most likely, from data independent of customer calls.
The **stakeholder explainer** in the app (D) states how a planner should read the list and what it cannot
do (§ Limitations).

## Open items for this section

- [x] Class balance and per-day numbers refreshed from features v2 (2026-12-10).
- [ ] Add the final model results (C).
- [x] Citations verified against the original sources (2026-12-11).
- [ ] Optional: confirm the 10 % figure in the published Abeberese et al. (2021) text (verified in the
  authors' 2017 IGC working paper; the published abstract confirms the productivity gain but its visible
  text does not state the size). The published version notes that shifting product mix reduces the harm:
  do not claim that no coping strategy helps.
- [ ] **Final report:** keep the contingent-valuation caveat with the Amoah et al. figure (method under
  scrutiny; authors' validity tests support the estimate).
- [ ] C: produce `cost_sensitivity_v2.csv` and confirm D-007.
- [x] Cross-check wording with the README decision box (README updated to "site", 10/day, original split).

## References (this section)

- Abeberese, A. B., Ackah, C. G., & Asuming, P. O. (2021). Productivity losses and firm responses to electricity shortages: Evidence from Ghana. *The World Bank Economic Review*, 35(1), 1-18. https://doi.org/10.1093/wber/lhz027
- Amoah, A., Ferrini, S., & Schaafsma, M. (2019). Electricity outages in Ghana: Are contingent valuation estimates valid? *Energy Policy*, 135, 110996. https://doi.org/10.1016/j.enpol.2019.110996
- Crispolti, V. (2026). *Ghana's energy sector: From fiscal vulnerability to a platform for sustained growth* (IMF Selected Issues Paper No. SIP/2026/086). International Monetary Fund. https://doi.org/10.5089/9798229056366.018
- Bariya, M., Hickman, M., & Flaspohler, G. (2023, January 11). *Estimating SAIDI.* nLine blog.
  https://blog.nline.io/estimating-saidi
- World Bank. (2024). *Ghana Energy Sector Recovery Program: Program appraisal document* (Report No. PAD4401). Cited in Crispolti (2026); not consulted directly.
- Klugman, N., Adkins, J., Paszkiewicz, E., Hickman, M. G., Podolsky, M., Taneja, J., & Dutta, P. (2021).
  Watching the grid: Utility-independent measurements of electricity reliability in Accra, Ghana. In
  *Proceedings of the 20th International Conference on Information Processing in Sensor Networks (IPSN '21)*
  (pp. 341-356). ACM. https://doi.org/10.1145/3412382.3458276
- Millennium Challenge Corporation (MCC). (2024, March). *MCC learning from final impact evaluation of
  investments in line bifurcation under the ECG Financial and Operational Turnaround Project.* UC Berkeley.
  https://nline.io/docs/mcc_learning24.pdf
- nLine. (2024, November 6). *Lessons from the Ghana Power Compact* (A. Wall). nLine blog.
  https://blog.nline.io/ghana-compact-lessons
