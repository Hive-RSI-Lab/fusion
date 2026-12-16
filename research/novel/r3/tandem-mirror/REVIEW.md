# Independent review: round-3 track `tandem-mirror`

Reviewer: independent verifier, round 3. I did not build this track and did not edit any of its files. My own files are in `review/`:
- `check_kappa.py` with its output `check_kappa.json`;
- `probe_edge.py` and `probe_short.py`, read-only probes of the track model.

Rerun my check with `heavy --quick python research/novel/r3/tandem-mirror/review/check_kappa.py --model`. It takes about 2 minutes. Without `--model` it runs in seconds and needs no track code.

## Bottom line

- **Verdict A ("killed": thermal-barrier tandem under 100 m on 17-25 T chokes) does not hold.** The kill rests on one number: kappa = 2.06 at the deepest GAMMA-10-measured barrier depth, phi_b/T_e = 6.0. That number came from a search that was narrower than the one used at the MINIMARS depth of 6.32:
  - At 6.32, the minimum kappa was taken over every central-cell field B_c and every L_c grid point.
  - At 6.0, it was taken over one point only: B_c 3.16 T, L_c 60 m, 95.4 m overall.
  - The L_c grid jumps from 60 to 75 m, so nothing between 95.4 and 110.4 m overall was looked at.

  I ran the track's own model at the edge of the window (L_c 64.6 m, 99.96 m overall). At depth 6.0, every valid 25 T design under 100 m has kappa between 1.56 and 1.91, and some reach 2.09. That is below the 2x kill line. One of them gives Q_eng 1.44 (139 MWe), and 1.10 at the adverse corner. On the track's own model the kill only starts below depth 5.8. At 6.32 the promote rule (Q_eng >= 1.5 under 100 m, loads held) is met with margin 0.07, not 0.01: Q_eng 1.57 (164 MWe), adverse 1.23 (80 MWe). **The correct status of A is "not settled".** It is promoted at depth 6.32 with MINIMARS-level ECRH coupling, it survives at 6.0, and it is killed only at depth 5.8 or below, or if ECRH coupling is poor. Note that the promote line is the brief's, not the lab gate. No case comes near the lab gate of nominal Q_eng >= 3.
- **The "at the measured TMX-U ECRH coupling no machine under 100 m reaches Q_eng = 1" claim rests on a misread.** The 15-22% in TMX-U UCRL-89286 is the rate at which hot-electron stored energy rises during build-up. The power absorbed into hot electrons is that storage rate plus the measured hot-electron losses: 37-54% of incident power. At f_ec = 0.42, the track's own `nom_fec042` case gives Q_eng 1.17 at 95.4 m and about 1.23 at 99.96 m. So the "measured coupling" case is above 1, not 0.84.
- **Verdict B (survives, 125-155 m, Q_eng 1.86-2.12, never gate 3) holds.**
- **Verdict C (shortest machine at Q_eng = 1 is 66.6 m, killed with kappa 3.0) holds.**
- Reproduction, ledger arithmetic, the MINIMARS benchmark and most citations check out.

## 1. Rerun from scratch: PASS

I copied the track to scratch and ran `run.sh` end to end. The only thing pre-copied was the Monte-Carlo table `results/hot_K.json`, because the ktable step waited in the shared `heavy` queue for over an hour. Result:
- rc = 0, 3 min 8 s.
- `bench.json`, `anomaly.json`, `costs.json` and `verdict.json` are byte-identical to the committed files.
- `scan_points.csv`: 444 rows on each side and 0 differing rows once the timing column `t_s` is excluded.

Not reproduced: the hot-electron loss table itself. My separate `ktable.py` rebuild was still queued behind about 30 jobs when I had to stop it. Its inputs and code were read, not rerun.

## 2. Code review (physics, units, ledger)

**Ledger: correct.** `review/check_kappa.py` re-adds the 25 T / 60 m power flow from the model's physics outputs, using the lab's generic-ledger constants:

| | Mine | Track |
|---|---|---|
| P_th | 940.4 | 940 |
| P_gross | 420.2 | 420 |
| Heating wall-plug | 142.7 | 142.7 |
| P_recirc | 278.3 | 278 |
| Q_eng | 1.510 | 1.51 |
| P_net | 142.0 MWe | 142 MWe |

