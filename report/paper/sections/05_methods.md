# Methods {#sec:methods}

<!-- DRAFT for C (Michael) and Elise to check and rewrite in their own words. Classical-model text condensed
from report/draft/C_methods_results.md sections 4.3-4.7; neural text from Michael's handover report (pp. 3-4, 9).
Every number checked against params.yaml and report/tables/models/*_tuning_v2.csv on 11 Dec 2026.
Michael: confirm Section V-C, and add where the neural code and notebooks live (src/outage/models/sequence.py
is still a stub). -->

All models receive the 31 features of Section\ \ref{sec:data} for one site-day and output a score; the planner
alerts the 10 highest-scoring sites each day. Every fitted step is learned on the training years only, and the
code that trains models drops test rows on loading and refuses to tune if any remain.

## Baselines

A model is useful only if it beats what a planner could do without one. Two persistence rules need no
training. *Persistence (yesterday)* scores a site 1 if it had a long outage in the previous 24 h and 0
otherwise; with only two values it leaves many sites tied and cannot order them. *Persistence (recent)*
ranks sites by the same flag, then by the number of long outages in the past 7 days, then by outage minutes
in the past week. It gives a full ranking from the same history the models see, and is the baseline to beat.

## Classical Models

*Logistic regression* is the interpretable reference: a linear model of the log-odds, fitted with an L2
penalty (derivation in Appendix\ \ref{app:logreg}). Minute counts, event counts and hours since the last long
outage are log-transformed, all numeric features are median-imputed and standardised, and month and weekday
are one-hot encoded. *Random forest* [@breiman2001random] averages 400 decision trees, each grown on a
bootstrap sample with a random subset of features considered at every split, and captures interactions and
non-linear effects with little tuning; trees are split by the Gini criterion derived in
Appendix\ \ref{app:tree}, and only median imputation is needed. *LightGBM* [@ke2017lightgbm] adds small trees
one at a time, each fitted to the errors of the ones before (learning rate 0.03, 80\% row and column
sampling), and handles missing values itself. Trees are a strong default on tabular data of this kind
[@grinsztajn2022tree]. Each model is a single scikit-learn pipeline, so preprocessing cannot see validation
or test rows. Classical models use one fixed seed (42).

## Neural and Pretrained Models

Michael trained neural models in a separate notebook on the same feature table and split. A multilayer
perceptron (31--64--32--1) sees the latest feature vector; a GRU [@cho2014learning], an LSTM
[@hochreiter1997long] and a 1-D convolutional network see the last three days of features for the site. Each
was trained with and without a positive-class weight in the cross-entropy loss, using AdamW (learning rate
0.001, batch 256, at most 25 epochs, early stopping after 5 epochs without improvement in validation average
precision), with three seeds whose scores are averaged. Sequence models need consecutive days of history, so
all neural comparisons use a matched cohort of site-days that have it (116,153 of the 125,984 test site-days)
and a 25-hour gap between splits. Two pretrained forecasters, Chronos-T5-Mini and Chronos-Bolt-Small
[@ansari2024chronos], were applied without fine-tuning to each site's last 14 days of labels or of outage
minutes. The unweighted MLP was selected on validation average precision before the test stage, but the
notebook's protocol record flags earlier access to the test year, so we treat its test results as a
retrospective evaluation, separate from the once-only test of the classical models (Section\ \ref{sec:results}).

## Model Selection

Each classical model was fitted on 2019--2021 for every combination in a small grid, and the combination with
the highest validation PR-AUC was kept (Table\ \ref{tab:tuning}; leaf = minimum site-days per leaf). Both tree models chose the smallest trees
offered, and logistic regression chose the second-strongest penalty without class weights, which keeps its
scores calibrated (Appendix\ \ref{app:logreg}). The choice matters little: validation PR-AUC varies by
0.02--0.03 across each grid. Because the settings were chosen on 2022, comparing the models with persistence
on 2022 flatters them slightly. We therefore use 2022 only to choose between models, and make the claim that
models beat persistence on 2023, scored once by the selected models as fitted on 2019--2021.
A guard in the scoring script records the first final run and refuses a second unless a reason is given, and
every attempt is logged.

\begin{table}[t]
\centering
\caption{Hyperparameter Grids, Selected Settings and Their Validation PR-AUC (2022)}
\label{tab:tuning}
\footnotesize
\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.16\columnwidth}>{\raggedright\arraybackslash}p{0.33\columnwidth}>{\raggedright\arraybackslash}p{0.23\columnwidth}r@{}}
\hline
\textbf{Model} & \textbf{Grid} & \textbf{Selected} & \textbf{PR-AUC} \\
\hline
Logistic regression & $C$: 6 values, $10^{-4}$ to 1; class weight none or balanced & $C = 3{\times}10^{-4}$, no weight & 0.207 \\
Random forest (400 trees) & depth 6, 12, none; leaf 20, 100; features $\sqrt{p}$, $0.5p$ & depth 6, leaf 20, $\sqrt{p}$ & 0.225 \\
LightGBM & 200, 600 trees; 7, 15, 31 leaves; leaf 50, 200 & 200 trees, 7 leaves, leaf 50 & 0.221 \\
\hline
\end{tabular}
\end{table}

## Metrics

Outages occur on 8\% of site-days, so a model that never alerts is 92\% accurate, and accuracy and ROC-AUC
reward correct "no outage" answers that the planner does not act on [@saito2015precision]. We report four
measures. *PR-AUC* (average precision) scores the whole ranking; its no-skill value is the outage rate, not 0.5.
*Recall at the budget*, the decision metric, is the share of all outages in the year that fall among each
day's 10 alerts. *Precision at the budget* is the share of alerts that hit an outage. When several sites tie
at the tenth score, which is common for the persistence rules, they share the remaining alerts in expectation,
so coarse scores are neither favoured nor penalised by an arbitrary tie-break. *Expected calibration error*
(10 equal-width bins) measures whether a score of 0.2 means a 20\% chance; it is reported for the models only,
since the persistence rules rank rather than estimate probabilities. Finally, the daily cost (\ref{eq:cost}) is
averaged over days at cost ratios of 5:1, 10:1 and 20:1.

## Uncertainty

Sites in a district share outages on the same day, so site-days are not independent. Confidence intervals
therefore use a day-level block bootstrap [@kunsch1989jackknife]: whole days are resampled with replacement
(1,000 resamples), and a day drawn twice counts twice. Differences between a model and persistence use a
paired bootstrap, with the same resampled days for both after checking that both scored exactly the same
site-days; a difference is called real only if its 95\% interval excludes zero. The neural experiments use a
seven-day moving-block bootstrap with 500 resamples, so their intervals are comparable in spirit but not
identical.
