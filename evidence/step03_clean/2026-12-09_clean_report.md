# Evidence: cleaning report (counts per rule, D-011)

Command: `python -m outage.pipeline clean` over 869 ingested days. Per-day numbers: `data/interim/clean_report_per_day.csv`.
Thresholds: `{'voltage_valid_range': [0, 300], 'frequency_valid_range': [45, 55], 'soc_valid_range': [0, 100], 'conflict_powered_below_v': 50, 'conflict_unpowered_above_v': 150, 'offline_gap_minutes': 10, 'nominal_voltage': 230, 'sag_fraction': 0.9, 'min_label_coverage': 0.8}`

| year | readings | R1_voltage_nulled | R3_freq_nulled_powered | R4_freq_nulled_unpowered | R5_soc_nulled | R6_power_conflict | R2_low_voltage_kept | R7_duplicates_removed | rows out |
|---|---|---|---|---|---|---|---|---|---|
| 2018 | 3,603,693 | 4 (0.000%) | 36,648 (1.017%) | 18,308 (0.508%) | 7 (0.000%) | 68,099 (1.890%) | 316,704 (8.788%) | 0 (0.000%) | 3,603,693 |
| 2019 | 55,384,739 | 5,572 (0.010%) | 147,443 (0.266%) | 19,952 (0.036%) | 943 (0.002%) | 32,205 (0.058%) | 6,254,781 (11.293%) | 0 (0.000%) | 55,384,739 |
| 2020 | 87,463,279 | 10,050 (0.011%) | 182,309 (0.208%) | 99,975 (0.114%) | 1,512 (0.002%) | 15,857 (0.018%) | 10,363,125 (11.849%) | 0 (0.000%) | 87,463,279 |
| all | 146,451,711 | 15,626 (0.011%) | 366,400 (0.250%) | 138,235 (0.094%) | 2,462 (0.002%) | 116,161 (0.079%) | 16,934,610 (11.563%) | 0 (0.000%) | 146,451,711 |