Other ledger checks:
- House loads are present and not zeroed: cryo 7.6 MW, footprint site load 69.5 MW, 58 MW of other loads, and a 27.7 MW drift pump.
- In the adverse cases, the site, fuel and pumping loads are held at the size of the nominal design, as the gate requires (`design.ledger(house=...)`).
- I found no double counting. Mantle ECRH, synchrotron and drift-pump power each appear once as an electric draw and once as recovered heat, which is correct.
- One conservative omission: the direct converter's reject heat, (1 - eta_dc) P_end = 27 MW, is not returned to the thermal cycle. It is worth about +0.04 on Q_eng. It does not change any verdict.

**Cohen strong-ECRH relation: correct form.** `plug.cohen_phic` has the structure of TMX-U UCRL-89286 eq. 3:
- the (R_pb - 1)/R_pb factor;
- n_p/n_b times exp(phi_b/(T_e(R_mb - 1)));
- the 2/3 power;
- minus ln(n_c/n_b).

The track reports a 1.6% match to GAMMA-10's closed form, and I accept it.

**Calibration knobs (a caveat, not a bug).** Each plug channel is scaled once to MINIMARS:
- hot 0.641, warm 4.90, NB 2.68, trapping 0.294, axial 1.566;
- alpha-to-wall fraction x_al 0.607.

x_al and C_ax are the knobs that close the MINIMARS central-cell power balance (61% of alpha power is sent to the wall as heat). The track says plainly that the model measures change relative to MINIMARS. I did not test how sensitive the relative kappa is to these knobs.

**Constraint not enforced everywhere: wall loading.** `wall_MW_m2` is computed but never checked:
- At B_c 3.16 T it is 3.2 MW/m², close to MINIMARS (about 3.3 by my hand estimate). That is acceptable.
- At B_c 3.5 T it is 4.5 MW/m², and at 4.0 T, 7.2 MW/m².

None of the track's verdict points use B_c above 3.16. The 3.5 T rows in this review are flagged for that reason, and my main conclusion does not rely on them.

**Kappa is largely a geometry number.** kappa is plug power per MW of fusion. At fixed plug physics, it falls roughly as 1/L_c. The README's statement (item 4 of its open items) that "the kill … depends only on plug physics" is wrong: the kill also depends on how long a central cell the window allows. This is the root of the main finding below.

## 3. Main finding: the depth-6.0 kill was searched on one grid point (changes verdict A)

How the minimum is taken in `src/summary.py`:
- `min_kill_ratio_under_100m_by_RB` takes the minimum over all scan rows with a given RB.
- For RB 6.32 those rows cover B_c 2.0, 2.5 and 3.16 T at every L_c.
- For RB 6.0 the only rows are the sensitivity rows (`SENS` in `src/scan.py`). These run only at the best point (B_c 3.16, L_c 60) plus the 24 T barrier variant.
- So the depth-6.0 "minimum kappa under 100 m = 2.06" is a single point, not a minimum.
- The L_c grid also steps 60 → 75. At 25 T, L_tot = L_c + 35.36 m, so the window allows L_c up to 64.64 m.

**An independent closed-form estimate** (`check_kappa.py`, no track code):
- Hold phi_c/T_e and the mirror ratios fixed in the Cohen relation, with n_b = n_c exp(-R_B). The sloshing density then rises by 1.37x when R_B goes from 6.32 to 6.0. The track model gives 1.41x.
- Scaling the track's kappa of 1.459 at depth 6.32 by 1.37 gives 2.00 at the 60 m point.
- Rescaling the track's own 2.063 to the window edge by central-cell length gives 2.063 × 60/64.6 = **1.92**. Using the model's P_fus ratio gives 1.92 as well.
- So even at the track's chosen B_c, the depth-6.0 kappa under 100 m is below 2.

**The track model at the window edge** (25 T, L_c 64.6 m, 99.96 m overall, nominal ledger; adverse means F 2, k_perp 0.5, heating 0.4, cryo x2, eta_dc 0.5, loads held). Every row is a valid design (converged, plug beta OK):

