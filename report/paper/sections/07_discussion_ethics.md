# Discussion and Ethical and Fairness Review {#sec:ethics}

<!-- DRAFT: discussion (A) and ethics (D) for Elise to check and rewrite in her own words. Numbers from
report/tables/fairness/*.csv (python -m outage.fairness.run, 11 Dec 2026); regulations checked against
GhaLII, the Parliament of Ghana repository and the ESMAP RISE copy of L.I. 1935 on 11 Dec 2026. -->

## What the Results Mean for the Planner

The models improve a hard task by a small, consistent margin. A planner who follows the list gets about 3 hits
in 10 crew visits instead of 2.8 with the rule, and saves about 4 cost units a day at 10:1. Nine in ten outages
are still not on the list, because most give no warning in these data. The list is therefore an aid to
prioritising, not a forecast to plan around. The three models are tied, so the simplest, logistic regression,
is a defensible choice: its coefficients can be explained to an engineer, and its calibrated scores can be shown
as probabilities. The binding constraint is crew capacity, not the cost ratio, so the gain from a better model
is capped by how many sites can be visited.

## Who the Daily List Serves

We broke the 2023 results down by district, by the nLine study group of each site (Control, Treatment or
unassigned) and by sensor coverage (the share of expected readings received in 2021--2022, split at the median
site). Each group's numbers are read off the one city-wide list the planner receives (Table\ \ref{tab:fair}).

\begin{table}[t]
\centering
\caption{Who the 2023 List Serves (Random Forest, 10 Alerts a Day). Recall in Brackets: 95\% Day-Bootstrap Interval}
\label{tab:fair}
\footnotesize
\setlength{\tabcolsep}{2.5pt}
\begin{tabular}{@{}lrrrcr@{}}
\hline
\textbf{Group} & \textbf{Sites} & \textbf{Outages \%} & \textbf{Alerts \%} & \textbf{Recall} & \textbf{Rule} \\
\hline
Control & 69 & 13.1 & 8.1 & 0.072 [0.058, 0.090] & 0.068 \\
Treatment & 71 & 13.2 & 7.9 & 0.072 [0.056, 0.093] & 0.053 \\
Unassigned & 295 & 73.7 & 84.0 & 0.128 [0.117, 0.141] & 0.115 \\
\hline
Lower coverage & 214 & 47.9 & 50.0 & 0.141 [0.127, 0.157] & 0.123 \\
Higher coverage & 221 & 52.1 & 50.0 & 0.088 [0.078, 0.099] & 0.079 \\
\hline
Achimota & 106 & 22.1 & 11.3 & 0.051 [0.039, 0.065] & 0.050 \\
Mampong & 47 & 17.9 & 21.1 & 0.124 [0.093, 0.156] & 0.115 \\
Legon & 39 & 8.5 & 7.1 & 0.070 [0.048, 0.095] & 0.077 \\
Dansoman & 49 & 8.5 & 5.0 & 0.088 [0.068, 0.118] & 0.069 \\
Kaneshie & 49 & 6.5 & 4.3 & 0.053 [0.034, 0.073] & 0.038 \\
Makola & 20 & 4.2 & 8.9 & 0.576 [0.515, 0.640] & 0.515 \\
Nsawam & 10 & 4.2 & 9.1 & 0.212 [0.173, 0.254] & 0.166 \\
\hline
\end{tabular}
\end{table}

Three findings stand out. First, Control and Treatment sites are served equally (recall 0.072 each), but both
less well than unassigned sites (0.128): they hold 26\% of outages and receive 16\% of alerts. Second, service
is very uneven across districts. Achimota has 22\% of outages but 11\% of alerts, and only 1 in 20 of its
outages is listed; Makola and Nsawam receive about twice their share of alerts. Third, sites with lower sensor
coverage are served better than well-measured ones. In every case the persistence rule shows the same pattern,
and the model's recall is at least as high as the rule's in every study group, both coverage bands and all but
four districts (the largest gaps: Kasoa South, 0.046 against 0.070, and Legon, 0.070 against 0.077), so the
model does not create these gaps. They reflect where outages follow a visible recent pattern. Scores also
overstate the risk of study-group sites (mean score 1.34--1.41 times their outage rate, against 1.09 for the
rest), a calibration gap within groups that the overall calibration error hides.

## Proxy Analysis

The groups are not model inputs, but other features could stand in for them. On 2022 data, a site's coverage
is unrelated to its outage rate (Spearman $\rho = -0.06$, $p = 0.24$) and to its mean score ($\rho = -0.03$),
and study groups are spread over five districts with only a weak association between district and group
(Cramér's $V = 0.13$). Median coverage is similar in all three groups (0.82--0.85). District therefore does
not stand in for the study group, and coverage does not stand in for risk at site level. We cannot test the
proxy that matters most: whether district or sensor density stands in for household income or for investment
in the network, because the data hold no income, customer-type or asset information. The study groups
themselves are undocumented in the release, so we make no claim about the effect of whatever intervention they
mark.

## One Mitigation and Its Trade-Off

To narrow the gap between districts' shares of outages and of alerts, we tested a *recent-outage quota*: $r$ of
the 10 daily slots are shared among districts in proportion to their outages over the past 28 days, using only
days whose labels are final by the cutoff, and each district fills its slots with its highest-scoring sites;
the rest of the list is unchanged. The size $r = 6$ was chosen on 2022 as the one that most reduced the imbalance
while losing at most half a point of recall, and then applied once to 2023. On 2023 it moved a third of the
imbalance: the share of alerts that would have to move for every district to be served in proportion to its
outages fell from 21\% to 14\%, and Achimota's share of alerts rose from 11\% to 16\%. But it cost a full point
of recall (0.113 to 0.103) and 3.1 units a day, about 80\% of the model's saving over the rule, and Achimota's
recall rose only from 0.050 to 0.059, while Mampong's fell from 0.124 to 0.090. Redistributing alerts to
districts whose outages are hard to predict buys little service there and costs more elsewhere. We therefore
do not apply the quota by default. It is a policy choice for the utility, which the app could offer as an
option with this trade-off stated.

## Regulation and Data Protection

*Data protection.* Ghana's Data Protection Act, 2012 (Act 843) governs the processing of personal data and is
enforced by the Data Protection Commission, with registration of data controllers and principles that include
purpose limitation and data minimisation [@ghana2012dpa]. We drop respondent identifiers and coordinates at
ingest, publish only aggregate tables, and keep the site location table off the public repository. A utility
that linked the list to customer records would become a data controller for that processing and would have to
register and meet these principles.

*Service quality.* Electricity tariffs and quality of service are regulated by the Public Utilities Regulatory
Commission under Act 538 [@ghana1997purc], and licensing and technical standards by the Energy Commission under
Act 541 [@ghana1997ec]. The Energy Commission's Standards of Performance Regulations, 2008 (L.I. 1935) set
benchmarks for interruptions and restoration, notice of planned interruptions and reporting, with prescribed
payments to customers for some failures [@ghana2008standards]. A risk list could help a distribution utility
restore supply faster, but it does not replace the outage reporting these rules require, and its uneven
coverage of districts should be considered before it is used to prioritise regulated restoration work.

*Licence.* The GridWatch data are released under CC BY-NC 4.0 [@nline2026gridwatch]; operational use by a
utility would need nLine's permission.

## Risks in Use

The main risks are over-trust and blind spots. A planner may treat an unlisted site as safe, although most
outages occur there; the app therefore shows the list with its hit rate and what it misses. Sites without
GridWatch sensors are invisible to the model, and sequence models, if adopted, would also skip poorly covered
sites (Section\ \ref{sec:results}). Crews sent to listed sites may change what is observed next, so outcomes
should be monitored by district and month after any deployment.
