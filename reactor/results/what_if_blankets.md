# The scan under each blanket option

Written by `scan/what_if.py blankets`. Each row re-runs the systems stage on every machine under both gate scalings with the blanket from `plant.BLANKETS`: its multiplication (heat taken out at blanket temperature, the only heat that counts toward the 0.40 cycle) in the ledger, its Be layer in the cost, and its extra radial build in the TF coil (inboard field and coil size). Shield heat is a separate line, off the cycle. Coil life keeps the scan's wall-load scaling for every option. Only an option from this lab's own neutronics model (not provisional) can count for the gate.

| blanket | M at blanket temperature / shield | source | designs passing on both | machines passing | highest nominal Q_eng, IPB98 / 2026 fit | cheapest pass, else closest design | its nominal Q_eng | its adverse Q_eng, loads held | lean $/kWe | tritium breeding | Be inventory and cost at that design | first-wall nuclear heat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| assumed M 1.2 | 1.200 / 0.000 | ASTRA | 0 | 0 | 2.96 / 2.96 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.80 / 2.86 | 1.79 / 2.71 | 20,640 / 22,361 | - | 0 t, $0M | - |
| design 3 cm Be (own neutronics) | 1.190 / 0.011 | NEUTRONICS | 0 | 0 | 2.95 / 2.94 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.79 / 2.85 | 1.79 / 2.69 | 20,996 / 22,753 | 1.186 | 40 t, $65M | 337 MW, 0.42 MW/m^2 |
| FLiBe90 + 20 cm Be (blanket-gain, provisional) | 1.596 / 0.001 | provisional: BLANKETGAIN | 91 | 16 | 3.38 / 3.38 | PT R10.0 B8.0 q*3.0 pulsed 100 MW | 3.08 / 3.14 | 1.66 / 2.12 | 14,485 / 14,227 | 1.177 1-D, ~1.08 3-D | 480 t, $768M | 728 MW, 0.51 MW/m^2 |
| FLiBe90 + 20 cm Be out / 10 cm in (blanket-gain, provisional) | 1.532 / 0.004 | provisional: BLANKETGAIN | 81 | 15 | 3.32 / 3.32 | PT R10.0 B8.0 q*3.0 pulsed 100 MW | 3.02 / 3.08 | 1.63 / 2.07 | 14,769 / 14,500 | 1.269 1-D, ~1.19 3-D | 381 t, $610M | 728 MW, 0.51 MW/m^2 |
| 20 cm Be out / 3 cm in (own neutronics) | 1.434 / 0.011 | NEUTRONICS | 33 | 6 | 3.22 / 3.22 | PT R9.5 B9.0 q*3.36 pulsed 75 MW | 3.12 / 3.04 | 1.58 / 1.74 | 16,973 / 15,836 | 1.404 | 282 t, $451M | 467 MW, 0.36 MW/m^2 |
| 20 cm Be all round (own neutronics) | 1.545 / 0.003 | NEUTRONICS | 83 | 15 | 3.33 / 3.33 | PT R10.0 B8.0 q*3.0 pulsed 100 MW | 3.03 / 3.09 | 1.63 / 2.08 | 14,910 / 14,639 | 1.465 | 480 t, $768M | 563 MW, 0.39 MW/m^2 |
| 20 cm Be out / 3 cm in, 4 % ports, M x0.94 (own neutronics) | 1.348 / 0.011 | NEUTRONICS | 0 | 0 | 3.13 / 3.12 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.96 / 3.03 | 1.91 / 2.89 | 19,537 / 21,190 | 1.341 | 176 t, $281M | 309 MW, 0.38 MW/m^2 |
| 20 cm Be all round, 4 % ports, M x0.93 (own neutronics) | 1.437 / 0.003 | NEUTRONICS | 33 | 6 | 3.23 / 3.22 | PT R9.5 B9.0 q*3.36 pulsed 75 MW | 3.12 / 3.04 | 1.58 / 1.74 | 17,407 / 16,226 | 1.362 | 433 t, $693M | 432 MW, 0.33 MW/m^2 |

