# Introduction {#sec:intro}

Unplanned power outages are a daily cost of doing business and running a household in Accra. Ghana's
2012--2015 electricity crisis made outages a national issue, and the evidence on their cost is consistent:
for small and medium manufacturers, cutting outage days from about ten a month to zero could raise
productivity by about 10%, and backup generators do not insulate firms from the loss
[@abeberese2021productivity]; Ghanaian households report being willing to pay about 7% of their income for
reliable supply [@amoah2019outages]. The Electricity Company of Ghana (ECG), which distributes power in the
city, must decide every day where to send a limited number of maintenance crews.

That decision is made with poor information. Outages on the low-voltage network, the part closest to
customers, have been reported mainly through customer phone calls, "a source known to be fraught with
inconsistencies" [@wall2024compact], and many utilities in low- and middle-income countries do not compute
standard reliability indices at all [@bariya2023saidi]. Since 2018, the GridWatch deployment has measured
the grid from the customer side instead: plug-in sensors in homes and businesses that report every few
minutes whether they have power [@klugman2021watching]. The resulting open dataset covers 2,010 days (July
2018 to December 2023), about 909 million readings, and 447 sites in 21 ECG districts
[@nline2026gridwatch]. The evaluation that funded it concluded that such data can help "prioritize
investments \ldots{} by targeting the areas with highest needs" [@mcc2024learning].

We ask whether the same data can support daily operations, not only multi-year investment: *each morning
at 06:00, which 10 transformer areas in Greater Accra are most likely to have an outage of at least one hour
in the next 24 hours?* A GridWatch site, two or three sensors under roughly one local transformer, is the
unit of prediction, because it is a fixed place a crew can be sent to and because a site-level outage (all
of its sensors off together) filters out the much more common case of a single customer unplugging a
sensor. We frame this as supervised binary classification on time series, evaluated as a ranking under a
fixed daily alert budget, with a temporal split (train 2019--2021, validate 2022, test 2023) so that every
model is judged on a year it has never seen.

Our contributions are:

1. a decision-centred problem formulation for outage-risk forecasting in an African city: decision-maker,
   site-level label, an alert budget of 10 sites a day, and a cost matrix whose role in the decision we make
   explicit (Section\ \ref{sec:problem});
2. a reproducible end-to-end pipeline from 259 GB of raw sensor files to 414,865 labelled site-days and 31
   past-only features, with leakage tests and a documented quality-check log (Sections\ \ref{sec:data} and \ref{sec:repro});
3. data-quality evidence that sets the limits of any model on these data: firmware that hides outages,
   reporting gaps that cluster at outages, and uneven coverage by district, each measured and, where it
   could matter, tested for its effect on results (Sections\ \ref{sec:data} and \ref{sec:limitations});
4. an honest comparison against a persistence baseline, using recall within the daily budget, PR-AUC and
   calibration with day-level bootstrap intervals (Sections\ \ref{sec:methods} and \ref{sec:results}). On the 2023 test year, random forest,
   gradient-boosted trees and logistic regression all beat persistence: about 3 in 10 of their daily alerts hit
   an outage, against 2.8 for persistence, and they cost less at every cost ratio we tested;
5. an ethical and fairness review and a planner-facing app that presents the daily list with its
   limitations (Section\ \ref{sec:ethics}).
