# Evidence: site x hour panel (step 5), aggregates only

Command: `python -m outage.pipeline process`. One row per site per hour with any reading; voltage/frequency from powered, non-conflict readings.

Rows: 2,231,039 · sites: 197 · hours with no powered reading (v_mean null): 75,646 · rows without district: 0

## By year

| year | site_hours | sites | mean_coverage | share_hours_unknown | share_time_site_off | share_time_any_device_off | v_mean | sag_share | low_v_share | f_std |
|---|---|---|---|---|---|---|---|---|---|---|
| 2018 | 95,723 | 65 | 0.051 | 0.944 | 0.000 | 0.000 | 221 | 0.163 | 0.085 | 0.087 |
| 2019 | 837,175 | 147 | 0.538 | 0.443 | 0.022 | 0.149 | 219 | 0.216 | 0.132 | 0.086 |
| 2020 | 1,298,141 | 197 | 0.730 | 0.260 | 0.017 | 0.163 | 220 | 0.210 | 0.132 | 0.079 |
| all | 2,231,039 | 197 | 0.629 | 0.358 | 0.019 | 0.151 | 220 | 0.210 | 0.130 | 0.082 |

## Consistency with step 4 (`interim/events/site_slots.parquet`)

| | panel | step 4 | match |
|---|---|---|---|
| site slots observed | 16,836,727 | 16,836,727 | yes |
| site slots off | 311,582 | 311,582 | yes |
