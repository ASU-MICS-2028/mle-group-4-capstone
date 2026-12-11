# Presentation story: slide points and speaker notes

**Owner:** A (story, slides 1 & 6) · **For:** every speaker · **Status:** draft 1, 2026-12-10
**Format (brief §8):** ~15 min + 8-10 min Q&A, every member speaks and owns a slot.

Numbers are from **features v2** (`ics553/processed/features_v2.meta.json`, 2019-2023, final split D-007).
Model results are still to come from C; refresh any number here if the features version changes.

**The story in one line:** *Every morning, an ECG planner gets a ranked list of the 10 Accra transformer
areas most likely to lose power for an hour or more in the next 24 hours, built from customer-side sensors
instead of customer phone calls.*

---

## Slot 1 · Problem and decision (A, 2 min)

**On the slide**
- Decision-maker: ECG maintenance planner, Accra. Decision: which **10 sites** get a crew check today.
- Today: low-voltage outages are known mostly from **customer calls**, which are incomplete and late.
- One **site** = 2-3 GridWatch sensors under roughly **one local transformer** (~230 customers).
- Question asked at **06:00**: *will this site have a new outage of at least 60 minutes in the next 24 h?*

**Speaker notes**
- Lead with the person and the decision, not the data.
- "Why sites, not sensors?" One sensor going dark is usually someone unplugging it; a site outage means
  every sensor at that location lost power together.
- "Why not feeders?" The public data has no feeder or transformer IDs, so we cannot predict or check them.

## Slot 2 · Data and features (B, 3 min)

**On the slide**
- nLine GridWatch, Accra, 2019-2023: **414,865 site-days** (one site on one day = one row = one prediction).
- About **350 sites** have a usable label on a typical day (≥ 80 % of the day observed), out of 447.
- **31 features**, all from before 06:00: past outage minutes, sensor coverage, voltage, frequency,
  district activity, calendar.

**Speaker notes**
- Define a **site-day** early; every later number counts site-days.
- A day is dropped when too many sensors were offline, because we cannot tell whether an outage happened.
- Quality checks worth one sentence: firmware 26 hides outages (2018-early 2020 only); data gaps cluster
  right after power cuts, so outage counts are a lower bound (QC-06, QC-07).

## Slot 3 · Models, validation, results (C, 4 min)

**On the slide**
- **Positive rate 8.5 %**: about a **1-in-11** chance per site per day (train 9.2 %, validation 7.9 %, test 8.0 %).
- A model that always says "no outage" is **91 % accurate and useless**, so we report
  **recall@10** (outages caught in the top-10 list), PR-AUC and calibration, not accuracy.
- Honest split: train 2019-2021 → tune on 2022 → test once on 2023.
- Baseline to beat: **persistence** (rank sites by their recent outages).

**Speaker notes**
- **Ceiling on recall:** 10 alerts against a median of **20 outages a day** means even a perfect model
  catches about half. Say this before showing recall@10, so the audience reads it correctly.
- **Weight ratio:** with `class_weight="balanced"`, each outage day counts **≈ 9.8×** a normal day
  (146,862 negatives ÷ 14,951 positives), so both groups carry equal weight in training.
- **The link:** 9.8 is almost exactly the **10:1 cost ratio** (slot 1/report §3.5). The weighted model is
  roughly trained for the cost of our errors.
- **The catch, and why it doesn't bite:** weighting would inflate the probabilities (a "40 %" would not be
  40 %). Validation chose the **unweighted** models, and their risks are well calibrated on 2023 (ECE
  0.009-0.016), so a planner can read a score as a risk.
- If no model beats persistence on v2, say so plainly: it is a finding, not a failure.

## Slot 4 · Ethics, fairness, regulation (D, 3 min)

**On the slide**
- Results by district and by evaluation group (Treatment / Control).
- Coverage does not depend on signal strength or group (QC-08); it varies by district (82-96 %).
- Sites were placed near **planned new transformers**: results describe instrumented areas, not all of Accra.

**Speaker notes**
- Six districts have very little training data (Swedru 13 rows … Dodowa 613): their metrics are noisy;
  group them or flag them.
- Site locations are kept out of the repo; a site point may be a participant's home.

## Slot 5 · Artefact, explainer, limitations (D + B, 2 min)

**On the slide**
- The app: today's **10 alerted sites**, summarised by district.
- How to read it: a ranked list; each score is a calibrated chance of an outage at that site.

**Speaker notes**
- Read the list top-down; scores are calibrated on 2023 (see slot 3), for monitored sites only.
- Limitations: outage counts are a lower bound; firmware 26 in early data; sites not a random sample.

## Slot 6 · Next steps and contributions (A, 1 min)

**On the slide**
- Next: link sites to ECG transformer/feeder records; monitor and retrain yearly; test with a planner.
- Contributions: one line per member.

**Speaker notes**
- Close on the decision: what the planner does differently tomorrow morning.

---

## Likely defence questions (prepared answers)

| Question | Answer |
|---|---|
| Why 10 alerts a day, not 20? | Crew capacity, not the model. ~350 sites and a median of 20 outages a day; 10 keeps the list selective (D-013). |
| Where does 10:1 come from? | An assumption, not a measurement: ~230 customers per transformer, household willingness to pay, firm productivity losses vs one crew trip. Results shown at 5:1, 10:1 and 20:1. |
| Does the cost ratio change the alerts? | No. With a fixed budget the planner always gets the top 10. The ratio only changes the reported expected cost. |
| Why not accuracy? | 91 % accuracy by always saying "no outage". |
| Why is recall@10 so low? | Half of a typical day's outages is the ceiling with 10 alerts. |
| Can you trust the probabilities? | Yes, on 2023: the chosen models are unweighted and their calibration error is 0.009-0.016. Class weighting would have inflated them, which is why we check. |
| What is a site, physically? | 2-3 sensors under roughly one transformer, one fixed location, recorded to 10 m (Klugman et al. 2021; QC-10). |
