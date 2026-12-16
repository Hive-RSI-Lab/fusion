# Review of round-3 track `sfs-long-column`

Independent verifier. I did not build this track. Paths below are relative to this track folder unless they start with `research/` or `reactor/`.

## Bottom line

**All four verdicts hold.** I found no constraint that applies in one phase and not another, no zeroed house load, no double-counted energy channel and no parameter tuned to close the ledger. My own integrator (`review/indep.py`, written from the equations and not from the track's code) reproduces the decisive numbers to three digits. The full rerun of `run.sh` in a clean scratch copy gives byte-identical result files (see section 1).

The verdict that matters most to the lab does not move either: **no version of the long-column SFS pinch passes the lab gate (nominal Q_eng >= 3 and adverse > 1) at lab conventions.** The track's adverse corner is a little softer than the lab's `r2_corner` in `reactor/plant.py`, so its adverse numbers read high by about 15-20 %. That makes the gate result firmer, not weaker.

Verdict by verdict:

| track verdict | holds? | my check |
|---|---|---|
| anchor adiabat (K = 0.20): survives; nominal 2.21 (+100 MWe), adverse 0.67 (-55); no design reaches nominal 3 | **holds** | pulse Q 3.426 at 2 m (track 3.426); plant 2.211 (+100) at 4 m, 3 MA, 0.976 Hz (track 2.212). Adverse without carbon 0.72 (-44) on the track's convention and **0.60 (-76) on the lab's r2_corner** |
| K = 1 floor: survives (kill rule not met), not promoted | **holds**, but see finding 2 | pulse Q 1.136 (track 1.138) at 10 m, 2 MA. Plant 0.870 (-254) at 10 m, 4 MA (track 0.872, -251). Below break-even on plant Q at every scanned flat top up to 50 us. It "survives" only because the kill rule is joint over both adiabats |
| measured 2024 state (K = 4.0): killed | **holds** | pulse Q 0.648 (track 0.649); plant 0.22 (-94) at that point |
| FuZE-3 adiabat (K 0.13 / 0.30): survives | **holds on a press-release input** | K 0.129 and 0.30 recomputed by hand from 830 MPa. I did not rerun its plant points independently. They come from the same code paths I checked for the anchor |

## 1. Rerun

`bash run.sh` was run from a fresh copy of the track folder in scratch, with `PY` set to the lab's `.envs/sys` Python, so the committed `results/` were not touched. All 23 committed result files reproduce **byte for byte**: bench.json, traj_fuze_like.csv, scan_summary.json, best_by_ell.csv (from the 144,200-run scan), layers.json, plant.csv, edge_probe.json, kscan.*, taus.*, durations.*, states.*, advbest.* and crosscheck.json. The shared job queue was slow, so the last two steps (advbest.py and crosscheck.py) ran from a second scratch copy of `src/` and `data/`, fed with the rerun's own scan_summary.json and kscan.json. After that I stopped the main rerun before it repeated those two steps. The README numbers I spot-checked against these files agree: anchor pulse Q 3.43 / 3.02 / 2.60 at 2 / 5 / 10 m; K = 1 best 1.138 (10 m, 2 MA) and 1.567 at a 30 us flat top; 2024 state 0.649; advbest anchor 2.212 / 0.67 and adverse-best 1.876 / 1.13; FuZE-3 at 5e24 m^-3 2.389 / 0.828; 0 designs at nominal >= 3 at lab conventions; crosscheck 1.215 / 1.830. A rerun of advbest also shows the anchor with an absolute 220 km/s end flow and a 30 us flat top reaching an adverse-best of 2.574 (+100) / 1.651 (+72). That is still below nominal 3.

## 2. Code read (physics and units)

Files read: `src/model.py`, `src/phys.py`, `src/layers.py`, `src/advbest.py`, `src/scan.py`, `src/bench.py`, `src/analyze.py`, `src/crosscheck.py`, `run.sh`. I checked md5 sums of `src/trueclamp_r2_original.py` and the stage_a snapshot against the round-2 files: they are identical.

What I checked and found right:

- **Radius floor in every phase.** The round-2 bug was a floor applied on the flat top and not during the current rise. Here the floor `a >= a_pk (I_pk/I)^1.5` is tested on every RHS call with no phase gate. When P_net < 0 on the floor, the code sets g = -1.5 Idot/I and solves Idot = (V - RI)/(L + 1.5 Lambda), and the heater supplies P_make = -P_net. I re-derived this from 6W Idot/I + 4Wg = P_net and the circuit equation L Idot - Lambda I g = V - RI: consistent. Off the floor with P_net = 0, compression follows the adiabat exactly, so the floor binds only when the plasma loses energy. In my integrator a_min equals a_pk_floor exactly in every case (`review/indep.json`).
- **Heater charged in every phase** at 0.5 wall-plug in the plant ledger and 0.9 in the pulse ledger (the round-2 reviewer's convention).
- **Energy closure** in my own integrator is 0.6-2.4 x 10^-4 of the source energy. No channel is counted twice. Energy lost to the external resistor and the magnetic energy left at the end are not recovered, which is conservative.
- **Reactivities:** Bosch-Hale D-T, D-D(n) and D-D(p) coefficients match the standard table. Stix slowing-down time, bremsstrahlung and the Wesson synchrotron formula have the right form and units (keV handled consistently).
- **End loss:** enthalpy 5NkT v_z, flow kinetic energy (1/2) m N v_z^3 charged to the driver, end resistance mu0 v_z/8pi. These are the right forms.
- **f_dep(L):** the I axis of `data/stageB_fdep.json` is in A, and the code uses it that way. The T axis stops at 32 keV and f_dep rises with T (2 MA, X = 0.2: 0.359 at 12 keV, 0.426 at 32 keV), so clamping the 48 keV runs at 32 keV is slightly conservative.
- **3 MV cut** includes the recovery voltage and is applied to the adverse run as well in `advbest.py`.
- **Validity cut g/v_A <= 0.3** is checked on the flat top only, but in my integrator the rise-phase value is 0.07-0.08 at the key points (0.015-0.11 across the cases I ran), so no excluded run is being let through.
- **House loads (`src/layers.py`):** 1 % pumping; tritium plant max(2, 15.2/2000 P_fus); controls 2 MW; cryo 1 MW; site max(5, 9.6 (P_th/708)^(2/3)) plus 0.0435 P_th. These follow `reactor/plant.py` (site 70.6 (R0/8.94)^2 gives 9.6 at ARC; scaling it by P_th^(2/3) stands in for geometry). None is zero, and adverse runs hold them at design size. The rep rate is solved for +100 MWe net, capped at 10 Hz; Q_eng depends on it only through the fixed loads.

## 3. Findings

1. **The adverse corner is softer than the lab's (not verdict-changing).** The track's adverse case keeps heater and driver at 0.5 wall-plug and cryo at 1x. The lab's `r2_corner` (`reactor/plant.py`) uses 0.40 heating wall-plug and cryo x2. On the lab corner (no carbon) I get anchor 4 m 0.60 (-76) against the track's convention 0.72 (-44, or 0.67 with 1 % carbon), and K = 1 0.24 against 0.29. The track's adverse-best figures (anchor 1.13 / 1.54, FuZE-3 1.66) are therefore optimistic by roughly 15-20 %. I did not rerun those specific designs on the lab corner. No design passes nominal 3 anyway, so the gate verdict is unchanged and firmer.
2. **The kill and promote tests use different ledgers.** The kill rule is read on pulse Q, which counts recovered field energy in the numerator (a column with no fusion scores 0.72 at r = 0.8, README section 2). The promote rule is read on pulse Q too, but the track declines to promote on plant Q. On plant Q at lab conventions the K = 1 floor is below break-even at every point: 0.87 (10 us), 0.96 (30 us), 1.02 only at a 100 us flat top (`results/taus.csv`). So "K = 1 survives" means only that the joint kill rule is not met, carried by the anchor adiabat (plant 2.21). Read alone, the K = 1 floor would be killed on plant Q. The README says this in effect; the verdict label could be plainer.
3. **K = 1 pulse Q crosses 1.5 at a 30 us flat top (1.567) and at an absolute 220 km/s end flow (1.55).** By the letter of the promote rule that is "promote". The track declines because plant Q is 0.96 and 1.64 / 0.36, and because 220 km/s is 0.08 v_A at 48 keV. I agree: the brief's rule names Q_eng, and the plant Q_eng is below 1 or fails the adverse corner badly.
4. **The 0.51 v_A end flow is a convention.** It is 224 km/s (the press-release "approaching 500,000 mph") divided by v_A for deuterium at 1 keV (I get 4.38 x 10^5 m/s). The README says so plainly (section 5.6) and scans 0.2-1.0 v_A and an absolute 220 km/s. The verdicts hold across that scan except that K = 1 at 0.2 v_A reaches plant 1.04 (+14), still far below the gate.
5. **README inconsistency (minor).** The verdict table (row 1) and the section 5.6 table give the anchor as 2.18 (+100) / 0.65 (-66); the summary and `results/advbest.csv` give 2.21 (+100) / 0.67 (-55). Both are real outputs: 2.18 is the best design in `results/layers.json` (switching up to 10 us), 2.21 the best in `advbest.py` (switching up to 20 us). The README should say which is which.
6. **Parallel Spitzer resistivity** is used. Perpendicular is about 1.96x larger. My integrator with the perpendicular value gives the same pulse Q to three digits (ohmic loss is under 1 % of the budget). Nit.
7. **Engineering gap.** The adverse-best designs run at very low rep rates (0.26 Hz at 5 m, 8 MA), which means GJ-scale fusion yield per pulse. Chamber and electrode survival at that yield is not modelled. This only matters for designs that already fail the gate.
8. **Garage-scale current estimate is pessimistic.** The README puts a < 50 kJ D-D shot at about 105 kA. arXiv 2408.05171 reports 200 kA from 180 kJ and 336-370 kA from a slightly smaller bank at higher voltage, so about 200 kA at 50 kJ looks reachable with a fast bank. The conclusion (a garage shot can measure K but not a 10 us low-K state at MA current) is unchanged.

Nothing found suggests a parameter was picked to close the ledger. The anchor K = 0.20 comes from round 2's adiabatic projection of Shumlak's IAEA 2020 point (2 MA, 32 keV, 120 um); I get K_anchor/K_FuZE = 0.204. The K values for the 2024 state (4.02) and FuZE-3 (0.129, 0.30) also recompute from the cited numbers.

## 4. Benchmark checks

- **Round-2 points.** The committed `results/bench.json` and `results/crosscheck.json` reproduce on the rerun (section 1). The 0.63 / 0.63 / 0.62 / 0.62 verdict points and the 1.215 / 1.830 crosscheck points match the round-2 files I opened (`research/novel/r2/sfs-pinch/review/`, `results/stageA_edge.json`).
- **FuZE 2024 neutron rate (Levitt et al., PRL 132, 155101, 2024; I read the PDF).** The paper gives about 250 kA, T_i about 1-2 keV, a fitted radius of about 6 mm (range 3-10 mm), density of order 10^17 cm^-3, and D-D yield giving about 3 x 10^7 n/us measured against about 4 x 10^7 from a thermal estimate. My own Bosch-Hale rate at 1.5 keV, 5 x 10^22 m^-3, 6 mm, 30 cm gives 3.51 x 10^7 n/us (track 3.5 x 10^7). At 10^23 m^-3 it would be 1.4 x 10^8, so the low density matters. The K = 1 floor at 250 kA and 1.5 keV gives a 2.27 mm pinch and about 9.4x the measured rate, as the track says. The benchmark is real, and it supports the track's conclusion that the K = 1 floor is more compressed than FuZE.

## 5. Independent recompute (`review/indep.py`, `review/indep.json`)

Scalar Heun integrator written from the equations: my own Bosch-Hale, f_dep interpolation, pulse ledger, plant ledger, and two adverse corners (the track's and the lab's `r2_corner`). Rerun from this folder with `heavy --quick ../../../../.envs/sys/bin/python review/indep.py` (numpy and scipy only).

| case | pulse Q r 0.8, mine (track) | plant nominal (net MWe) | adverse, track convention, no C | adverse, lab r2_corner, no C |
|---|---|---|---|---|
| K = 1, 10 m, 2 MA, 10 us, switching 10 us | 1.136 (1.138); QF 1.549 (1.552) | 0.70 (-154) | 0.25 | 0.20 |
| K = 1, 10 m, 4 MA, 10 us, switching 20 us | 1.338 (1.339) | 0.870 (-254); track 0.872 (-251) | 0.29 | 0.24 |
| K = 1, 10 m, 4 MA, 30 us, switching 20 us | 1.565 (1.567) | 0.958 (-149); track 0.96 (-143) | 0.36 | 0.29 |
| anchor, 2 m, 6 MA, 10 us | 3.426 (3.426) | 1.97 (+100) | 0.61 | 0.51 |
| anchor, 4 m, 3 MA, 10 us, switching 20 us | 3.724 (3.724) | 2.211 (+100), 0.976 Hz; track 2.212 | 0.72 (-44); track 0.67 with 1 % C | 0.60 (-76) |
| 2024 state, 10 m, 1 MA, 10 us | 0.648 (0.649) | 0.22 (-94) | 0.12 | 0.10 |

The decisive number for the kill rule is the anchor pulse Q at r = 0.8 (3.43, far above 1). For the gate it is the best nominal plant Q_eng on the anchor (2.21 at lab conventions, below 3). Both reproduce.

## 6. Citations opened

| source | claim in README | check |
|---|---|---|
| Levitt et al., PRL 132, 155101 (2024) | 250 kA, 1-2 keV, about 6 mm (3-10 mm), D-D rate | **matches**. The 5 x 10^16 cm^-3 used is below the Thomson-scattering resolution; the paper quotes "approximately 10^17". The track's K range 1.6-7.9 covers this |
| Zhang et al., arXiv 1806.05894 (FuZE 2019) | sustained neutron-producing pinch, about 1 keV | matches |
| EurekAlert 1106155 (FuZE-3 release) | 830 MPa electron pressure, preliminary, about 1 us, no current given | matches, and it is a press release. The FuZE-3 verdict rests on it |
| EurekAlert 1154124 (flow release) | "approaching 500,000 mph" | matches the release, which gives no paper value. 0.51 v_A is built on it (finding 4) |
| Kube et al., FuZE-Q abstract | 50-200 km/s flow, about 20 eV, > 15 us | matches |
| arXiv 2511.00354 | electrode erosion 0.01-0.1 mg/C | matches |
| arXiv 2408.05171 | garage-scale SFS current | 200 kA at 180 kJ; 336-370 kA from a smaller, higher-voltage bank. The README's 105 kA at 50 kJ is pessimistic (finding 8) |
| Shumlak, IAEA FEC 2020 poster | 2 MA, 32 keV, 120 um, Q about 29 (adiabatic projection) | matches; it is a projection, not a measurement, as the README says |

I did not confirm the Goyon OSTI abstract cited in the README.

## 7. What would change the verdict

Same as the track's own next step. The low-K adiabats (anchor, FuZE-3) carry the "survives". Nothing published shows K <= 0.3 lasting 10 us at MA current. A measured or 2-D extended-MHD K(t) history over the current rise is what would kill or promote it. Even then, the nominal plant Q_eng at lab conventions tops out at 2.2-2.9, so the gate also needs a 0.9 wall-plug pulsed driver and about 90 % field-energy recovery, which no concept in the lab is allowed to assume.
