# Outage Risk Forecasting for Accra (nLine GridWatch)

ICS553 Machine Learning Essentials · Final Capstone · Team of 4

> **Decision supported:** an ECG maintenance planner in Accra deciding, each morning, which **10 transformer
> areas (GridWatch sites)** to inspect or pre-position crews at for the next 24 hours. The app also
> summarises the alerted sites by district.
>
> **ML task:** binary classification on time series. Will a **site** have a new outage of **≥ 60 minutes**
> starting between 06:00 and 06:00 the next day? Temporal validation: train ≤ 2021, validate 2022,
> test 2023 (24 h gap between splits; site folds for grouped checks).
>
> A **site** is 2-3 GridWatch sensors under roughly one local transformer; it is in outage when all its
> reporting sensors (at least 2) lose power. Details: [problem formulation](report/draft/A_problem_formulation.md),
> [label definition](docs/label_definition.md), decisions D-006, D-007, D-013 in
> [knowledge/decisions/](knowledge/decisions/README.md).

**Progress board:** [PROGRESS.md](PROGRESS.md) · **Team rules:** [CONTRIBUTING.md](CONTRIBUTING.md) ·
**Proposal:** [docs/proposal/](docs/proposal/README.md) (the project evolved from it in agreement with, and with the
approval of, the instructor) · **Execution plan:** `ICS553_Capstone_Execution_Plan.pdf`

---

## Team and where each person works

| Role | Member | Owns | Main folders | Review partner |
|---|---|---|---|---|
| A · Problem lead | Henry Olletey | Framing, cost matrix, related work, report, slides 1 & 6 | [`report/`](report/), [`knowledge/literature/`](knowledge/literature/) | C |
| B · Data lead | Isaac Amoah | Data pipeline, preprocessing, EDA, labels, features, Datasheet, repo | [`src/outage/data/`](src/outage/data/), [`src/outage/eda/`](src/outage/eda/), [`src/outage/features/`](src/outage/features/), [`data/`](data/) | D |
| C · Modelling lead | Micheal Boadi | Splits usage, models, validation, diagnostics, derivations | [`src/outage/models/`](src/outage/models/), [`src/outage/evaluation/`](src/outage/evaluation/) | A |
| D · Ethics & comms lead | Elise Kennedy-Angbo | Fairness, Model Card, regulation, app, slides | [`src/outage/fairness/`](src/outage/fairness/), [`app/`](app/), [`docs/`](docs/) | B |

Every folder has a `README.md` with its owner, inputs and outputs, how to run it, and a task checklist.

## Repository map

```
.
├── params.yaml          # every team decision (label X, horizon, splits, seed, paths)
├── src/outage/          # the Python package (pip install -e .)
│   ├── data/            # B: ingest → clean → outage events → hourly panel
│   ├── eda/             # B: coverage, outage patterns, label sensitivity
│   ├── features/        # B: labels, past-only features, splits
│   ├── models/          # C: baselines, logistic regression, RF, LightGBM, comparison, locked test scoring
│   ├── evaluation/      # C: metrics, bootstrap CIs, diagnostics
│   └── fairness/        # D: groups, disaggregated metrics, mitigation
├── app/                 # D: Streamlit app
├── notebooks/           # neural-network and pretrained-model experiments (Colab)
├── tests/               # 128 tests: ingest, cleaning, events, labels, leakage, splits, metrics, models, fairness, app
├── docs/                # Datasheet, Model Card, data dictionary, contributions
├── report/              # paper/ (final IEEE paper), slides/, figures/, tables/, draft/
├── data/                # local data folder (gitignored except README)
├── knowledge/           # what we know: domain, dataset, methods, literature, decisions
└── learnings/           # what we learned: running log, retrospectives
```

## Data

The raw GridWatch data is **not** in this repository (licence CC BY-NC 4.0; it is also very large).
It lives in the team's shared Google Drive folder. See [`data/README.md`](data/README.md) for access,
licence and citation. Pipeline outputs are shared through Drive too:

