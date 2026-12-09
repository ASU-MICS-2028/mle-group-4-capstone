# Evidence: outage definitions compared (aggregates only)

Command: `python -m outage.eda.outage_definitions --save`. Method: see module docstring (5-min slots, gap <= 10 min continues an event, power_conflict readings excluded).

device-slots: 49,876,516 | site-slots with >=2 devices: 16,836,727 | district-slots with >=5 devices: 648,390
sites with only 1 device ever (cannot be used at site level): 1 of 197

## Events and positive rate (share of unit-days with an outage >= X min starting that day)

| definition | year | units | unit_days | events | median_min | p90_min | pos_rate_X15 | pos_rate_X30 | pos_rate_X60 | pos_rate_X120 | pos_rate_X240 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| device | 2018 | 73 | 5,365 | 212 | 5 | 15 | 0.004 | 0.002 | 0.001 | 0.001 | 0.000 |
| device | 2019 | 361 | 67,018 | 38,057 | 80 | 740 | 0.315 | 0.288 | 0.252 | 0.210 | 0.165 |
| device | 2020 | 751 | 119,246 | 59,454 | 80 | 705 | 0.301 | 0.268 | 0.233 | 0.194 | 0.155 |
| device | all | 850 | 191,629 | 97,723 | 80 | 725 | 0.298 | 0.268 | 0.233 | 0.194 | 0.155 |
| site (all >=2 devices off) | 2018 | 7 | 313 | 1 | 5 | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| site (all >=2 devices off) | 2019 | 129 | 21,969 | 5,624 | 40 | 285 | 0.144 | 0.122 | 0.093 | 0.063 | 0.033 |
| site (all >=2 devices off) | 2020 | 194 | 43,019 | 9,102 | 35 | 330 | 0.133 | 0.106 | 0.079 | 0.051 | 0.028 |
| site (all >=2 devices off) | all | 195 | 65,301 | 14,727 | 40 | 305 | 0.136 | 0.111 | 0.083 | 0.054 | 0.029 |
| area: >= 20% of district devices off | 2018 | 1 | 153 | 2 | 8 | 10 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| area: >= 20% of district devices off | 2019 | 3 | 955 | 711 | 25 | 265 | 0.306 | 0.251 | 0.202 | 0.145 | 0.080 |
| area: >= 20% of district devices off | 2020 | 4 | 1,161 | 699 | 25 | 235 | 0.284 | 0.228 | 0.165 | 0.102 | 0.059 |
| area: >= 20% of district devices off | all | 4 | 2,269 | 1,412 | 25 | 250 | 0.274 | 0.223 | 0.170 | 0.113 | 0.063 |
| area: >= 30% of district devices off | 2018 | 1 | 153 | 0 | - | - | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| area: >= 30% of district devices off | 2019 | 3 | 955 | 281 | 35 | 255 | 0.153 | 0.123 | 0.093 | 0.063 | 0.032 |
| area: >= 30% of district devices off | 2020 | 4 | 1,161 | 291 | 25 | 175 | 0.132 | 0.097 | 0.066 | 0.034 | 0.015 |
| area: >= 30% of district devices off | all | 4 | 2,269 | 572 | 30 | 210 | 0.132 | 0.101 | 0.073 | 0.044 | 0.021 |
| area: >= 50% of district devices off | 2018 | 1 | 153 | 0 | - | - | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| area: >= 50% of district devices off | 2019 | 3 | 955 | 141 | 35 | 200 | 0.085 | 0.070 | 0.043 | 0.022 | 0.009 |
| area: >= 50% of district devices off | 2020 | 4 | 1,161 | 136 | 30 | 190 | 0.074 | 0.054 | 0.039 | 0.021 | 0.005 |
| area: >= 50% of district devices off | all | 4 | 2,269 | 277 | 35 | 190 | 0.074 | 0.057 | 0.038 | 0.020 | 0.007 |

## Positive rate at X = 60 min by district

| definition | district | unit_days | pos_rate_X60 |
|---|---|---|---|
| device | Achimota | 95,754 | 0.209 |
| device | Kwabenya | 846 | 0.195 |
| device | Dansoman | 51,085 | 0.263 |
| device | Kaneshie | 35,639 | 0.248 |
| device | Mampong | 8,305 | 0.274 |
| site (all >=2 devices off) | Achimota | 30,525 | 0.076 |
| site (all >=2 devices off) | Kwabenya | 302 | 0.083 |
| site (all >=2 devices off) | Dansoman | 18,570 | 0.090 |
| site (all >=2 devices off) | Kaneshie | 12,809 | 0.072 |
| site (all >=2 devices off) | Mampong | 3,095 | 0.165 |
| area: >= 20% of district devices off | Achimota | 869 | 0.113 |
| area: >= 20% of district devices off | Dansoman | 663 | 0.154 |
| area: >= 20% of district devices off | Kaneshie | 657 | 0.239 |
| area: >= 20% of district devices off | Mampong | 80 | 0.350 |
| area: >= 30% of district devices off | Achimota | 869 | 0.051 |
| area: >= 30% of district devices off | Dansoman | 663 | 0.080 |
| area: >= 30% of district devices off | Kaneshie | 657 | 0.072 |
| area: >= 30% of district devices off | Mampong | 80 | 0.275 |
| area: >= 50% of district devices off | Achimota | 869 | 0.020 |
| area: >= 50% of district devices off | Dansoman | 663 | 0.062 |
| area: >= 50% of district devices off | Kaneshie | 657 | 0.026 |
| area: >= 50% of district devices off | Mampong | 80 | 0.138 |

## Background: share of a district's devices unpowered in a 5-min slot

| year | district | median_share_off | p90_share_off | p99_share_off | median_devices_reporting |
|---|---|---|---|---|---|
| 2018 | Achimota | 0.000 | 0.000 | 0.026 | 27 |
| 2019 | Achimota | 0.060 | 0.124 | 0.307 | 74 |
| 2019 | Dansoman | 0.090 | 0.162 | 0.915 | 75 |
| 2019 | Kaneshie | 0.091 | 0.175 | 0.432 | 53 |
| 2020 | Achimota | 0.083 | 0.133 | 0.326 | 179 |
| 2020 | Dansoman | 0.075 | 0.149 | 0.273 | 69 |
| 2020 | Kaneshie | 0.083 | 0.171 | 0.279 | 48 |
| 2020 | Mampong | 0.057 | 0.131 | 0.588 | 99 |
