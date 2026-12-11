# Limitations (draft)

**Owner:** A · **Reviewers:** B (data), D (fairness) · **Status:** draft 1, 2026-12-10 · Report §8 (rubric D)

Every number below comes from a file in the repo (named in brackets). Data numbers are from the 2019-2023
build (features v2). Model results are still to come from C; §8.6 must be updated when they arrive.

## 8.1 The site is a good proxy for a transformer area, with two residual gaps

**What the label already handles.** A single sensor also loses power when its socket is switched off,
unplugged or, for a prepaid customer, when credit runs out. Requiring **all reporting sensors (at least 2)**
at a site to be off removes almost all of these: over 2019-2023, *any* sensor at a site was off 15 % of the time
but *all* of them only 1.8 %, and the gap holds every year [`evidence/step05_hourly/2026-12-10_site_hourly.md`; D-006]. Two
households cutting their own power at the same moment for an hour is a rare coincidence. Each site is also a
fixed place that never moved or changed district in 2018-2023 (QC-10, QC-11), so it is a location a crew can
be sent to.

**Residual gaps.**
- **A site may span two transformers.** Sensors are placed so that they are *"typically"* under one
  transformer, but the deployment team notes this *"is difficult to ensure due to the high density of the grid
  in Accra"* (Klugman et al., 2021). If a site's sensors sit on two transformers, the "all off" rule fires
  only when both fail. This can **miss** a local outage but cannot create a false one, so it adds to the
  undercount in §8.2.
- **No link to grid assets.** The public data have no transformer or feeder identifiers. A planner must match
  a site to ECG equipment by location, and outages caused higher up the network (a *"significant share"* in
  Accra occur at medium and high voltage; MCC, 2024) cannot be separated from local ones.

## 8.2 Missing data are not random, so outage counts are a lower bound

- **Sensors go silent at outages.** For every device, a reporting gap is **2-2.5× more likely right after an
  "off" reading** than after an "on" reading (QC-07). Gaps cluster exactly when outages happen.
- **Firmware 26 hides outages.** Devices on firmware 26 rarely report losing power and instead go silent
  (0.7 % vs 12.7 % of readings unpowered in the same district and year; QC-06). It affected 25 Achimota sites,
  last seen on 2020-03-02 (QC-09), so only the **training** years are affected; validation and test are not.
  At those site-days the label positive rate is only 2.5 %, against 8.6 % at other Achimota site-days of
  2019-2020: outages there are clearly undercounted. **A sensitivity check shows this does not affect the
  model:** removing the 1,896 affected training rows (1.2 %) changes validation PR-AUC by +0.0002 (95 % CI
  [−0.0001, +0.0003]) and recall@10 by +0.0007 (CI [0.0000, +0.0015]), no more than removing the same number of
  random Achimota rows (QC-12, `report/tables/quality/qc12_fw26_sensitivity.csv`). We therefore keep these rows in training and report the issue as a known data-quality limitation.
- **Days we cannot label are dropped.** A site-day is kept only if ≥ 80 % of it was observed. That keeps
  **47 % of site-days in 2019, 69 % in 2020 and 78-80 % in 2021-2023** [`evidence/step06_eda/2026-12-10_eda_summary.md`].
  Among dropped days whose label can still be known, the positive rate is only 1.8-3.4 %, against 8-10 % for
  kept days, so the labelled set over-represents days with good sensor coverage and is **not a random sample
  of site-days**.
- **Outages that run into a gap.** 7-15 % of outages of 60 minutes or more end at a data gap, so their true
  length is unknown (2019: 15 %, 2021: 7 %, 2023: 11 %) [`evidence/step04_events/2026-12-10_site_events.md`].
  Our rule keeps an outage as positive if it had already lasted 60 minutes and drops the day otherwise
  (0.1 % of site-days).

**Effect:** the true number of long outages is higher than our labels show, most likely in 2019 and at sites
with poor coverage. Recall figures describe outages we can see, not all outages.

