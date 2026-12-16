# PROGRESS (track pjmif, round 3)

Second attempt (2026-12-15). The first attempt left code and a failed 1-D calibration; nobody reviewed it.

- [x] Read LH17, Shih 2018, Samulyak 2015, LaJoie 2024, round-2 README/REVIEW, plant.md.
- Key reading result: LH17 itself (Sec. III C) says a 5 m first wall, Mach 63 xenon liner at 1 eV spreads to about 15 cm
  before it meets the target, while the gain of 22 needs a 1 cm liner; 2 cm liner gives gain 0.10 (Table III).
- [ ] Fix the 1-D model (why the tau0 calibration fails), benchmark on LH17 Table II/III.
- [ ] Merging benchmark, jet scans, target compression with measured asymmetry, Q_eng, jet count, rep rate, gun life.

State 2026-12-15 evening
- [x] `src/lh17.cpp` (own 1-D LH17 model) replaces the failed tau0 calibration. With one fitted factor (end loss x0.5, fend=0.0025) it gives rms ln(gain) 0.38 over LH17 Table II/III (2a 17.1 vs 22). `src/bench_lh17.py`.
- [x] First attempt's Athena++ cone runs: arriving ram/impulse rms 45-65 % for N 36-400, liner 30-90 cm thick at the target.
- [ ] `src/jet3d.cpp` (own 3-D one-sector moving-mesh code): merging, then target compression. Compiles; mesh control being fixed.
- [ ] benchmarks: Samulyak 90 jets, Yates density jumps, Athena cone. Then scans, Q_eng ledger, README, run.sh.

State 2026-12-15 night (third attempt)
- Read reactor/plant.md + plant.py: PJMIF ledger must carry tritium plant (0.0076 MWe/MW_fus), site (70.6 MWe x size^2 scaling),
  cooling water/BOP (0.0435 x P_th), coolant pumps (0.01 x P_th); heating -> gun bank at wall-plug.
- Samulyak 2015 (arXiv:1512.01518) benchmark numbers: 90 Ar jets, 100 km/s, M60, R 137.2-162.7 cm; target-free self-implosion
  stagnation pressure ~50x lower in 3-D than 1-D; with target, average target pressure 7.5e4 bar (90 jets) vs 6.3e6 bar (1-D).
- jet3d and lh17 recompiled into scratch (g++ -O3 -march=native -fopenmp).

State 2026-12-15 23:30 (fourth attempt, after context compaction)
- Convergence of the nominal cell case (N150 jets, fr 0.6, jet3d, scratch runs c150/cv_nt10/cv_nt16):
  nt6 nr80 rms_q 1.694; nt10 nr160 1.693; nt16 nr160 1.690 (rms_cell 5.8/9.7/13.6 not converged, the quadrant
  rms is). f_far 0.98: 98% of the impulse goes through the far (4-jet junction) quadrant. KE_frac 0.93, 10-90% thickness ~41 cm.
  -> jet-scale ram-pressure asymmetry ~170%, far above the 10% kill line. To be re-made by `runs.py conv`.
- lh17 benchmark (results/bench_lh17.json): rms ln(gain) 1.18 at fend 0.005, 0.38 at fend 0.0025 (2a: 17.1 vs 22).
- Gain vs liner thickness at 18.19 g Xe (results/gain_thickness.json): 0.5 cm 45; 1 cm 17; 1.5 cm 0.27; 2 cm 0.075; 3 cm 0.011; 5 cm 5e-4.
- Gain on jet3d 1-D-averaged profiles (results/gain_profiles.json): nominal M28.7 47 cm -> ~0; M63 <=1e-6; M200 <=6e-3
  (one M200 L30 chirp0.3 case gives 51 at "0.1 cm": suspicious, not used).
