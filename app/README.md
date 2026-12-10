# `app/`: Streamlit deployment artefact

**Owner:** D (Ethics & communication lead) · **Demo support:** B · **Reviewer:** B · **Status:** 🟨 UI complete; waiting for C's final `predictions_v1.parquet`

A utility planner chooses a **district and date** and sees **outage risk** for the next 24 hours, a short
plain-language explanation, and a limitations box.

## Run

From the repository root, with the project's environment active:

```bash
streamlit run app/streamlit_app.py
```

Then open <http://localhost:8501>. The theme lives in `.streamlit/config.toml` (repo root).

## Inputs

- **Real data**, in this order:
  1. `OUTAGE_PREDICTIONS=/path/to/file.parquet`, if set (one specific file);
  2. the highest `predictions_vN.parquet` in the models folder (`params.yaml → paths.models`, i.e. `OUTAGE_MODELS` in `.env`): C's final models;
  3. the highest `predictions_baseline_vN.parquet` there: C's persistence baselines (blue *Baseline predictions only* banner).
  Required columns (C's contract): `site_id, district, cutoff_ts, split, y, score, model, seed`.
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
| KPI row | District risk level (High / Elevated / Typical, percentile-based), average site risk vs 30-day average, crew alerts in district (of the daily citywide budget, `decision.alert_budget_per_day`), sites reporting |
| What this means | Generated plain-language summary: district rank, which sites to visit first, coverage warning |
| Charts | 60-day trend (predicted vs observed), all districts on the selected day |
| Site table | Sites ranked by risk, crew-alert flag, citywide rank (+ observed outcome in hindsight mode) |
| Limitations | Fixed box, plus "How this works" expander |

Code: `streamlit_app.py` (UI only) and `predictions.py` (loading, demo data, alerts and bands, no Streamlit,
tested in `tests/test_app_predictions.py`).

## Tasks (execution plan)

- [x] Skeleton with dummy predictions: district + date selectors, risk display, explanation (Mon 21:00)
- [x] "What this means" text; limitations box
- [x] Reads C's baseline predictions (`predictions_baseline_vN.parquet`), checked on real features_v1 data
- [ ] Connect the final model: nothing to code; C writes `predictions_v1.parquet` to Drive `models/` and the app uses it
- [x] One-page plain-language user explainer: [`docs/app_user_explainer.md`](../docs/app_user_explainer.md)
- [x] Demo script for slide 5: [`docs/app_demo_script.md`](../docs/app_demo_script.md) (fill in the two demo dates once final predictions exist)

## Verification

- `tests/test_app_predictions.py`: 10 tests (contract, determinism, seed averaging, alert budget, bands,
  file discovery and baseline fallback, hidden train rows, probability detection, model order).
- Every district × model × 4 dates × hindsight on/off run headless with Streamlit AppTest, no exceptions:
  Streamlit **1.40.2 / Python 3.12** (pinned) in demo mode and on real baseline predictions, and 1.58 / Python 3.14.
- Rendered in headless Chrome on 1.40.2 and checked visually in both modes.

## Definition of done

- A non-expert can run the app from these instructions.
- No raw GridWatch data is bundled with the app.
