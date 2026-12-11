# Results and Diagnostics {#sec:results}

<!-- DRAFT for C and Michael to check and rewrite in their own words. Condensed from
report/draft/C_methods_results.md sections 5.1-5.10; test numbers from report/tables/models/test_comparison_v2.csv
and cost_sensitivity_test_v2.csv; neural numbers from Michael's handover report (pp. 5-13). Checked 11 Dec 2026. -->

## Test Year 2023

On an average 2023 day, 347 sites are monitored and about 28 of them have an outage; 10 can be alerted.
Table\ \ref{tab:test} gives the once-only test results. All three models beat the recent-outage persistence
rule on PR-AUC and on recall at 10 alerts a day, and every paired interval excludes zero. In practical terms,
of each day's 10 alerts about 3.2 hit an outage for random forest and 3.0 for logistic regression, against
2.8 for the rule and 0.8 for a random choice of sites. Over the year random forest alerted 1,146 of the
10,125 outages. The three models are tied: their intervals overlap, and random forest is highest on every
ranking measure but not clearly. Scores are well calibrated (expected calibration error 0.009--0.016), so a
score of 0.2 can be read as a 20\% chance for a monitored site.

\begin{table*}[t]
\centering
\caption{Test Results, 2023 (125,984 Site-Days, 8.0\% Positive). Brackets: 95\% Day-Bootstrap Intervals; $\Delta$: Paired Difference from Persistence (Recent)}
\label{tab:test}
\footnotesize\setlength{\tabcolsep}{4pt}
\begin{tabular}{@{}lcccccc@{}}
\hline
\textbf{Model} & \textbf{PR-AUC} & \textbf{$\Delta$ PR-AUC} & \textbf{Recall@10} & \textbf{$\Delta$ Recall@10} & \textbf{Precision@10} & \textbf{ECE} \\
\hline
Random forest & 0.194 [0.181, 0.208] & +0.028 [+0.020, +0.036] & 0.113 [0.103, 0.126] & +0.013 [+0.007, +0.019] & 0.316 & 0.016 \\
LightGBM & 0.190 [0.179, 0.205] & +0.025 [+0.015, +0.035] & 0.110 [0.100, 0.122] & +0.010 [+0.004, +0.016] & 0.307 & 0.016 \\
Logistic regression & 0.181 [0.169, 0.196] & +0.015 [+0.007, +0.024] & 0.109 [0.098, 0.121] & +0.009 [+0.003, +0.015] & 0.304 & 0.009 \\
Persistence (recent) & 0.166 [0.153, 0.181] & --- & 0.100 [0.090, 0.111] & --- & 0.280 & --- \\
Persistence (yesterday) & 0.099 [0.090, 0.109] & $-$0.067 [$-$0.077, $-$0.058] & 0.072 [0.065, 0.079] & $-$0.029 [$-$0.035, $-$0.023] & 0.200 & --- \\
\hline
\end{tabular}
\end{table*}

*Cost.* At 10:1, sending no crews costs 278.9 units a day and the persistence rule 258.1. The models save a
further 2.6 (logistic regression) to 3.9 (random forest, 95\% interval 2.3--5.7) units a day against the
rule. The savings hold at 5:1 (1.4--2.1) and 20:1 (5.0--7.5), with every interval above zero, so the
conclusion does not depend on the assumed cost ratio.

*From validation to test.* Scores fall from 2022 to 2023 (random forest PR-AUC 0.225 to 0.194), partly from
the selection effect of Section\ \ref{sec:methods} and partly because 2023 is harder; persistence falls too
(0.191 to 0.166), so the gap to the rule is about the same.

## Diagnostics on the Validation Year

*Alert budget.* Fig.\ \ref{fig:budget} shows recall for 1 to 40 alerts a day. The three models lie on top of
each other and above both rules at every budget, and the gap to persistence widens from 1 point at 10 alerts
to 2 points at 40. Even 40 alerts a day reach only about a quarter of outages.

![Share of 2022 outages alerted against the number of alerts per day. The three models overlap; the dotted line marks the budget of 10.](models/recall_by_budget_val.png){#fig:budget width=\columnwidth}

*What the models use.* Permutation importance is led by the site's own outage history: outage minutes in
the past week, hours since the last long outage, and outage minutes and long-outage counts over 24 h and 7
days. The models weigh these together rather than in the rule's fixed order, which is where their gain comes
from. Sensor coverage in the past week also carries signal; it may reflect the grid or only how well a site
is measured. Voltage adds little once outage history is known.

*Overfitting.* The tree models lose only 0.02--0.03 PR-AUC from training to validation, against a drop from
0.51 to 0.13 when an earlier version was trained on 2019--2020 only.

*Seasons and districts.* The outage rate peaks in April and May (about 16\% of site-days in 2022). With a
fixed budget, recall is lowest in those months (0.063 in April for LightGBM, against 0.18 in July), but the
models' advantage over persistence is largest then, when alerts matter most. Across districts the gain is
uneven: it comes mostly from Mampong and Makola, while in Legon, Kwabenya and Kasoa South the models alert
fewer outages than the rule. We return to this in Section\ \ref{sec:ethics}.

## More Data or a Larger Validation Year?

An earlier run on 2019--2020 found no model better than persistence. To separate the effect of more training
data from that of a larger validation year, we fixed validation at 2022 and trained on growing subsets, from
a quarter of the 2021 sites (26,431 rows, about the size of the earlier training set) to all of 2019--2021.
Trained on that smallest subset, logistic regression and random forest already beat persistence on 2022. The
main change was the validation year: 127,068 site-days instead of 12,869 over four months, which halves the
width of the paired intervals so that a gain of about 0.02 PR-AUC can be told apart from chance. More data
helped the flexible models (LightGBM 0.188 to 0.221 PR-AUC), but recall at 10 stayed between 0.104 and 0.112
for every model and amount of data: extra years improve the ranking more than the daily list.

## Agreement with the Neural Experiments

Michael's neural experiments (Section\ \ref{sec:methods}) are not in Table\ \ref{tab:test}: they score a
smaller set of site-days, use an alert budget of 10\% of sites a day (about 35) rather than 10, and their
test year was opened before selection was final. Their direction agrees with ours. The selected MLP reaches
a test average precision of 0.169 (95\% interval 0.154--0.189) against 0.094 for yesterday's-outage
persistence on the same rows. All four architectures and a weighted logistic regression lie within
0.166--0.174, so added complexity does not help. Training on 2019--2021 rather than 2019--2020 adds 0.014
(0.006--0.023), and the pretrained Chronos forecasters do no better than a simple average of past outage
minutes. Two findings add to ours. Sequence models must skip site-days without consecutive history, keeping
99\% of rows at well-covered sites but 79\% at poorly covered ones, whereas the classical models score every
reporting site-day. And average precision varies by month from 0.12 (November) to 0.24 (February), so a
deployed model would need monitoring.
