# Data and Pipeline {#sec:data}

## Data Source and Integrity

We use nLine's GridWatch data for Accra and nearby towns [@nline2026gridwatch], released under CC BY-NC 4.0:
one CSV file per day with one row per sensor reading (power state, voltage, frequency, battery, site and
district metadata), recorded about every two minutes. The study period, 1 July 2018 to 31 December 2023,
holds 2,010 daily files and 909 million readings from 1,966 sensors at 447 sites in 21 districts. The network
grows from 69 sites in 2018 to 197 in 5 districts (2020) and about 440 in 21 districts (2021--2023).

Every file was checked against the size listed in nLine's bucket, and the team's shared copy was compared with
that reference and completed (46 missing days restored). The years were ingested on two machines (2018--2020
and 2021--2023) by the same code; both manifests record the same fingerprint of the ingest rules, no timestamp
failed to parse, and duplicate readings were negligible. Respondent identifiers and site coordinates are
dropped at ingest and never stored.

## Pipeline Design

The pipeline has seven stages, each one command (Table \ref{tab:pipeline}). All thresholds and split dates
live in one settings file, and every output carries a metadata file with the settings hash and the git commit
that produced it, so each number can be traced to its code and settings. Intermediate data are stored as
Parquet (259 GB of CSV become 6.5 GB). To fit about 125 million five-minute site slots in a 16 GB laptop,
per-day results are written to disk and summarised in batches of sites, which changed no result.

\begin{table}[t]
\centering
\caption{Pipeline Stages and Outputs (2018--2023)}
\label{tab:pipeline}
\begin{tabular}{p{0.22\columnwidth}p{0.70\columnwidth}}
\hline
\textbf{Stage} & \textbf{What it does / output} \\
\hline
Ingest & Keep 14 columns (11 per reading, 3 per device-day), fix types, drop personal data; one Parquet file per day \\
Clean & Rules R1--R8 applied on read; impossible values set to missing \\
Events & 5-min site slots $\rightarrow$ 99,009 site outage events \\
Process & Site $\times$ hour panel, 13.1 M rows (coverage, outage minutes, voltage, frequency) \\
EDA & Tables and figures; signal analysis on training years only \\
Labels & 416,273 labelled site-days (8.5\% positive) \\
Features & 31 past-only features, truncation test, temporal split: 414,865 rows \\
\hline
\end{tabular}
\end{table}

## Cleaning

Our rule was that *unusual is not wrong*. Physically impossible values become missing (voltage outside
0--300 V, 0.011% of readings; frequency outside 45--55 Hz or any frequency while unpowered, 0.25%; battery
outside 0--100%). Readings whose power flag contradicts their voltage (0.08%) are kept but excluded from
outage detection. Low voltage (150--200 V, 11.6% of powered readings) is a real grid condition and a candidate
warning signal, so it is kept. Nothing is clipped and no row is deleted. All limits are fixed physical
values rather than statistics estimated from the data, so cleaning before the split cannot leak information.

## Outage Events and Label

