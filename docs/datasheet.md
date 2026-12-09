# Datasheet: GridWatch Accra as used in this project

**Owner:** B · **Reviewer:** D · **Status:** ⬜ template
Structure follows Gebru et al., *Datasheets for Datasets* (2021).

## 1. Motivation
- Why was the dataset created, and by whom? Who funded it?
- Why are **we** using it (decision supported, see `docs/label_definition.md`)?

## 2. Composition
- What does an instance represent (2-min reading per sensor)? How many sensors, districts, readings?
- Household vs business split; coverage per district (from `docs/eda_summary.md`).
- Missing data, sensor dropout, censored outages.
- Does it contain personal or sensitive data (locations, participant identity)? How do we handle it?

## 3. Collection process
- How were sensors deployed? Which districts and participants were selected, and how?
- Over what time frame? Known hardware or connectivity issues?

## 4. Preprocessing / cleaning / labelling
- Cleaning rules (`src/outage/data/clean.py`), outage event definition, offline-gap rule.
- Hourly aggregation; label definition; features; what was dropped and why (quality report numbers).

## 5. Uses
- Intended: research on outage-risk forecasting for maintenance planning (non-commercial).
- Not suitable for: individual-level decisions, commercial use (licence), inferring household income.

## 6. Distribution
- Licence CC BY-NC 4.0; raw data not redistributed in our repository; access via nLine / team Drive.

## 7. Maintenance
- Who maintains the original dataset? How would updates affect our results (feature version in `.meta.json`)?

## Known biases and limitations
- Focus districts only; participants not representative of all of Accra.
- Sensor coverage differs by district or participant type (see EDA), which can bias both labels and errors.
