# Review: round 3, centrifugal mirror on impurities

Independent verifier's review of `research/novel/r3/centrifugal-impurity`. I did not build this track. I did not edit any of the track's own files. My own files are `REVIEW.md` and `review/`: scripts `recompute_qp.py`, `nm_point_check.py`, `local_grid.py`, `rm_edge.py` and `rm_edge2.py`, with their outputs in `review/results/`. Each runs with `python3 review/<script>.py` from the track folder (put the MCTrans++ ones under `heavy`).

## Bottom line

All three kills hold, but the reason that carries them is not the headline number. The track's own kill line (Q_p < 4 at 3 MV with the realistic mix) is **not** established: the headline 3.87 is a lower bound, and the track's own optimiser finds 4.01 for the same mix. What kills the concept is the lab gate, which fails robustly.

- **The lab gate fails robustly.** No light-impurity floor gives a nominal long-column Q_eng of 3 at 3 MV. The clean floor reaches 2.53 (round-2 ledger) and the TMX floor 1.79. At 5 MV the TMX floor reaches 2.76 (ledger) and 1.82 (plant.py loads with 0.5 kW/m). Only the clean floor under the round-2 ledger reaches 3.67, and only at about 14 km. The ledger is not pessimistic: it uses DC supply efficiency 0.9, eta_dc 0.6 and the round-2 conventions, and it is byte-identical to round 2's `ledger.py`. With plant.py loads every case is lower again.
- **The track's own kill line (Q_p < 4 at 3 MV) is not met on the evidence given.** This is the main finding of this review.
  - The headline 3.87 comes from a 20-step local search. The track's own README (lines 47 and 205) says that search gives a *lower bound* on the mix's best Q_p. A lower bound below 4 cannot show that Q_p < 4.
  - I ran the track's own `optimise.best_qp` (Nelder-Mead, 70 evaluations) from the track's own local point for the same mix (`3.0|W|central|screened`). It finds **Q_p 4.0116** at dens_scale 0.0301, width 0.328 m, R_m 11.79 (T_e 15.3 keV, T_i 39.3 keV, Z_eff 1.73).
  - My own config writer, parser and Q_p formula reproduce 4.0116 at that point (`review/nm_point_check.py`). The ±2 % neighbours give 3.90-4.00, so this is a narrow ridge, not one noisy point.
  - So the central realistic mix sits at Q_p ≈ 4.0, on the threshold, not below it. The kill rests on the lab gate and on the edge neutral density, not on Q_p < 4.
  - The headline 3.87 is also only one of 12 central 3 MV variants.
  - Seven of those 12 give Q_p 4.06-4.21 (steel or graphite walls, screened with anomalous D 1 or 10). Three give 0 (unscreened, classical). One gives 3.87 (W, screened).
  - The "central" light floor is the TMX upper limit (each of C, N, O below 0.4 %) used as a central value.
  - What makes the kill direction safe is something else: the edge neutral density. The MCTrans++ minimum n0/n_e is 4.5e-8, and CMFX infers about 1e-4. Q_p drops below 4 at 1.17x the MCTrans n0 even on the TMX floor alone (track). For the W mix, at the 3.87 point, 2x n0 gives 2.98. At the 4.01 optimum a rise of a few per cent in n0 takes it below 4. Every realistic n0 is far beyond the MCTrans minimum.
- **The promotion test fails cleanly.** Points with Q_p >= 4 have kW/m fusion power: the central W point has P_fus 1.66 kW/m at n_e 1.2e18, and the 4.01 optimum has 1.13 kW/m. A 200 m column at 1.13 kW/m makes 0.23 MW of fusion power, against a 3 MW house load alone. No TMX-floor scan point reaches Q_p >= 4 at a useful power.

## 1. Rerun

- **Track pipeline, partial rerun.** I ran `sh run.sh` from a fresh copy of the track folder in scratch, so the track's results were not overwritten.
  - `benchmark.py` finished, and its numbers match the README:
    - patched binary identical to pristine with switches off: True
    - Bosch-Hale error at 10 keV: 1.46e-4
    - power linear in length: P_fus/m 2.874e6, 2.870e6 and 2.870e6 at L 10, 20 and 40 m
    - Schwartz 2023 Table 5 comparison: as below
  - `checks.py` reran, and `results/checks.json` is byte-identical to the track's.
  - `profiles.py` reran. `results/profiles.json` agrees with the track's on all 1267 numbers to a relative 3.6e-9.
  - The first critgrid batch reran (`floor|3|O`, `Ar`, `C`, `CNO`). The c_crit values are identical (for example O 9.28e-3 and Ar 2.10e-3).
  - The rest of the pipeline (about 9 more critgrid batches, `sources.py` and about 15 realmix batches) waits in the shared `heavy` queue, often for 10-45 minutes per step. It did not finish inside my 7000 s cap. I stopped it there, and these steps are **not** independently rerun.