Each site's readings are placed in five-minute slots. A gap of more than ten minutes means "offline", not
"outage". A site is off in a slot when all of its reporting sensors, at least two, are unpowered, and
consecutive off slots form one event. Events touching a data gap are flagged as censored. This yields 99,009
outage events at 445 sites, with a median length of 45 minutes; the panel reproduces the event slots exactly
(124.6 M observed, 2.27 M off). The unit matters: some sensor at a site is off 15% of the time, but the whole
site only 1.8%. At device level 23.3% of days would count as outage days, against 8.3% at site level and 7.3%
for a district-wide definition (at least 30% of a district's sensors off) that we keep as a cross-check.

The label follows (\ref{eq:label}) in Section\ \ref{sec:problem}. 2018 is excluded: only 216 of 6,660 site-days meet the
coverage rule and none is positive, because all 2018 sensors ran a firmware version that goes silent instead
of reporting power loss. Of 547,790 site-days from 2019, 24% are dropped for low coverage and 0.1% as
censored, leaving 416,273 labelled site-days with 35,209 positives (8.5%; 7.9--9.9% in every year).

## Exploratory Findings That Shaped the Features

Outage starts peak at 09--12 h and around 18 h, weekends have about 20% fewer outages, and the rate peaks
every March-May. Outages cluster: after an outage day the next day is positive 19.0% of the time, against 7.3%
otherwise, in every year, so persistence is the baseline to beat. To keep feature choice away from the
evaluation years, the signal analysis used only data before 1 January 2022. Within it, the top fifth of
site-days by the site's own recent outage minutes has a 1.71 times higher positive rate, district outage
activity 1.40 times and frequency variability 1.32 times, while voltage level and sags are weak (1.0--1.09
times) despite a shift in mean voltage from about 220 V to 230 V after 2020.

## Features and Leakage Control

The 31 features cover the site's outage history (outage minutes in the past 6, 24 and 168 h; long outages in
the past 7 days; hours since the last long outage), persistence (a long outage yesterday), district outage
activity, grid quality (voltage mean, minimum and sag share; frequency spread), sensor noise and data quality
(device-off minutes, coverage, sensors reporting) and the calendar. Each is computed for one site-day from
that site's or district's own data before 06:00; no statistic is estimated across rows, so a row's values do
not depend on which split it falls in, and every fitted transform (imputation, scaling, tuning) uses the
training split only. Panel hours are used only once they have ended, and an outage counts as long only from
the moment it reaches 60 minutes, never by its final length. A truncation test deletes all data after the
cutoff for 200 random real site-days and recomputes their features: no value changed. Missing values are
rare (at most 177 of 414,865 rows per feature).

## Temporal Split

The split is by calendar year (Table \ref{tab:splits}), with a 24-hour embargo at each boundary (1,408 rows
removed) so that no label window crosses into the next split; each split holds whole years, so every season
appears in each. The split is stored in the feature table itself, and site folds for grouped cross-validation
inside training are fixed by a hash of the site ID, so every model is trained, tuned and scored on the same
rows. Before any results table is built, a check confirms that every model has exactly one score for each
site-day of the split, matching the persistence baseline, which scores every row. All 21 districts appear in
every split, but six have few training rows (from 13 for Swedru to 613 for Dodowa; Section\ \ref{sec:limitations}).

\begin{table}[t]
\centering
\caption{Temporal Split of the 414,865 Site-Days}
\label{tab:splits}
\begin{tabular}{lllrr}
\hline
\textbf{Split} & \textbf{Period} & \textbf{Rows} & \textbf{Pos.} & \textbf{Sites} \\
\hline
Train & 2019--2021 & 161,813 & 9.2\% & 441 \\
Validation & 2022 & 127,068 & 7.9\% & 441 \\
Test & 2023 & 125,984 & 8.0\% & 435 \\
\hline
\end{tabular}
\end{table}

## Data Quality Checks

Twelve checks (QC-01 to QC-12) are logged with method, result and evidence. Those that bound our results:
sensors on firmware 26 hide outages at 25 Achimota sites until March 2020, inside training only (QC-06,
QC-09), and removing those rows does not change validation results (QC-12); every sensor is 2--2.5 times more
likely to go silent right after an "off" reading, so outage counts are a lower bound (QC-07); weak cellular
signal does not explain which site-days are dropped, and the two study groups that nLine assigns to sites in the data
(Treatment and Control; the study design is not documented in the release) keep similar shares
(87.3% and 87.9%; QC-08); and each site keeps one location and district throughout, so a prediction maps to
a fixed place (QC-10, QC-11). Their consequences are discussed in Section\ \ref{sec:limitations}.

## Reproducibility

After ingest, the build from Parquet to features runs on a laptop in under an hour, and rebuilding gives the
same rows and split. A clean-machine test reproduced the validation results table exactly from the shared
feature table; commands, environment and data access are given in Section\ \ref{sec:repro}.
