# Problem Formulation and Cost Matrix {#sec:problem}

## Decision and Decision-Maker

The decision-maker is a maintenance planner at ECG. Every morning the planner decides which local
transformer areas to inspect, or where to pre-position repair crews, for the next 24 hours. Crews are
limited, so this is a ranking decision under a fixed budget: we assume the planner can act on 10 sites per
day. In the validation and test years (2022--2023) about 350 sites have a usable label on a typical day and a
median of 20 of them have an outage, so 10 alerts cover about 3% of sites and at most half of a typical
day's outages; the list must be selective. Our planner-facing app also groups the alerted sites by ECG
district, but the decision and every metric stay at site level. We do not frame the decision at feeder level:
the public data carry no feeder or transformer identifiers, so a feeder cannot be predicted or evaluated.

## Unit of Prediction

A GridWatch site is a fixed location with two or three sensors placed to sit under roughly one transformer
[@klugman2021watching]. We verified in the raw data that every device at a site carries the same recorded
location, that no site moved or changed district between 2018 and 2023, and that sites are a median 452 m
apart. We predict per site rather than per sensor because a single sensor going dark is mostly a customer
unplugging it: at device level 23% of device-days would be positive, against 8.3% at site level.

## Target

For each site and day, at prediction time $t$ = 06:00 (Ghana time),

\begin{equation}
y = \mathbb{1}\big[\exists\, o:\; t \le s_o < t + 24\,\text{h},\; d_o \ge 60\,\text{min}\big],
\label{eq:label}
\end{equation}

where $o$ ranges over the site's outages, with start time $s_o$ and duration $d_o$, and a site is in outage
when all of its reporting sensors (at least two) are unpowered. 06:00 precedes
crew dispatch, and outage starts peak later (09--11 h and 18--20 h). The 60-minute threshold separates outages
that matter to customers and crews from brief flickers and gives a stable positive rate (7.9--9.9% in every
year from 2019 to 2023). Site-days with less than 80% of the window observed are dropped, because we cannot
tell whether an outage happened; an outage already running at 06:00 does not count, since the label asks
about new outages.

## Learning Task

This is supervised binary classification on time series. Every feature at 06:00 uses only data from before
06:00, and models are trained on 2019--2021, selected on 2022 and tested once on 2023, with a 24-hour gap
between splits. With 8.5% positives (414,865 labelled site-days), accuracy is uninformative; we report
PR-AUC, recall and precision at the alert budget of 10, and calibration error, with confidence intervals from
a bootstrap over days [@saito2015precision]. The baseline to beat is persistence, which ranks sites by their
recent outages.

## Cost Matrix

\begin{table}[t]
\centering
\caption{Cost Matrix for a Daily Alert Decision}
\label{tab:cost}
\begin{tabular}{p{0.15\columnwidth}p{0.36\columnwidth}p{0.36\columnwidth}}
\hline
 & \textbf{Outage ($y=1$)} & \textbf{No outage ($y=0$)} \\
\hline
\textbf{Alerted} & True positive: crew nearby; outage may be shortened & False positive: one wasted crew visit ($c_{FP}=1$) \\
\textbf{Not alerted} & False negative: unplanned outage for everyone under the transformer ($c_{FN}=10$) & True negative: no cost \\
\hline
\end{tabular}
\end{table}

Table \ref{tab:cost} costs a missed outage at ten times a wasted crew visit. This ratio is an assumption, not
a measurement: no source we found prices an ECG crew visit. It rests on three pieces of evidence. First, one
missed outage affects many customers: nLine's sensors cover 441 of Accra's 8,535 low-voltage transformers
[@bariya2023saidi] in a grid of about 2 million customers [@wall2024compact], of the order of 230 customers
per transformer. Second, Ghanaian households are willing to pay about GHS 67 (US\$17) a month, 7% of income,
for reliable supply [@amoah2019outages]; the estimate comes from contingent valuation, a method "under wide
scrutiny", but the authors' tests for hypothetical bias, the gap between willingness to pay and to accept,
and income effects support it. A World Bank appraisal likewise puts willingness to pay for reliable power at
US\$0.15/kWh against a production cost of US\$0.10/kWh [@worldbank2024pad; @crispolti2026ghana]. Third,
removing outages could raise the productivity of small and medium manufacturers by about 10%, and generators
do not insulate firms from the loss [@abeberese2021productivity].

The ratio does not change the alert list: with a fixed budget the planner always receives the 10
highest-ranked sites. It changes the reported expected cost. For a day with $P$ outages, $T\!P$ of them
among the 10 alerts, the cost is

\begin{equation}
\text{cost} = c_{FN}\,(P - T\!P) + c_{FP}\,(10 - T\!P),
\label{eq:cost}
\end{equation}

which we report at ratios of 5:1, 10:1 and 20:1. Under a threshold rule instead of a budget, a calibrated
model would alert any site with risk above $c_{FP}/(c_{FP}+c_{FN}) \approx 0.09$, close to the base rate; the
crew budget, not the cost ratio, is the binding constraint.
