# Progress, r3 sfs-long-column

## Done
- First attempt wrote the model and scan scripts and one run of each. Second attempt read all of it, found no physics error, and confirmed `trueclamp_r2_original.py` and the stage A snapshot are byte-identical to round 2.
- Benchmark (`src/bench.py`, `src/analyze.py`): reproduces the r2 reviewer's floor-enforced points and the 5 m grid values to about 1 %.
- `src/states.py` (new): where measured shots sit on the adiabat axis, end-flow basis, blanket multiplier, FuZE-3 adiabat held 1 or 10 us, garage-scale D-D shot, most favourable corner. Writes `results/states.*`.
- `run.sh` now covers every script (bench, scan, analyze, layers, edge, kscan, taus, durations, states).
- Hand-over note corrected: "near 0.7 at 8 m" is the pulse-level Q of the 2024-measured adiabat (`meas`); "about 0.05" is the plant-level Q of that same 0.5 MA, 1 us point, not a long-pulse row.

- Third attempt: `states.py` had been extended (favourable corner, absolute-220 km/s by K, flow shear, yield exponent) after its last run, so README placeholders @@V48 @@S48 @@FAV @@V220K @@EXP were unfilled. Full `bash run.sh` restarted (log in scratch runsh3.log); results of attempt 2 kept in scratch results_before3/.
- New `src/crosscheck.py` (in run.sh, writes `results/crosscheck.json`): the round-2 code (snapshot) and this model both give 1.215 (6 MA, 4 m, 10 us) and 1.830 (6 MA, 7 m, 20 us) on r2 settings (f_end 0.2, r 0.6). Difference to this track's verdict is the end flow: at f_end 0.51 they drop to 0.94 and 1.33 (r 0.8); plant Q_eng 0.52 (-1531 MWe) and 0.78 (-1241). With f_end 0.2 and r 0.8 the 7 m, 20 us point reaches plant 1.44 (+100 MWe).
- Attempt 3, rerun: bench, scan, analyze, layers, edge, kscan, taus and states rerun; every csv identical to attempt 2 (bench.json gained the FuZE-Q values). Placeholders @@V48 (0.081), @@S48 (0.033), @@EXP (7.7) and @@V220K filled.
- Finding from states.json `favourable`: at the FuZE-3 adiabat (K 0.129), 10 us flat top, driver 0.9 and r 0.9, the plant-best design moves to 10 m, 2 MA, 32 keV and gives nominal 3.14 (+100 MWe), adverse 1.17 (+22). Probe: at lab conventions (driver 0.5, r 0.8) that design gives 2.07 (+100) / 1.18 (+31); the adverse corner barely drops because the column is self-heated (E_make 0) and with reactivity x0.3 it stays more compressed and burns about the same energy. So the adverse numbers in the verdict table, taken at the nominal-best design, understate the best adverse. New `src/advbest.py` (results/advbest.*) scans every valid design for nominal-best, adverse-best and gate-passing designs at lab conventions. Run under heavy; add to run.sh after run.sh finishes (do not edit run.sh while it runs).

- Attempt 3, finished: run.sh completed (states.json gained only the added `favourable` and yield-exponent blocks; crosscheck 1.215 / 1.830 reproduced). `src/advbest.py` revised (adverse run also held to 3 MV; driver-0.9/r-0.9 variant) and run; it is now in run.sh before crosscheck. Result: at lab conventions no design on any adiabat reaches nominal 3 (best 2.89 / 1.22 adverse, anchor, 220 km/s, 30 us). Gate passed only with driver 0.9 and r 0.9 on low adiabats (FuZE-3 5e24: 3.00 / 1.28 at 10 m, 2 MA, 10 us; anchor 3.02 / 1.27 at 30 us). The 3.14 / 1.17 cell fails the 3 MV cut on its adverse run (3.11 MV). README 5.3 table and text, verdict bullets, section 8 and 9 updated. No placeholders left.

## Verdict so far (final)
- Kill rule not met (anchor adiabat pulse 3.43 at r 0.8). Promote rule not met at the 0.51 v_A end flow (pulse 1.14 on K=1); crossed on paper only with absolute 220 km/s (1.55 pulse, plant 1.64 / 0.36), rejected because 220 km/s is 0.08 v_A at 48 keV. Survives, only through the low adiabat.
- On the 2024-measured adiabat (K 4.0): pulse 0.55-0.82, plant 0.27 (-3459) / 0.16 (-4700). Killed there.
- No adiabat passes the lab gate at lab conventions (advbest: 0 designs with nominal >= 3).

## Next
- Nothing left in this track. Next physics step: 2-D extended-MHD run of a FuZE-3-like pulse, or a published FuZE-3 K(t) history over >= 10 us at MA current.
