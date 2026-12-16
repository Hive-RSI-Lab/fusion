# PROGRESS (track r3/hybrids)

Python: `.envs/sys/bin/python` (repo-relative). Everything reruns with `sh run.sh` (finished per-case parts are reused; `--force` recomputes).
Adverse corner everywhere = plant.py r2_corner: heating wall-plug 0.40, cryo x2, house loads held at nominal design size.

| step | command | state |
|---|---|---|
| ledger identity vs reactor/plant.py | `src/ledger.py` | PASS, rel. error <= 2.2e-16 |
| MCTrans++ + alpha-channel patch | `src/cf/bench.py` -> `results/bench_mctrans.json` | PASS vs arXiv 2304.01496 Table 5 (identical at eps 0) |
| A, B | `src/cf/run_ab.py` -> `results/hyb_A.json`, `hyb_B.json` | DONE. Both KILLED |
| C | `src/hyb_c_gdt.py` -> `results/hyb_C.json` | DONE. Bench vs Beklemishev 2016 within 2-11 %. KILLED |
| D | `src/hyb_d_qi.py <case>` + `merge` -> `results/hyb_D.json` | DONE (11 cases, 44,960 evals each) |
| D checks | `check_d_stellaris.py`, `check_d_sens.py` -> `results/check_D_*.json` | DONE |
| D mechanism check (Ti/Te free 0.5-1.8) | `check_d_split.py <case>` + `merge` -> `results/check_D_split.json` | DONE (3 cases). Kills D: hybrid 3.96/1.32 vs parent 4.08/1.36 at 2 GW |
| E | `src/hyb_e_sfs.py <case>` + `merge` -> `results/hyb_E.json` | DONE (10 cases). KILLED; meas adiabat 0.47/0.17 |
| F | `src/hyb_f_pjmif.py <case>` + `merge` -> `results/hyb_F.json` | DONE (6 cases). KILLED |
| G (first model, pinned phi_c; superseded) | `src/hyb_g_tandem.py` -> `results/hyb_G.json` | DONE (25 cases) |
| G self-consistent (after review) | `src/hyb_g_phic.py all` -> `results/hyb_G_phic.json` | DONE 95 cases + 12 r2eff seed cases (107) |
| ranking | `src/rank.py` -> `results/ranking.json/.csv` | DONE (final rerun after all merges): all seven KILLED |
| tables | `src/tables.py` -> `results/tables.md` | DONE (final rerun) |

## Verdict so far (rank.py, after review)
1. G KILLED (was promoted). Self-consistent phi_c, best of 8 seeds each: robust G 4.28 (+2051) / 1.50 (+979) at 4999 MW vs
   parent 4.02 (+2003) / 1.48 (+947): objective +6.4 % (passes 3 % rule). Smallest gate pass G 1907 MW vs parent 2043 MW:
   6.7 % smaller, fails the 10 % size rule. At eta_ec 0.325 (cohen_r2eff, best of 4 seeds) G is 17.7 % smaller
   (1908 vs 2320 MW) and +11.5 % on the objective: the kill rests on eta_ec 0.5 and on no wave path being known. Parent tandem itself passes at 2.0-2.4 GW (a 0.6-1.0 m, eta_ec 0.5, beta<=0.6).
2. D KILLED by check_d_split (Ti/Te free 0.5-1.8 for both): hybrid 3.96 (+695) / 1.32 (+251) at 1986 MW vs parent
   4.08 (+706) / 1.36 (+282) at 1998 MW (P_ie -76 MW: electrons heat ions classically). The earlier gain (3.81/1.36 vs
   2.85/1.88) came from pinning the parent at Ti = Te. At 5 GW the parent split gives 4.68 (+1841) / 3.26 (+1815).
   Side finding for the QI track: the box (R 9.8, A 6, B 10 T) passes at 2 GW; the published Stellaris point gives 1.67/0.73.
3. E killed: 2.55 (+136) / 0.88 (-22) anchor adiabat with wall cap; parent (M_n 1.59 now) 2.42 / 0.81; without wall cap 3.58/1.08 at 42.8 MW/m2 (infeasible).
4. A killed: 1.87 (+880) / 1.07 (+82) at 3 MV; passes only at 5 MV (parent's own voltage wall).
5. B killed: best nominal 1.71 (+2408).
6. C killed: 0.91 (-264) / 0.23.
7. F killed: 0.22 / 0.10, G 0.07 (cylindrical convergence + mirror end loss).

## Citations checked this session
- DEC: Barr & Moir 1983 FST 3(1) 98 (TMX, 48 % net single stage) [M], https://wx1.ans.org/pubs/journals/fst/a_20820;
  UCRL-75174 (Barr et al. 1973) "anticipated ... 65 % for a 2-stage Venetian blind" [X], https://www.osti.gov/servlets/purl/4365161 (read via pdftotext).

## Response to review (REVIEW.md): DONE
All six issues and the citation problems are answered in README "Response to review". Summary:
1. Fixed: src/hyb_g_phic.py, phi_c free for G and parent, Cohen plug law, closure S <= 0, 8 seeds -> G killed (size rule).
2. Reproduced (fixed_closed G 4.00/0.75, parent 3.03/0.67); not self-consistent with X pinned; free X is the physical case.
3. Accepted: adv_eps0 3.00/1.05 vs 1.04 with channelling.
4. Accepted and documented: (a/0.5)^2, T factor replaced and bracketed (T0, Tboth05, T60), a05, r2box, r2eff cases.
5. Accepted: eps cap [N] for G.
6. E parent M_n 1.59 and rerun (2.42/0.81); F no asymmetry; C conservative (kinetic floor 0.55).
Identity check: G_minP_fixed_dump 1556 MW and parent 2149 MW vs the track's 1588 / 2142.
Commands: `sh run.sh` (step 7b `hyb_g_phic.py all`, 107 cases, ~10 s each on 4 workers), then rank.py and tables.py
(both in run.sh). Logs of the last session are in scratch only (phic_*.log, e_par2.log).
Nothing pending.
