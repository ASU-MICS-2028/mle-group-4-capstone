# `app/`: Streamlit deployment artefact

**Built by:** Elise (with AI assistance) · **Reviewed by:** Isaac · **Status:** ✅ runs on Elise's real predictions v2 (LightGBM, random forest, logistic regression, baselines); test-period predictions pending

A utility planner chooses a **district and date** and sees **outage risk** for the next 24 hours, a short
plain-language explanation, and a limitations box.

## Run

From the repository root, with the project's environment active:

```bash
streamlit run app/streamlit_app.py
```

Then open <http://localhost:8501>. The theme lives in `.streamlit/config.toml` (repo root).

## Hosting (Streamlit Community Cloud)

The repo is public and must not contain data (CC BY-NC), so the hosted app downloads its predictions
from a link kept in the app's **secrets**, not in the code.

1. Build the one file the app needs (held-out rows only, under 1 MB):
   `python app/export_for_hosting.py app_predictions_v2.parquet`
2. Upload it to Google Drive → Share → **Anyone with the link** (viewer). Copy the file ID from the link
   (`https://drive.google.com/file/d/<FILE_ID>/view`).
3. On <https://share.streamlit.io>, sign in with GitHub → **Create app** → repo `ASU-MICS-2028/mle-group-4-capstone`,
   branch `main`, main file `app/streamlit_app.py`; *Advanced settings* → Python **3.12** and secrets:

   ```toml
   OUTAGE_PREDICTIONS_URL = "https://drive.google.com/uc?export=download&id=<FILE_ID>"
   ```
4. Deploy. If the link is wrong or not shared, the app shows an error instead of data.

Anyone with the link can download the file: it holds site IDs, districts, dates, observed outcomes and
model scores (no personal data). Agree this as a team before sharing it.

## Inputs

- **Real data:** `OUTAGE_PREDICTIONS=/path/to/file.parquet` if set (one file); otherwise **every file of the newest
  version N** in the models folder (`params.yaml → paths.models`, i.e. `OUTAGE_MODELS` in `.env`), combined:
  `predictions_vN.parquet` (all models), `predictions_<model>_vN.parquet` (Elise's per-model files, e.g. `predictions_lgbm_v2`)
  and `predictions_baseline_vN.parquet`. If only baselines exist, a blue *Baseline predictions only* banner is shown.
  Required columns (the models' shared format): `site_id, district, cutoff_ts, split, y, score, model, seed`.
  Several seeds are averaged; several models appear in the sidebar's *Model* menu (trained models first).
  **Train rows are hidden** whenever val/test rows exist: scores on training data flatter the model.
  Scores are shown as percentages only for trained models with scores in [0, 1]; persistence scores are shown as plain ranking scores.
- **Demo mode:** if no valid file is found, the app generates synthetic predictions with the same columns and
  shows a yellow *Demo mode* banner. Synthetic numbers must never appear in the report or slides.
- `district_lookup.csv` is not needed: the predictions file already carries `district`.

## What the page shows

| Section | Content |
|---|---|
| Sidebar | District, date, model, "Show what actually happened" (hindsight) toggle, data source |
| KPI row | District risk level (High / Elevated / Normal, percentile-based), average site risk vs 30-day average, crew alerts in district (of the daily budget across all sites, `decision.alert_budget_per_day`), sites reporting |
| What this means | Generated plain-language summary: district rank, which sites to visit first, coverage warning |
| Charts | 60-day trend (predicted vs observed), all districts on the selected day |
| Site table | Sites ranked by risk, crew-alert flag, overall rank (+ observed outcome in hindsight mode) |
| Limitations | Fixed box, plus "How this works" expander |

Code: `streamlit_app.py` (UI only) and `predictions.py` (loading, demo data, alerts and bands, no Streamlit,
tested in `tests/test_app_predictions.py`).

## Tasks (execution plan)

- [x] Skeleton with dummy predictions: district + date selectors, risk display, explanation (Mon 21:00)
- [x] "What this means" text; limitations box
- [x] Reads the baseline predictions (`predictions_baseline_vN.parquet`), checked on real features_v1 data
- [x] Connected to the real predictions v2 (per-model files); LightGBM is the default model
- [ ] Test-period (2023) predictions: nothing to code; when Elise runs `predict --final` (files `predictions_<model>_v2_test.parquet`), the app adds 2023 to the dates
- [x] One-page plain-language user explainer: [`docs/app_user_explainer.md`](../docs/app_user_explainer.md)
- [x] Demo script for slide 5: [`docs/app_demo_script.md`](../docs/app_demo_script.md), with two demo days and their real numbers

## Verification

- `tests/test_app_predictions.py`: 12 tests (contract, determinism, seed averaging, alert budget, bands,
  newest-version file discovery, combining per-model files, skipping a bad file, explicit file, hidden train rows,
  probability detection, model order).
- Every district × model × 4 dates × hindsight on/off run headless with Streamlit AppTest, no exceptions:
  Streamlit **1.40.2 / Python 3.12** (pinned) in demo mode and on real baseline predictions, and 1.58 / Python 3.14.
- Rendered in headless Chrome on 1.40.2 and checked visually in both modes.
- Real predictions v2 (21 districts, 2022 validation): every district on LightGBM plus every model on 3 districts,
  × 4 dates × hindsight on/off = 264 AppTest runs on 1.40.2, no exceptions; checked visually.

## Definition of done

- A non-expert can run the app from these instructions.
- No raw GridWatch data is bundled with the app.