- Literature: PLX 2024 (arXiv 2401.11066) uniformity is qualitative only; HyperJet final report (OSTI 1808879) measured
  shot-to-shot 5.8% velocity and 12% mass variance [M]; with Rw 5 m this gives arrival radius spread sigma_r = Rw sigma_v/v ~ 29 cm.
  Gun/electrode life ~20 million shots (~7 months at 1 Hz) [X: APS DPP 2017 UP11.123 abstract via search snippet;
  openaccessgovernment.org article]. 1 Hz rep rate [X LH17 eq. 49]. World Xe ~12 million L/yr ~70 t/yr [M USGS MCS 2026 via search].
- Jobs queued (heavy, load ~65): job_merge.log (runs.py conv merge), job_target.log (runs.py target target1d),
  job_bench.log (runs.py bench_sam bench_yates). Commands: `JTIMEOUT=... NPAR=4 NTH=1 heavy timeout 14400 python src/runs.py <groups>`.
- Next: src/qeng.py (ledger with house loads), run.sh, README.md; fold target/merge results when they land.

State 2026-12-15 23:50 (fourth attempt, continued)
- [x] `src/qeng.py` -> results/qeng.json: lab ledger (house loads at G 22 design: pump 7.4, tritium 4.6, site 31.8 + 32.2, Xe 1 MWe).
  Round-2 numbers reproduce exactly (G23.5, eta 0.5 -> 3.947). Reference ideal 1 cm liner G 22: Q_eng 2.22 (+163 MWe) nominal,
  0.21 (-158 MWe) adverse -> fails the lab gate (>=3) even before merging. As delivered (47 cm liner): 0.10 (-120 MWe).
  Measured 5.8 % velocity jitter -> sigma_r 29 cm -> 0.10. Q_eng=1 needs sigma_v/v <= 2.7e-4 (200x better than measured).
  G needed: Q1 9.3, Q3 30.2 (> 22), adverse Q1 15.6.
- [x] `run.sh` (one command; `./run.sh quick` skips the jet3d runs and only re-makes the post-processing).
- [x] `src/bench_report.py` -> results/bench_jet3d.json (Samulyak 50x/80x, Yates Table I, LH17).
- Old scratch Samulyak test (b1d/bcell/bcone, low res): P_peak(1-D)/P_peak(90 jets cell) = 10.75/6.83 = 1.6, cone 1.13,
  vs published ~50: jet3d is optimistic about jet merging (asymmetries it reports are lower bounds). Re-made by `runs.py bench_sam`.
- Heavy queue blocked (load > 60). Added `runs.py mergeq` (same jet-count scan at nt6 nr80, converged per conv table) and
  scratch driver mergeq.sh running it chunk by chunk through quick lanes -> results/mergeq.json. qeng.py uses merge.json
  where present, else mergeq.json. Quick test N600 fr0.6 nt6 nr80: rms_q 1.07, f_far 0.03 (impulse on the jet axis).
- Target runs do not fit quick lanes (low-res uniform target reaches CR ~10 at 0.72 us in 280 s); need the plain heavy job.

State 2026-12-16 00:05 (fourth attempt, after second compaction)
- run.sh: heavy stages via hv() (falls back to plain timeout when heavy is absent); stages shell conv / mergeq mergeq2 /
  target targetlo target1d / bench_sam bench_yates, then lh17_runs.py, bench_report.py, qeng.py.
- runs.py: new groups mergeq2 (N2400/N4800, nt10 resolution checks at N600/N1200, L3/L30, adiabatic gamma 1.67/1.2)
  and targetlo (measured N150 pattern shape scaled to 0.5/1/2 % areal-mass rms).
- qeng.py: jet count now read straight off the scan (min rms_q over fr per N; no power-law fit), stagnation threshold
  from target.json (+targetlo.json), verdict block with kill reasons.
- Jet-count scan (nt6 nr80, rms_q = 2x2-quadrant impulse rms, best fr per N): N36 1.66, N90 1.66, N150 1.66, N300 1.26,
  N600 0.73, N1200 0.17, N2400 0.17, N4800 0.30. No case below 0.10 up to 4800 jets.
- Target (N150 pattern, ideal 1 cm liner seeded with areal-mass rms): seed 0.05 -> fuel rms at stagnation 0.36, Yn 1.0e19;
  0.10 -> 0.31, 6.3e18; 0.20 -> 0.29, 4.4e18. Delivered pattern (rms 5.75) -> CR 7.4, Yn 7.2e15.
