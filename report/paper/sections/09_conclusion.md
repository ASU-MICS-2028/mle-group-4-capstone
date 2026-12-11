# Conclusion {#sec:conclusion}

We framed outage-risk forecasting in Greater Accra around a concrete decision: which 10 transformer areas a
maintenance planner should inspect each morning. Customer-side sensor data from GridWatch support that
decision. On a test year that no model saw during development, random forest, gradient-boosted trees and
logistic regression all ranked at-risk sites better than a baseline built on recent outages, and cost less at
every cost ratio we considered. The improvement is modest: about 3 in 10 daily alerts hit an outage, against
2.8 for the baseline, and most of the predictable signal lies in recent outage history.

The data shape what these results can claim. Sensors fall silent when power is lost, so outage counts are a
lower bound, and the instrumented sites were placed for an impact evaluation rather than to represent the
grid. The predicted risks are well calibrated on the test year, so a planner can read a score as the chance
of an outage at that site, but neither the risks nor the ranking should be generalised to the whole city.

Three steps would make the list more useful to a utility: linking sites to ECG transformer and feeder records,
so that alerts map to assets and upstream faults; monitoring calibration and performance as the grid changes,
with yearly retraining; and testing the list with planners to measure whether earlier crew visits shorten
outages. A further step is to weight costs by outage length, since our cost matrix treats a one-hour and a
twelve-hour outage alike. Scoring the frozen models by the outage-minutes they catch would be a first check;
predicting expected minutes directly is harder, because the longest outages are the ones sensors measure
worst, and because an outage's length depends on how quickly crews respond, which the list itself changes.
