# Progress log, track qi-stellarator (round 3)

## State (attempt 3)
Done, with the command that makes each result:
- `python src/checks.py` -> results/checks.json: sigma-v, p_ei, Stix and 1/nu checks all pass.
- `python src/bench_ntss.py` -> results/bench_ntss.json: our DKES-table D11 and ambipolar E_r against the published NTSS converged profiles (Zenodo 11302192, Lascas Neto et al. 2024). D11 ratio 0.78-1.2 (vacuum ions up to 1.49 at r/a 0.2). E_r ion and electron roots reproduced.
- `python src/bench_ntss_solver.py` -> results/bench_ntss_solver.json: full solver against the NTSS burning runs. onlyQI W 538 vs 531 MJ, P_alpha 339 vs 338 MW. finiteb and vacuum match on the ion root (W within 3-5%). The electron root runs away to a hotter branch, so thermal multiplicity.
- `python src/w7x.py` -> results/w7x.json: W7-X calibration. gBg model with C_an 4.58 fits the gas shot (f_ren 0.70) and underpredicts the pellet shots (0.97 vs ~1.3). The powerlaw model fits the record but degrades as P^-0.85.

Open items:
- reactor scan (src/reactor.py)
- ledger on plant.py conventions (src/ledger.py)
- run.sh, README.md
- citations via WebFetch
- eps_eff of W7-X: 0.009 is assumed. Either cite it or finish eps_eff_desc.py.

## Attempt 4 (resumed after a context cut)
- transport.solve has `collapse_stop`: a run whose Te falls below 0.05 keV inside rho 0.9 stops and is flagged `collapsed`. reactor.run_case marks `ok = converged and not collapsed`.
- reactor.py now runs in chunks: `reactor.py OUT full scan|size I N` writes OUT/parts/, and `reactor.py OUT full merge` joins them. `src/run_chunks.sh ../results 6 10` runs each chunk as one `heavy --quick` step.
- Single-case tests (gas-cal model, Stellaris density shape, <n> 3.17e20, T_edge 0.2 keV, central ECRH):
  - P_aux 0-50 MW: radiative collapse.
  - P_aux 300 MW: beta 1.81 %, f_ren_net 0.81.
  - P_aux 600 MW: beta 2.47 %, f_ren_net 0.77.
  - P_aux 1000 MW: beta 2.95 %, f_ren_net 0.755.
  - So reactor beta needs about 850 MW of aux, at f_ren_net about 0.76: below the 0.9 kill line for the W7-X turbulence-dominated calibration.
- Pellet-solved density (gas-cal, P_aux 500 MW): f_ren_net 0.70, beta 1.87 %, density flat (peaking 1.11).
- Launched the full scan (606 cases) and size scan (216 Sudo-density machines with adverse reruns) through src/run_chunks.sh. Log: scratch logs/scan.log.
- The DESC eps_eff job is still waiting in the heavy queue.
Next: src/ledger.py (f_ren at beta 2.76 %, power degradation, plant.py Q_eng), run.sh, README, citations.

## Attempt 5 (resumed after a second context cut)
- run.sh written: checks, NTSS benchmarks, W7-X calibration, optional DESC eps_eff (EPS=1), chunked scans, ledger. It uses repo-relative paths only.
- src/ledger.py now has:
  - a beta validity cap of 5 %. Cases above it never pass.
  - NOT_VERDICT for 'gas-cal local gB' (W7-X power degradation P^-0.31, runs to beta 20 %) and 'gas-cal powerlaw' (a W7-X fit, not size-transferable).
  - sens_at_beta.csv: one input at a time around gas-cal.
  - peaked_at_beta.csv: the prescribed post-pellet density shape at lower <n>.
