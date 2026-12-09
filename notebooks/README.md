# `notebooks/`

Notebooks **show** results; reusable logic lives in `src/outage/` and is imported.

## Naming

`<Member><NN>_<topic>.ipynb`, e.g. `B01_schema_and_quality.ipynb`, `C01_baselines.ipynb`, `D01_fairness.ipynb`.

## Planned notebooks

| Notebook | Owner | Step | Purpose |
|---|---|---|---|
| `B00_colab_setup.ipynb` | B | 1 | Mount Drive, clone repo, `pip install -e .`, check paths |
| `B01_schema_and_quality.ipynb` | B | 2-5 | Look at raw files, schema, cleaning and quality report |
| `B02_eda_outages.ipynb` | B | 6 | Coverage, outage patterns, label sensitivity + written findings |
| `B03_label_and_features.ipynb` | B | 7-9 | Class balance, feature sanity checks, handoff summary |
| `C01_…` | C | | Model comparison, diagnostics |
| `D01_…` | D | | Fairness analysis |

## Rules

- First cell: Drive mount (Colab) + `from outage.config import load_params, get_paths`.
- Restart and run top to bottom before committing; clear large outputs (> 1 MB).
- No raw data printed in bulk (licence); show `head()` only.