## The closest design at M 1.2 (PT R7.5 B11.0 q*3.36 pulsed 50 MW) under each blanket

Same machine, mode and installed heating; the operating point is re-picked under each option.

| blanket | nominal Q_eng, IPB98 / 2026 fit | adverse Q_eng re-tuned, loads held (net MWe) | lean $/kWe | passes on both | inboard coil field (T) | Be |
|---|---|---|---|---|---|---|
| assumed M 1.2 | 2.80 / 2.86 | 1.79 (245) / 2.71 (483) | 20,640 / 22,361 | no | 17.4 (limit 23) | 0 t, $0M |
| design 3 cm Be (own neutronics) | 2.79 / 2.85 | 1.79 (242) / 2.69 (478) | 20,996 / 22,753 | no | 17.4 (limit 23) | 40 t, $65M |
| FLiBe90 + 20 cm Be (blanket-gain, provisional) | 3.21 / 3.28 | 2.09 (366) / 3.17 (664) | 17,157 / 18,602 | yes | 18.1 (limit 23) | 270 t, $432M |
| FLiBe90 + 20 cm Be out / 10 cm in (blanket-gain, provisional) | 3.15 / 3.22 | 2.05 (346) / 3.10 (635) | 17,530 / 19,003 | yes | 17.4 (limit 23) | 214 t, $343M |
| 20 cm Be out / 3 cm in (own neutronics) | 3.05 / 3.12 | 1.97 (316) / 2.99 (590) | 18,461 / 20,016 | yes | 17.4 (limit 23) | 176 t, $281M |
| 20 cm Be all round (own neutronics) | 3.17 / 3.23 | 2.05 (350) / 3.11 (641) | 17,667 / 19,160 | yes | 18.1 (limit 23) | 270 t, $432M |
| 20 cm Be out / 3 cm in, 4 % ports, M x0.94 (own neutronics) | 2.96 / 3.03 | 1.91 (290) / 2.89 (551) | 19,537 / 21,190 | no | 17.4 (limit 23) | 176 t, $281M |
| 20 cm Be all round, 4 % ports, M x0.93 (own neutronics) | 3.06 / 3.12 | 1.98 (317) / 2.99 (591) | 18,866 / 20,470 | yes | 18.1 (limit 23) | 270 t, $432M |

## Pass count against multiplication at the design build

The design option (3 cm Be, ARC build) with only M at blanket temperature changed: the multiplication a blanket must reach, with no extra build, before designs pass on both scalings.

| M at blanket temperature | designs passing on both | machines passing | cheapest pass, else closest design | its nominal Q_eng | its adverse Q_eng, loads held | lean $/kWe |
|---|---|---|---|---|---|---|
| 1.30 | 0 | 0 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.91 / 2.98 | 1.87 / 2.83 | 19,335 / 20,946 |
| 1.35 | 0 | 0 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 2.97 / 3.03 | 1.91 / 2.89 | 18,676 / 20,228 |
| 1.38 | 0 | 0 | closest: PT R7.5 B11.0 q*3.36 pulsed 50 MW | 3.00 / 3.06 | 1.93 / 2.92 | 18,306 / 19,824 |
| 1.39 | 11 | 2 | PT R7.5 B11.0 q*3.36 pulsed 50 MW | 3.01 / 3.07 | 1.94 / 2.94 | 18,186 / 19,694 |
| 1.40 | 22 | 4 | PT R9.5 B9.0 q*3.36 pulsed 75 MW | 3.09 / 3.00 | 1.56 / 1.72 | 16,544 / 15,459 |
| 1.45 | 33 | 6 | PT R9.5 B9.0 q*3.36 pulsed 75 MW | 3.14 / 3.06 | 1.59 / 1.75 | 16,039 / 14,990 |
| 1.50 | 70 | 13 | PT R9.0 B7.0 q*2.6 pulsed 75 MW | 3.03 / 3.15 | 1.25 / 1.57 | 14,278 / 13,336 |
