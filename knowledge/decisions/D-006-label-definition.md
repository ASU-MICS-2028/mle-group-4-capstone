# D-006 Label definition: unit, X, horizon

**Status:** accepted by B (2026-12-09); A and C to confirm at the label meeting
**Evidence:** [evidence/step04_events/2026-12-09_outage_definitions.md](../../evidence/step04_events/2026-12-09_outage_definitions.md)
(`python -m outage.eda.outage_definitions --save`)

## Context

A GridWatch device reports `is_powered = false` when *its* plug has no power. That happens in a grid
outage, but also when someone unplugs the device or switches off the socket. Step 2 showed that two
devices at the same site disagree on power state 94-98 % of the time, so "one device unpowered" is
mostly not a grid outage. The label must use a unit where unplugging is unlikely to look like an outage.

## Options compared (2018-2020, 5-min slots, gap > 10 min = offline, power_conflict readings excluded)

| Definition | Units | Unit-days | Positive at X = 60 | Median event |
|---|---|---|---|---|
| Device: the device is unpowered | 850 | 191,629 | 23.3 % | 80 min (p90 ~12 h) |
| **Site: all (>= 2) reporting devices of the site unpowered** | **195** | **65,301** | **8.3 %** | **40 min** |
| Area: >= 20 % of a district's (>= 5) devices unpowered | 4 | 2,269 | 17.0 % | 25 min |
| Area: >= 30 % | 4 | 2,269 | 7.3 % | 30 min |
| Area: >= 50 % | 4 | 2,269 | 3.8 % | 35 min |

Background: in a typical 5-min slot, 6-9 % of a district's devices are unpowered (median share). That is
the "unplugging noise" level that device-level labels would learn.

## Decision

- **Unit: site.** A site-slot is unpowered when at least 2 devices report and all of them are unpowered.
- **X = 60 minutes.** An outage event must last at least 60 min. X = 30 (11 % positive) is the fallback if C needs more positives.
- **Horizon:** 24 h from the 06:00 prediction time (unchanged).
- **Offline:** a gap of more than 10 min in the site's slots ends an event; the time is unknown, not outage.
- **Check:** the area definition at θ = 30 % is kept as a sanity check and for the report, not as the training label.

## Consequences

- Prediction rows are site-days (~65k for 2018-2020), not device-days; D-001 changes from "per sensor" to "per site".
- Sites with only one device reporting on a slot are unknown for that slot (the coverage rule in step 7 handles this).
- **2018 is open:** at site level there is 1 event in 313 site-days. Step 6 (EDA) decides whether 2018 is excluded.
- Fairness (D): Mampong has a higher site-level rate (16.5 %) on few days; worth a look in the disaggregated results.
- Settings: `params.yaml → label` (`unit: site`, `site_min_devices`, `slot_minutes`, `area_check_theta`, `area_min_devices`).
