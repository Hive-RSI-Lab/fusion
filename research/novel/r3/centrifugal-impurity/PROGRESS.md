# PROGRESS (centrifugal-impurity)
- Round-2 code copied into code/ and checked identical; MCTrans-r3 binary = r2 + code/patch_r3.py (code/build_r3.sh).
- code/transport.py: multi-species classical viscosity/conduction, reproduces 4 Braginskii numbers unfitted. KEY: MCTrans++ leaves impurities out of ion viscosity (drive) -> about Z_eff^1.35 more drive.
- code/mixpoint.py: self-consistent point (ash, dilution, radiation). At the r2 best point (3 MV): O at Z_eff 3 falls from Q_p 3.5 to 1.2; clean + own He ash 4.9.
- code/scan.py: grids per variant -> results/scan_*.csv.gz.
- code/optimise.py optimum -> results/optimum.json (best Q_p per variant, Nelder-Mead over s, w, R_m; B_max 25 T):
  floor 3 MV 5.96 | trace (CNO 0.1% each) 5.90 | tmx (CNO 0.4% each) 4.22 | psp2 (Z_eff 2.4) 2.49 | 5 MV: floor 10.7, trace 10.0, tmx 7.29, psp2 4.43.
- code/profiles.py -> results/profiles.json (done, 2026-12-15 23:30 EST; `heavy --quick timeout 280 python3 profiles.py`, about 1 min).
  Benchmarks pass (Kolmes 2025 axial limits, Kolmes 2018 radial thresholds).
  AXIAL: impurities strongly expelled from the throat (C at the mirror 1.6e-8 of midplane, W 1e-144): all impurity content sits at the midplane.
  RADIAL: steady core/edge depends on n vs T profile shape: T as peaked as n (fn=fT) -> O x5-30, W grows without limit (no sink, linear in time,
  about 10 x c_edge per tau_i); T more peaked than n (fn 0.3, fT 0.1) -> screened, core/edge 0.005-0.07. Classical D about 1.5-2.8e-5 m^2/s.
- code/optimise.py critical: KILLED unstarted (2026-12-15 23:50): one point costs 2-9 s under load, the multi-start bisection needs ~10 h.
  Replaced by code/critgrid.py (fixed-geometry bisection + 20-step local re-optimisation; ~3 min/job, run in 4-job heavy --quick batches;
  appends results/critgrid.jsonl, `python3 critgrid.py collect` -> results/critical.json).
- mixpoint.py fix (2026-12-15 23:50): limit-cycle acceptance after 20 passes (T frozen at MCTrans print precision, c_He flipping <1%).
  Before it, W 3e-6 on the TMX optimum was thrown away as 'unsolved'. Fixed-geometry W on TMX optimum: 0 -> 4.22, 3e-6 -> 4.20, 1e-5 -> 4.13, 3e-5 -> 3.99.
- code/sources.py -> results/sources.json (done 23:48; run with OMP_NUM_THREADS=1, ~1 min; multithreaded BLAS under load timed out).
  bench_diffusion 0.25% vs w^2/12D. Central-knob channels at 3 MV tmx point: CX flux 2.6e16/s per 20 m at 144 keV; W yield 6.2e-4;
  S_W(outer wall) 1.4e13/s; end plates 8.9e11/s (f_reach 1.8e-3); hBN insulator B,N 5.5e9/s each.
  tau_z/tau_i: screened shape (0.3,0.1) W 0.42 (outer) 1.28 (vol); unscreened (0.3,0.3) W unbounded (content grows S t);
  D_an = 10 x classical: W 0.17-2.2. Contents: W wall low knobs 1.7e-6; central (unscreened) unbounded -> 7.5e-4 after 1 h.
  Neutral scan: CX drag alone drops Q_p 4.22 -> 2.71 at 3 x MCTrans n0, 1.21 at 10 x.
