# R2 rescan check

An independent check of the R2 rescan under the revised gate (commit 46866bb: `reactor/scan.md`, `reactor/results/scan_tables.md`, `what_if_settings.md`, `what_if_grid.md`), asked for by the lab lead before the result is recorded. The checker wrote the R1 to R4 review (`review/R-review.md`) and built none of the scan. Checked 2026-12-15.

## Verdicts

| # | Item | Verdict |
|---|---|---|
| 1 | Rerun of the closest design and other machines | **Pass.** Five machines rerun from the committed code. Nominal Q_eng, P_net, adverse Q_eng with loads held and line fGW match the tables to the printed digit (0.00% in my own ledger). |
| 2 | Gate applied as written | **Pass.** All six settings are in the code as written and show up in the rerun numbers. |
| 3 | Anything unfair to nominal or kind to adverse | **The finding holds, with two reservations to record beside it.** (a) The pulsed heating floor P_fus/50 is not one of the written gate settings, it binds the nominal Q_eng, and it alone decides pass or fail. (b) The closest design's adverse 2.71 (2026 fit) is too high: the re-tuned adverse plasma is 26% larger than the design the loads are held at. A fairer figure is 2.49 or 2.18. Neither changes pass or fail at the settings as coded. The picker, the ranking and the NT fit do not change the result. |
| 4 | Findings 1 to 17 fixed in the code | **Pass**, 17 of 17, with reservation (b) as a leftover on finding 3. |

**Bottom line.** "No design passes the revised gate" is correct for the gate as coded and is safe to record. It should be recorded as a near miss, not a clear fail: the best nominal Q_eng is 2.96 against 3 (1.3% short), `plant.md` gives Q_eng an error of ±20%, and the result flips to 91 passing designs if the heating floor is P_fus/100 instead of P_fus/50.

## How it was run

- **Code.** A clean export of commit 46866bb (`git archive 46866bb reactor`), not the working tree. The working tree held another agent's uncommitted edits to `reactor/plant.py`, `reactor/scan/run_scan.py`, `reactor/scan/what_if.py` and both test files (a blanket option). Those edits were not used and are not checked here. No file under `reactor/` or `review/` changed in a commit after 46866bb up to the check.
- **Unit tests** on the export: `python -m unittest test_plant scan.test_scan` ran 61 tests, all passed (33 + 28, the counts `plant.md` and `scan.md` give).
- **POPCON arrays.** The lab's cache (`reactor/results/scan_cache`, untracked, 5 820 files), read only. To test the cache itself, POPCON was run afresh from the export for four machines (PT R7.5 B11 q\*3.36, PT R7.0 B9 q\*3.0, PT R9.5 B9 q\*3.36 and NT R7.5 B9 q\*2.6; both gate scalings; nominal, adverse and hot; 24 runs). Every array came out identical to the cached one (largest relative difference 0). The other machines in the cache were not rerun. The atomic-data folder (`.data`, untracked) was the lab's.
- **My own code.** The operating points were picked by the committed `run_scan.py`. Beside each one I recomputed the pulsed power ledger with a separate implementation of my own (heating wall-plug, dwell, ramp, pumps, cryo, site and fuel-cycle loads), and searched the adverse grid myself for the best held-loads point. For item 3 I wrote my own masks over every machine in the cache and changed one rule at a time.

## 1. Rerun

Each cell: table value / rerun value. "Adverse held" is the re-tuned adverse Q_eng with loads held, then net MWe and line fGW.

