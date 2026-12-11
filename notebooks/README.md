# `notebooks/`

Notebooks **show** results; reusable logic lives in `src/outage/` and is imported.

## Notebooks

| Notebook | Data | Purpose |
|---|---|---|
| `GridWatch_V2_Master_Experiments.ipynb` | `features_v2` (2019-2023) | **The neural and pretrained-model results in the paper:** MLP, GRU, LSTM and 1D-CNN (three seeds each, weighted and unweighted loss), window, feature and training-history ablations, zero-shot Chronos, fairness and coverage checks. Run in Colab with a GPU (about 42 min of training) |
| `DL_00_GridWatch_Data_Inspection_v2.ipynb` | `features_v1` | Earlier run: data inspection for the neural models |
| `DL_01_GridWatch_Preprocessing.ipynb` | `features_v1` | Earlier run: preprocessing and sequence construction |
| `DL_02_GridWatch_Training.ipynb` | `features_v1` | Earlier run: training on validation |
| `DL_03_GridWatch_Final_Evaluation_v2.ipynb` | `features_v1` | Earlier run: final evaluation of three-seed ensembles |
| `DL_04_GridWatch_Foundation_Models.ipynb` | `features_v1` | Earlier run: zero-shot foundation models |

The classical models, baselines, test scoring and fairness analysis are scripts in `src/outage/`, not
notebooks; see "Reproduce end to end" in the main README.

## Rules

- First cell: Drive mount (Colab) + `from outage.config import load_params, get_paths`.
- Restart and run top to bottom before committing; clear large outputs (> 1 MB).
- No raw data printed in bulk (licence); show `head()` only.
