# `app/`: Streamlit deployment artefact

**Owner:** D (Ethics & communication lead) · **Demo support:** B · **Reviewer:** B · **Status:** 🟨 skeleton done (demo data)

A utility planner chooses a **district and date** and sees **outage risk** for the next 24 hours, a short
plain-language explanation, and a limitations box.

## Run

From the repository root, with the project's environment active:

```bash
streamlit run app/streamlit_app.py
```

Then open <http://localhost:8501>. The theme lives in `.streamlit/config.toml` (repo root).

## Inputs

- **Real data:** the highest-numbered `predictions_vN.parquet` in the models folder (`params.yaml → paths.models`,
  i.e. `OUTAGE_MODELS` in `.env`). To use one specific file: `OUTAGE_PREDICTIONS=/path/to/file.parquet`.
  Required columns (C's contract): `site_id, district, cutoff_ts, split, y, score, model, seed`.
  Several seeds are averaged; several models appear in the sidebar's *Model* menu.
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
- [ ] Connect the real model; "what this means" text; limitations box (Wed 21:00)
- [ ] One-page plain-language user explainer for a utility planner (Thu 12:00)
- [ ] Demo script for slide 5 (D demos, B explains how it is built)

## Definition of done

- A non-expert can run the app from these instructions.
- No raw GridWatch data is bundled with the app.