- src/reactor.py has a new group `peak` (plan_peaked, 108 cases): the W7-X post-pellet density shape at <n> 1.8/2.2/2.6e20, so beta crosses 2.76 %. gas-cal also runs at C_ADV for the adverse corner. Run it with `reactor.py ../results full peak I 3` (scratch logs/peak.log).
- Citations opened: IPP press release on the 2025 record; Yamada 2005 (ISS04) on iopscience; Lion 2025 Stellaris (KIT repository PDF); Grulke NF 66 (2026) on the ORNL page; Bozhenkov 2020 (doi via search, text from a local copy).
- Interim results from 4 of the 6 scan chunks (UNVERIFIED until the merge):
  - gas-cal (W7-X turbulence-calibrated): f_ren_net at beta 2.76 % is 0.74-0.79 for every density shape the model can make (flat, Stellaris alpha_n 0.35, pellet-solved). It needs 500-1000 MW of aux; Q_eng 0.4-1.0. KILL line.
  - pellet-cal (the upper bracket, calibrated on the W7-X post-pellet shots): f_ren 0.90-1.0, aux 240-520 MW, Q_eng 0.7-1.4.
  - neoclassical transport (f_neo 0 to 2) and the E_r root have no effect at reactor scale: turbulence dominates.
  - The sensitivities that do matter are c_ei 0.5 (f 0.98), mu_mass -0.5 (0.91) and a prescribed peaked density (0.96 at beta 3.6 %).
  - Ions run cold: Ti/Te 0.5-0.75. Electron heating (ECRH plus alphas) and chi_i = chi_e cause it. Stellaris assumed 0.95.

## Attempt 6 (resumed after a third context cut)
- src/eps_eff_desc.py fixed for DESC 0.17.4 (the `EffectiveRipple` objective; `eq.compute("effective ripple", X=..)` is refused). Result results/eps_eff_w7x.json: DESC example W7-X standard configuration eps_eff = 0.0066/0.0061/0.0054/0.0065 at rho 0.2/0.4/0.6/0.8.
- src/eps_sens.py -> results/eps_sens.json: W7-X recalibration with eps_eff 0.0061/0.009/0.018. C_an moves < 1 %, the pellet-shot prediction moves < 0.2 %. The assumed 0.009 stays (neo share at mid-radius 0.03 on the gas shot).
- Peak group done (parts/peak_000-002): the prescribed W7-X post-pellet density shape (a/L_n(0.6) 1.73, peaking 1.9). gas-cal f_ren_net 0.95-0.99, gas-cal adverse (C_ADV) 0.82-0.87, pellet-cal 1.19-1.23, gBg 0.8 1.06-1.09.
- New group `szpk` in src/reactor.py: peaked density, size scan (gas-cal and pellet-cal x B 9/11 x R 8-18 x P_aux 0/50/100/200), n_avg found by `beta_density` so <beta> = 2.76 % (log-secant), Sudo limit checked (line average), not imposed. Adverse plasma rerun at the same machine, density and heating. First version (Sudo density) gave beta 5-13 % and P_fus 9-38 GW: dropped.
  - P_aux 0 small machines: there is no burning branch at beta 2.76 % (thermal bistability), so the iteration lands on a high-beta ignited branch: flagged beta_on_target False, invalid above beta 5 %.
  - Adverse plasma at the same density and heating mostly collapses for P_aux 0 below R 15 m.
- src/ledger.py: size rows now carry sudo_ok, beta_on_target, Gamma_n (report only), passes_sudo; outputs smallest/cheapest passing (with and without the Sudo limit) and best_Q_eng_size_scans.
- run.sh: adds eps_sens, the peak and szpk chunks before run_chunks.sh (which merges all groups).

## Attempt 7 (final write-up)

- Added `src/verdict.py`. It reads results/ledger.json and results/ledger_size.csv and writes results/verdict.json. It runs as the last step of `run.sh`.
- Wrote README.md: verdict, method, benchmark, results, caveats, sources.
- Checked the README sensitivity table against results/sens_at_beta.csv. Added the DKES-table swap row: with the QI_Er finite-beta and vacuum tables (1/nu D11 about 100 times onlyQI) the plasma never reaches beta 2.76 % (max 1.8 %). The verdicts therefore assume that Stellaris has an effective ripple at the onlyQI level.
- Verdicts (from results/verdict.json):
  1. Gas-cal, self-made density: **killed**. f_ren_net 0.71-0.81 at beta 2.76 %. Q_eng 0.37-1.23 (-1647 to +255 MWe). No size-scan row passes.
  2. Gas-cal, W7-X post-pellet peaked density held steady: **survives**. f 0.95-0.97 at the Stellaris machine. Smallest passing machine: R 12.74 m, B 11 T, P_aux 100 MW, f 0.908, Q 3.74 (2052 MWe), adverse 2.33 (830 MWe), $19.8B. Cheapest: R 15 m, B 9 T, Q 3.15 (1493 MWe), adverse 1.53 (306 MWe), $18.5B.
  3. Pellet-cal (transient W7-X f 1.3 as the base): **survives, not promoted**. Smallest passing machine: R 10 m, B 11 T, P_aux 50 MW, f 1.19, Q 3.49 (961 MWe), adverse 2.17 (390 MWe), $11.9B.
