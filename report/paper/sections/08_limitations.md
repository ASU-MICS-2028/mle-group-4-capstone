# Limitations {#sec:limitations}

*The site is a proxy for a transformer area.* Requiring all reporting sensors to be off removes almost all
customer-side events: over 2019--2023 some sensor at a site was off 15% of the time, but all of them only
1.8%. Two gaps remain. A site's sensors may sit under two transformers, which the deployment team notes is
hard to avoid in Accra's dense grid [@klugman2021watching]; the rule then misses a local outage but cannot
create a false one. And without asset identifiers, a planner must match sites to ECG equipment by location,
and outages caused higher up the network, a "significant share" in Accra [@mcc2024learning], cannot be
separated from local ones.

*Outage counts are a lower bound.* Missing data are not random. For every device, a reporting gap is 2--2.5
times more likely right after an "off" reading than after an "on" reading. Sensors on one firmware version
(26) rarely reported losing power and went silent instead; at the 25 affected sites (until March 2020, so
training data only) only 2.5% of site-days are labelled positive, against 8.6% at comparable sites. Removing
these 1,896 training rows changes validation PR-AUC by +0.0002 (95% CI $-0.0001$ to $+0.0003$), no more than
removing the same number of random rows, so we keep them. The 80% coverage rule keeps 47% of site-days in
2019 but 78--80% in 2021--2023, and dropped days whose label is still knowable have fewer outages (1.8--3.4%
against 8--10%). Finally, 7--15% of outages of an hour or more end in a data gap. The true outage burden is
therefore higher than our labels show, and recall describes the outages we can see.

*The sites are not a random sample of the grid.* They were placed near planned new transformers for an
impact evaluation [@klugman2021watching], cover about 5% of Accra's low-voltage transformers, and grow from
197 sites in 5 districts (2020) to 447 in 21 districts (2021--2023). Sites in smaller towns beyond Accra (e.g. Kasoa, Swedru, Koforidua, Suhum) form small districts with very little training data (from 13 to 613 site-days), and the
share of site-days kept ranges from 26% to 95% by district, so results for small districts are noisy.

*The world shifts.* The 2020 lockdown halved the outage rate for three weeks; mean voltage rises from about
220 V to 230 V after 2020; outages peak every March--May. The temporal split is the honest design
[@cerqueira2020evaluating], but the final result rests on one test year in one region. Sites in a district
share outage days, so rows are not independent; we bootstrap by day, and site-day counts overstate the
effective sample size.

*Decision assumptions were not tested with ECG.* The budget of 10 sites a day and the 10:1 cost ratio are
our assumptions (Section\ \ref{sec:problem}); we have not tested the list with a planner, nor whether a crew visit shortens
an outage. The selected models are unweighted and their risks are well calibrated on 2023 (expected
calibration error 0.009--0.016); a class-weighted variant would inflate them (Appendix\ \ref{app:logreg}), so calibration
must be rechecked whenever a model is retrained.

*Licence and privacy.* The GridWatch data are licensed CC BY-NC 4.0 [@nline2026gridwatch]. Operational
use by a utility would need an agreement with nLine, and site locations, which may coincide with
participants' homes, would need privacy safeguards.

*The gain over persistence is modest.* On the 2023 test year the classical models catch 10.9--11.3% of outages
within 10 daily alerts, against 10.0% for persistence; the paired intervals exclude zero, but the models are
close to each other and to the baseline. Much of the predictable signal is recent outage history, which
persistence already uses. The neural networks were evaluated on 2023 only retrospectively, on fewer site-days and with a different alert
budget, so they are not part of the once-only test (Section\ \ref{sec:results}).
