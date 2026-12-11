# Related Work {#sec:related}

*Measuring reliability from the customer side.* Klugman et al. [@klugman2021watching] introduced the
GridWatch (PowerWatch) methodology used here: plug-in sensors in homes and businesses, grouped into sites
that are "typically the homes under common grid infrastructure, e.g. a transformer", with an outage inferred
when several sensors at a site lose power together. We adopt this site as our unit of prediction and their
multi-sensor rule as the basis of our label. Their deployment also explains a limitation we inherit: sites
were placed near the planned locations of new transformers for an impact evaluation, not to sample the grid.

*Evaluation under class imbalance.* Only about 8.5% of our site-days are positive. Saito and Rehmsmeier
[@saito2015precision] show that ROC plots "can be deceptive" on imbalanced data, while precision-recall
analysis gives "an accurate prediction of future classification performance". We therefore report PR-AUC
and precision and recall within the daily alert budget, not accuracy or ROC-AUC.

*Validation for time-dependent data.* Cerqueira et al. [@cerqueira2020evaluating] compare cross-validation,
holdout and prequential estimates on 174 real time series and find that, for non-stationary series, "the most
accurate estimates are produced by out-of-sample methods". Our data contain known shifts (the 2020 lockdown,
a change in voltage levels after 2020, a growing network), so we use a temporal holdout: train on 2019--2021,
select on 2022 and test once on 2023, rather than random cross-validation. Our single test year is one
holdout rather than the repeated holdout they recommend, which we note in Section\ \ref{sec:limitations}.

*Model families for tabular data.* Grinsztajn et al. [@grinsztajn2022tree] benchmark tree ensembles against
deep networks on 45 tabular datasets and find that tree-based models "remain state-of-the-art on medium-sized
data". This motivates random forest and gradient-boosted trees as core models, with neural networks as a
comparison rather than an assumed improvement. Our training set (about 160,000 site-days) is larger than
their medium-sized setting, so their result motivates the comparison rather than predicting its outcome.

*Documentation.* We follow Datasheets for Datasets [@gebru2021datasheets] and Model Cards
[@mitchell2019model] to document the data and model for the ethical review in Section\ \ref{sec:ethics}.
