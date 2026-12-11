# 9 Reproducibility statement (draft)

**Owner:** A (input from B) · **Reviewers:** B, C · **Status:** draft 1, 2026-12-10 · Report §9 (rubric E)

> Statements marked **[to confirm]** describe checks that have not been run yet. Remove the mark only after
> the check passes; otherwise reword.

All code, settings and documentation are in the project repository
(github.com/ASU-MICS-2028/mle-group-4-capstone). Data are not committed, for licence and size reasons; this
section says how to obtain them and rebuild every result.

## 9.1 Data

- **Source.** nLine GridWatch (Accra and nearby towns), daily CSV files for 2018-07-01 to 2023-12-31 (2,010 files, about
  259 GB), published by nLine Inc. under **CC BY-NC 4.0** in a public cloud bucket
  (`nline-public-data/ghana/gridwatch_data/csv/<date>.csv`), accessed 7-9 December 2026.
- **Integrity.** Every downloaded file was checked against the size listed in the bucket (QC-03); the
  team's shared copy was compared with that reference and completed (QC-04). Each ingest run writes a
  manifest with row counts and a fingerprint of the ingest rules; both sources (2018-2020 and 2021-2023)
  have the same fingerprint (`4c8c168c0ec3`, QC-05).
- **Personal data.** Respondent IDs and site coordinates are dropped at ingest (D-009) and appear in no
  shared or committed file.

## 9.2 Environment

- **Python 3.12** (also the Colab version); dependencies pinned in `requirements.txt` (e.g. polars 1.17.1,
  pandas 2.2.3, scikit-learn 1.5.2, LightGBM 4.5.0, Streamlit 1.40.2); package installed with
  `pip install -e .`.
- **Paths** are set in `.env` (template `.env.example`); `python -m outage.pipeline check` prints every
  resolved folder.
- **Hardware.** The full 2018-2023 build runs on a 16 GB laptop. Steps 4 and 5 were made memory-safe for
  this (per-day work written to disk, worker processes recycled, sites processed in batches) without
  changing any output. Run times on a laptop: outage events 14 min, hourly panel 23 min, EDA 13 s, labels
  3 s, features and splits 28 s; ingest is I/O-bound and runs once per data source. Models train on CPU.

## 9.3 Rebuilding the results

Every stage is one command, and every setting (label threshold, coverage rule, split dates, alert budget,
cost ratio, seeds, model grids) is in `params.yaml`:

```bash
python -m outage.pipeline ingest --source <name>   # raw CSV → daily Parquet (+ manifest)
python -m outage.pipeline events                   # site-level outage events (D-006)
python -m outage.pipeline process                  # site × hour panel
python -m outage.pipeline eda                      # tables and figures in report/tables, report/figures
python -m outage.pipeline labels                   # site-day labels (frozen definition v1)
python -m outage.pipeline features                 # 31 features + final split → features_v2.parquet
python -m outage.models.train <model>              # fit on train, tune on validation   [C: confirm]
python -m outage.models.compare                    # one comparison table with bootstrap CIs [C: confirm]
```

- **Traceability.** Every shared artefact has a `.meta.json` recording the `params.yaml` hash and git commit
  that produced it (`features_v2`: params `078c1bbc277a`, commit `72addee`). Feature versions are never
  overwritten; v1 is kept for reproducibility.
- **Randomness.** The time split is fixed by date, and site folds for grouped checks by a hash of the site
  ID, so neither depends on a random seed. The classical models are each trained once with a fixed seed
  (`params.yaml: seed = 42`); logistic regression is deterministic, while random forest and LightGBM depend
  on the seed through their random sampling, so their results reflect one seed and small differences between
  them are not treated as meaningful. The neural networks are 3-seed ensembles whose scores are averaged per
  site-day before comparison. Bootstrap intervals (`evaluation.n_bootstrap = 1,000` day-level resamples) use
  a fixed seed.
- **Test set discipline.** Hyperparameters are chosen on 2022 only; the 2023 test year is scored once, at
  the end. Training code refuses test rows (`tune()` raises an error if any are passed; PR #4).
- **Every number in the report** comes from a CSV in `report/tables/` written by code, or from an evidence
  file in `evidence/` (aggregates only), so each can be regenerated and checked.

## 9.4 Automated checks

- **Test suite:** 83 tests (`python -m pytest`) covering configuration, I/O, ingest, cleaning, outage
  events, the hourly panel, labels, leakage, splits, metrics, baselines and the app's data layer.
- **Leakage:** a truncation test deletes all data after each prediction time and confirms that no feature
  value changes (passed on 200 random real rows, features v2).
- **Data quality:** twelve recorded checks (QC-01 to QC-12) in `knowledge/dataset/quality_checks_log.md`,
  each with its method, result and evidence file.
- **Clean-machine test** (B, 11 Dec 2026, commit `2b2c742`): a fresh clone of the repository with a new
  Python 3.12 environment built only from `requirements.txt` and the README, reading `features_v2` from the
  shared Drive and writing models to an empty folder, re-ran the baselines, logistic regression, random forest
  and LightGBM (35 min on a laptop, train and validation rows only; the test year was not read). The main
  results table (`val_comparison_v2.csv`), the cost-sensitivity, split-size and train-validation-gap tables
  and the logistic regression and LightGBM tuning tables came out **identical**. In the random forest tuning
  table, the models not selected differed in the fourth decimal (multi-threaded tree building); the selected
  model's results were unchanged. Run on Windows rather than Colab.

## 9.5 What cannot be reproduced exactly

- **Raw data availability** depends on nLine keeping the public bucket online; the ingest manifests record
  exactly which files and row counts were used.
- **Site locations** (used only for the optional site reference table) are not shared outside the team.
- **AI assistance** used during the project is listed in the team's AI-use log (kept outside the repository) and the AI-use declaration.

## Open items

- [ ] C: confirm the model commands in §9.3 once the model PRs are merged, and that `evaluation.n_seeds` matches the 3-seed ensembles.
- [x] B: run the clean-machine test (§9.4), then remove [to confirm]; fill the "date accessed" and citation
  in `data/README.md` (done 11 Dec 2026).
- [ ] Update the test count and QC count at submission.