| R_B | B_c (T) | kappa | Q_eng nominal (MWe) | Q_eng adverse (MWe) | Q at f_ec 0.42 | wall (MW/m²) |
|---|---|---|---|---|---|---|
| 6.32 | 2.2 | **1.18** | 0.90 (-17) | 0.74 | 0.70 | 0.96 |
| 6.32 | 3.16 | 1.35 | **1.57 (164)** | **1.23 (80)** | 1.23 | 3.22 |
| 6.32 | 3.5 | 1.44 | 1.71 (253) | 1.32 (140) | 1.34 | 4.54 |
| 6.0 | 2.2 | **1.56** | 0.88 (-22) | 0.71 | 0.68 | 0.95 |
| 6.0 | 2.5 | 1.64 | 1.09 (19) | 0.87 | 0.84 | 1.46 |
| 6.0 | 3.16 | **1.91** | **1.44 (139)** | **1.10 (39)** | 1.12 | 3.21 |
| 6.0 | 3.5 | 2.09 | 1.52 (213) | 1.15 (77) | 1.19 | 4.51 |
| 5.8 | 2.2 | 1.91 | 0.85 (-27) | 0.68 | 0.66 | 0.95 |
| 5.8 | 2.4 | 2.00 | 0.99 (-2) | 0.78 | 0.76 | 1.27 |
| 5.8 | 3.16 | 2.46 | 1.34 (116) | 1.01 (5) | 1.03 | 3.18 |

Earlier probes (`review/probe_edge.py`) give the same picture:
- At 20 T (R_mb0 8.33), B_c 2.5, L_c 60 (96.0 m): kappa 1.99.
- At 17 T, B_c 2.5, L_c 64 (100.0 m): kappa 1.99.
- Every kappa at depth 5.7 is at or above 2.12.

What this means for the brief's rules:
- **Kill rule** (more than 2x MINIMARS plug heating per unit fusion power): not met at depth 6.0 at any B_c under 100 m. Under the track's own model it is met only at depth 5.8 or below. It is met at every B_c at depth 5.7.
- **Promote rule** (Q_eng >= 1.5 under 100 m, loads held): met at depth 6.32 with Q_eng 1.57 at 99.96 m. The margin is 0.07, against the README's "0.01". The minimum kappa at 6.32 is 1.18, against the README's 1.32.
- These points carry the same unproven inputs as the track's own: MINIMARS plug physics, 95% ECRH absorption and a 25 T choke beyond WHAM's 17 T. Being 4.6 m longer than the track's best point does not change those caveats.

**Verdict A: does not hold.** It should read "not settled; it flips on barrier depth between about 5.8 and 6.0 (kill) and 6.32 (promote)". The track's "next step" stays right, but its threshold should be about 5.8-5.9 for the kill, not "below about 6.1". Even in the best case the lab gate of 3 is far away (best nominal 1.57-1.71).

## 4. Benchmarks: real, and reproduced against the opened sources

