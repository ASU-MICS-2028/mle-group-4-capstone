# 1 Introduction (draft)

**Owner:** A · **Reviewers:** all · **Status:** draft 1, 2026-12-10 · Report §1 (rubric A, D)

> The final paragraph of the contributions list needs the headline result from C. All citations were checked
> against the original sources on 2026-12-11 (see `knowledge/literature/related_work.md`).

Unplanned power outages are a daily cost of doing business and running a household in Accra. Ghana's
2012-2015 electricity crisis made outages a national issue, and the evidence on their cost is consistent:
for small and medium manufacturers, cutting outage days from about ten a month to zero could raise
productivity by about 10 %, and backup generators do not make up the difference (Abeberese, Ackah &
Asuming, 2021); Ghanaian households report being willing to pay about 7 % of their income for
reliable supply (Amoah, Ferrini & Schaafsma, 2019). The Electricity Company of Ghana (ECG),
which distributes power in the city, must decide every day where to send a limited number of maintenance
crews.

That decision is made with poor information. Outages on the low-voltage network, the part closest to
customers, have been reported mainly through customer phone calls, *"a source known to be fraught with
inconsistencies"* (nLine, 2024), and many utilities in low- and middle-income countries do not compute
standard reliability indices at all (Bariya, Hickman & Flaspohler, 2023). Since 2018, the GridWatch
deployment has measured the grid from the customer side instead: plug-in sensors in homes and businesses
that report every few minutes whether they have power (Klugman et al., 2021). The resulting open dataset
covers 2,010 days (July 2018 to December 2023), about 909 million readings, and 447 sites in 21 ECG
districts. The evaluation that funded it concluded that such data can help *"prioritize investments … by
targeting the areas with highest needs"* (MCC, 2024).

We ask whether the same data can support **daily operations**, not only multi-year investment: **each
morning at 06:00, which 10 transformer areas in Accra are most likely to have an outage of at least one hour
in the next 24 hours?** A GridWatch site, two or three sensors under roughly one local transformer, is the
unit of prediction, because it is a fixed place a crew can be sent to and because a site-level outage (all
of its sensors off together) filters out the much more common case of a single customer unplugging a
sensor. We frame this as supervised binary classification on time series, evaluated as a ranking under a
fixed daily alert budget, with a temporal split (train 2019-2021, validate 2022, test 2023) so that every
model is judged on a year it has never seen.

**Contributions.**

1. **A decision-centred problem formulation** for outage-risk forecasting in an African city: decision-maker,
   site-level label, alert budget of 10 sites a day, and a cost matrix (a missed outage costed at 10× a
   wasted crew visit) whose role in the decision we make explicit (§3).
2. **A reproducible end-to-end pipeline** from 259 GB of raw sensor CSVs to 414,865 labelled site-days and
   31 past-only features, with leakage tests and a documented quality-check log (§4, §9).
3. **Data-quality evidence** that sets the limits of any model on this data: firmware that hides outages,
   reporting gaps that cluster at outages, and uneven coverage by district, each measured and, where it
   could matter, tested for its effect on results (§4, §8).
4. **An honest model comparison** against a strong persistence baseline (ranking sites by their recent
   outages), using recall within the daily budget, PR-AUC and calibration, with day-level bootstrap
   confidence intervals (§5, §6). _C: one sentence with the headline test-set result._
5. **An ethical and fairness review** (Datasheet, Model Card, results by district and evaluation group) and
   **a planner-facing app** that presents the daily list with its limitations (§7).

The rest of the report is organised as follows. §2 reviews related work. §3 formulates the problem and
the cost matrix. §4 describes the data and pipeline. §5 presents the methods, including the derivations of
logistic regression and decision trees. §6 reports results and diagnostics. §7 is the ethical and fairness
review. §8 discusses limitations, §9 states how to reproduce the work, and §10 concludes.

## References (this section)

See `report/draft/A_problem_formulation.md` for full entries: Abeberese et al. (2021); Amoah et
al. (2019); Bariya, Hickman & Flaspohler (2023); Klugman et al. (2021); MCC (2024); nLine (2024).

## Open items

- [ ] C: headline test-set result in contribution 4.
- [x] Citations verified against the original sources (2026-12-11).
- [ ] Check section numbers once the report is assembled.
