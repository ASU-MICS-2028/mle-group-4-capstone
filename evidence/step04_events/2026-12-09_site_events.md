# Evidence: site-level outage events (D-006), aggregates only

Command: `python -m outage.pipeline events`. Site slot off = all (>= 2) reporting devices unpowered; gap > 10 min ends an event.

Site slots: 16,836,727 · site events (all lengths): 14,727

## Events and positive rate by year (must match the site row in the outage-definitions comparison)

| definition | year | units | unit_days | events | median_min | p90_min | censored_share | pos_rate_X15 | pos_rate_X30 | pos_rate_X60 | pos_rate_X120 | pos_rate_X240 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| site (D-006) | 2018 | 7 | 313 | 1 | 5 | 5 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| site (D-006) | 2019 | 129 | 21,969 | 5,624 | 40 | 285 | 0.184 | 0.144 | 0.122 | 0.093 | 0.063 | 0.033 |
| site (D-006) | 2020 | 194 | 43,019 | 9,102 | 35 | 330 | 0.111 | 0.133 | 0.106 | 0.079 | 0.051 | 0.028 |
| site (D-006) | all | 195 | 65,301 | 14,727 | 40 | 305 | 0.139 | 0.136 | 0.111 | 0.083 | 0.054 | 0.029 |
| area check (>= 30%) | 2018 | 1 | 153 | 0 | - | - | - | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| area check (>= 30%) | 2019 | 3 | 955 | 281 | 35 | 255 | 0.011 | 0.153 | 0.123 | 0.093 | 0.063 | 0.032 |
| area check (>= 30%) | 2020 | 4 | 1,161 | 291 | 25 | 175 | 0.000 | 0.132 | 0.097 | 0.066 | 0.034 | 0.015 |
| area check (>= 30%) | all | 4 | 2,269 | 572 | 30 | 210 | 0.005 | 0.132 | 0.101 | 0.073 | 0.044 | 0.021 |

## Events >= 60 min: share whose start or end touches a data gap (censored)

| year | events_ge_60 | share_censored_start | share_censored_end |
|---|---|---|---|
| 2019 | 2,421 | 0.055 | 0.152 |
| 2020 | 3,672 | 0.025 | 0.129 |

## Events >= 60 min by start hour (UTC = Accra time)

| start_hour_utc | events |
|---|---|
| 0 | 313 |
| 1 | 216 |
| 2 | 144 |
| 3 | 111 |
| 4 | 69 |
| 5 | 85 |
| 6 | 170 |
| 7 | 155 |
| 8 | 229 |
| 9 | 453 |
| 10 | 430 |
| 11 | 363 |
| 12 | 306 |
| 13 | 241 |
| 14 | 261 |
| 15 | 323 |
| 16 | 254 |
| 17 | 193 |
| 18 | 355 |
| 19 | 490 |
| 20 | 311 |
| 21 | 312 |
| 22 | 176 |
| 23 | 133 |
