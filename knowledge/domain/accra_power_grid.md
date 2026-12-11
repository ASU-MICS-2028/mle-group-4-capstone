# Domain notes: power supply and outages in Accra

**Main contributor:** A · Everything below is a starting point; verify and cite before using in the report.

## Decision context

- **Who decides:** a utility maintenance planner (e.g. Electricity Company of Ghana, ECG, the main distribution
  utility in southern Ghana) deciding where to inspect or pre-position crews for the next 24 hours.
- **Cost of errors (A's cost matrix):**
  - false negative = unplanned outage with no crew ready (longer outage for customers);
  - false positive = wasted dispatch (crew time, fuel).
- **Alert budget:** how many alerts per day a crew can act on (`params.yaml → decision.alert_budget_per_day`). (to verify with a realistic estimate)

## Grid basics

- Nominal supply in Ghana: 230 V, 50 Hz. (to verify: cite official source)
- "Dumsor" is the common Ghanaian term for repeated, often scheduled, power cuts (load shedding). (to verify: periods relevant to 2018-2023)
- Regulatory mapping (checked 11 Dec 2026, paper Section VII-E): Data Protection Act, 2012 (Act 843), enforced
  by the Data Protection Commission; Public Utilities Regulatory Commission Act, 1997 (Act 538), economic and
  quality-of-service regulator; Energy Commission Act, 1997 (Act 541), licensing and technical regulation;
  Electricity Supply and Distribution (Standards of Performance) Regulations, 2008 (L.I. 1935), made by the
  **Energy Commission** (not PURC): interruption/restoration benchmarks, notice of planned interruptions,
  reporting, prescribed payments to customers. Sources: GhaLII, Parliament of Ghana repository, ESMAP RISE.

## Open questions

- [ ] Were there load-shedding periods between 2018 and 2023 that should appear as regimes in the data?
- [ ] Does outage risk depend on season (rainy season storms, harmattan)?
- [ ] At what level do crews actually plan: district, feeder, substation?