## 8.3 The sites are not a random sample of the grid

- **Sites were placed for an evaluation, not for coverage.** They were chosen *"based on the anticipated
  locations of new transformers, provided by the utility"* for the Millennium Challenge Corporation's
  evaluation (Klugman et al., 2021). Results describe these instrumented areas, which may differ from the
  rest of the city.
- **Small share of the grid.** 447 sites over the whole period, against about 8,535 low-voltage transformers
  in Accra (nLine, 2023): about 5 %.
- **The network changes over time.** It grows from 197 sites in 5 districts (2020) to 447 sites in
  21 districts (2021-2023) [`docs/eda_findings.md`]. Districts that join late have little history.
- **Uneven data by district.** Six districts have very few training rows (Swedru 13, Koforidua 160,
  Asesewa 220, Asamankese 245, Suhum 473, Dodowa 613), and the share of site-days kept varies from **26 %
  (Swedru) and 61-63 % (Koforidua, Nsawam, Dodowa) to 95 % (Kasoa North)**
  [`evidence/step07_labels/2026-12-10_labels_v1.md`]. Metrics for small districts are noisy, and districts
  with poor coverage are under-represented. (Coverage does not depend on signal strength or on
  Treatment/Control group, QC-08.) See the fairness review (§7, D).

## 8.4 The world changes between training and test

- **One test year.** The split is temporal (train 2019-2021, validate 2022, test 2023), which is the honest
  choice for forecasting, but the final result rests on a single year of a single city.
- **Known shifts inside the data.** The 2020 COVID-19 lockdown halved the outage rate for three weeks
  (11.7 % → 4.9 % → 8.3 %); mean voltage rises from about 220 V to 230 V after 2020 as new districts join;
  outages peak every March-May [`docs/eda_findings.md`]. The positive rate itself is stable (7.9-9.9 % every
  year), but feature-outcome relationships may not be.
- **Rows are not independent.** Sites in the same district share outage days, so confidence intervals are
  bootstrapped by day, not by row; site-day counts overstate the effective sample size.

## 8.5 The decision rests on assumptions we could not test with ECG

- **Alert budget.** 10 sites a day (D-013) is our assumption about crew capacity, not a figure from ECG. With
  about 350 labelled sites and a median of 20 outages a day in 2022-2023, 10 alerts can catch at most about
  half of a typical day's outages.
- **Cost ratio.** A missed outage is costed at 10× a wasted crew visit. This is supported by evidence on how
  much customers value reliability, but no source prices an ECG crew visit (§3.5); we report 5:1 and 20:1 as a
  check.
- **No user test.** We have not tested the ranked list with a planner, nor whether a crew visit can prevent or
  shorten an outage. The value of the alerts is assumed, not measured.
- **Scores are a ranking, not risks.** Class weighting makes predicted probabilities too high (§5); they
  should be used to order sites, not quoted as the chance of an outage, unless recalibrated.

## 8.6 Model results (to complete with C)

- On the earlier 2019-2020 build, **no model clearly beat persistence** (ranking sites by their recent
  outages): validation PR-AUC 0.129 (logistic regression) vs 0.125 (persistence), with overlapping confidence
  intervals. Those results cannot be compared with the 2019-2023 build and must be redone.
- _C: replace with the final test-set comparison and state whether the gain over persistence is significant._

## 8.7 Licence and use

The GridWatch data are licensed **CC BY-NC 4.0** (non-commercial). This project is academic. Operational use
by a utility would need an agreement with nLine, and site locations, which may coincide with participants'
homes, would need privacy safeguards before being shown to anyone outside the team.

## Open items

- [x] Firmware-26 effect measured (QC-12) → §8.2 updated.
- [ ] C: final results → §8.6.
- [ ] D: align §8.3 with the fairness review; agree wording on site-location privacy (§8.7).
- [ ] A: keep this section consistent with the Datasheet (B) and Model Card (D).