- **Light steps, rerun directly.** I ran these in a second copy: `transport.py`, `sputter.py`, `insulator.py` and `civ.py`. All agree with the README:
  - Eckstein mean log10 ratio: -0.072 on Fe and -0.040 on W.
  - Insulator at 3 MV nominal: 8.94 kW per end. At the high case: 6.02 MW per end.
  - CIV core neutral limit: 6.0e13 m^-3 (midplane).
  - Transport factors: S_VISC at Z_eff 3 is 4.8 for W, 5.0 for Fe and 5.6 for Ar.
- **Report rerun.** I ran `report.py` (no MCTrans++ runs) on the track's stored results.
  - `report_digest.txt` is byte-identical to the track's copy, and `report.json` is identical.
  - So every Q_eng and MWe in the README follows from the stored scans and realmix results by the code as written.
- **Decisive point, recomputed independently.** See section 5. My own config and my own Q_p formula, run through the r3 binary, reproduce Q_p = 3.8706 exactly.

## 2. Code read: physics and units

What I checked and found correct:

- **Radiation.** MCTrans++ has no line radiation. The track injects it through the round-2 `MCT_RECOMB_EION_KEV` hack, which multiplies bremsstrahlung by 1 + share·E/T_e. `mixpoint.py` sets E = T_e(rad - 1)/share, so the multiplier equals the Mavrin total / bremsstrahlung ratio at the iterated T_e. That is consistent.
  - C_BREMS = 5.34e-37 W m^3 keV^-1/2, which equals NRL 1.69e-38 x sqrt(1000). Correct.
  - My own Z_bar and cooling evaluation reproduces f 0.8506, Z_eff 1.730 and rad 2.084 for the decisive mix.
- **Radial impurity equilibrium** (`profiles.py`). d ln n_z = Z(d ln n_i - 2.5 g) + A g - (Z/2 + 1) d ln T, with g = m_p u^2 dr/(T r).
  - The rotation term is (m_z - Z m_i) Omega^2 r / T for DT (mean mass 2.5). Correct.
  - The thermal-force term follows from the classical flux, which goes as d ln p_i - (1/Z) d ln p_z - (3/2) d ln T. I re-derived it, and the signs and the factor (Z/2 + 1) are right.
- **Consistency across phases** (the round-2 failure mode). The validity window (rho* <= 0.2, beta <= 60 %, Mach_A <= 2) and the T_e >= 3 keV floor are applied in `optimise.point`. Every phase calls that function: scans, critgrid and realmix, both the fixed point and the local search. I found no constraint applied in one phase and dropped in another.
  - The heat-flux limit sets the expander fraction x. It is the smallest x >= 1/R_m meeting q_max, the same in every phase.
  - The Gamma m u^2 floor on parallel drive is applied in `ledger.p_par` for every Q_p.
- **Energy channels.**
  - Pickup heating (round-2 patch) adds 0.5 m u^2 times the replacement rate (parallel + classical + CX) to ion heating.
  - The drive charged in Q_p and in the ledger covers this energy. It includes P_visc, max(code drive, Gamma m u^2 (R_ex/R_mid)^2) and P_cx, which is at least m u^2 per replaced ion.
  - So the pickup term is the thermalised half of drive energy already paid for, not a free source.
  - The ledger heat balance (heat = P_alpha + P_drive + P_aux - eta P_DEC + P_CIV + P_ins; gross = eta P_DEC + eta_th(M_n P_n + heat)) closes. I found no channel counted twice.
- **House loads are not zeroed.**
  - Round-2 ledger: 0.05 gross + P_fix 3 MW.
  - plant.py convention: fuel cycle 15.2/2000 P_fus, pumping 0.01 and site 0.0435 of thermal, p_L 0, 0.5 or 2 kW/m, plus P_fix 3 MW.
  - Insulator leakage is per end, not per metre. That is handled correctly in `min_plant`.
- **No tuned parameters.** x is set by the q_max limit. P_fix 3 MW comes from the brief. eta_dc is 0.6 nominal and 0.48 adverse. I found nothing tuned to close the ledger.

Minor issues, none of which changes a verdict:

- **Cryo is generous.** p_L = 0.5 kW/m (and 2 kW/m in the scan) is below what plant.py-style cryo for a 25 T throat plus a central-cell solenoid would scale to; I estimate a few kW/m. This pushes toward the kill.
- **Scan and optimum disagree.** The digest shows `tmx|3MV|Qp>=4` as nan, meaning no scan point has Q_p >= 4, while the Nelder-Mead optimum on the same floor is 4.22. Both statements in the README are true as worded. The optimum sits at about kW/m, so it cannot change the plant result.
- **Two Z_eff values.** The digest Z_eff for the decisive mix (1.67) excludes He ash. The value fed to MCTrans++ includes it (1.73). The README quotes 1.67. This is cosmetic.
- **Missing adverse values.** The `Ar3|3MV` adverse at 200 m prints nan, because no point is valid at the adverse corner. The README gives only the nominal 1.09, which is correct.