- critgrid done for 12/17 jobs (results/critical.json via `python3 critgrid.py collect`), c_crit where re-optimised Q_p = 4:
  on TMX floor at 3 MV: W 2.78e-5, Fe 1.54e-4, Ar 2.87e-4; on clean floor 3 MV: CNO 3.55e-3 each (low: full optimum at 4e-3 gives 4.22), O 9.3e-3, Ar 2.1e-3, W 2.2e-4, Fe >= 2.7e-4;
  5 MV: floor CNO 1.0e-2, floor W 6.8e-4, tmx W 4.2e-4, tmx Fe 2.05e-3. Remaining batch: floor|3|C,B,Al floor|5|Fe,Ar.
- code/realmix.py (46 realistic mixes from sources.json, MCTrans++ at the TMX-optimum geometry + 20-step local re-optimisation) running in
  4-job heavy --quick batches; appends results/realmix.jsonl; `python3 realmix.py collect` -> results/realmix.json.
- code/report.py written (2026-12-16 00:00): linear-in-L plant ledger in two conventions ('ledger' = round 2, 'plant' = plant.py loads
  0.0076 P_fus + 0.0535 P_th + p_L per metre), P_fix 3 MW; nominal (nom, eta_dc 0.6) and adverse (pess, eta_dc 0.48, same loads).
  CORRECTION to the earlier plant line: round 2 and my first ledger pass picked the plant with the smallest FUSION POWER (km columns, ~kW/m).
  The SHORTEST column with Q_eng = 1 is a dense point: floor 3 MV 8-10 m (Q_p ~2, P_fus 13 MW), but its Q_eng never exceeds ~1.5-2.5 for any length.
  With Q_p >= 4 required: floor 3 MV 123 m (P_fus 10 MW, net 3 MWe at 2L*), trace 496 m, tmx: no grid point with Q_p >= 4 at all.
  Lab gate nominal Q_eng >= 3: not reached at 3 MV by any mix at any length (long-column limit: floor 2.53, trace 2.31, tmx 1.79 ledger convention).
- run.sh written (scans/optimum behind RUN_SCANS=1).
- NEXT: wait for realmix + critgrid, collect, `python3 report.py`, README.md, final summary.
- VERDICT SO FAR: KILLED at 3 MV: TMX floor alone 4.22 (5% margin), W central wall + screened transport takes it below 4 (c_W 4.4e-5 > c_crit 2.8e-5);
  PSP-2 Z_eff 2.4 gives 2.49; no realistic-mix point is both Q_p >= 4 and a short plant; nominal Q_eng never reaches 3 at 3 MV.
- 2026-12-16 00:20 EST: critgrid 17/17 collected (critical.json). realmix 46/46 collected (realmix.json).
  mixpoint.py guard: a partial MCTrans print (missing P_drive_par_code etc.) now counts as 'no solution' (two 5 MV graphite unscreened jobs crashed with KeyError; rerun ok: 2.61, 7.30). Changes only cases that crashed before.
- report.py fix (00:26): 'plant' convention double counted the insulator leakage heat in the per-metre thermal load (only matters in the adverse corner, P_ins 0.46 MW). Rerun: results/report.json, results/report_digest.txt.
- Realistic-mix points sit at the Q_p-optimal geometry: n_e 1.2e18 m^-3, P_fus 1.6 kW/m, so their own L* is km (Q_eng 0.06 at 200 m). Plant numbers for the verdict come from the scans (plants_scan, upper bounds).
- FINAL VERDICT: KILLED. 3 MV realistic central mix (W electrodes/wall, TMX light floor, screened): Q_p 3.87; central variants 3.87-4.21; PSP-2 2.44; unscreened collapses.
  Gate: nominal Q_eng >= 3 never reached at 3 MV (long-column limit tmx 1.79 ledger / 1.35 plant pL500); 5 MV tmx 2.76/2.25 ledger.
- NEXT: README.md, final summary.
- 2026-12-16 00:31 README.md written (verdict, method, benchmarks, results, sources, what would change it); run.sh now writes results/report_digest.txt. Track complete.
