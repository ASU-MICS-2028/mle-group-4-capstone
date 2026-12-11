# Reproducibility Statement {#sec:repro}

All code, settings and documentation are in the project repository; data are not committed, for licence
and size reasons.

*Data.* The 2,010 daily GridWatch files (July 2018 to December 2023, about 259 GB) are published by nLine
under CC BY-NC 4.0 in a public cloud bucket [@nline2026gridwatch] and were accessed on 7--9 December 2026.
Every file was checked against the size listed in the bucket, and both ingest runs (2018--2020 and 2021--2023)
record the same fingerprint of the ingest rules. Respondent identifiers and site coordinates are dropped at
ingest and appear in no shared or committed file.

*Environment.* Python 3.12 with pinned dependencies (`requirements.txt`). The full build runs on a 16 GB
laptop: outage events take about 14 minutes and the hourly panel 23 minutes; labels, features and the
classical models take minutes. The neural networks were trained on Google Colab.

*Rebuilding.* Each pipeline stage is one command (`python -m outage.pipeline` with `ingest`, `events`,
`process`, `eda`, `labels`, `features`), followed by `outage.models.train`, `outage.models.compare` and, once,
`outage.models.predict --final` for the test year, and `outage.fairness.run` for the fairness tables. The
deployment artefact, a planner-facing Streamlit app that shows each day's list with its hit rate and what it
misses, runs locally with `streamlit run app/streamlit_app.py`. Every setting (label threshold, coverage rule, split dates,
alert budget, cost ratios, seeds and model grids) is in one file, `params.yaml`, and every output carries a
metadata file with the settings hash and git commit that produced it. The time split is fixed by date, and the
classical models use one fixed seed; the neural networks are three-seed ensembles averaged per site-day.
Hyperparameters were chosen on 2022 only; the 2023 test year was scored once, and a committed record flags any
second attempt. Every number in this paper comes from a table written by code in `report/tables/` or from an
aggregate evidence file.

*Checks.* An automated test suite (128 tests) covers ingest, cleaning, outage events, labels, leakage, splits,
metrics, models, the fairness analysis and the app; a truncation test confirms that no feature uses data from after the prediction
time; and twelve recorded data-quality checks are documented with their evidence. In a clean-machine test, a
fresh clone with a new environment built only from `requirements.txt` and the README re-trained the classical
models from `features_v2` on a Windows laptop (35 minutes, training and validation years only) and reproduced
the validation comparison table exactly; only unselected random forest settings differed, in the fourth
decimal, because trees are built in parallel.