## 3. Benchmark check

- **Schwartz et al. 2023 Table 5** (arXiv 2304.01496, opened).
  - The paper gives T_e 56 keV, T_i 45 keV, M 4.5, P_in 20 MW and Q 7.0.
  - The track's MCTrans++ replica gives T_e 56.3, T_i 44.7, M 4.54, P_in 19.6 and Q 6.95. It matches.
  - The paper's printed neutron rate (2.4e19 /s) is half of what its own power implies. The track flags this, and it is an inconsistency inside the paper, not a fault of the track.
- **Kolmes 2025 axial limits** (arXiv 2504.18634, opened).
  - Eq. 6 for a single species gives 1/(1 + Z T_e/T) = 0.5.
  - Eq. 7 for trace protons gives 1 - Z_b mu_b/(1 + Z_b): -0.75 for Li-7 and -0.833 for B-11.
  - The track reproduces both.
- **Kolmes 2018** (arXiv 1801.06591, opened). Eq. 18, the range -2 < alpha H < -4/3, is the p-11B ash ordering. The track reproduces it exactly. However, that benchmark does not validate the temperature-screening term the verdict leans on; that term rests on the classical thermal force, which I checked by derivation above.
- **Jacob 2016 sputter data.** I checked only through the track's comparison table, by rerunning `sputter.py`, not against the preprint itself.

## 4. Citations checked

| Source | README claim | What I found |
|---|---|---|
| Schwartz et al. 2023, arXiv 2304.01496 | Table 5 reactor point; PSP-2 Z_eff 2.4 | Matches. PSP-2 is quoted from Volosov 2009: an old hydrogen device with neutral density about 1e18, so it is weak evidence for a reactor edge. |
| CMFX first results, arXiv 2505.23047 | W-coated grounding electrodes; arcing blamed on the insulator design; n0 about 2.4e14 [X]; Z_eff 3 assumed; n about 3e18 [M] | First four as stated. **n about 2.8e18 is MCTrans-inferred with Z_eff 3 assumed, so it is [X], not [M].** |
| Strand 1982, TMX EUV, OSTI 5012308 | C, N, O, Ti each below 0.4 % [M] | It is an upper limit. **The track uses the limit as its central value.** That is defensible as conservative, but it is the input the 3.87 depends on. |
| Kolmes 2025, arXiv 2504.18634 | Axial limits | Matches. |
| Kolmes 2018, arXiv 1801.06591 | Radial thresholds | The equation matches, but it is the ash ordering, not a screening validation (see section 3). |
| MCTrans (Schwartz/Abel code) | Base code | Commit 32bcd23 is reused from round 2. |

## 5. Independent recompute of the decisive number

The decisive number is **Q_p = 3.87 at 3 MV for the central realistic mix**: W wall and electrodes, the TMX floor, a screened profile and W at 1.6x critical.

My script `review/recompute_qp.py` does the following:

1. It takes only the mix and geometry from the track's `results/realmix.json` (job `3.0|W|central|screened`).
2. It recomputes the fuel fraction, Z_eff and radiation ratio itself.
3. It writes its own MCTrans++ config and runs the r3 binary once.
4. It parses the output with its own regexes and applies its own Q_p = P_fus / (P_visc + max(P_par, Gamma m u^2 (R_ex/R_mid)^2) x + P_cx).

Results, in `review/results/recompute_qp.json`:

| Quantity | Value |
|---|---|
| Q_p (my code) | **3.8706**, identical to the track's 3.8706 |
| Gamma m u^2 floor | binds (12.9 kW vs code P_par 11.9 kW per 20 m); without it Q_p = 3.915, still < 4 |
| P_fus | 1.66 kW/m (n_e 1.17e18, B_mid 2.38 T, width 0.29 m) |
| n0/n_e | 4.5e-8 (MCTrans minimum) |
| Q_p vs n0 multiplier | 0.5x: 4.55; 1x: 3.87; 1.17x: 3.68; 2x: 2.98; 10x: 1.05; 100x: 0.13; 2000x (CMFX-like): 0.006 |


## 5a. Is 3.87 really the best this mix can do?

The track's realmix step reports a fixed-geometry value and a 20-step local search, and both gave 3.8706. A short search could hide a better point, so I probed around it with the track's own solver (`optimise.point`, same validity window and T_e floor):