| Machine (PT, pulsed) | Scaling | Nominal Q_eng | P_net (MWe) | Line fGW | Adverse held: Q_eng (MWe, fGW) |
|---|---|---|---|---|---|
| R7.5 B11 q\*3.36, 50 MW (closest) | IPB98 | 2.80 / 2.800 | 455 / 455.4 | 0.62 / 0.619 | 1.79 (245, 0.78) / 1.794 (245.4, 0.784) |
| | 2026 fit | 2.86 / 2.861 | 408 / 407.5 | 0.50 / 0.497 | 2.71 (483, 0.78) / 2.705 (482.8, 0.784) |
| R9.5 B9 q\*3.36, 75 MW | IPB98 | 2.86 / 2.864 | 651 / 650.7 | 0.82 / 0.822 | 1.44 (174, 0.89) / 1.440 (173.6, 0.895) |
| | 2026 fit | 2.79 / 2.786 | 721 / 720.9 | 0.74 / 0.740 | 1.59 (270, 0.89) / 1.588 (269.8, 0.895) |
| R7.0 B9 q\*3.0, 75 MW | IPB98 | 2.83 / 2.833 | 364 / 363.6 | 0.74 / 0.740 | 1.04 (14, 0.86) / 1.044 (14.1, 0.858) |
| | 2026 fit | 2.79 / 2.791 | 326 / 325.6 | 0.58 / 0.578 | 1.16 (52, 0.82) / 1.164 (52.1, 0.821) |
| R6.5 B9 q\*2.6, 30 MW | IPB98 | 2.81 / 2.806 | 311 / 311.1 | 0.58 / 0.578 | 1.96 (196, 0.89) / 1.960 (196.1, 0.895) |
| | 2026 fit | 2.75 / 2.755 | 311 / 310.6 | 0.46 / 0.456 | 2.21 (244, 0.86) / 2.207 (243.7, 0.858) |
| R8.0 B9 q\*3.36, 100 MW | IPB98 | 2.76 / 2.763 | 407 / 407.2 | 0.82 / 0.822 | 0.97 (−9, 0.89) / 0.974 (−9.4, 0.895) |
| | 2026 fit | 2.84 / 2.842 | 522 / 522.3 | 0.78 / 0.781 | 0.95 (−21, 0.89) / 0.954 (−20.7, 0.895) |

- My own ledger agrees with the code's on every one of these points to three decimals, nominal and adverse, held and loads-scale.
- My own search of the adverse grid finds the same best held-loads point as the code on all ten rows.
- The strict reading on the closest design (2026 fit) reruns as 0.930, −42.9 MWe, fGW 0.452 (table: 0.93, −43, 0.45).
- All differences are rounding. The 2% tolerance is met with room.

## 2. The gate as written

| Setting (from `review/R-review.md`) | In the code at 46866bb | Seen in the rerun |
|---|---|---|
| Heating wall-plug 0.5, ECRH too | `SCAN_ASM = dict(eta_heat=0.5)`; `plant.heating_wallplug` returns `asm.eta_heat` for every heating system when it is set | Wall-plug backed out of each nominal ledger: 0.500 |
| Dwell 300 s | `PULSE = dict(t_dwell=300.0, ...)` | Dwell 300 s in every row; my ledger reproduces Q_eng with it |
| Thermal efficiency 0.40 | `plant.Assumptions.eta_th = 0.40` | My ledger reproduces P_net with 0.40 |
| Line fGW ≤ 0.90 at every operating point | `LIM f_GW_line = 0.90`, applied to nominal and adverse grids with each one's own line/volume ratio | Highest line fGW among valid points: 0.895 |
| 2026 fit as published, H 1.0 / 0.85 | `SCALING_RUNS["ITPA26"]`; `variant_H` gives PT 1.00 nominal, 0.85 adverse; the double-penalised form is a separate `ITPA26dp` column | H printed 1.0 / 0.85 on the gate run |
| Adverse loads held at design size | `HELD = True`; `held()` takes the nominal thermal and fusion power | My ledger with design-size pump, site and fuel-cycle loads, cryo at twice nominal and wall-plug 0.40 reproduces every held figure |

One point on wording, not a fault: the peaking +0.4 "hot" twin is checked against the wall limits only, and its line fGW is printed as "not an operating point". That is consistent with the gate text, since the plant is not meant to run there.

## 3. Fairness

### What I ran

Every machine in the cache, pulsed, both gate scalings, my own masks. "Max nominal" is the highest nominal Q_eng on any machine inside the coil and wall limits. "Pass" counts designs that clear nominal ≥ 3 and adverse held > 1 on both scalings.

| Case | PT max nominal (IPB98 / 2026) | NT max nominal | Designs passing on both |
|---|---|---|---|
| A. As coded | 2.963 / 2.956 | 2.773 / 2.812 | 0 |
| B. Without the hot-twin wall check | 3.062 / 3.042 | 2.989 / 2.983 | 0 |
| C. Heating floor P_fus/100 | 3.327 / 3.384 | 3.110 / 3.097 | 91 on 14 machines |
| E. Floor at ARC V3A's own ratio, 21.5/1133 = P_fus/52.7 | 3.007 / 3.011 | 2.773 / 2.845 | 0 |
| F. Floor P_fus/51 | 2.963 / 3.011 | 2.773 / 2.812 | 0 |
| G. E and B together | 3.096 / 3.100 | 2.989 / 3.065 | 4 on 1 machine |
| D1. Points needing less heating than the floor kept and charged the floor | 2.999 / 3.008 | 2.809 / 2.831 | 0 |
| D2. Same, over-ignited points too | 3.004 / 3.012 | 2.820 / 2.834 | 0 |