```
My Drive/
├── nlinedata/           # raw GridWatch CSVs 2018-2020, one per day in year folders (read only; B uses it)
└── ics553/
    ├── ingested_2021_2023/  # A's ingest of 2021-2023 (Parquet per day + device_days + manifest); B copies to data/interim
    ├── processed/       # features_vN.parquet + .meta.json + README  → C and D read this (current: features_v2)
    └── models/          # model files + predictions_vN.parquet (C) → D reads this
```

B's large intermediate files (`data/interim/`) stay on B's own disk and are not shared.

**Who needs what:** only **B** needs the raw data. **C and D** only need `ics553/processed` (and `ics553/models`),
which are small, so a laptop with little free space is fine.

## Quick start

Python **3.12** on every machine (matches Colab). Check with `python3 --version` (macOS) or `python --version` (Windows).

### 1. Get Drive access (once)

- B shares `nlinedata` and `ics553` with teammates (named people only, no public link).
- Each teammate: drive.google.com → *Shared with me* → right-click each folder → **Organize → Add shortcut → My Drive**.
  Shortcuts in *My Drive* are what Colab and Drive for desktop can see.
- Laptop: install **Google Drive for desktop**.
  - Windows: Drive appears as `G:\My Drive\`.
  - macOS: Drive appears under `~/Library/CloudStorage/GoogleDrive-<account>/My Drive/` (run `ls ~/Library/CloudStorage/`).
  - For B on a laptop: right-click `nlinedata` → *Available offline* if reading it repeatedly.

### 2. Set up the code

**macOS / Linux**

```bash
git clone <repo-url> && cd <repo>
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
cp .env.example .env          # then edit: uncomment the macOS block, fill in your path
python -m outage.pipeline check
python -m pytest
```

On Apple Silicon (M1/M2/M3), if `import lightgbm` fails with a `libomp` error: `brew install libomp`.

**Windows (PowerShell)**

```powershell
git clone <repo-url>; cd <repo>
py -3.12 -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt; pip install -e .
copy .env.example .env         # Windows block is already filled in; adjust if your Drive letter differs
python -m outage.pipeline check
python -m pytest
```

**Colab**

```python
from google.colab import drive; drive.mount("/content/drive")
!git clone <repo-url> repo && cd repo && pip install -e . -q
import os
os.environ["OUTAGE_PROCESSED"] = "/content/drive/MyDrive/ics553/processed"
os.environ["OUTAGE_MODELS"] = "/content/drive/MyDrive/ics553/models"
!python -m outage.pipeline check
```

`check` prints every resolved folder and whether it exists. If something is wrong, fix `.env`, not the code.

### Troubleshooting setup

| Symptom | Cause | Fix |
|---|---|---|
| `No module named outage` although the venv is active | The editable install points to an old folder (repo was moved or renamed after `pip install -e .`) | Re-run `pip install -e .` (or `uv pip install -e .`) from the repo root |
| `UnicodeEncodeError: 'charmap' codec ...` on Windows | Console uses cp1252 and cannot print polars tables | Fixed in `pipeline.py` (output forced to UTF-8). For other scripts: `$env:PYTHONIOENCODING="utf-8"` |
| `No module named pip` inside `.venv` | The venv was created by `uv` (no pip inside) | Use `uv pip install ...` instead of `pip install ...` |

## Pipeline status

| Step | Stage | Owner | Status |
|---|---|---|---|
| 1 | Setup: config, paths, I/O, CLI | B | ✅ |
| 2 | Ingest raw GridWatch (2018-2023: 2,010 days, 909M readings; 2021-2023 ingested by A) | B (+A) | ✅ |
| 3 | Clean readings (D-011) | B | ✅ |
| 4 | Detect outage events (site level, D-006: 99,009 events, 445 sites) | B | ✅ |
| 5 | Site × hour panel (13.1M rows, 21 districts) | B | ✅ |
| 6 | EDA → label meeting (D-012) | B (+A, C) | ✅ |
| 7 | Labels (definition v1: 416,273 site-days, 8.5 % positive) | B | ✅ |
| 8 | Features + leakage tests (31 features, truncation test PASS) | B | ✅ |
| 9 | Splits final (train 2019-21 / val 2022 / test 2023) + `features_v2` handoff | B → C, D | ✅ |
| 10 | Baselines, logistic regression, random forest, LightGBM; tuned on 2022 | C | ✅ |
| 11 | Neural and pretrained models (MLP, GRU, LSTM, 1D-CNN, Chronos), `notebooks/` | C | ✅ |
| 12 | 2023 test scored once (guarded) + final comparison | A | ✅ |
| 13 | Fairness: groups, disaggregated results, proxy checks, mitigation | D (built by A) | ✅ |
| 14 | Streamlit app, paper, slides, Datasheet, Model Card | D, A | ✅ |

Legend: ⬜ not started · 🟨 in progress · ✅ done. Details in [PROGRESS.md](PROGRESS.md).

## Reproduce end to end

After the setup above (`python -m outage.pipeline check` passes), run the steps in order. Each writes the
files the next one reads; every output has a `.meta.json` with the settings hash and git commit.

| # | Step | Command | Reads → writes | Time |
|---|---|---|---|---|
| 1 | Data pipeline: ingest, clean, outage events, hourly panel, EDA, labels, features and splits | `python -m outage.pipeline data` (or one stage at a time: `ingest`, `clean`, `events`, `process`, `eda`, `labels`, `features`; `--source NAME` to ingest one raw source) | raw CSVs → `data/interim/`, `features_v2.parquet` | about 1 h after ingest (ingest itself: hours, 259 GB) |
| 2 | Persistence baselines | `python -m outage.models.baselines` | features → `predictions_baseline_v2.parquet` | seconds |
| 3 | Classical models, tuned on 2022 | `python -m outage.models.train logreg`, then `rf`, then `lgbm` | features → model files + validation predictions | about 35 min on a laptop |
| 4 | Validation comparison, cost tables | `python -m outage.models.compare` | predictions → `report/tables/models/` | minutes |
| 5 | Diagnostics and learning curve | `python -m outage.evaluation.diagnostics`, `python -m outage.models.learning_curve` | → `report/figures/models/`, `report/tables/models/` | minutes |
| 6 | **2023 test, once** | `python -m outage.models.predict --final`, then `python -m outage.models.compare --split test` | saved models → test predictions, `test_comparison_v2.csv` | minutes |
| 7 | Fairness review | `python -m outage.fairness.run` | predictions + device-day tables → `report/tables/fairness/` | seconds |
| 8 | App (deployment artefact) | `streamlit run app/streamlit_app.py`, then open <http://localhost:8501> | predictions (or built-in demo data) | — |
| 9 | Paper | `bash report/paper/build.sh` (needs pandoc and tectonic) | `report/paper/sections/` → `report/paper/paper.pdf` | seconds |
| 10 | Neural and pretrained models (the paper's results) | Run `notebooks/GridWatch_V2_Master_Experiments.ipynb` in Colab with a GPU | `features_v2` from Drive → result tables and figures in the notebook | about 42 min of GPU training |

**Step 6 is locked.** The test year is scored once: the first run is recorded in
`evidence/step10_test/test_scoring_record.json`, and a second run is refused unless `--rescore-reason "..."`
is given; every attempt is logged. Do not rerun it to reproduce the results: steps 2-5 reproduce the
validation tables, and the committed test tables are the once-only result.

## Reproducibility

- Seeds fixed (`params.yaml: seed`; three-seed ensembles for the neural networks), requirements pinned, no raw
  data or secrets committed.
- Every artefact has a `.meta.json` recording the git commit and parameters that produced it.
- Tests: `python -m pytest` (128 tests).
- Clean-machine test: a fresh clone on a Windows laptop, set up from `requirements.txt` and this README only,
  re-trained the classical models from `features_v2` and reproduced the validation comparison table exactly.

## Licence and citation

Code: for academic use within ICS553. Data: nLine GridWatch, CC BY-NC 4.0. Cite nLine as in [`data/README.md`](data/README.md).
