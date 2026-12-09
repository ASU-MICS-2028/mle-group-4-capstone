# Model Card: 24-hour outage-risk model

**Owner:** D · **Reviewer:** C · **Status:** ⬜ template
Structure follows Mitchell et al., *Model Cards for Model Reporting* (2019).

## Model details
- Model type and version (from C), training date, feature version (`features_vN`), seeds.

## Intended use
- Primary use: prioritise districts/feeders for inspection or crew pre-positioning in the next 24 h.
- Primary users: utility maintenance planners.
- Out of scope: individual household decisions, tariff or credit decisions, real-time protection systems.

## Factors
- Groups evaluated: district, household vs business, sensor-coverage band.

## Metrics
- PR-AUC, recall at the alert budget, F1 at the chosen threshold, calibration; bootstrap 95% CIs.

## Evaluation data
- Test year (2023?), same preprocessing as training; see `docs/datasheet.md`.

## Training data
- Train years and validation year; class balance (from `docs/label_definition.md`).

## Quantitative analyses
- Overall and per-group tables (link `report/tables/fairness/`).

## Ethical considerations
- Who is missed (false negatives) or over-targeted (false positives)? Proxy analysis result. Mitigation and its trade-off.

## Caveats and recommendations
- Coverage gaps, focus-district sampling, temporal drift; human review of alerts.