Case A reproduces the tables' highest nominal (2.96 / 2.96 PT, 2.77 / 2.81 NT) and the zero. Case C reproduces the what-if row (91 / 14, 3.33 / 3.38, PT R10 B7 q\*2.6 50 MW at 3.16 / 3.25 with adverse 1.43 / 1.94). D1 and D2 are upper bounds only: adding heating to a point moves the plasma off that point, so the code is right to drop those points.

### Nominal pushed down?

1. **The operating-point picker is fair.** My own search over the same grids finds no nominal above the tables' on any machine (case A).
2. **The heating floor decides the result and is not in the written gate.** The floor (absorbed heating ≥ P_fus/50, pulsed) binds the nominal Q_eng of the best points: at each row's maximum in case A the heating sits on the floor (within 2% above it, the grid step). At P_fus/100, 91 designs pass. At ARC V3A's own ratio (case E) the best nominal crosses 3.00 on two PT machines per scaling, but no design clears the whole gate on both scalings. A 2% change is enough to move the nominal side: at P_fus/51 (case F) the closest design itself, PT R7.5 B11 q\*3.36, reaches 3.01 under the 2026 fit. `scan.md` is open about this (limitation 6 and the what-if table), so nothing is hidden. But the six written gate settings do not include it, and it is the one setting whose value alone flips the result.
3. **The floor is slightly stricter than its reference.** The code comment and `scan.md` say "about ARC V3A's 23 MW at 1 133 MW". The lab's own benchmark uses 21.5 MW (P_fus/52.7). The ARC paper's text gives "roughly 20 MW of heating power (ohmic and ICRH)" beside "approximately 1.13 GW of fusion power" [ARC3]; I did not find 21.5 or 23 MW in the page text, and Table 4 was not in the text I could read. So P_fus/50 asks for 22.7 MW of ICRF alone where the paper has about 20 MW for ICRF and ohmic together.
4. **The hot-twin wall check is a second rule outside the written gate.** It costs about 0.1 in best nominal (case B). On its own it flips nothing. Together with the floor at ARC's ratio (case G) one machine passes: PT R7.0 B9 q\*3.0 at 100 MW and above, nominal 3.08 / 3.04, adverse held 1.03 / 1.21. That pass is thin on the adverse side.
5. **The 30 keV grid top** costs about 0.03 (the fine-grid file reports 2.99; I did not rerun it).
6. **Size of the miss.** 2.96 against 3 is 1.3% short. `plant.md` puts ±20% on Q_eng, and the same ledger gives ARC 2026 a Q_eng of 3.68 against the paper's 5. The miss is real under the rules as coded, but it is far inside the model's error.

### Adverse pushed up?

7. **Yes, on the closest design under the 2026 fit, without changing pass or fail.** "Loads held at design size" was meant to stop the loads shrinking with a weaker adverse plasma. On this machine the re-tuned adverse plasma is larger than the design: 1 729 MW fusion against 1 379 MW, thermal power 1.26 times design. Holding the loads at the smaller design size then flatters the adverse case, and the plant's turbine and cooling are being asked for 26% more than they were sized for.

   | PT R7.5 B11 q\*3.36, 2026 fit, adverse re-tuned | Q_eng | Net MWe |
   |---|---|---|
   | As printed (loads held at design size) | 2.705 | 483 |
   | Loads at the larger of design and actual | 2.489 | 459 |
   | Adverse plasma capped at the design's thermal power | 2.184 | 307 |

   The same happens mildly on PT R6.5 B9 q\*2.6 (2.207 printed; 2.178; 2.070; thermal 1.04 times design). On the other eight rows of the rerun the adverse plasma is smaller than the design and the three figures are identical. `scan.md` discloses the effect in its notes ("loads held" above "loads scale"), but the headline prints 2.71 and 483 MWe, and the unit test for held loads only covers an adverse point smaller than the design. Under IPB98 the closest design's adverse figure (1.79, thermal 0.83 times design) is unaffected.
8. **The adverse line/volume density ratio** (1.043 against 1.146 nominal for PT) lets the adverse plasma run a higher volume density under the same line limit. That follows from the flatter adverse profile and is the correct reading of a line-average limit.

### Ranking and the NT fit

9. **Ranking by min(Q_nom/3, Q_adv)** only chooses which failing design is named "closest". It plays no part in pass or fail. The named design (2.80 / 2.86, margin 0.933) is not the highest-nominal machine (2.96, PT R9.0 B12 and PT R7.5 B9, both at q\*3.36); the tables print both. Two other machines sit at about the same margin (R7.0 B9 q\*3.0 and R9.5 B9 q\*3.36, both in the rerun table). With the adverse figure corrected as in note 7, R7.5 B11 keeps its margin, because its margin is set by the nominal side.
10. **NT under the 2026 fit, H 0.90 / 0.75.** The scan adds the same 0.11 to the NT IPB98 values (0.79 / 0.64). Scaling by the PT ratio instead (1.00/0.89) would give about 0.89 and 0.72. So the additive choice is slightly kind to NT, by 0.01 to 0.03 in H. NT's best nominal is 2.81 and no NT design is near passing, so this does not touch the result.

