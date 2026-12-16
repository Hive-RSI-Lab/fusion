# What one changed setting does to the whole scan

Written by `scan/what_if.py settings`. Diagnostics: the gate itself is the first row. Each row re-runs the systems stage on every machine (PT and NT, pulsed and steady) under both gate scalings with one setting changed. "Pass" means the same machine, mode and installed heating passes on both scalings. The adverse corner keeps its own 0.40 heating wall-plug and doubled cryoplant power.

| setting | designs passing on both | machines passing | highest nominal Q_eng, IPB98 / 2026 fit | cheapest pass, else closest design | its nominal Q_eng | its adverse Q_eng, loads held | lean $/kWe |
|---|---|---|---|---|---|---|---|
| as gated | 0 | 0 | 2.96 / 2.96 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.80 / 2.86 | 1.79 / 2.49 | 20,640 / 22,361 |
| heating wall-plug 0.55 | 0 | 0 | 3.03 / 3.03 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.88 / 2.93 | 1.79 / 2.49 | 20,343 / 22,101 |
| heating wall-plug 0.6 | 0 | 0 | 3.09 / 3.09 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.94 / 2.98 | 1.79 / 2.49 | 20,103 / 21,890 |
| heating wall-plug 0.7 | 17 | 3 | 3.19 / 3.19 | PT R9.5 B9.0 q*3.36 pulsed 75 MW | 3.08 / 3.04 | 1.44 / 1.59 | 18,139 / 16,790 |
| dwell 120 s | 0 | 0 | 3.02 / 3.01 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.85 / 2.92 | 1.86 / 2.56 | 20,193 / 21,869 |
| dwell 60 s | 0 | 0 | 3.04 / 3.03 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.87 / 2.93 | 1.88 / 2.58 | 20,285 / 21,975 |
| thermal efficiency 0.42 | 0 | 0 | 3.11 / 3.10 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.94 / 3.00 | 1.88 / 2.61 | 19,294 / 20,907 |
| thermal efficiency 0.45 | 75 | 14 | 3.33 / 3.33 | PT R10.0 B8.0 q*3.0 pulsed 100 MW | 3.01 / 3.07 | 1.63 / 2.05 | 14,674 / 14,401 |
| site and cooling loads -10 % | 0 | 0 | 3.13 / 3.13 | closest: PT R7.0 B9.0 q*3.0 pulsed 75 MW | 3.00 / 2.95 | 1.08 / 1.20 | 20,416 / 22,149 |
| site and cooling loads -20 % | 66 | 12 | 3.32 / 3.32 | PT R9.0 B7.0 q*2.6 pulsed 75 MW | 3.03 / 3.16 | 1.24 / 1.51 | 16,289 / 15,161 |
| coil life 8 full-power years | 0 | 0 | 3.07 / 3.14 | closest: PT R7.5 B10.0 q*3.36 pulsed 75 MW | 2.98 / 2.92 | 1.22 / 1.29 | 16,863 / 16,667 |
| q_par limit 50 GW/m^2 | 0 | 0 | 2.96 / 2.96 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.80 / 2.86 | 1.79 / 2.49 | 20,640 / 22,361 |
| absorbed heating down to P_fus/100 | 91 | 14 | 3.33 / 3.38 | PT R10.0 B7.0 q*2.6 pulsed 50 MW | 3.16 / 3.25 | 1.43 / 1.94 | 15,155 / 14,567 |
| absorbed heating at least P_fus/30 | 0 | 0 | 2.56 / 2.57 | closest: PT R8.5 B7.0 q*2.6 pulsed 75 MW | 2.49 / 2.49 | 0.97 / 1.07 | 18,706 / 17,234 |
| flat-top cap 4 h | 0 | 0 | 3.03 / 3.02 | closest: PT R9.5 B9.0 q*3.36 pulsed 75 MW | 2.93 / 2.85 | 1.44 / 1.60 | 18,209 / 17,028 |
