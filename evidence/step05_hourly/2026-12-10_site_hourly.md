# Evidence: site x hour panel (step 5), aggregates only

Command: `python -m outage.pipeline process`. One row per site per hour with any reading; voltage/frequency from powered, non-conflict readings.

Rows: 13,125,646 · sites: 447 · hours with no powered reading (v_mean null): 307,578 · rows without district: 0

## By year

| year | site_hours | sites | mean_coverage | share_hours_unknown | share_time_site_off | share_time_any_device_off | v_mean | sag_share | low_v_share | f_std |
|---|---|---|---|---|---|---|---|---|---|---|
| 2018 | 127,358 | 69 | 0.060 | 0.935 | 0.000 | 0.000 | 222 | 0.149 | 0.076 | 0.085 |
| 2019 | 863,501 | 147 | 0.539 | 0.443 | 0.022 | 0.149 | 219 | 0.216 | 0.131 | 0.087 |
| 2020 | 1,314,907 | 197 | 0.730 | 0.260 | 0.017 | 0.163 | 220 | 0.210 | 0.132 | 0.079 |
| 2021 | 3,260,218 | 447 | 0.811 | 0.177 | 0.021 | 0.153 | 228 | 0.099 | 0.054 | 0.087 |
| 2022 | 3,800,495 | 444 | 0.832 | 0.159 | 0.017 | 0.148 | 230 | 0.073 | 0.039 | 0.083 |
| 2023 | 3,759,167 | 439 | 0.837 | 0.154 | 0.017 | 0.148 | 230 | 0.076 | 0.040 | 0.095 |
| all | 13,125,646 | 447 | 0.791 | 0.198 | 0.018 | 0.149 | 228 | 0.104 | 0.058 | 0.087 |

## Consistency with step 4 (`interim/events/site_slots.parquet`)

| | panel | step 4 | match |
|---|---|---|---|
| site slots observed | 124,636,505 | 124,636,505 | yes |
| site slots off | 2,270,877 | 2,270,877 | yes |