## 4. Findings 1 to 17

Checked in the files at 46866bb, by reading the code or the page and, where marked, by a run.

| # | Finding (short) | Fixed? | Evidence |
|---|---|---|---|
| 1 | 2026-fit corner 1.04 presented as a pass | Yes | Gate text in `scan.md`; `LIM`, `HELD`; net MWe and fGW beside each adverse Q_eng; rerun (item 1) |
| 2 | Family H98 multiplied onto the 2026 fit | Yes | `SCALING_RUNS`, `variant_H`; `ITPA26dp` as sensitivity; H 1.0 / 0.85 in the rerun |
| 3 | Adverse loads fall with power | Yes, with note 7 | `held()` and its unit test; "loads scale" printed beside; my ledger reproduces the held figures. Not covered: an adverse plasma larger than the design |
| 4 | Nominal gate rested on wall-plug 0.7, dwell, thermal defaults | Yes | 0.5, 300 s and 0.40 are the scan defaults (item 2); sensitivity table present |
| 5 | Cost on the lean basis only | Yes | Fabricated $/kWe printed beside lean in the tables and headline. The cost figures themselves were not re-derived |
| 6 | Divertor limit referenced to ARC V3A | Yes | "ARC V3A class" wording; P_sep·B/R and radiated-share rows |
| 7 | Coil life margin and fatigue | Yes | Margin row nominal / hot; pulses-in-30-years row; fatigue stated as not modelled |
| 8 | Calibration check weak near ignition | Yes | Heating-needed columns and "code-to-code" label in `benchmark.md` |
| 9 | ITER case is a clipped point | Yes | "ITER 500 MW (T_ped 3.8 keV, clipped)" |
| 10 | `benchmark.json` stale | Yes | Regenerated file and `test_benchmark_json_matches_ledger` (run, passes) |
| 11 | Adverse P_net row missing | Yes | "P_net, adverse re-tuned (MWe)" row in the margins table |
| 12 | Tritium in no gate | Yes | Headline: "Tritium self-sufficiency is untested until R3" |
| 13 | H98 0.89 citation | Yes | Sourcing row in `scan.md` |
| 14 | ITER helium axis against average | Yes | `benchmark.md`: 3.2% volume average (4.4% on axis) |
| 15 | q\* 3.36 wording | Yes | "the model's q\* for ARC V3A at 12 MA; the paper gives 3.23" |
| 16 | Rerun commands disagree | Yes | `fit_cases.py` under `heavy --quick` finished and rewrote `results/fit.json` byte-identical (run) |
| 17 | Test count | Yes | 33 + 28 = 61 ran and passed (run) |

## Suggested changes

None made by me. In order of weight:

1. Record the result as "no design passes; near miss, decided by the pulsed heating floor", and write the floor into the gate text as a seventh setting with its value and source, so the gate as written and the gate as coded are the same list. Do the same for the hot-twin wall check.
2. Correct "about ARC V3A's 23 MW" to the figure the lab can source (21.5 MW in the benchmark, "roughly 20 MW" ohmic plus ICRH in the paper's text) and say that P_fus/50 is the rounder, slightly stricter number.
3. Hold the adverse loads at the larger of design and adverse size, or cap the adverse plasma at the design's thermal power, and add a unit test for an adverse point larger than the design. Then the closest design's 2026-fit adverse figure becomes 2.49 or 2.18 instead of 2.71. No pass or fail changes.

## Not checked

- `what_if.py settings` and `what_if.py grid` were not rerun as wholes. Of the settings table I reproduced only the as-gated row and the P_fus/100 row with my own code. The fine-grid figures (2.99; closest design 2.79 / 2.88) are as reported.
- The cost columns ($/kWe lean and fabricated) and the steady-state mode.
- The 21.5 MW heating figure against the ARC paper's Table 4.
- The uncommitted working-tree edits mentioned under "How it was run".
- The POPCON cache beyond the four machines rerun afresh. The item 3 sweep reads the cache for every machine.

[ARC3] Hillesheim et al., "Overview of the physics basis for the ARC fusion power plant", J. Plasma Phys. 92 (2026) E69, doi:10.1017/S0022377826101706.