- bench_sam: uniform 1-D Ppk 10.8 Mbar vs 90-jet cell nt10 6.78 Mbar: ratio 1.6 vs published ~50 -> jet3d optimistic.
- Running: target uniform + rms0.500 + target1d (job_target.log), targetlo (queued), tail.sh (extras + conv), benchq.
- Verdict so far: KILLED (asymmetry >= 0.17 at arrival for every jet count scanned, >= 0.29 at stagnation).

State 2026-12-16 00:20 (fourth attempt, after third compaction)
- README.md written: verdict first (KILLED), method, benchmarks, results tables, sources, what would change it. All
  tables were checked against results/*.json in this step.
- runs.py stores case args with scratch paths written as $PJMIF_SCRATCH (no machine paths in results/).
- qeng.py gives Q_eng and net MWe per target case. Gun life is cited to the Open Access Government article (20 M shots,
  about 7 months) [X], and Xe to the USGS MCS 2026 sheet (12 million L/yr, about 70 t/yr) [M]. Both pages were opened.
- Landed: mergeq complete (M200_N600 rms_q 1.69, FWHM 8.1 cm); mergeq2 complete (adiab_g1.67_N600 0.79, FWHM 23).
  Uniform target Yn 5.36e19, CR 9.5; 1-D 4.70e19, CR 9.2. Seed 0.5 -> stag rms 0.27, YOC 0.042.
  qeng: 35 merging cases, 1 below 0.10 (M14_N600, 103 cm thick). C ideal 2.22 (+163) / 0.21 (-158); measured 0.103
  (-120) / 0.069 (-187).
- bench_sam jets90_cell_nt20 timed out in the queue (only nt10 and cone stand).
- Still running or queued: bench_yates (benchq.sh, quick lane), conv (tail.sh), targetlo (long lane, queued).
  When they land: `PJMIF_SCRATCH=... python src/qeng.py; python src/bench_report.py` (or `./run.sh quick`), then
  refresh README 3.5 (Yates status) and the conv numbers.
- Verdict: KILLED. Arriving rms >= 0.17 at nominal Mach for every N up to 4800 (0.46 at N1200 on the finer grid). The only
  uniform case is 103 cm thick. Fuel rms at stagnation is 0.27-0.40. Best measured Q_eng is 0.103 (-120 MWe).

## State 2026-12-16 00:50 (fourth attempt, final)
All jobs done; nothing running. `./run.sh quick` reran end to end (rc 0) after the last results landed.
- conv (`runs.py conv`, results/conv.json): N150 fr0.5 rms_q 1.683-1.685 at nt6/10/16 (nr160) and nt10 nr320, FWHM 40 cm; nt24 drops to 1.27 (f_far 0.80). Not fully converged, still 13x the kill line.
- bench_yates (results/bench_yates.json): Ar max/min jumps 1.45-6.13 vs PLX 4.2 +- 1.1 (6 of 9 within 2 sd); Xe 8.9-22.0 vs 6.6 +- 3.1. Summary in results/bench_jet3d.json.
- targetlo (`runs.py targetlo`, results/targetlo.json): seeds 0.005/0.01/0.02 give YOC 0.44/0.36/0.29, Q_eng nom 1.03/0.87/0.72 (net +4/-18/-38 MWe); stagnation rms 0.35/0.34/0.35 (saturated, partly numerical). Q_eng 1 needs an arriving pattern <= 0.5 % rms; no seed reaches 2.
- README sections Verdict, 4.2 and 5 updated with these.
Verdict: KILLED. Nominal Q_eng 0.103 (-120 MWe), adverse 0.069 (-187 MWe) with measured inputs; ideal 1 cm reference 2.22 (+163) / 0.21 (-158) fails the gate.
Next (for a successor, not needed for the verdict): a 3-D MHD+radiation merging run at N >= 1200, nt >= 24; or a PLX measurement of arriving-liner uniformity with >= 36 jets.