- **MINIMARS (UCID-20559, Table 3-1; the track's downloaded text).** I checked these numbers myself:
  - P_fus 1237 MW, Q 33.6, plant Q_eng 5.68;
  - B_c 3.16 T, barrier field 2.40 T;
  - T_e 20.9 keV;
  - phi_c 111 kV, phi_b 132 kV, phi_e 158 kV;
  - plug beta 0.332, trapping current 157 A;
  - ECRH a/b 2.10 / 13.1 MW, NB absorbed 1.35 MW, trapping fraction 0.193;
  - mantle 19.9 MW, beam 425 keV, drift pump 15 MW per plug (ANTENA estimate).

  The calibrated model reproduces all of these within 3% (`results/bench.json`). The kill reference (13.1 + 2.10 + 1.35)/1237 = 0.01338 per MW excludes the mantle and the drift pump on both sides, so it is consistent.

  The MINIMARS central cell is 90 m, which makes the track's 125 m case essentially MINIMARS on the lab ledger: 1.86 there, against 5.68 on MINIMARS's own ledger. The gap is plausibly due to lab conventions (69 MW site load, heating wall-plug 0.5, 28 MW drift pump). This is a calibration, not an independent check of MINIMARS, as the track itself says.
- **GAMMA-10 (Saito, J. Plasma Fusion Res. Series 4, 2001, p. 61).** The paper says the barrier potential "normalized by the electron temperature is five through six" and that phi_c reaches 0.7-0.8 kV. Confirmed. Carrying 5-6 over to reactor scale is an assumption, and the track says so.
- **TMX-U.** I confirmed osti 6441174: tau_parallel 50-100 ms, non-ambipolar tau_perp 14 ms, and floating end walls doubled tau_perp. On UCRL-89286, see section 5.

## 5. Citations (the six the verdicts lean on most, all opened)

| Source | Claim in README | Finding |
|---|---|---|
| MINIMARS UCID-20559 (INIS) | plug heating, potentials, Q, 15 MW drift pump | Confirmed (section 4) |
| Saito 2001, JPFRS vol 4 p 61 | phi_b/T_e = 5-6; phi_c 0.7-0.8 kV | Confirmed |
| Cho et al., FEC 2004 EX/9-6Rd | strong radial shear suppresses radial loss; strong-ECH + Pastukhov theory | Confirmed. The paper also reports phi_c about 3x higher than in 1992-2002, which the track did not use. |
| TMX-U UCRL-89286 (osti 5808168), Table III | "15-22% of ECRH reaches the hot electrons" | **Misread.** See below. |
| TMX-U osti 6441174 | tau_perp 14 ms, tau_par 50-100 ms → k_perp 3.6-7.1 | Confirmed |
| ANS Nuclear Newswire, July 2024 (WHAM) | first plasma with 17 T HTS magnets | Confirmed |

On the UCRL-89286 misread, the paper's text is: "From the rate of rise of diamagnetic signal, 13 to 20 J/ms, we determine a 15 to 22% efficiency for conversion of ECRH power to magnetically trapped electrons … hot electron loss power … 18 to 27 kW … We can account for one-half to two-thirds of the power." Its Table III (90 kW incident) lists:
- storage, 15-22 kW;
- hot-electron losses, 18-27 kW;
- gas ionization, 3-6 kW;
- cold stream, 4-7 kW.

So the 15-22% is the storage rate during build-up. Absorption into hot electrons is storage plus losses: (15-22 + 18-27)/90 = **37-54%** (`check_kappa.json`), and in steady state the losses dominate. A third of the power is not accounted for at all, so 37-54% is a lower bound on absorption, not a measured value. The track's `nom_fec020` case, and its claim that "with measured ECRH coupling, a machine under 100 m does not reach Q_eng = 1", therefore use the wrong number. The track's own `nom_fec042` case gives Q_eng 1.17 at 95.4 m and 1.49 at L_c 90. At the window edge, f_ec 0.42 gives 1.12-1.23 at 25 T (table above). The direction of the risk still stands: below about 40% absorption, nothing under 100 m reaches 1. But the size of the "measured" penalty is overstated by about 2x.

## 6. Verdict-by-verdict

- **A (killed): does NOT hold.** The kill number at depth 6.0 (2.06) was a single point, not the minimum under 100 m. The true range on the track's own model is 1.56-1.91, plus 2.09 at B_c 3.5. At depth 6.32 the promote rule is met (1.57, 164 MWe, adverse 1.23 at 99.96 m). The status should be "not settled / survives". The kill holds only at depth 5.8 or below or at ECRH absorption of about 40% or less. It is not reactor-grade: the lab gate of 3 is missed by about 2x.
- **B (survives, 125-155 m): holds.** The numbers reproduce. Q_eng 1.86 (283 MWe) and 2.12 (424 MWe) nominal; 1.48 and 1.72 adverse. It never reaches 3.
- **C (shortest machine at Q_eng = 1 is 66.6 m, killed): holds.** At 25 T, B_c 3.16, L_c 31.2 my probe gives Q_eng 1.005, kappa 3.01, P_fus 426 MW and wall load 3.27 MW/m². A higher B_c barely shortens it: 3.5 T needs L_c 31.2 (L_c 26 is invalid), and 4.0 T needs 36 at 7.2 MW/m². Every Q_eng = 1 machine has kappa above 2.2. The costs (3.12 / 2.04 B$) come straight from `costs.json`, which reproduced byte-identical. I did not audit the r2 cost model.

## 7. What the track should change

1. Run the RB sensitivity, or better the full RB axis, over every B_c and over an L_c grid that includes the window edge (64.6 m at 25 T, about 64 m at 17-20 T). Report the minimum kappa under 100 m from that full search.
2. Replace f_ec = 0.20 with 0.37-0.54, labelled "TMX-U storage + loss, lower bound". Keep a low-coupling case as a scanned risk, not as "measured".
3. Enforce a wall-load cap (for example the MINIMARS value) in `valid()`, or report it next to every point.
4. Restate the threshold for the next step: the Fokker-Planck barrier depth decides A between about 5.8 (kill) and 6.3 (promote), not at 6.1.
5. Drop the claim that the kill "depends only on plug physics". Kappa per MW of fusion falls about as 1/L_c.
