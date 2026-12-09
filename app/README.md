# `app/`: Streamlit deployment artefact

**Owner:** D (Ethics & communication lead) · **Demo support:** B · **Reviewer:** B · **Status:** ⬜ not started

A utility planner chooses a **district and date** and sees **outage risk** for the next 24 hours, a short
plain-language explanation, and a limitations box.

## Inputs

- `predictions_vN.parquet` (C) and `district_lookup.csv` (B), read from the Drive `processed/` / `models/` folders.
- Until real predictions exist: dummy predictions with the same columns.

## Run

```bash
streamlit run app/streamlit_app.py
```

## Tasks (execution plan)

- [ ] Skeleton with dummy predictions: district + date selectors, risk display, explanation (Mon 21:00)
- [ ] Connect the real model; "what this means" text; limitations box (Wed 21:00)
- [ ] One-page plain-language user explainer for a utility planner (Thu 12:00)
- [ ] Demo script for slide 5 (D demos, B explains how it is built)

## Definition of done

- A non-expert can run the app from these instructions.
- No raw GridWatch data is bundled with the app.
