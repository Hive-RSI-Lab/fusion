# Progress log (tandem-mirror, round 3)

- Started. Papers read so far: the two MINIMARS texts (OSTI 6072665, 5521261).
- MINIMARS anchor numbers [X]: P_fus 1219 MW, NB 7.76 MW, ECRH 31.8 MW (plug + mantle), phi_c 132 kV,
  phi_b -126 kV (relative to the central cell), phi_e 146 kV, choke 26 T, plug min field 1.98 T, 340 kV beams.
- Next: MARS, TMX-U, GAMMA-10 numbers; plug model in src/; benchmark; scans; README.
- Papers read (text in the author's scratch; URLs go in README): TMX-U (OSTI 6441174, 5003365, 5808168, 6986276), GAMMA-10
  (IAEA FEC2004 EX/9-6Rd; JPFR Series 4 (2001) 61), Hammir classical tandem (arXiv 2411.06644).
- Checked in page images: Cohen strong-ECRH relation (UCRL text 5808168 eq. 3):
  phi_c/Te = [(3 sqrt(pi)/4) (Rpb-1)/Rpb (np/nb*) exp{phi_b/(Te (Rmb-1))}]^(2/3) - ln(nc/nb*), nb* = nc exp(-phi_b/Te).
  GAMMA-10's 0.665 and 1.19 are the same formula with Rpb = 2, Rmb = 6.2.
- Plan: src/plug.py (1-D plug: potentials, sloshing ions, hot electrons, pumping, ECRH), src/bench.py, src/scan.py, run.sh.
- Second arm: classical tandem (no barrier) with the same ledger, as a comparison.
- BEST SOURCE: MINIMARS interim report UCID-20559 vol 1 (https://inis.iaea.org/records/44xmb-yqr86/files/17075114.pdf), Table 3-1, full
  point with the plug power split [X]: Pfus 1237, central 90 m, a 0.361, Bc 3.16, choke 24, end-cell midplane 2.40, outer mirror 8.98,
  Ti 26.7, Te 20.9, ni 3.82e20, beta 0.6; end cell 8 m, beta 0.332, phi_c 111, phi_b 132, phi_e 158, trapping current 157 A,
  passing density at barrier 6.34e18 m^-3, sloshing peak/midplane 2.0, hot e 212 keV, warm e at plug 222 keV; absorbed ECRH: plug 2.10,
  barrier 13.1, mantle 19.9 MW (both ends); NB absorbed 1.35 MW, trapping fraction 0.193; cold fuelling 644 A; Q 33.6; Qeng 5.68.
- Core.ac.uk (MARS summary) and OSTI refused downloads (403 / 429) on this run; left alone.

## Attempt 3 (review of attempts 1-2)
- Checked: the "1237 MW, Q_eng 5.68" point is the published MINIMARS Table 3-1 value, not a result of this code.
- results/bench (no .json suffix) = output of `python src/bench.py`. Model vs MINIMARS per channel is off by 0.3-5x, so
  per-channel calibration factors (hot 0.64, warm 4.9, nb 2.7, trap 0.29, axial 4.2) are used; flagged in README.
- GAMMA-10: Cohen relation matches their closed form (1.6%); Te needed for measured phi_c is 0.041 keV vs 0.043-0.052 measured.
- GAMMA-10 classical warm-electron plug loss is 1e-3 of injected ECRH -> plug power not set by classical loss.
- TMX-U west plug (UCRL-89286 Tab. III): hot-e loss 18-27 kW measured vs 1.8-4.3 kW classical model.
- (fixed) bench.py now writes results/bench.json; calibration hot 0.641, warm 4.90, nb 2.68, trap 0.294, ax 1.566, x_al 0.607.
- Next: src/scan.py + run.sh; anomaly factor F from experiments; kill metric; Q_eng scans; README.
- TMX-U hot electrons (UCRL-89286 text): authors' classical estimate tau = 0.35 tau_ee log R = 20 ms equals the diamagnetic
  decay time -> hot-electron loss is classical, F_hot ~ 1 [M]. Mean hot energy 48 keV. ECRH->hot-e efficiency 15-22% [M] (text re-read in attempt 4; 42% was a misreading), half to two-thirds of horn power accounted.
  My MC K-table gives 117-507 ms at that point (6-25x too long) -> absolute MC fails; use per-channel calibration to MINIMARS.
- design.py ran away with phi_b fixed at 132 (np/nc rises with Te). Fix: phi_b = RB*Te, RB scanned. At MINIMARS geometry
  RB 6.32 gives Pfus 832 MW, Q_eng 2.0 (rough ledger), RB 5 -> 1.31, RB 4 -> 0.67.
- MINIMARS drift-pump antenna: ~15 MW/plug absorbed (ANTENA code), x5 with flat profiles; not in Table 3-1 ECRH totals.
  ECRH cavity: <=5-6 passes, <5% transmission loss -> MINIMARS assumed ~95% absorption.

## Attempt 4
- src/design.py rewritten: physics(B_ch, L_c, B_c, RB, F, k_perp, ...) iterates central balance + plug; ledger() on r2 generic_ledger
  with mirror cryo/site loads (r2 tandem formulas), drift pump 30 MW x I_trap/157, mantle ECRH scaled, DEC eta_dc.
- MINIMARS geometry check (24 T, 90 m, 3.16 T): P_fus 1206 (1237), Te 20.8 (20.9), phi_c 112 (111), phi_b 132 (132), phi_e 158 (158),
  beta_p 0.336 (0.332), I_trap 156 (157), plug absorbed 16.5 (16.55), Q_p 33.1 (33.6). Lab ledger: Q_eng 1.83, P_net 278 MWe, L_tot 126 m
  (published Q_eng 5.68 is on MINIMARS's own ledger).
- Test points (t3, scratch): 25 T/60 m/3.16 T: P_fus 808, kill 1.46, Q_eng 1.51, net 142 MWe, L_tot 95 m.
  20 T/45 m: Q 1.05, kill 3.2. 25 T/30 m: Q 0.98, kill 3.1. 17 T/60 m and B_c 2.0: no ignited state.
- src/anomaly.py -> results/anomaly.json: our electron Pastukhov loss = 0.69 x GAMMA-10 consolidated formula (all x, both regimes).
  GAMMA-10 barrier depth phi_b/Te = 5-6 measured (RB, MINIMARS 6.32). GAMMA-10 injected/required 7-730. TMX-U F_hot ~1,
  injected/absorbed 4.5-6.7. k_perp measured <0.25 (GAMMA-10 sheared) to 2-20 (TMX-U).
- src/scan.py (full grid + Q_eng=1, 1.5 bisections) launched via heavy (queued); src/costs.py (costingfe python) after it.
- Next: run costs.py, run.sh, README, citations.

## Attempt 5 (this session)
- scan.py: SENS adds RB 5.5/6.0, F 3/5, k_perp 0.25-10; ledger cases nom_fec020 (TMX-U coupling 0.20) and nom_eta035 (r2 ECRH
  wall-plug); SENS sweep also on the barrier-2.4 T variant (17, 20 T). costs.py fixed for "_Bb2.4" keys (B_ch from ph).
- summary.py (new) -> results/verdict.json: best design under 100 m per choke, sensitivities, min kill ratio by RB, shortest
  machines with costs, rule checks, best-point power breakdown (recomputed with design.physics/ledger).
- VERDICT (README.md top):
  A. tandem < 100 m, 17-25 T: KILLED. 25 T/95.4 m Q_eng 1.51 (142 MWe), adverse 1.18 (60 MWe), kill 1.46 only at RB 6.32
     (MINIMARS). RB 6.0 (GAMMA-10 measured max): kill 2.06 (25 T), 2.33-2.43 (17-20 T); RB 5.5: 4.0-4.5. fec020: Q 0.79-0.84.
  B. long 25 T tandem 125-155 m: SURVIVES, not reactor-grade: 1.86 (283) / adv 1.48 (191) at 125 m; max 2.12 (424) at 155 m.
  C. shortest Q_eng=1: 25 T, 66.6 m, 426 MW, kill 3.0, adv 0.78 (-64 MWe), 3.12 B$ central / 2.04 B$ anchored: KILLED.
- README.md written (verdict, method, benchmark, results, limits, what would change it, sources).
- run.sh end-to-end rerun started (log in scratch runsh.log); md5 of results before it in scratch md5_before.txt.
- run.sh end to end: rc 0 (all chunks from cache). bench.json, anomaly.json, costs.json, verdict.json byte-identical after the
  rerun; scan.json / scan_points.csv differ only in row/timing fields (t_s). Track is complete; next step is in README
  "What would change this verdict" (Fokker-Planck barrier depth, reactor ECRH coupling).

## Attempt 6: response to REVIEW.md
- Read REVIEW.md (verdict A does not hold: depth-6.0 kill was one grid point; promote margin understated; TMX-U f_ec misread;
  kappa ~ 1/L_c; wall load not enforced; calibration sensitivity untested; DEC reject heat omitted).
- Checked the TMX-U text myself (scratch dl/tmxu_5808168.txt, Table III): the reviewer is right. 15-22% is the storage rate;
  storage + hot-electron loss = 33-49 kW of 90 kW = 0.37-0.54 (lower bound, 1/3-1/2 of horn power unaccounted).
- MINIMARS Table 3-1 neutron wall load 3.28 MW/m^2 [X] (UCID-20559); blanket inherent-safety limit < 5 MW/m^2 [X]. Model formula
  gives 3.30 at MINIMARS geometry with published P_fus.
- Plan: design.ledger adds DEC reject heat; valid() gets wall cap 3.3 (5.0 as sensitivity); new src/window.py = full search under
  100 m (every B_c on a fine grid x L_c incl. the window edge x RB 5.5-7.0); src/calsens.py = calibration sensitivity; f_ec cases
  0.37/0.54 (TMX-U lower bound) + 0.20 as risk; summary.py uses window.json for verdict A.
- DONE (code): design.py ledger(dec_heat=True) adds (1-eta_dc) P_end to the thermal cycle; WALL_MAX 3.3, WALL_MAX_HI 5.0.
  scan.py valid() enforces the wall cap; cases nom_fec054/nom_fec037 (TMX-U) + nom_fec020 (risk) + nom_nodecheat.
  anomaly.py TMX-U fixed (ecrh_to_hot_fraction 0.37-0.54, lower bound). New src/window.py (5 groups x L_c {45,55,edge} x 9 B_c x
  9 RB, adverse at decisive points, f_ec thresholds, cost_points) and src/calsens.py. summary.py: verdict A from window.json.
  costs.py costs window_best_RB6.32 / RB6.0. run.sh: window loop + calsens added.
- RUNNING: window.py (heavy timeout 3600, log scratch window.log) and calsens.py (heavy timeout 1800, scratch calsens.log).
- NEXT: when both finish, rerun window.py (fast, cached) to write cost_points, then run.sh end to end (bench, anomaly, scan from
  cache with new ledger/valid, window, calsens, costs, summary); then README verdict table + "Response to review".
- The heavy main queue was ~25 jobs deep; stopped my two queued jobs (never started) and switched to the quick lane: window.py in
  240 s budget chunks (cached, exit 3 = run again), then calsens.py, same as run.sh. Loop script and log in scratch (chunks.log).
- DONE: window.py (both wall caps) and calsens.py finished through the quick lane; scan, costs, summary rerun.
  Results (results/verdict.json, window.json, calsens.json):
  A. tandem < 100 m: SURVIVES, NOT SETTLED. Window best at every RB = 25 T, B_c 3.16, L_c 64.6, 99.96 m.
     RB 6.32: Q 1.606 (174 MWe), adv 1.266 (93), kappa 1.35 -> meets promote rule (margin 0.11). 20 T barrier 2.4: 1.52 (157)/1.19.
     RB 6.0: Q 1.475 (150), adv 1.135 (53), kappa 1.905; min kappa among Q>=1 designs 1.61 (any 1.56) -> not killed.
     Kill threshold RB 5.80 (5.76 any); promote threshold 6.06; max Q under 100 m 1.77 (RB 7.0); never lab gate 3.
     f_ec 0.37-0.54 (TMX-U lower bound): 1.09-1.25 at RB 6.0, 1.19-1.37 at 6.32. Q=1 at RB 6.0 needs f_ec >= 0.30.
     Wall cap 5.0 sensitivity: RB 6.32 1.74 (267), RB 6.0 1.56 (228) at B_c 3.5, wall 4.5; promote threshold 5.92.
     calsens: kappa_rel at 6.32 1.313-1.328; absolute kappa 0.84-2.36 (6.32), 1.27-3.14 (6.0); trap x2 -> no ignited state.
  B. long 25 T: SURVIVES, not reactor-grade: 125 m 1.90 (296)/1.52 (207); 155 m 2.16 (441)/1.76 (343).
  C. shortest Q=1: 25 T 65.2 m, 407 MW, kappa 3.14, 1.007 (1.6)/0.78 (-62), 3.07 / 2.01 B$: KILLED.
- README.md rewritten (verdict table, window/calsens tables, corrected TMX-U, "Response to review" for all 7 issues + Cho note).
  Pre-rewrite copy in scratch (README_before_attempt6.md).
- Final run.sh end to end started from cache (scratch runsh_final.log; md5s before in md5_before_final.txt).
- Final run.sh: rc 0, 7m24s (from cache, shared queue). verdict.json, costs.json, bench.json, anomaly.json byte-identical;
  window.json / calsens.json / scan.json / scan_points.csv differ only in timing fields (t_s, wall_s). Track complete.
  NEXT (for round 4): Fokker-Planck reactor barrier depth (5.8 vs 6.06 decides A), then reactor ECRH hot-electron absorption;
  cheap check: phi_b/T_e in Cho FEC2004 high-phi_c discharges.
