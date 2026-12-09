# Method: from 2-minute readings to outage events

**Main contributor:** B · Implemented in step 4 (`src/outage/data/events.py`)

## Why events come before hourly aggregation

If we aggregate to hours first, a 3-hour outage from 10:30 to 13:30 becomes four partial hours, and
"an outage longer than X minutes" can no longer be recognised. So we find events in the 2-minute data
first, then spread their minutes over hours.

## Sensor offline ≠ power outage

| Situation | What the data shows | Meaning |
|---|---|---|
| Readings continue, power flag off | unpowered readings | **outage** |
| No readings for longer than the gap threshold | a gap | **sensor offline**: unknown, not an outage |

The gap threshold (`quality.offline_gap_minutes`) is chosen from EDA, not guessed.

## Censored events

An outage that touches an offline gap or the end of the data has an unknown true duration (we only see
a lower bound). We keep it with `censored = True` and decide in step 4 how labels treat it.

## Questions to answer in step 4

- [ ] Gap threshold value and its evidence
- [ ] Event start and end definitions
- [ ] Treatment of censored events in labels and features
