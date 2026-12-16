# R2 tokamak design scan

**Status: rescanned under the revised gate (2026-12-16). No design passes.** The independent review (`review/R-review.md`, 2026-12-14) withdrew the first headline: its 2026-fit adverse corner (1.04) was break-even, and the 2026 fit was penalised twice. This file is the rescan under the lab lead's revised gate in that file. The closest designs miss only the nominal Q_eng ≥ 3 test, by 1 to 5%.

`scan/run_scan.py` runs POPCON and the plant ledger over major radius, field, edge safety factor, density and temperature. It does this for a positive-triangularity family (ARC V3A shape) and a negative-triangularity family (MANTA shape), under IPB98(y,2) and the 2026 current-dominated fit. Every point that meets the plasma, coil and wall limits goes through `plant.power_ledger` and `plant.cost` (plant.md, reviewed). Designs are ranked by overnight cost per net kWe on the lean basis, with the fabricated basis beside it. Tags as in plant.md: [M] measured, [E] extrapolated from a design study, [A] an assumption with its reason.

**The gate** (lab lead's revision, `review/R-review.md`, "Lab lead's answers"):
- Defaults: heating wall-plug efficiency 0.5 (one value for R1 and R2), dwell 300 s, thermal efficiency 0.40.
- Nominal Q_eng ≥ 3, cycle-averaged.
- Line-average Greenwald fraction ≤ 0.90 at every operating point, adverse included.
- The 2026 fit used as published (H 1.0 nominal, 0.85 adverse); the double-penalised form (family H98 on top) is a sensitivity column only.
- Adverse Q_eng > 1 on **both** scalings, with the adverse plasma re-tuned to its best (n, T) inside the installed heating, and the cooling, pump, fuel-cycle and site loads held at their design (nominal) size. Net MWe and line Greenwald are printed beside every adverse Q_eng. The "loads scale" figure is printed as the other end of the range. The strict reading (adverse plasma at the same n, T) is printed beside it but is not the gate.

```
cd reactor
heavy timeout 5400 ../.envs/sys/bin/python scan/run_scan.py                  # full scan, 4 workers (POPCON cached after the first run)
heavy timeout 1800 ../.envs/sys/bin/python scan/run_scan.py --systems-only   # plant side only, from the POPCON cache (under 1 min)
heavy --quick ../.envs/sys/bin/python scan/run_scan.py --quick               # one machine, for a smoke test
heavy --quick ../.envs/sys/bin/python -m unittest scan.test_scan             # 30 tests
heavy timeout 1500 ../.envs/sys/bin/python scan/what_if.py settings          # what would make it pass: one setting at a time (~9 min)
heavy timeout 3600 ../.envs/sys/bin/python scan/what_if.py grid              # the nearest machines on a finer, hotter grid (~17 min)
heavy timeout 1800 ../.envs/sys/bin/python scan/what_if.py blankets          # the whole scan per blanket option, then a sweep of M (~3 min)
```

Output: `results/scan_tables.md` (every table below, generated), `results/scan.json.gz` (every design, about 15 MB, git-ignored), `results/what_if_settings.md`, `results/what_if_grid.md` and `results/what_if_blankets.md` (diagnostics, not the gate). The POPCON cache is `results/scan_cache/` (5 820 files including some from earlier settings, 765 MB, git-ignored). Workers default to 4: the lab's cap is 8, but 8 workers took 5 GB and the tower's memory guard stopped the run.

## Result in one paragraph

**No design passes the revised gate**, on the scan grid or on a finer grid run to 40 keV. Every design that clears the adverse test misses the nominal Q_eng ≥ 3 test. The best nominal Q_eng anywhere is 2.96 on the scan grid (2.99 on the fine grid, under the 2026 fit only). **The closest design is PT, R0 7.5 m, B0 11 T, q* 3.36 (Ip 18.8 MA), pulsed, with 50 MW installed heating: about 1.4 to 1.6 GW fusion, 0.41 to 0.46 GWe net, Q_eng 2.80 (IPB98) and 2.86 (2026 fit) nominal, and 1.79 (245 MWe) and 2.49 (459 MWe) at the re-tuned adverse corner with the loads held, at $20,640 and $22,361 per net kWe lean ($157,810 and $175,634 fabricated).** Its adverse corner is robust. It fails on nominal Q_eng, by 7% under IPB98 and 5% under the 2026 fit. It would pass with a heating wall-plug of 0.7 (sensitivity table). Across the whole scan, four single changes would each produce passing designs: wall-plug 0.7, thermal efficiency 0.45, site and cooling loads 20% lower, or a heating floor of P_fus/100 instead of P_fus/50 (What would make it pass). **Lower confinement can't be made up with heating; it can only be met by moving the operating point.** At the same (n, T), the adverse plasma of the closest design would need 179.7 MW of heating against 50 MW installed (2026 fit; under IPB98 that point does not exist), and no design passes the strict reading on either ledger. Moved to n 12.3 × 10¹⁹ m⁻³ at 14 to 17 keV, inside the same 50 MW, the same plasma gives 1.79 and 2.49. The fixed site and cooling loads (about 130 MWe at this size) are what keep nominal Q_eng under 3. Without them 3 741 records pass. **Tritium self-sufficiency is untested until R3**: the closest design burns 77 to 87 kg of tritium per full-power year, and the blanket options below carry breeding from the neutronics models, not a self-sufficiency check. **The blanket is the next lever** (Blanket options): our own neutronics gives a multiplication of 1.19, the assumed 1.2, so nothing changes; the closest design passes from 1.39 with the build held. Our 3-D model gives 1.434 for 20 cm Be outboard and 3 cm inboard (33 designs pass port-free, none with 4 % ports) and 1.545 for 20 cm all round (83 port-free, 33 with ports, at 17 cm more inboard build), not yet independently checked.

## The closest design and its margins

PT, R0 7.5 m, B0 11.0 T, q* 3.36, Ip 18.8 MA, pulsed (7 200 s flat-top, 300 s dwell), 50 MW installed heating. Each scaling picks its own nominal (n, T) on the same machine. The re-tuned adverse point is the adverse plasma at its best (n, T) inside the 50 MW and the same limits. It is ranked closest by the gate margin: the lower of nominal Q_eng / 3 and adverse re-tuned Q_eng with the loads held, taken on the worse scaling.

| | IPB98(y,2) | 2026 fit | Limit | Pass |
|---|---|---|---|---|
| n (10¹⁹ m⁻³, volume) / T (keV), nominal | 8.8 / 21 | 7.1 / 30 | | |
| P_fus / P_heat absorbed (MW) | 1 553 / 39 | 1 379 / 28 | | |
| **Q_eng, cycle-averaged, nominal** | **2.80** | **2.86** | ≥ 3 | **no** |
| P_net, nominal (MWe) | 455 | 408 | > 0 | yes |
| **Q_eng, adverse re-tuned, loads held (MWe net, fGW line)** | **1.79** (245, 0.78) | **2.49** (459, 0.78) | > 1 | yes |
| P_net, adverse re-tuned (MWe) | 245 | 459 | reported | |
| Re-tuned adverse n / T / P_fus / P_heat | 12.3 / 14 / 1 265 / 49.7 | 12.3 / 17 / 1 729 / 43.7 | inside 50 MW | yes |
| Re-tuned adverse NWL (MW/m²) / coil life (FPY) | 1.25 / 14.2 | 1.71 / 10.4 | ≤ 2.5 / ≥ 10 | yes |
| Other end: adverse re-tuned, loads scale (MWe net) | 1.91 (264) | 2.49 (459) | reported | |
| Strict: adverse at the same n, T, loads held (MWe net, fGW line) | no valid point | 0.93 (−43, 0.45); needs 179.7 MW of 50 | > 1 (not the gate) | no |
| Greenwald fraction, line (volume) / line, hot | 0.62 (0.54) / 0.66 | 0.50 (0.43) / 0.53 | ≤ 0.90 | yes |
| β_N | 1.27 | 1.46 | ≤ 2.8 | yes |
| H on this scaling, nominal / adverse | 0.89 / 0.74 | 1.00 / 0.85 (as published) | | |
| P_SOL / P_LH | 2.43 | 1.53 | ≥ 1 | yes |
| P_SOL / R (MW/m) | 37.6 | 26.6 | reported | |
| P_sep·B / R (MW T/m) | 414 | 293 | reported | ITER about 85 |
| λq Eich (mm) | 0.40 | 0.40 | | |
| q∥ upstream, nominal / hot (GW/m²) | 33.0 / 32.5 | 23.2 / 22.3 | ≤ 40, ARC V3A class | yes |
| Radiated share of P_SOL for q∥ 10 GW/m² / total radiated fraction (core + SOL) | 0.70 / 0.76 | 0.57 / 0.72 | reported | |
| q∥ at λq/10 (GW/m²) / extra dissipation to reach 40 | 330 / 0.88 | 232 / 0.83 | reported | |
| Neutron wall load, nominal / hot (MW/m²) | 1.53 / 1.72 | 1.36 / 1.48 | ≤ 2.5 | yes |
| Coil life (FPY); margin nominal / hot | 11.5; 1.15 / 1.03 | 13.0; 1.30 / 1.19 | ≥ 10; ≥ 1 | yes, thin when hot (IPB98) |
| Coil nuclear heating / total 20 K load (kW) | 41 / 96 | 36 / 92 | in the cryoplant | |
| TF peak field (T); margin to the limit | 17.4; 5.6 | 17.4; 5.6 | ≤ 23 | yes |
| Winding-pack J (A/mm²) / J ÷ Je | 110 / 0.085 | 110 / 0.085 | ≤ 0.7 | yes |
| HTS strain | 0.2% [A] | 0.2% [A] | < 0.4% | assumed |
| Pulses in 30 years at 80% availability | about 100 000 | about 100 000 | reported | CS and TF fatigue not modelled |
| Solenoid recharge in the 300 s dwell (MW grid) | 46.9 | 46.9 | in the cycle ledger | |
| Tritium burned (kg per full-power year) | 87 | 77 | reported | breeding untested until R3 |
| Overnight cost, lean / fabricated ($B) | 9.40 / 71.86 | 9.11 / 71.57 | | |
| $ per net kWe, lean / fabricated | 20,640 / 157,810 | 22,361 / 175,634 | ranked on lean | |
| COE, lean / fabricated ($/MWh) | 350 / 2 562 | 379 / 2 851 | | |
| plant.r2_corner cross-check (nominal pulse, loads scale) | – | 0.945 | | |

Plant loads at the nominal IPB98 point, in MWe: heating wall-plug 74.6, cryoplant 14.6, pumps 18.4, CS recharge 1.9, tritium/fuel/vacuum 11.8, magnet supplies 2.0, site 49.7, cooling and BOP 80.0. The site and cooling terms (130 MWe together) are the largest.

Under the 2026 fit the "loads held" and "loads scale" figures are the same (2.49). The re-tuned adverse plasma there makes more fusion power than the nominal one (1 729 against 1 379 MW), so the held loads take the adverse point's own, larger size, which is what "loads scale" uses. Holding them at the smaller design size instead gave 2.71 and flattered the corner (review/R2-rescan-check.md). "Loads scale" is the upper end only when adverse power is below nominal, as under IPB98.

### Sensitivity, beside the headline

The same machine and 50 MW, with one setting changed; the operating point is re-picked under each. The adverse corner keeps plant.r2_corner's 0.40 heating wall-plug and ×2 cryo throughout, so the wall-plug rows move only the nominal value. Each cell: Q_eng nominal / adverse re-tuned (net MWe) / $ per kWe lean.

| Case | IPB98(y,2) | 2026 fit | Gate |
|---|---|---|---|
| base (wall-plug 0.5, dwell 300 s, thermal 0.40, M_n 1.2, fGW line ≤ 0.90, loads held) | 2.80 / 1.79 (245) / 20,640 | 2.86 / 2.49 (459) / 22,361 | fail |
| heating wall-plug 0.7 | 3.06 / 1.79 (245) / 19,736 | 3.08 / 2.49 (459) / 21,566 | **pass** |
| heating wall-plug 0.4 | 2.61 / 1.79 (245) / 21,504 | 2.70 / 2.49 (459) / 23,106 | fail |
| dwell 60 s | 2.87 / 1.88 (278) / 20,285 | 2.93 / 2.58 (495) / 21,975 | fail |
| dwell 600 s | 2.72 / 1.70 (210) / 21,652 | 2.77 / 2.39 (419) / 23,477 | fail |
| thermal efficiency 0.38 | 2.66 / 1.70 (218) / 22,213 | 2.72 / 2.36 (421) / 24,056 | fail |
| blanket multiplication 1.1 | 2.68 / 1.71 (215) / 22,414 | 2.74 / 2.38 (415) / 24,287 | fail |
| line Greenwald cap 0.85 | 2.80 / 1.79 (245) / 20,640 | 2.86 / 2.49 (459) / 22,361 | fail |
| adverse fusion power −5% | 2.80 / 1.71 (219) / 20,640 | 2.86 / 2.53 (397) / 22,361 | fail |
| adverse loads scale with power | 2.80 / 1.91 (264) / 20,640 | 2.86 / 2.49 (459) / 22,361 | fail |
| 2026 fit × family H98 (double-penalised) | – | 2.89 / 1.00 (1) / 19,803 | fail |

The adverse corner holds under every change but one. The exception is the double-penalised fit, where it falls to break-even (1.00, 1 MWe). Nominal Q_eng moves 2 to 9% per change and crosses 3 only at wall-plug 0.7.

## The closest designs

One pair of rows per machine, at its best installed heating; ranked by the gate margin. All PT, all pulsed. Nominal and adverse Q_eng are IPB98 / 2026 fit. Adverse is re-tuned with the loads held; MWe net and line Greenwald are in brackets.

| Machine | Ip (MA) | Installed | Q_eng nominal | Adverse IPB98 | Adverse 2026 fit | $ per kWe lean, IPB98 / 2026 |
|---|---|---|---|---|---|---|
| R7.5 B11 q* 3.36 | 18.8 | 50 MW | 2.80 / 2.86 | 1.79 (245, 0.78) | 2.49 (459, 0.78) | 20,640 / 22,361 |
| R7.0 B9 q* 3.0 | 16.1 | 75 MW | 2.83 / 2.79 | 1.04 (14, 0.86) | 1.16 (52, 0.82) | 21,006 / 22,819 |
| R9.5 B9 q* 3.36 | 19.5 | 75 MW | 2.86 / 2.79 | 1.44 (174, 0.89) | 1.59 (270, 0.89) | 18,801 / 17,569 |
| R8.0 B9 q* 3.0 | 18.4 | 50 MW | 2.87 / 2.78 | 1.69 (200, 0.89) | 1.81 (274, 0.86) | 19,538 / 17,994 |
| R8.0 B9 q* 3.36 | 16.4 | 100 MW | 2.76 / 2.84 | 0.97 (−9, 0.89) | 0.95 (−21, 0.89) | 22,467 / 18,657 |
| R6.5 B9 q* 2.6 | 17.2 | 30 MW | 2.81 / 2.75 | 1.96 (196, 0.89) | 2.18 (241, 0.86) | 21,298 / 21,280 |
| R9.0 B9 q* 3.36 | 18.4 | 75 MW | 2.73 / 2.73 | 1.23 (85, 0.89) | 1.29 (129, 0.86) | 18,352 / 18,178 |
| R7.5 B10 q* 3.36 | 17.1 | 50 MW | 2.76 / 2.73 | 0.97 (−8, 0.71) | 1.16 (48, 0.78) | 19,996 / 20,251 |

Several of these sit at or near the 0.90 line-Greenwald cap at the adverse corner: the re-tuned adverse plasma moves to higher density. The cheapest design whatever the gate is PT R10 B7 q* 2.6 pulsed at 100 MW: $16,849 / $15,287 per kWe lean ($83,653 / $75,608 fabricated), Q_eng 2.47 / 2.92 nominal and 1.38 (167 MWe, 0.89) / 1.94 (451 MWe, 0.89) adverse.

## What would make it pass

These are diagnostics. The gate is not relaxed. `scan/what_if.py settings` reruns the whole scan with one setting changed at a time (`results/what_if_settings.md`):

| Setting changed | Designs passing / machines | Highest nominal Q_eng, IPB98 / 2026 | Cheapest pass (or closest) | Its nominal | Its adverse, loads held | $ per kWe lean |
|---|---|---|---|---|---|---|
| none (the gate) | 0 / 0 | 2.96 / 2.96 | closest: PT R7.5 B11 q* 3.36, 50 MW | 2.80 / 2.86 | 1.79 / 2.49 | 20,640 / 22,361 |
| heating wall-plug 0.55 | 0 / 0 | 3.03 / 3.03 | closest: same | 2.88 / 2.93 | 1.79 / 2.49 | 20,343 / 22,101 |
| heating wall-plug 0.6 | 0 / 0 | 3.09 / 3.09 | closest: same | 2.94 / 2.98 | 1.79 / 2.49 | 20,103 / 21,890 |
| **heating wall-plug 0.7** | **17 / 3** | 3.19 / 3.19 | PT R9.5 B9 q* 3.36, 75 MW | 3.08 / 3.04 | 1.44 / 1.59 | 18,139 / 16,790 |
| dwell 120 s | 0 / 0 | 3.02 / 3.01 | closest: same | 2.85 / 2.92 | 1.86 / 2.56 | 20,193 / 21,869 |
| dwell 60 s | 0 / 0 | 3.04 / 3.03 | closest: same | 2.87 / 2.93 | 1.88 / 2.58 | 20,285 / 21,975 |
| thermal efficiency 0.42 | 0 / 0 | 3.11 / 3.10 | closest: same | 2.94 / 3.00 | 1.88 / 2.61 | 19,294 / 20,907 |
| **thermal efficiency 0.45** | **75 / 14** | 3.33 / 3.33 | PT R10 B8 q* 3.0, 100 MW | 3.01 / 3.07 | 1.63 / 2.05 | 14,674 / 14,401 |
| site and cooling loads −10% | 0 / 0 | 3.13 / 3.13 | closest: PT R7.0 B9 q* 3.0, 75 MW | 3.00 / 2.95 | 1.08 / 1.20 | 20,416 / 22,149 |
| **site and cooling loads −20%** | **66 / 12** | 3.32 / 3.32 | PT R9.0 B7 q* 2.6, 75 MW | 3.03 / 3.16 | 1.24 / 1.51 | 16,289 / 15,161 |
| coil life limit 8 FPY | 0 / 0 | 3.07 / 3.14 | closest: PT R7.5 B10 q* 3.36, 75 MW | 2.98 / 2.92 | 1.22 / 1.29 | 16,863 / 16,667 |
| q∥ limit 50 GW/m² | 0 / 0 | 2.96 / 2.96 | closest: same | 2.80 / 2.86 | 1.79 / 2.49 | 20,640 / 22,361 |
| **heating floor P_fus/100** | **91 / 14** | 3.33 / 3.38 | PT R10 B7 q* 2.6, 50 MW | 3.16 / 3.25 | 1.43 / 1.94 | 15,155 / 14,567 |
| heating floor P_fus/30 | 0 / 0 | 2.56 / 2.57 | closest: PT R8.5 B7 q* 2.6, 75 MW | 2.49 / 2.49 | 0.97 / 1.07 | 18,706 / 17,234 |
| flat-top cap 4 h | 0 / 0 | 3.03 / 3.02 | closest: PT R9.5 B9 q* 3.36, 75 MW | 2.93 / 2.85 | 1.44 / 1.60 | 18,209 / 17,028 |

"Same" is the closest design, PT R7.5 B11 q* 3.36 at 50 MW. A highest nominal Q_eng above 3 on one scaling is not a pass: the same design must reach 3 on the other scaling and clear the adverse test on both.

What each passing change would mean:
- **Wall-plug 0.7** is what the first scan assumed and the review called favourable. DEMO targets about 0.5.
- **Thermal 0.45** needs a higher-temperature blanket and cycle than the 0.40 [E] in plant.md.
- **Loads −20%** means the site and cooling loads are scaled from EU-DEMO and are the least certain term in the ledger (plant.md Limitations 1).
- **Floor P_fus/100** allows Q_plasma near 100 at the floor. That is further from operated machines than ARC V3A's heating.

None is adopted here; each is the lab lead's call.

`scan/what_if.py grid` reruns POPCON for 25 machines, those nearest the gate and those with the highest nominal Q_eng, on a finer, hotter grid: density step 0.0125 n_GW (scan 0.035), temperature step 0.5 keV up to 40 keV (scan 1 keV up to 30). The result is in `results/what_if_grid.md`. The best nominal Q_eng over these machines rises from 2.96 to 2.99 (PT R10 B8 q* 2.6: 2.94 / 2.99, the 2026 value at 38.5 keV); the largest single change is PT R8.5 B9 q* 3.0 under IPB98, 2.55 to 2.93. **Designs passing on both scalings: 0 on the scan grid, 0 on the fine grid.** The grid spacing is not what keeps designs out.

## Blanket options

The ledger above holds the blanket's energy multiplication at the assumed 1.2. `plant.BLANKETS` now makes the blanket an option. Each option carries its multiplication (heat taken out at blanket temperature, which feeds the cycle, and shield heat, which goes to cooling water and is off the cycle), its tritium breeding, its Be layer (mass at 1,850 kg/m³ and 90 % packing, priced at $1,600/kg [USGS], charged once and assumed recycled), its first-wall nuclear heat and any extra radial build, which moves the TF coil. `scan/what_if.py blankets` reruns the whole scan once per option (`results/what_if_blankets.md`). **Only an option from this lab's own neutronics model can count for the gate**, and the tables in this file are the assumed column, unchanged.

| blanket | M hot / shield | source | designs passing on both | machines | best design | nominal Q_eng, IPB98 / 2026 | adverse, loads held | lean $/kWe | tritium breeding | Be at that design |
|---|---|---|---|---|---|---|---|---|---|---|
| assumed | 1.200 / 0 | screening value | 0 | 0 | closest: PT R7.5 B11 q* 3.36 pulsed 50 MW | 2.80 / 2.86 | 1.79 / 2.49 | 20,640 / 22,361 | not computed | none |
| design: 3 cm Be, ARC build | 1.190 / 0.011 | own neutronics, 3-D [NEUTRONICS] | 0 | 0 | same closest | 2.79 / 2.85 | 1.79 / 2.48 | 20,996 / 22,753 | 1.186 | 40 t, $65M |
| 20 cm Be all round, +0.17 m in and out | 1.596 / 0.001 | blanket-gain 1-D stack, provisional [BLANKETGAIN] | 91 | 16 | cheapest: PT R10 B8 q* 3.0 pulsed 100 MW | 3.08 / 3.14 | 1.66 / 2.12 | 14,485 / 14,227 | 1.177 (1-D), about 1.08 in 3-D (estimated) | 480 t, $768M |
| 20 cm Be out, 10 cm in, +0.17 m out | 1.532 / 0.004 | blanket-gain torus fitted to ARC's inboard space, provisional | 81 | 15 | cheapest: same | 3.02 / 3.08 | 1.63 / 2.07 | 14,769 / 14,500 | 1.269, about 1.19 with a 4 % port | 381 t, $610M |
| **20 cm Be out, 3 cm in, +0.17 m out** | **1.434 / 0.011** | **own neutronics, 3-D, port-free [NEUTRONICS]** | **33** | **6** | cheapest: PT R9.5 B9 q* 3.36 pulsed 75 MW | 3.12 / 3.04 | 1.58 / 1.74 | 16,973 / 15,836 | 1.404 | 282 t, $451M |
| 20 cm Be all round, +0.17 m in and out | 1.545 / 0.003 | own neutronics, 3-D, port-free | 83 | 15 | cheapest: PT R10 B8 q* 3.0 pulsed 100 MW | 3.03 / 3.09 | 1.63 / 2.08 | 14,910 / 14,639 | 1.465 | 480 t, $768M |
| 20 cm Be out, 3 cm in, 4 % ports (M ×0.94, the high end) | 1.348 / 0.011 | own neutronics × port factor | **0** | 0 | closest: PT R7.5 B11 | 2.96 / 3.03 | 1.91 / 2.64 | 19,537 / 21,190 | 1.341 | 176 t, $281M |
| 20 cm Be all round, 4 % ports (M ×0.93, the low end) | 1.437 / 0.003 | own neutronics × port factor | 33 | 6 | cheapest: PT R9.5 B9 q* 3.36 pulsed 75 MW | 3.12 / 3.04 | 1.58 / 1.74 | 17,407 / 16,226 | 1.362 | 433 t, $693M |

**From our own 3-D model (`afbeb`, e96bbca):** the design blanket (3 cm Be) gives 1.19, which is the assumed 1.2 to within its split, and changes nothing. 20 cm of Be outboard with 3 cm inboard, the lab's design choice, gives 1.434 port-free and passes 33 designs on 6 machines; the closest design passes at 3.05 / 3.12 with 176 t of Be ($281M) and no change to the inboard coil. With 4 % ports it fails: at the generous end of the port factor (M ×0.94, 1.348) nothing passes and the closest design reads 2.96 / 3.03, so it fails over the whole port range. 20 cm all round gives 1.545 and still passes with ports at the harsh end (M ×0.93, 1.437: 33 designs on 6 machines, the closest at 3.06 / 3.12), but only by paying 17 cm of inboard build (coil field 17.4 to 18.1 T) and 270 t ($432M) at the closest design, 433 to 480 t at the cheapest. The design blanket's 1.19 is also port-free, so all rows compare like for like; the port factors (TBR ×0.93–0.955, M ×0.93–0.94) are the blanket-gain review's and not from our model. The 3-D rows have not had an independent check yet.

Under the provisional 1-D stacks, the closest design (PT R7.5 B11) passes under either thick-Be stack, at 3.21 / 3.28 (270 t of Be) all round and 3.15 / 3.22 (214 t) with 20 cm outboard only; its inboard coil field rises from 17.4 to 18.1 T in the first case and stays at 17.4 T in the second.

**The multiplication a blanket must reach.** With the design build held and only the multiplication changed, nothing passes up to 1.38 (the closest design reads 3.00 / 3.06 there, just under 3 under IPB98), and the closest design passes from **1.39** (11 designs on 2 machines; 22 on 4 at 1.40, 70 on 13 at 1.50). So a blanket from our own model that reaches about 1.39 at blanket temperature, with breeding of 1.1 or more and no inboard build penalty, would let designs pass the gate, subject to the lead's R2 check.

Caveats on the provisional rows. Both are from simplified stacks with no ports, vessel or 3-D geometry. At 3 cm of Be the 1-D stack gives 1.28 where the 3-D model gives 1.19, so 1.596 is probably high. The all-round stack's breeding falls under 1.1 in 3-D. The outboard-only stack has 10 cm of Be inboard where the lab's design choice is 3 cm, and its first-wall heat is taken from the all-round stack. Be swelling, toxicity and the supply (480 t is about two years of US use [USGS]) are not modelled. `afbeb`'s 3-D runs of the same two layouts are now the own-neutronics rows above, and only those can count. The 3-D breeding came out well above the 1-D estimates (1.40 and 1.47), so the 20 cm layer is an energy lever, not a breeding one. Be-sphere benchmarks (C/E 0.97–1.04) put about ±4 % on any Be-driven multiplication, which is larger than the margin of the port-free outboard case (the closest design clears 3 by 1.7 % under IPB98).

## Strict and re-tuned readings

The adverse corner is peaking −0.4, H 0.15 lower, Z_eff +0.3, heating wall-plug 40% and cryo ×2. Cooling, pumps, fuel cycle and site are held at the larger of design and adverse size.

- **Strict**: the adverse plasma at the nominal (n, T). Holding that point with 0.15 less H needs the missing confinement replaced by heating. On the closest design that is 179.7 MW against 50 MW installed (2026 fit), and even then Q_eng is 0.93 (−43 MWe). Under IPB98 the point does not exist inside the limits. **No design passes strict on either ledger under both scalings.** Without site loads, 165 records pass strict, but none on both scalings.
- **Re-tuned (the gate)**: the operator moves the adverse plasma to the best (n, T) it can reach inside the installed heating and the same plasma and wall limits. This is what a plant would do when it finds its confinement lower than designed. On the closest design it moves to higher density (n 12.3, line Greenwald 0.78), lower temperature (14 to 17 keV), and stays inside 50 MW.

This is a finding in its own right. **Lower confinement can't be made up with heating; it can only be met by moving the operating point.** A plant built for its nominal point needs room to move: Greenwald headroom (here 0.62 → 0.78 of the 0.90 cap) and wall-load headroom (2026 fit: coil life 13.0 → 10.4 FPY against 10).

`plant.r2_corner` keeps the nominal pulse and heating mix and lets loads scale. It reads 0.945 for the 2026 strict point, which is its own cross-check. It is not the gate.

## The two scalings side by side

`results/scan_tables.md` gives every table under IPB98(y,2) and the 2026 current-dominated fit [IPFIT].
- The fit is used as published: H 1.0 nominal, 0.85 adverse for PT; 0.90 and 0.75 for NT. NT keeps its family offset of −0.10 from PT, added rather than multiplied.
- On the closest design the two scalings agree within 2% nominal. The 2026 fit's adverse corner is stronger (2.49 against 1.79).
- **Double-penalised** (family H98 multiplied onto the fit, the first scan's form; sensitivity only):
  - On the closest design the nominal is unchanged (2.89), but the adverse corner falls to 1.00, 1 MWe.
  - Of the twelve machines in the side-by-side table, only one other clears 1 (R8.5 B10 q* 3.36: 1.03).
  - Under that form almost nothing has adverse margin. This is why the first scan's 2026 corner was thin.
- **Machines missing under the published fit.** Some high-current machines (R10 B8 q* 2.6, R10 B10 q* 3.36, R7.0 B12 q* 3.36) have no valid point under the published fit on the scan grid.
  - Their plasma is over-ignited, or outside the limits, at every temperature up to 30 keV.
  - The fine grid finds points for them only at 33 to 39 keV, and none passes.
  - A machine like that would run at lower H, which the scan does not search.

## Families, steady state and compact machines

Highest nominal Q_eng reached, any machine within limits, gate or not:

| Family, mode | IPB98 | 2026 fit | 2026 double-penalised |
|---|---|---|---|
| PT pulsed | 2.96 (R9.0 B12 q* 3.36) | 2.96 (R7.5 B9 q* 3.36) | 2.98 |
| PT steady | 1.14 | 1.52 | 1.36 |
| NT pulsed | 2.77 (R8.5 B10 q* 2.6) | 2.81 (R7.5 B9 q* 2.6) | 2.83 |
| NT steady | 1.07 | 1.38 | 1.31 |

- **NT** stays below PT on nominal Q_eng (2.77 to 2.81 at best). Its H98 is lower (0.79) and so is its β_N limit (2.0). No NT design is among the closest.
- **Steady state** never comes near 3. The best points are at R0 9.5 to 10 m, the edge of the grid (1.07 to 1.52); the current-drive power is the difference.
- **Compact machines** do the physics but not the plant. The smallest current giving 1 GW of fusion at Q_plasma ≥ 10 is 10.3 to 12.0 MA, at R0 3.5 to 4.5 m and B0 10 to 12 T: PT 11.3 MA (IPB98), 10.3 (2026); NT 12.0, 10.6.

Best pulsed nominal Q_eng by size, IPB98 / 2026 fit:

| R0 (m) | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|
| PT, full ledger | 0.65 / 0.95 | 1.92 / 2.27 | 2.48 / 2.70 | 2.74 / 2.80 | 2.91 / 2.87 | 2.87 / 2.95 | 2.96 / 2.92 | 2.93 / 2.92 |
| PT, no site loads | 0.84 / 1.40 | 4.14 / 4.97 | 5.50 / 5.77 | 5.98 / 6.04 | 6.32 / 6.32 | 6.36 / 6.39 | 6.49 / 6.46 | 6.45 / 6.29 |
| NT, full ledger | 0.52 / 0.85 | 1.48 / 2.14 | 2.05 / 2.45 | 2.31 / 2.65 | 2.58 / 2.74 | 2.58 / 2.80 | 2.60 / 2.71 | 2.68 / 2.77 |
| NT, no site loads | 0.64 / 1.24 | 3.20 / 4.85 | 4.61 / 5.37 | 5.13 / 5.94 | 5.74 / 6.05 | 5.69 / 6.27 | 5.92 / 6.18 | 6.06 / 6.27 |

On the full ledger, nominal Q_eng flattens at about 2.9 above R0 7 m: the site and cooling loads grow with size about as fast as gross power does. Without them a 4 m PT machine reaches 4.1 to 5.0.

## With and without the site loads

As plant.md's Limitations 1 suggests, the scan also runs a ledger with P_site_ref = f_site = 0 (`no_site` in scan.json.gz, second half of scan_tables.md).

| Closest design, PT R7.5 B11 q* 3.36, 50 MW | IPB98 | 2026 fit |
|---|---|---|
| Q_eng nominal, full / no site | 2.80 / 5.75 | 2.86 / 6.36 |
| Q_eng adverse re-tuned, full / no site | 1.79 / 3.09 | 2.49 / 4.53 |
| Q_eng strict, full / no site | – / – | 0.93 / 1.16 |

Without the site loads:
- **The gate:** 3 741 records pass. The best on both scalings is PT R10 B7 q* 2.6 pulsed at 100 MW: 4.52 / 6.29 nominal, 2.93 / 4.00 adverse, $12,966 / $12,034 per kWe lean.
- **Strict:** 165 records pass, none on both scalings.

## Grid edges

- **Temperature.** The 2026-fit nominal points of the closest design and of several others sit at T 30 keV, the top of the scan's axis. The fine grid runs to 40 keV and still gives no pass (What would make it pass), so the edge does not hide one.
- **q\*.** The closest design is at q* 3.36, the top of the grid. Higher q* means lower current at the same field, so less confinement under both scalings; it is not expected to help. The cheapest designs sit on the 2.6 floor, which is kept for disruption risk.
- **R0 and B0.** The closest design is interior (R0 7.5 m, B0 11 T). The cheapest whatever the gate is at the R0 10 m and B0 7 T corner, as are the best steady points.

## How the scan works

1. **Machines.** R0 3.0 to 10.0 m in 0.5 m steps, B0 6 to 12 T in 1 T steps, and three edge safety factors q*: 3.36 (the model's q* for ARC V3A at 12 MA; the paper gives 3.23), 3.0, and 2.6 (the floor). The plasma current follows from q* and the shape (ITER Physics Basis q*, as cfspopcon computes it). That makes 315 machines per family. The scan reproduces ARC V3A's 12.0 MA at R0 4.62 m, B0 11.4 T, q* 3.36 [ARC3] and MANTA's 9.99 MA against its stated 10 MA at R0 4.55 m, B0 11 T [MANTA]; both are unit tests.
2. **Two families.**
   - *Positive triangularity (PT):* ARC V3A's shape (ε 0.255, κ_A 1.6, δ95 0.36), cfspopcon's H-mode PRF profiles, H98 0.89, β_N ≤ 2.8. P_SOL must stay above the L-H threshold [ARC3].
   - *Negative triangularity (NT):* MANTA's shape (ε 0.264, κ_A 1.4, δ −0.5 at the separatrix), analytic profiles, MANTA's own H98 0.79, β_N ≤ 2.0. There is no L-H requirement, since NT runs an L-mode edge [MANTA].
   - Both start from R1b's fitted ARC V3A settings [ARC3, benchmark.md section 6]:
     - density peaking 1.52 (electrons) and 1.42 (ions);
     - Ti/Te 0.9, a/L_T 1.8 and temperature peaking 2.5;
     - ARC V3A's impurity mix: He 6%, W 1.5e-5, O 3.1e-3 (Z_eff about 1.35).
3. **POPCON.** cfspopcon 9.0.2 runs over a 25 × 27 grid: volume-average density 0.15 to 1.0 of the Greenwald density, and temperature 4 to 30 keV. It runs for each machine, family, scaling (IPB98, the 2026 fit as published, and the double-penalised form) and plasma variant: 5 670 runs. A point whose alpha and ohmic heating already exceed the loss power is over-ignited, which cfspopcon hides by clipping the auxiliary power at zero; those points are dropped.
4. **Two confinement scalings, side by side.**
   - IPB98(y,2) with each family's H98 (0.89 PT, 0.79 NT).
   - The 2026 current-dominated fit [IPFIT]: τ_E = 0.1226 × 0.8958 × Ip^1.308 × P^−0.492 × R^1.052 (high-Z wall, MA, MW, m; no density, field or shape term). It is used as published, H 1.0 for PT and 0.90 for NT (the family offset added). The fit already carries its own wall factor (0.8958), so the family H98 is not multiplied onto it.
   - The double-penalised form (H98 × the fit) is run as a sensitivity column.
   - Every design is evaluated under IPB98 and the published fit, and the gate needs **both**.
5. **Plant side.** Each valid (n, T) point becomes a `plant.OperatingPoint` and goes through `plant.power_ledger` and `plant.cost` (plant.md, reviewed). Heating wall-plug efficiency is 0.5 for ICRF and ECRH alike, the same value R1 uses. Thermal efficiency is 0.40. Ranking is overnight cost per net kWe, lean basis, from `plant.cost`, at the installed heating rather than the absorbed heating of the point. The fabricated basis is reported beside it.
   - *Pulsed:* the CS supplies the flux.
     - Its flux scales from ARC V3A's 215 Wb with R0² (same CS field and build).
     - Flat-top comes from cfspopcon's flux balance, capped at 2 h and at least 300 s.
     - Ramps run at 0.5 MA/s, with a 300 s dwell. The solenoid recharge in the dwell is a grid load inside the cycle ledger (46.9 MW on the closest design).
     - ICRF heating is at least P_fus/50 (the heating floor, a gate setting: item 7).
     - Q_eng is the ledger's cycle average over ramp-up, flat-top, ramp-down and dwell.
   - *Steady state:* no transformer.
     - The non-inductive current I_p(1 − f_BS) is driven at γ_CD = 0.3 × 10²⁰ A/(W m²) (ECCD, ITER class), so P_CD = n20 R0 I_CD / γ_CD.
     - The absorbed heating must cover both P_CD and the ohmic power it replaces.
     - ECRH carries the current-drive share; ICRF carries the rest.
   - *Installed heating:* each design is built with 20, 30, 50, 75, 100, 150, 200 or 300 MW of absorbed heating. At each level the scan picks the (n, T) point with the lowest $/kWe that fits.
6. **Adverse corner.** The corner is goals.md's: peaking −0.4, H 0.15 lower, Z_eff +0.3 (as extra oxygen), heating wall-plug efficiency 40% and cryoplant power ×2.
   - The plasma side comes from a separate cfspopcon run per machine. Peaking −0.4 moves the temperature peaking and both density peakings.
   - The engineering side is `plant.r2_corner`'s η_heat 0.40 and twice the nominal design's cryoplant power. The cooling and BOP, coolant pumps, tritium, fuelling and vacuum, and site loads are **held at the larger of their nominal design size and the adverse point's own size**: the plant is built for nominal, so a weaker adverse plasma does not shrink its loads, and a re-tuned adverse plasma that runs hotter than the design (it moves to higher density) carries its own larger loads. This is a closed form on the ledger, checked by a test. The "loads scale" figure (those loads in proportion to power, the ledger's default) is reported as the other end.
   - *Re-tuned (the gate):* the operator moves to the adverse plasma's best (n, T) on the same machine. It must be a valid point (line Greenwald ≤ 0.90, β_N, L-H for PT, flat-top or current drive), with its heating inside the installed heating and inside the same wall limits (NWL, coil life, q∥).
   - *Strict (reported):* the adverse plasma at the same (n, T) as the nominal one, under the same conditions.
   - `plant.r2_corner` itself, which keeps the nominal pulse and heating mix and lets loads scale, is reported as a cross-check.
7. **Gate and selection.** A design passes when, under both IPB98 and the published 2026 fit:
   - the coils are within limits;
   - line Greenwald ≤ 0.90 at the nominal and adverse points;
   - nominal Q_eng ≥ 3;
   - the re-tuned adverse point exists inside the installed heating and gives Q_eng > 1 with the loads held (item 6);
   - **heating floor** (pulsed): the absorbed heating at the nominal point is at least P_fus/50. Source: ARC V3A's 400 MWe scenario absorbs 21.5 MW of RF with 0.8 MW ohmic at 1 133 MW fusion [ARC3] Table 4, which is P_fus/52.7 in RF alone; P_fus/50 is set slightly above it so the plasma never runs at a lower heating fraction than the published design (Q_plasma ≤ 50). It binds: P_fus/100 lets 91 designs pass, and at P_fus/51 the closest design reaches 3.01 under the 2026 fit (What would make it pass; `review/R2-rescan-check.md`);
   - **hot-twin wall check**: the same (n, T) rerun at peaking +0.4 with nominal H (the adverse corner's peaking step taken the other way; [A] LAB, review finding 5) must stay inside the nominal wall limits: neutron wall load ≤ 2.5 MW/m², coil life ≥ 10 full-power years and q∥ ≤ 40 GW/m² (Limits table). It costs about 0.1 in the best nominal Q_eng (`review/R2-rescan-check.md`).

   At each installed-heating level the scan keeps the cheapest point that passes the gate, the cheapest that passes strict, and the cheapest whatever the gate. A point whose hot twin breaks NWL, coil life or q∥ is not a candidate at all. When nothing passes, designs are ranked by the gate margin, the lower of nominal Q_eng / 3 and adverse Q_eng, taken on the worse scaling.
8. **Ledger cases.**
   - The full ledger, which is the one used for ranking.
   - A second ledger with the EU-DEMO-scaled site and cooling loads set to zero (`P_site_ref = f_site = 0`), as plant.md's Limitations item 1 suggests.

## Limits

| Margin | Limit | Tag and source |
|---|---|---|
| Greenwald fraction, line average | ≤ 0.90, nominal and adverse | [A] Lab lead's revised gate (`review/R-review.md`). n_GW is defined on the line-average density. cfspopcon reports the volume average, so the scan multiplies it by the line/volume ratio of cfspopcon's own profile at that peaking: 1.146 PT and 1.185 NT nominal (1.04 adverse, 1.22 to 1.31 hot). ARC V3A runs at 0.87 volume, 1.00 line [ARC3]. The hot variant is reported, not capped: it is not an operating point |
| β_N | ≤ 2.8 PT, ≤ 2.0 NT | [A] LAB: ARC V0 runs 2.59 [ARC1] and ARC V3A 1.8 thermal [ARC3]; 2.8 leaves a margin under the no-wall limit. NT's 2.0 is set lower because NT's ideal limit is lower [MANTA] |
| H98 (IPB98) | 0.89 PT, 0.79 NT | [E] The ARC V3A paper states H98 0.9 [ARC3]; 0.89 is R1's solve at its point and is used here. MANTA states 0.79 [MANTA]. The 2026 fit is used as published (H 1.0, 0.90 NT) |
| P_SOL / P_LH | ≥ 1 (PT only) | [E] Martin 2008 threshold with isotope-mass correction (cfspopcon's default) |
| q∥ upstream at the Eich λq | ≤ 40 GW/m², nominal and hot: "ARC V3A class" | [A] LAB: ARC V3A's own value in this model (40 GW/m² at 1 144 MW, f_GW 0.87) [ARC3]. ARC V3A is an unbuilt design, so a pass means "no worse than ARC V3A", not "within operated experience". P_sep·B/R (ITER about 85 MW T/m) and the radiated fraction needed for q∥ 10 GW/m² are reported beside it, not gated |
| q∥ at λq / 10 (narrow case) | reported, with the extra dissipated fraction that brings it back to 40 GW/m² | [E] research/watch.md: ST40 measured a heat channel up to 10 times narrower than Eich. A design risk the divertor must carry, not a scan filter |
| Neutron wall load | ≤ 2.5 MW/m², nominal and hot | [A] LAB: benchmark.md ranks on NWL but sets no limit; ARC V0 runs about 2 [ARC1] |
| Coil lifetime | ≥ 10 full-power years, nominal and hot; margin (life / 10) reported | [E] ARC V0's REBCO reaches its fluence limit after 9 FPY at its wall load [ARC1]; scaled as 1/NWL on the same surface (plant.py's plasma-edge area). This binds before the NWL limit: it caps NWL at about 1.77 MW/m². R3 neutronics replaces the 1/NWL scaling |
| Pulse count | reported: pulses in 30 years at 80% availability | [A] CS and TF fatigue are not modelled; about 100 000 pulses at a 2 h flat-top |
| Coil nuclear heating | in the 20 K load and the cryoplant | [E] plant.py: 3.3e-5 of the neutron power reaches the cold mass (14 kW at 420 MW, ARC1 Table 4); reported per design |
| TF peak field | ≤ 23 T | [E] ARC V0's design peak [ARC1] |
| Winding-pack J / REBCO Je(B, 20 K) | ≤ 0.7 | [A] LAB: J scales from ARC V0's ~520 A/mm² as B_peak / R_inboard; Je 1 170 A/mm² at 20 T, ∝ B^−0.7 |
| HTS strain | < 0.4% irreversible | [A] not computed: plant.py sizes the TF structure at its allowable stress, and the scan assumes that holds the 0.2% design strain at every point. A strain model is open work |
| Pulsed flat-top | ≥ 300 s | [A] LAB: below this the thermal cycling and dwell share dominate |
| Tritium | reported: kg burned per full-power year | Not gated. The breeding ratio and start-up inventory are untested until R3 |

## Limitations

1. **CS flux and CS energy are not linked.** Flat-top uses a CS flux of 215 Wb × (R0/4.62)², independent of B0. The ledger charges plant.py's E_CS = 0.03·R0³ GJ per pulse. The dwell is a fixed 300 s, so the solenoid recharge (46.9 MW on the closest design) must fit inside the installed power: a bigger swing raises the recharge power rather than lengthening the dwell. A 60 s dwell would add about 0.07 to Q_eng; 600 s would take about 0.08 away (sensitivity table).
2. **Steady-state current drive is optimistic and does not matter.** γ_CD 0.3 × 10²⁰ A/(W m²) is at the top of the ECCD range. Even so, no steady point comes close to the gate, so a more realistic 0.2 would only widen the gap. Steady points are a mask (P_heat ≥ P_CD), not a self-consistent current closure.
3. **NWL ≤ 2.5 never binds.** Coil life ≥ 10 FPY caps NWL at about 1.77 MW/m² first. The 2.5 limit is kept only so the table shows it.
4. **HTS strain is assumed, not computed** (see Limits). A TF strain model is open work.
5. **The divertor is reported, not gated, beyond q∥ ≤ 40.** The closest design needs 57 to 70% of P_SOL radiated to reach q∥ 10 GW/m², at P_sep·B/R 3.5 to 5 times ITER's. At λq/10 it needs a further 83 to 88% dissipation. No 0-D scan can say whether a divertor gives that, and no seeded-radiation variant is run.
6. **The pulsed heating floor P_fus/50** follows ARC V3A's heating (21.5 MW RF absorbed at 1 133 MW, P_fus/52.7 [ARC3] Table 4), which allows Q_plasma up to 50 at the floor. The floor matters: P_fus/100 would let designs pass, P_fus/30 would move the best nominal to 2.57 (What would make it pass).
7. **0-D physics.** POPCON points are steady 0-D balances on fixed profile shapes. There is no transport model, no pedestal model, no disruption or ELM limit, and no density limit beyond Greenwald (the edge-collisionality limit in research/watch.md is not checked).
8. **Grid edges.** The 2026-fit nominal points sit at the 30 keV top of the scan's temperature axis. The fine grid to 40 keV raises the best nominal from 2.96 to 2.99 and finds no pass. The closest design is at the top of the q* axis (3.36); the cheapest designs are on the q* 2.6 floor and the R0 10 m edge. The optimum along q* is not searched beyond 2.6 to 3.36.
9. **Over-ignition under the published 2026 fit.** Some high-current machines have no valid point under the fit at H 1.0 up to 30 keV, because the plasma would heat itself past a steady point. The scan does not search lower H for them, so those machines are missing rather than failed. The fine grid finds points for three of them only at 33 to 39 keV.
10. **Radiative collapse is filtered out.** Points where impurity radiation takes all the heating (no power crosses the separatrix) are dropped as not operating points.
11. **Cost per kWe is overnight, first of a kind.** Ranking uses plant.cost as reviewed in plant.md, on the lean basis. The fabricated basis, which matches ARC's published TF structure cost, is 5 to 8 times higher at these sizes (7.6 to 7.9 on the closest design). The ranking of the closest designs is not changed by it. The absolute dollars carry that ledger's uncertainty.
12. **Tritium is not gated.** Burn is reported (77 to 87 kg per full-power year on the closest design); breeding ratio and start-up inventory wait on R3.

## Review

An independent Opus agent that did not build the scan read run_scan.py, popcon.py and the tests, and reran `evaluate_machine` on the cache of the first grid. It raised 12 findings. What was done:

| # | Finding | Done |
|---|---|---|
| 1 | The adverse gate was passed by moving the adverse plasma to its best (n, T) anywhere on the grid; the brief reads as the same operating point | The strict gate now uses the adverse plasma at the same (n, T). The re-tuned value is kept as a second, separately labelled reading, held inside the installed heating and the same wall limits. Both are reported |
| 2 | The cheapest point per installed-heating level was chosen before the gate, so passing designs were missed | Selection now keeps, per level, the cheapest strict pass, the cheapest re-tuned pass and the cheapest point whatever the gate; a test checks that the per-point pass check agrees with the design gate |
| 3 | Coil life mixed two surface areas, so NWL read about 16% high against its own ARC reference | Both NWL and the ARC V0 reference use plant.py's surface; tested on an exact ARC copy (9 FPY) |
| 4 | "Peaking −0.4" moved only the temperature peaking | The variants now move the temperature peaking and both density peakings |
| 5 | The hot variant (peaking +0.4) was not gated | Hot-variant NWL, coil life and q∥ are wall limits every candidate must meet |
| 6 | The narrow-λq case was reported only, with a meaningless dissipation metric | Kept as a reported case (λq/10, from the ST40 measurement in research/watch.md); the dissipation it needs is now stated against the q∥ limit. Not gated (Limitations 5) |
| 7 | The dissipation metric used the outboard-midplane flux, so it read 0.998 everywhere | Replaced by the extra dissipated fraction that brings q∥ at λq/10 back to the q∥ limit |
| 8 | CS flux and CS energy are not linked, and the dwell is fixed | Not changed; Limitations 1 |
| 9 | Greenwald was checked on the volume-average density | Now on the line average, through the line/volume ratio of cfspopcon's own profile at each peaking; tested |
| 10 | HTS strain is a constant | Labelled [A] in the Limits and margins tables; Limitations 4 |
| 11 | γ_CD 0.3 is optimistic and steady points never come near the gate | Kept, stated in Limitations 2; the scan confirms steady state stays far below the gate |
| 12 | NWL ≤ 2.5 never binds; the pulsed heating floor P_fus/50 is weak | NWL noted as implied by coil life (Limitations 3). P_fus/50 is at or above benchmark.md's starting floor (10% of P_fus/Q_target) for any Q_target ≥ 5; kept (Limitations 6) |

The reviewer also checked and found correct: Z_eff +0.3 from the extra oxygen, P_CD units, Greenwald density units, absorbed versus launched heating, and the engineering side of the adverse corner against `plant.r2_corner`.

After that review, two changes were made: points with no power across the separatrix (radiative collapse) are dropped, and the narrow-λq dissipation guards against a zero q∥.

The results and this file were then reviewed in `review/R-review.md` (18 findings). This rescan answers them under the lab lead's revised gate, and each finding is marked in that file's Status column. The rescan added:
- the published 2026 fit, with the double-penalised form as a sensitivity;
- loads held at the adverse corner;
- the 0.90 line-Greenwald cap;
- wall-plug 0.5 and a 300 s dwell;
- both cost bases, the sensitivity table, and the divertor, coil, pulse and tritium rows.

The tests cover the held-loads closed form, the published-fit H and the blanket setting (30 in all).

## Sources

- **ARC1**: Sorbom et al., Fusion Eng. Des. 100 (2015) 378, arXiv:1409.3540 (ARC V0).
- **ARC3**: Hillesheim et al., J. Plasma Phys. 92 (2026) E69, doi:10.1017/S0022377826101706 (ARC 2026, V3A).
- **MANTA**: MANTA Collaboration, MANTA: a negative-triangularity NASEM-compliant fusion pilot plant, arXiv:2405.20243.
- **IPFIT**: Revisiting confinement scalings and fusion performance, arXiv:2604.22728 (the 2026 current-dominated fit; research/watch.md).
- **ST40**: ST40 overview, Nucl. Fusion, doi:10.1088/1741-4326/ae4a3c (narrow heat-flux channel; research/watch.md).
- **CFSPOPCON**: cfspopcon 9.0.2, Commonwealth Fusion Systems, github.com/cfs-energy/cfspopcon.
- **PLANT**: reactor/plant.md (reviewed), the power ledger and cost model.
- **LAB**: Lab choice for this scan; reason given in the Limits table.
- **NEUTRONICS**: the lab's OpenMC model of the ARC-like FLiBe blanket, region split by `reactor/neutronics/region_split.py` (design case: 3 cm Be, 51 cm WC+B4C shield).
- **BLANKETGAIN**: `research/novel/r2/blanket-gain`, case FLiBe90+Be20_t100 (1-D-like torus) and the Be20-outboard / Be10-inboard torus fitted to ARC's inboard space (`results/review_torus_fit.csv`); both provisional.
- **USGS**: U.S. Geological Survey, Mineral Commodity Summaries 2026, Beryllium, pubs.usgs.gov/periodicals/mcs2026/mcs2026-beryllium.pdf (Be in Be-Cu master alloy, $1,600/kg in 2025).
