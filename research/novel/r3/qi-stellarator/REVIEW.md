# Independent review: round-3 track `qi-stellarator`

Reviewer files are in `review/` (scripts) and `review/results/` (outputs). To rerun them, use `sh review/run.sh`. Every
review number below comes from those files. I did not edit any track file. The fix experiments load
`src/transport.py` as text, change one line in memory and run the track's own `w7x.py`, `reactor.py` and `ledger.py`
against it.

## Bottom line

- **One real physics bug, and it matters.** `src/transport.py` counts the electron-ion energy exchange in the
  ion equation but not in the electron equation (details in section 2). The model therefore creates energy whenever
  Te > Ti. On the W7-X gas shot that sets the calibration (ECRH, Te > Ti), this fake ion heating is 4.37 MW
  against 4.68 MW of real net heating, so the solver conducts 9.04 MW out of the plasma. Calibration then needs an
  anomalous coefficient C_an about 1.8 times too large (4.58 as is, 2.50 fixed). At reactor scale Te is close to Ti,
  so the fake heating there is small, but the oversized C_an carries over. Every reactor f_ren in the track is
  therefore low.
- **Concept 1 (killed): the kill holds.** With the fix, f_ren_net at beta 2.76 % is 0.79-0.85 on the variants I
  reran (the track had 0.71-0.81). That is still below the 0.9 line, but the margin is narrower (gas-cal plus pellet
  pinch reaches 0.849).
- **Concept 2 (survives, "not promoted because f < 1"): the decisive number and the stated reason are wrong.**
  With the fix, f_ren_net is 1.05-1.07 on every beta-held machine in the size scan and at the Stellaris machine
  (the track had 0.85-0.97). That is above the brief's promote line of 1.0. The gate passes at 15 rows (the track
  had 12). Read literally, the brief's promote rule (f >= 1.0, house loads held, gate passed) is met. My call is
  that it should stay at **survives (conditional)**, because the whole concept rests on a prescribed steady
  density peaking (a/L_n 1.7) that no source measures as steady. That reason is different from the one the track
  gave.
- **Concept 3 (survives): holds.** f_ren_net rises from 1.08-1.32 to 1.39-1.43. Smallest and cheapest passing
  machine is still R 10 m, B 11 T, but the numbers change (see the table in section 3).
- **The NTSS benchmark is reported on the wrong E_r root in each case.** It is also blind to the bug.
  - NTSS's onlyQI run is on the ion root (E_r < 0 at every radius). NTSS's QI_Er runs have a core electron root
    (E_r +24 to +37 kV/m at r/a 0.3-0.4).
  - The README shows the onlyQI comparison on the electron root and the QI_Er comparison on the ion root, which
    reverses the pairing in both cases.
  - Matched correctly, onlyQI agrees (ion root: W 518 vs 531 MJ as is, 503 fixed). The QI_Er electron-root cases
    fail: W 619 vs 469 MJ (+32 %) and 931 vs 430 MJ (2.2x), and with the fix 537 (+14 %) and 930.
- **Verdict overall: does not hold as written.**
  - The kill of concept 1 stands.
  - Concept 2's headline (f 0.91-0.97, below 1.0) is a bug artefact.
  - Every Q_eng, cost and smallest-machine number in concepts 2 and 3 needs to be redone with the fix. Section 3
    has my rerun.

## 1. Rerun

- **Full `sh run.sh` in a scratch mirror of the repo.**
  - The whole script finished with exit code 0, including the reactor chunk scans that go through `heavy`.
  - Every JSON in `results/` matches the track's file with a maximum relative difference of 0, ignoring
    wall-clock timing fields. The files are `checks`, `bench_ntss`, `bench_ntss_solver`, `eps_eff_w7x`,
    `eps_sens`, `ledger`, `reactor_peaked`, `reactor_scan`, `reactor_size`, `reactor_size_peaked`,
    `reactor_stellaris_check`, `verdict` and `w7x`.
  - `fren_at_beta.csv`, `ledger_size.csv`, `peaked_at_beta.csv` and `sens_at_beta.csv` are byte-identical.
  - `reactor_peaked.csv`, `reactor_scan.csv`, `reactor_size.csv` and `reactor_size_peaked.csv` differ only in
    the per-row run-time column (for example 3.0 s against 2.5 s).
  - Conclusion: the track's results reproduce exactly from one command.
