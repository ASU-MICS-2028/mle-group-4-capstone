# `eda/`: exploratory data analysis

**Owner:** B (Data lead) · **Reviewer:** D · **Status:** ✅ done (step 6): findings and decisions in `docs/eda_findings.md` (D-012)

EDA answers the questions the rest of the project depends on. Its outputs feed:
- **the label meeting** (A, B, C): which X gives a meaningful and workable label;
- **D's fairness plan**: where sensor coverage is thin, and which groups are under-represented;
- **A's report** (Data section) and **the Datasheet**.

## Questions and outputs (`python -m outage.pipeline eda`, ~3 s)

Reads the site × hour panel (step 5), site events (step 4) and device-day tables (step 2). Label = D-006 via
`features/labels.py` (`site_day_labels`, the same function step 7 freezes).

| # | Question | Module | Table (`report/tables/eda/`) / figure (`report/figures/eda/`) |
|---|---|---|---|
| 1 | Is 2018 usable? | `coverage.monthly_sites` | `monthly_sites.csv`, `label_status_by_year.csv`, `sites_usable_monthly.png` |
| 2 | What does the coverage rule cost? Does dropping bias the label? | `coverage.coverage_loss` | `coverage_loss.csv` |
| 3 | Positive rate of the real label for each X | `label_sensitivity` | `label_sensitivity.csv`, `label_sensitivity.png` |
| 4 | Outage length, timing, months, lockdown | `outages.*` | `durations.csv`, `outage_starts_by_*.csv`, `monthly_pos_rate.csv`, `lockdown_effect.csv`, figures |
| 5 | Groups for fairness (district, experimental group) | `coverage.group_counts` | `group_counts.csv` |
| 6 | Is yesterday predictive? (persistence baseline) | `outages.persistence` | `persistence.csv` |
| 7 | Which past-24 h signals go with an outage next day? **Only site-days before `eda.signals_end`** (no test-period peeking) | `signals.signal_lift` | `signal_lift.csv`, `signal_lift.png` |

Numbers: `docs/eda_summary.md` (regenerated each run); interpretation and decisions in `docs/eda_findings.md` (hand-written, never overwritten). Figure style: `plots.py` (fixed district colours, CVD-validated palette).

## Tasks (execution plan)

- [ ] Coverage summary and missingness report
- [ ] Counts by district and participant type (household vs business)
- [ ] Outage duration and timing profiles
- [ ] Label sensitivity table shared before the label meeting
- [ ] Class balance after the label is frozen (flag if below ~2%)
- [ ] Figures readable for slide 2 and the report

## Definition of done

- Every number in the Data section of the report comes from a table in `report/tables/eda/`.
- The label meeting decision cites the sensitivity table.
- D has the coverage-by-group tables.