- Next: a reactor pellet-penetration and pinch model, a gyrokinetic ITG/TEM check (c_ei, isotope, the F(a/L_n) switch), and the Stellaris-boundary eps_eff.

## Attempt 8 (response to REVIEW.md)
- Fixed the e-i exchange bug in src/transport.py: `pe_nx = pe + pei` became `pe_nx = pe`, so the exchange that heats the ions now comes out of the electrons. Every solve now records its power balance (P_cond_e, P_cond_i, P_src_net, P_exch, balance_rel), and so does every reactor row (src/reactor.py keys).
- src/checks.py: added global power-balance checks (W7-X gas shot: conducted against net sources, and ion flux against exchange; reactor peaked case). The marginal 1/nu check is replaced by a deep-1/nu check (ratio 3.996 against 4, tol 0.02) plus a plateau-bent check at 3 keV. Every check passes in scratch.
- src/bench_ntss_solver.py: NTSS's own root is read from its E_r (onlyQI ion, QI_Er core electron) and a `matched_root` block compares each case with the solver run on the same root. Scratch run: onlyQI ion W 503 vs 531 (-5 %). QI_Er finite-beta electron 537 vs 469 (+14 %). QI_Er vacuum electron 930 vs 430 (2.2x, fails).
- Saved the pre-fix results to scratch (old_results). Started the full `sh run.sh` in the background (log in scratch run.log).
- Next: wait for the run, read verdict.json, rewrite the README tables and add a "Response to review" section.
- Rerun progress: checks, bench_ntss, bench_ntss_solver, w7x, the peak and szpk chunks are done with the fixed code. New C_an: gas-cal 2.498, pellet-cal 1.141 (results/w7x.json). C_ADV = 3.769/2.498 = 1.509. NTSS matched-root (results/bench_ntss_solver.json `matched_root`): onlyQI ion W 503 vs 531, QI_Er finite-beta electron 537 vs 469, QI_Er vacuum electron 930 vs 430. Every solve's power balance is within 1e-4.
- src/checks.py: the Bosch-Hale references are now UWFDM-1268 Table 6 (opened; its code lists the same coefficients as physics.py). src/verdict.py now adds the f >= 1.0 counts and the global power balance over every converged reactor solve.

## Attempt 9 (response to review, final)

Done:
- Checked `src/cei_recal.py` output (`results/cei_recal.json`): C_an 3.504 / 2.498 / 1.616 for c_ei 0.5 / 1 / 2;
  concept-1 best f 0.854 once refitted. The old c_ei 0.5 row (0.930) is withdrawn as an artefact.
- README.md rewritten in full with post-fix numbers and a "Response to review" section (5 issues, citation
  items, extra corrections: He 10 %, house-load label, Ti/Te caveat, reviewer scripts' assert).
- Power balance over 790 converged reactor solves: max 2.0 %; 38 runaways clamped at 80 keV excluded (none
  brackets a beta-2.76 % interpolation).

Verdicts (all from `sh run.sh` -> results/verdict.json):
- C1 killed: f 0.714-0.882 at beta 2.76 %; nominal 0.44-2.56 (-1380 to +940 MWe); size-scan best 12.74/11/200
  1.33 (+218) / 0.47 (-364), $13.4B. Weakest: isotope exponent (mu -0.5 gives 0.86-0.97).
- C2 survives (meets promote numbers, held for transient density basis): f 1.047-1.088, 15 passes.
  12.74/11/100: 3.60 (+1858) / 2.42 (+902), $19.0B. Cheapest 15/9/50: 3.60 (+1502) / 1.56 (+232), $18.0B.
- C3 survives: f 1.386-1.435; 10/11/50: 3.34 (+861) / 2.25 (+422), $11.4B.

Next: reactor pellet-penetration and pinch model for steady a/L_n ~1.7 (decides C2); gyrokinetic D-T isotope
exponent and F switch; Stellaris-boundary eps_eff; QI_Er electron-root discrepancy against NTSS.
