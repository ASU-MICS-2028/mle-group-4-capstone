# Glossary

| Term | Meaning in this project |
|---|---|
| **Reading** | One 2-minute measurement from one sensor (power state, voltage, frequency) |
| **Outage event** | Consecutive unpowered readings from one sensor; has start, end, duration |
| **Sensor offline** | A gap in readings longer than the threshold; unknown state, *not* an outage |
| **Censored event** | Outage whose true duration is unknown because it touches an offline gap or the end of data |
| **Coverage** | Share of expected readings actually received (per hour, day or window) |
| **Bucket** | A group of sensors (by hash) processed together; holds their full history |
| **Cutoff t** | The moment a prediction is made; features use data before t, the label looks after t |
| **Horizon H** | Length of the label window (24 h) |
| **X** | Minimum outage length (minutes) that counts as a positive label |
| **Positive rate** | Share of rows with y = 1 |
| **Embargo** | Gap left at split boundaries so label windows don't cross into the next split |
| **Leakage** | Any use of information not available at time t |
| **Truncation test** | Recompute features with data after t deleted; nothing at t may change |
| **Alert budget** | Number of alerts per day a crew can act on |
| **Persistence baseline** | Predict that recent outage activity continues |
| **PR-AUC** | Area under the precision-recall curve; suited to rare positives |
| **Artefact** | A file produced by the pipeline (Parquet + `.meta.json`) |
| **Feature version** | `features_vN`: bumped whenever the feature table's columns or definitions change |