- **Control harness `review/fix_rerun.py` with `FIX=0`.** It calls the track's own functions with nothing changed
  and reproduces the README to the printed digits (`review/results/fix_rerun_control.json`,
  `review/results/quick_fix0.json`):
  - C_an: gas-cal 4.581, pellet-cal 2.141, no switch 1.971, h_edge 5 2.798. C_ADV 1.503.
  - f at beta, gas-cal flat: 0.737 (P_aux 1010 MW, Q 0.43).
  - f at beta, gas-cal Stellaris shape: 0.761.
  - f at beta, gas-cal pellet pinch: 0.786 (Q 0.96).
  - f at beta, pellet-cal Stellaris shape: 1.004 (Q 1.37, +282 MWe).
  - Size row 12.74 m / 11 T / 100 MW: f 0.9085, nominal 3.74 (+2052 MWe), adverse 2.33 (+830 MWe).
  - Size row 15 m / 9 T / 100 MW: f 0.933, 3.15 (+1493), adverse 1.53 (+306).
  - Pellet-cal 10 m / 11 T / 50 MW: f 1.1945, 3.49 (+961), adverse 2.17 (+390).
  - Conclusion: the README numbers are what the code produces.
- **Independent recomputation `review/recompute.py`.** My own Bosch-Hale reactivity and ISS04 formula, applied to
  the track's reported profiles, reproduce the track's diagnostics (`review/results/recompute.json`):
  - 12.74/11/100: f 0.909 vs 0.9085, W 848 vs 847 MJ, P_fus 5880 vs 5896 MW.
  - 15/9/100: f 0.9335 vs 0.9328.
  - Pellet-cal 10/11/50: f 1.195 vs 1.1945.
  - So the error is not in the post-processing (f, beta, P_fus, ledger). It is in the transport solve that makes
    the profiles.

## 2. The exchange bug (major, changes the verdict numbers)

`src/transport.py`:

- `sources()`, lines 164-167, computes `pei = ph.p_ei(...)`, which is k (Te - Ti). It returns
  `pe = pe - prad_b - prad_z - psyn`. **Exchange is not subtracted from `pe`.**
- `solve()`, lines 262-270 and the lines after, builds the implicit exchange:
  `k = pei/(Te-Ti)`, then `pe_nx = pe + pei  # remove explicit exchange (added implicitly)`. The electron equation
  is then `rhs_e = ... + pe_nx*dV + kk*dV*Ti` with diagonal `ce_ + kk*dV`, and the ion equation gets
  `+ kk*dV*Te_new`.

The result:

- **Electrons:** the comment assumes `pe` already contains -pei. It does not. Adding +pei puts back an exchange
  term that was never removed, and the implicit -k(Te-Ti) then cancels it. The electrons' net exchange is 0.
- **Ions:** they gain +k(Te-Ti).
- **Net effect:** with Te > Ti the solver creates P_ei of energy; with Ti > Te it destroys it. The one-line fix is
  `pe_nx = pe`.

Evidence (`review/power_balance.py` and `review/results/power_balance.json`, W7-X gas shot, 5 MW ECRH, gas-cal C_an):

| | conducted out (e + i) | true net heating (P_aux - P_rad) | excess | W | f_ren_abs |
|---|---|---|---|---|---|
| as is | 9.04 MW | 4.68 MW | **4.37 MW = P_ei** | 0.594 MJ | 0.701 |
| fixed (same C_an) | 4.58 MW | 4.58 MW | 0 | 0.472 MJ | 0.557 |

As is, the electrons carry out all of the real heating (4.68 MW at the edge). The ions conduct another 4.37 MW
that has no source. `checks.json` has no energy-balance check, which is why this was missed. The builder's
summary says "checks.json is all OK: ... energy balance", but no such check exists in `src/checks.py`.

**Why this is the "constraint applied in one phase and not another" pattern.** The fake source is large in the
calibration phase (W7-X, where Te is about 1.7 Ti) and small in the prediction phase (reactor, where Ti/Te is 0.5-0.9
and alphas heat both species). So calibration absorbs it into C_an, and the inflated C_an then penalises the
reactor. A related point: the track's model gives f 0.96-0.98 on the 2018 post-pellet W7-X shots, against about 1.3
measured. That was read as "the steady model underpredicts the transient enhancement". With the fix the gas-cal
post-pellet value is 0.987 (`fix_rerun.json`, `w7x_pellet_3p5MW_nbar0p7_gascal`), so that conclusion is not
affected. The power-degradation exponent moves from -0.62 to -0.58 (ISS04 has -0.61).