- **75-point grid** (`review/local_grid.py`, results in `review/results/local_grid.json`).
  - The grid spans dens_scale 0.7-1.4x, width 0.8-1.25x and R_m 9, 10.5 and 12.
  - 73 points are valid. The best is **Q_p 3.897**, at R_m 12 (the edge of the track's box), dens_scale 1.2x and width 1.1x. No point reaches 4.
  - The best Q_p for each R_m is 3.58 (R_m 9), 3.87 (10.5) and 3.90 (12).
- **Past the box edge** (`review/rm_edge.py` and `review/rm_edge2.py`, results in `review/results/rm_edge*.json`).
  - I tried 20 points at R_m 13-16 with wider and denser columns.
  - The best is **Q_p 3.92** (R_m 14, width 1.25x, dens_scale 1.4x). Q_p falls again at R_m 16 and at wider columns.
  - So the R_m <= 12 box does not hide a Q_p >= 4 point.
- **Multi-start Nelder-Mead** (Part C of `review/recompute_qp.py`, results in `review/results/recompute_qp.json` under `partC`). This uses the track's own `optimise.best_qp` (70 evaluations per start) for the same mix, from four starts:

  | Start (dens_scale, width, R_m) | Best Q_p | At (dens_scale, width, R_m) | P_fus kW/m |
  |---|---|---|---|
  | track local point (0.0310, 0.285, 10.51) | **4.0116** | 0.0301, 0.328, 11.79 | 1.13 |
  | (0.05, 0.15, 8) | 3.697 | 0.0275, 0.247, 8.93 | 2.14 |
  | (0.1, 0.32, 8) | 3.896 | 0.0335, 0.299, 11.28 | 1.54 |
  | (0.25, 0.15, 8) | no valid point | | |

- **Check of the 4.01 point** (`review/nm_point_check.py`, results in `review/results/nm_point_check.json`).
  - The track's `optimise.point` gives 4.0116 there.
  - My own config, parser and Q_p formula (as in section 5) also give **4.0116**, with Z_eff 1.726.
  - ±2 % neighbours: dens_scale 4.003 / 3.986, width 3.944 / 3.915, R_m 3.904 / 3.986 (R_m capped at 12). It is a narrow ridge, which is why my grid (steps of 10-25 %) missed it.

So the decisive number is wrong as a kill: **the best Q_p of the central realistic mix is about 4.01, not 3.87.** It sits on the threshold, at about 1 kW/m. The track's critical concentrations come from the same 20-step search, so they are lower bounds too; the "W at 1.6x critical" in the README overstates how far over budget W is. All of this assumes the impurity concentrations do not change with geometry, which is the track's assumption too.

## 6. Verdicts

- **Centrifugal mirror at 3 MV, realistic impurity mix: killed. Holds.**
  - It fails the lab gate at every length on every floor, including a perfectly clean one (long-column 2.53).
  - The track's own Q_p < 4 line is **not** shown. 3.87 is a lower bound. The track's own optimiser reaches 4.01 for the same mix, and seven of the 12 central variants give 4.06-4.21. The decisive number should read "Q_p ≈ 4.0 (on the threshold) at about 1 kW/m". It also depends on the TMX upper bound being read as a central value.
  - Promotion still fails. The Q_p >= 4 points make about 1 kW/m, so a 200 m column cannot cover the 3 MW house load. The lab gate fails at every length.
  - The edge neutral density points the same way. The assumed value is the optimistic MCTrans minimum, and a rise of a few per cent takes the 4.01 point below 4 (2x n0 takes the 3.87 point to 2.98).
- **Centrifugal mirror at 5 MV: killed (lab gate). Holds.** Q_p 7.1-7.3 passes the track's line. But long-column nominal Q_eng is at most 2.76 on the TMX floor (ledger) and 1.82 with plant.py loads. The clean floor reaches 3.0 only at about 14 km.
- **Argon seeding or impurity pumping: killed. Holds.**
  - Ar at Z_eff 3 gives Q_p 2.53 and long-column Q_eng 1.27.
  - Perfect metal pumping can do no better than the TMX floor (Q_p 4.22, Q_eng 1.43 at 200 m).
  - The tolerable core Ar (c_Ar <= 2.9e-4) is too small to radiate usefully.
  - The pumping-time numbers (tau_p <= 306 s) inherit the profile-shape uncertainty: tau_z spans 40 s to 1.8e8 s.

## 7. What would change the verdict

- A measured C, N, O floor of 0.1 % or less, plus measured temperature screening of heavy impurities, plus edge neutrals within about 1x of the MCTrans minimum. Even then the gate is not passed: the clean floor gives a long-column Q_eng of 2.53 at 3 MV.
- The gate needs Q_p of about 7-8 at a dense point. That is a drive and direct-conversion question at 5 MV or more, as the track says, not an impurity question.
