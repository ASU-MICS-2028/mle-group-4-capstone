# Conclusion

We framed outage-risk forecasting in Greater Accra around a concrete decision: which 10 transformer areas a
maintenance planner should inspect each morning. Customer-side sensor data from GridWatch support that
decision. On a test year that no model saw during development, random forest, gradient-boosted trees and
logistic regression all ranked at-risk sites better than a baseline built on recent outages, and cost less at
every cost ratio we considered. The improvement is modest: about 3 in 10 daily alerts hit an outage, against
2.8 for the baseline, and most of the predictable signal lies in recent outage history.

The data shape what these results can claim. Sensors fall silent when power is lost, so outage counts are a
lower bound, and the instrumented sites were placed for an impact evaluation rather than to represent the
grid. The ranked list is therefore best used to order inspections among monitored sites, not to estimate the
probability of an outage or to generalise to the whole city.

Three steps would make the list more useful to a utility: linking sites to ECG transformer and feeder records,
so that alerts map to assets and upstream faults; recalibrating scores so that they can be read as risks; and
testing the list with planners to measure whether earlier crew visits shorten outages.