## 3. Rerun with the fix

Files: `review/results/fix_rerun.json` (recalibration plus the decisive groups), `review/results/size_scan_fix1.json`
and `.txt` (the full 80-row peaked size scan, same grid and code path as the track's `szpk` group), and
`review/results/bench_ntss_solver_fixed.json`.

Recalibrated C_an values (fixed, with as is in brackets):

- gas-cal 2.498 (4.581)
- pellet-cal 1.141 (2.141)
- no switch 1.109 (1.971)
- h_edge 5 1.543 (2.798)
- C_ADV 1.509 (1.503)

**Concept 1, f_ren_net at beta 2.76 % (Stellaris machine, R 12.74 m, B 9 T):**

| model, density | as is: f / P_aux (MW) / Q_nom | fixed: f / P_aux (MW) / Q_nom (net MWe) |
|---|---|---|
| gas-cal, flat | 0.737 / 1010 / 0.43 | 0.788 / 748 / 0.61 (-695) |
| gas-cal, Stellaris shape | 0.761 / 823 / 0.53 | 0.813 / 597 / 0.77 (-346) |
| gas-cal, pellet c_pinch 1 | 0.786 / 492 / 0.96 | 0.849 / 254 / 1.67 (+565) |
| h_edge 5, flat | 0.735 / 1028 / 0.42 | 0.790 / 746 / 0.61 (-689) |
| h_edge 5, Stellaris shape | 0.761 / 819 / 0.53 | 0.817 / 572 / 0.81 (-269) |
| no switch, flat | 0.736 / 1024 / 0.43 | 0.801 / 677 / 0.73 (-454) |
| no switch, Stellaris shape | 0.749 / 849 / 0.55 | 0.813 / 512 / 0.99 (-16) |

All of these stay below 0.9, so the kill holds. I did not rerun the pellet c_pinch 0 variant (the track had
f <= 0.67) or the Sudo-density size scan (the track's "no machine on the 8-22 m grid passes adverse"). Both
should rise by a similar amount, about 0.05-0.07 in f. The best Sudo row in the track (R 22 m: adverse 0.06) may
change, so that sentence of concept 1 is unverified after the fix.

**Concept 2, prescribed post-pellet peaked density (peaking 1.9):**

- **At the Stellaris machine (12.74 m, 9 T):**

  | n_avg | f_ren_net, fixed (as is) | Q nominal, fixed (as is) | Q adverse, fixed (as is) |
  |---|---|---|---|
  | 1.8e20 | 1.068 (0.951) | 1.23 (0.52) | 0.73 (0.34) |
  | 2.2e20 | 1.067 (0.966) | 2.90 (1.21) | 0.09 (0.72) |
  | 2.6e20 | – (0.970) | – | – |

  - At 2.6e20 the fixed run already exceeds beta 3.5 % at P_aux 0.
  - The adverse plasma's f is 0.92-0.93 (it was 0.84-0.85).

- **Size scan (beta held at 2.76 %):**
  - f_ren_net is 1.047-1.101 on every valid row, and 15 of 40 rows pass the gate.
  - Smallest passing machine: R 12.74 m, B 11 T, P_aux 100 MW. Nominal 3.60 (+1858 MWe), adverse 2.42
    (+902 MWe), $19.0B, COE 170 $/MWh, P_fus 5.4 GW, neutron wall load 5.7 MW/m². This is the same machine as the
    track's (3.74 / 2.33). The 12.74 m / 11 T / 50 MW row also passes: 4.22 (+2006), adverse 2.89 (+928), $19.0B.
  - Cheapest passing machine: R 15 m, B 9 T, P_aux 50 MW. Nominal 3.60 (+1502 MWe), adverse 1.56 (+232 MWe),
    $18.0B, COE 200 $/MWh, wall load 3.4 MW/m². This row failed in the track. The track's cheapest was 15/9/100 at
    $18.5B; that row now gives 3.03 (+1365) / 1.75 (+452).
  - The Stellaris machine itself (12.74 m, 9 T) still fails at every P_aux. Its best case is P_aux 100: nominal
    2.57, adverse 1.04.

- **Implication for the verdict.** The track says concept 2 is "not promoted: f_ren < 1" and that "only 3 of the
  12 passing rows have f >= 0.9". Both statements are artefacts of the bug. On the corrected model concept 2 meets
  the brief's literal promote condition. It should not be promoted, but only because its density profile is an
  assumption: there is no steady W7-X or reactor evidence for a/L_n about 1.7. It also inherits the track's other
  caveats: onlyQI-level ripple assumed for Stellaris, and a gyro-Bohm law calibrated on one W7-X shot.

**Concept 3, pellet-enhanced calibration, peaked density:**

- f_ren_net is 1.39-1.43 (it was 1.08-1.32), and 16 of 40 rows pass (the track had 17).
- Smallest and cheapest passing machine: R 10 m, B 11 T, P_aux 50 MW. Nominal 3.34 (+861 MWe), adverse 2.25
  (+422 MWe), $11.4B, COE 219 $/MWh, wall load 4.3 MW/m². The track had 3.49 (+961) / 2.17 (+390), $11.9B.
- The ignited 10/11/0 row also passes: 4.65 (+1022) / 3.16 (+413), $11.5B.
- At the Stellaris machine with the Stellaris density shape, the fixed pellet-cal plasma overshoots beta (it
  self-heats past 2.76 % at P_aux 0). The track's "f 1.00, nominal 1.37" for that case no longer applies.
- The label (survives, not promoted because the calibration rests on a transient W7-X phase) holds.

## 4. Benchmark check (NTSS, Lascas Neto et al., Zenodo 11302192)

- **Source.** I opened the Zenodo record. It holds `NTSS_simulations.zip` and `SFINCS_DKESlike_databases.zip`, which
  matches `data/`. The NTSS profile files in `data/ntss_*.tsv` give the E_r profiles below. I read them with my own
  lines, not the track's code.

  | case | E_r (kV/m) | root |
  |---|---|---|
  | onlyQI | -0.3 to -7.7 out to r/a 0.8 | ion root everywhere |
  | QI_Er finite-beta | +6.9, +24.3, +27.6 at r/a 0.2-0.4, then negative | core electron root |
  | QI_Er vacuum | +14 to +37 at r/a 0.1-0.4, then negative | core electron root |

- **Root pairing.** README section "Benchmarks" pairs onlyQI with the solver's electron root
  (W 538 vs 531, Te0 36.3 vs 33.0) and says QI_Er "match within 3-5 % in W on the ion root". Both pairings are the
  opposite of what NTSS ran. Matched by root (`results/bench_ntss_solver.json` as is; `review/results/bench_ntss_solver_fixed.json` fixed):

  | case (NTSS root) | NTSS W (MJ) | as is | fixed |
  |---|---|---|---|
  | onlyQI (ion) | 531 | 518 (-2 %) | 503 (-5 %) |
  | QI_Er finite-beta (electron core) | 469 | 619 (+32 %) | 537 (+14 %) |
  | QI_Er vacuum (electron core) | 430 | 931 (+117 %) | 930 (+116 %) |
  | QI_Er finite-beta, solver ion root | 469 | 493 (+5 %) | 373 (-20 %) |
  | QI_Er vacuum, solver ion root | 430 | 442 (+3 %) | 353 (-18 %) |

- **What this means.** The solver reproduces NTSS where neoclassical transport is negligible and Te ≈ Ti (onlyQI).
  That case cannot detect the exchange bug, because Te0 and Ti0 are 33 and 37 keV. Where NTSS has a core electron
  root, the solver does not reproduce it. The README calls this "a thermal multiplicity that NTSS does not show".
  The headline verdicts use the onlyQI table, where `f_neo` 0 or 2 moves f by less than 0.005, so they do not lean on
  the electron-root physics. The secondary claim does lean on it: "with the NTSS QI_Er tables beta never reaches
  2.76 %". That claim is not benchmarked.
- **W7-X.** I opened Bozhenkov et al. 2020 (NF 60 066011). Gas shot 20180920.017 sits at about 70 % of ISS04. The
  post-pellet phases sit about 30 % above ISS04 "during the short plateau phase", lasting about two confinement
  times. I opened the Grulke et al. FEC 2025 overview (ORNL page; NF 66, 2026). It gives the triple product
  1.12e20 keV s m^-3 sustained for about 2 s, and the critical a/L_n near 1 with a heat-diffusivity change of
  about 4-5x. These match the README's calibration targets and the a/L_n switch (f_red 4.5, g_crit 1).
- **Stellaris reference point.** I compared with the Stellaris paper text (Table 5, Eq. A.7/A.8; ISS04 used
  self-consistently with P = W/tau). The track's reconstruction of point A (`results/reactor_stellaris_check.json`)
  has volume-average n_e 3.75e20 against the paper's 3.17e20 (+18 %) and W 575 against 505 MJ. Its self-consistent
  tau_ISS04 is 1.55 s against 1.46 s. This mismatch only affects the reference check and the shape of the
  "Stellaris shape" density. The f values in the verdicts are self-consistent within the solver (their own density
  goes into ISS04), so it does not move the verdicts.

## 5. Citations

- **Lascas Neto et al., arXiv 2405.12058.**
  - Opened. The real title is "Electron root optimisation for stellarator reactor designs" (J. Plasma Phys.
    2025).
  - README footnote [^ntss] gives a title that does not exist, "Neoclassical transport and fusion performance of
    QI stellarator reactors". The data and content claims are otherwise right.
- **Zenodo 11302192.** Opened. It is real and holds the NTSS runs and the coefficient databases. The record calls
  them "SFINCS DKES-like" databases; the README calls them DKES. That is a minor wording point.
- **Bozhenkov et al. 2020, NF 60 066011.** Opened. Confirms the gas-shot 70 % and the transient post-pellet
  +30 % lasting about two confinement times. The README's use is fair, and the track itself says the base is
  transient.
- **Grulke et al., W7-X high-performance overview (FEC 2025 / NF 66 2026).** Opened. Confirms 1.12e20 keV s m^-3
  for about 2 s and the critical-gradient picture.
- **IPP press release (2025 record).** Opened. It gives the 43 s and 1.8 GJ long-pulse records but no numeric triple
  product. The README footnote is labelled "triple-product record", so the number has to come from Grulke. That
  is acceptable, since both are cited.
- **Yamada et al. 2005 (ISS04).** The page opened; the formula is an image there. The exponents in the README and
  in `src/physics.py` match Stellaris Eq. A.7, which quotes ISS04.
- **Lion et al., Stellaris (KIT repository PDF).** Opened. Point A values (Table 5) and the f_ren 1.0, f_alpha
  0.95 and tau*/tau_E 8 assumptions (Table 4) match the README.

## 6. Minor issues

- README line 96 says the default is "h_edge = 0", but `src/transport.py` line 80 has `h_edge: float = 2.0`, and the
  calibrated runs use 2.0. This is a documentation error only.
- `checks.json` `one_over_nu_scaling`: 3.54 against 4, rel -0.115, against a tolerance of 0.12. The tolerance is
  just wide enough to pass.
- The Bosch-Hale check values in `src/checks.py` are written as "from memory". My own Bosch-Hale implementation in
  `review/recompute.py` agrees with the track's to within 0.3 % in P_fus, so the reactivity is right.
- The builder's summary says checks include an energy balance; none exists (see section 2). Adding one, in which
  edge-conducted power equals sources minus radiation, would have caught the bug at once.
- The adverse corner and house loads were checked:
  - `src/ledger.py` passes the r2 adverse corner to `reactor/plant.py` unmodified, with house loads held at design.
  - Cryo, pumping, tritium and site loads are scaled by geometry and are not zero.
  - No parameter was set to close the ledger: C_ADV is fixed by the W7-X gas shot at f 0.60, not tuned per row.
- Neutron wall load of 5.7-6.3 MW/m² at the smallest concept-2 machine. The lab's gate does not test it, but it is
  a real engineering limit, and the track flags it.

## 7. What the track should do

1. Change `pe_nx = pe + pei` to `pe_nx = pe` in `src/transport.py`.
2. Add an energy-balance check to `checks.py`: conducted power at the edge equals P_aux + P_alpha - P_rad, to
   within 1 %.
3. Rerun everything.
4. Restate concept 2 as conditional survival with f 1.05-1.07. It is not promoted only because the steady
   peaking is assumed.
5. Fix the NTSS root pairing in the benchmark table.
6. Fix the arXiv title.
