# Critique: tuned-tail ICRF for fast-ion ITG stabilisation (W2, r1)

Script: `research/invent/w2-tuned-tail-icrf/refute.py`. It imports the proposer's `model.py` and `arc_h.py` and leaves both unchanged.
Run: `.envs/sys/bin/python research/invent/w2-tuned-tail-icrf/refute.py`

**Verdict: killed.** The corrected nominal Q_eng is **1.80**, with a range of 1.77 to 1.87. The bar is 2.0. ARC itself, run through the same corrected solver, gives 1.83.

At every corrected point the tail costs more wall-plug power than its confinement gain returns. The optimistic point (1.87) is only 0.04 above ARC. The best choice is to switch the tail off.

The proposer's run reproduces: 1.90 nominal, 1.83 pessimistic, 2.12 optimistic.

## Shared-solver flaw (affects all of W2, including the h = 1.024 figure in `rejected/w2.md`)

`arc_h.solve` makes two errors against the ARC design paper (Sorbom et al. 2015, Fus. Eng. Des. 100, 378, arXiv:1409.3540). `refute.py` defines `solve_cd`, which corrects both. The other W2 refutations import it.

1. **ARC's 13.6 MW of ICRF is current drive, not removable bulk heating** [measured design].
   - Sorbom 2015 Sec. 3.3: the ICRF is a fast wave at 50 MHz, placed "below any fundamental or second harmonic ion cyclotron resonances". It drives **1.1 MA on axis**. "ICRF is required to drive current efficiently in the core", and LHCD cannot penetrate to the axis.
   - The 25 MW of LHCD drives 1.77 MA. So γ_LH = 0.0708 MA/MW and γ_FW = 0.0809 MA/MW.
   - The paper also says that "any power needed to heat the plasma will always be injected using the current drive system".
   - `arc_h.solve` books all 2.886 MA of non-bootstrap current on LHCD, at γ = 0.115 MA/MW, which is 62 % too efficient. It then treats the 13.6 MW of ICRF as heating that a confinement gain can switch off, so it pays twice for each unit of h.
   - The README claim that "ARC already spends 13.6 MW of absorbed ICRF on bulk heating" is wrong for the same reason.
   - `solve_cd` keeps both CD systems. It scales the on-axis FW current with the non-bootstrap current (nominal) or holds it fixed at 1.1 MA (optimistic, because FW current costs 18 MWe/MA against 39 MWe/MA for LH). It tops up heating only when CD power plus alphas fall short. At h = 1 it reproduces 1.829, against 1.836 in the ledger.
2. **The beta limit is β_N ≤ 4 l_i = 2.68, not 3.0** [measured design].
   - Sorbom 2015 Sec. 3 gives the Troyon form as β_N ≤ 4 l_i, and Table 1 gives l_i = 0.67. The text says ARC "operates far from the kink limit and at the Troyon limit".
   - With β_N = 2.59, the plasma current can fall by only **3.4 %** before the cap. Lowering Ip with more off-axis bootstrap current also lowers l_i, so the cap probably tightens [extrapolated]. That is why the pessimistic cap is 2.59.

Corrected Q_eng(h) for a pure confinement gain with no mechanism power, from the `refute.py` output:

| h | β_N ≤ 2.59 | β_N ≤ 2.68 | β_N ≤ 2.80 | β_N ≤ 3.0 | proposer solver (3.0) |
|---|---|---|---|---|---|
| 1.000 | 1.83 | 1.83 | 1.83 | 1.83 | 1.84 |
| 1.024 | 1.83 | 1.92 | 1.92 | 1.92 | **2.00** |
| 1.05 | 1.83 | 2.00 | 2.02 | 2.02 | 2.10 |
| 1.10 | 1.83 | 2.00 | 2.25 | 2.25 | 2.31 |
| ≥ 1.5 | 1.83 | **2.00 (ceiling)** | 2.28 | 2.96 | 2.98 |

What the table shows:
- At ARC's own Troyon cap, **no confinement gain of any size lifts ARC above 2.00 (nominal) or 2.05 (optimistic, fixed 1.1 MA on axis)**, even before the mechanism's own costs are paid.
- Where the cap allows it, the bar needs h = 1.045, not 1.024.
- W2 as a whole can only clear the bar by also raising the stability limit, for example with higher l_i or a wall. Better transport alone cannot do it.

## Flaws specific to the tuned tail and their effect on Q_eng

1. **The tail cannot reuse ARC's fast wave** (fatal together with the solver flaw).
   - The 50 MHz FW is placed below every ion resonance precisely so that it damps on electrons and drives current. A minority resonance in the core would absorb it before the electrons do [measured design, Sorbom 2015 Sec. 3.3].
   - So the tail needs its own launcher and power, which is extra to the 13.6 MW of FWCD. The proposer's P_IC_floor = max(P_tail, P_ctrl) counts the tail inside ARC's existing ICRF.
   - Effect: 1.90 → 1.82 with the tail power re-optimised (it falls to 2.5 MW), or 1.78 at the proposer's 10 MW.
2. **The Troyon cap at 2.68.** The fast-ion beta is added to β_N, and at 10 MW the cap binds.
   - Effect at P_tail = 10 MW: 1.78 → 1.69. The re-optimised point avoids the cap by staying small.
3. **Ion drag on the tail** [measured physics].
   - The tail energy E = 1.5 T_tail ≈ 3 E_c (E_c from Stix 1972 via `ph.stix_Ec`). The slowing-down rate is therefore (1 + (E_c/E)^1.5) ≈ 1.18 times the electron-only rate that `tail()` uses.
   - Correction: W_f × 0.85.
4. **Absorption share** [invented range 0.4-0.9, nominal 0.7].
   - At ω = ω_H = 2ω_D, the D second harmonic and the alphas compete with the H minority. The README acknowledges this overlap but gives the minority all the power.
   - Correction: only f_H P_tail feeds the tail. The rest still heats the plasma.
5. **Fuel dilution** [extrapolated].
   - At fixed n_e and β, a minority of f_min displaces fuel. P_fus scales as (1 − f_min/f_dil)².
   - ARC's FWCD uses no minority, so the nominal case takes the full penalty: 1.7 % gives −4 % P_fus. The optimistic case takes half.
   - Effect: −0.01 to −0.03.
6. **The resonance window is placed on no data** [invented].
   - F(T_tail/T_e) is a log-normal centred on 15, and Δ_sat = 0.5 with x_ref = 0.5. These calibrate the whole gain, and none of the three is measured.
   - The proposer cites the JET D-³He result (Mazzi et al. 2022, Nat. Phys. 18, 776) as an anchor. That result used **MeV-range ³He**, a trace of about 0.2-0.3 % of n_e, at E/T_e far above 15. Its route was multi-scale: fast-ion-driven TAEs feeding zonal flows.
   - If MeV ions stabilise ITG that way, ARC's alphas (E/T_e ≈ 46, given F = 0.28 by the proposer's own window) already do it in the baseline, so the H98 = 1.8 in the ARC design already counts any such gain.
   - The ITG threshold is quoted from Jenko et al. 2001 (PoP 8, 4096), which is an ETG threshold formula reused for ITG [extrapolated].
   - Corrected nominal: none of the corrected cases reaches the bar for any Δ_sat at β_N ≤ 2.68. At the optimistic inputs (β_N ≤ 2.8), it would take Δ_sat = 2.16, more than four times the proposer's nominal and above any measured critical-gradient change.
7. **Laws.** I found no conservation or second-law violation. The tail energy balance W_f = P τ_s/2 is self-consistent. The failure is in the accounting and the β limit.

## Corrected numbers

| Case | Assumptions | Q_eng | ARC at same cap |
|---|---|---|---|
| Proposer nominal | arc_h.solve, β_N ≤ 3.0, 10 MW | 1.90 | 1.84 |
| Corrected nominal | FWCD kept, β_N ≤ 2.68, f_H 0.7, drag, full dilution | **1.80** (2.5 MW tail) | 1.83 |
| Corrected pessimistic | β_N ≤ 2.59, f_H 0.4, proposer's pessimistic physics | **1.77** | 1.83 |
| Corrected optimistic | β_N ≤ 2.8, f_H 0.9, half dilution, 1.1 MA fixed on axis, Δ_sat 1.0 | **1.87** (10 MW tail) | 1.83 |

At these points the corrected h is 1.002 (nominal) and 1.031 (optimistic).

## Decisive uncertainty

The decisive question is whether fast ions at T_tail/T_e ≈ 10-20 raise the ITG critical gradient (Δ_sat) by about 2 in a reactor-grade core with T_i ≈ T_e, and do so beyond what the alphas already give. This number is [invented].

Even if Δ_sat were large, the Troyon cap (4 l_i = 2.68) limits the plant gain to Q_eng ≤ 2.0-2.05. So the second uncertainty is whether ARC's β_N limit can rise, for example through higher l_i or wall stabilisation.

## Cheapest experiment

Run a **linear and then nonlinear GENE (or GKW) flux-tube scan** at ARC ρ = 0.3 parameters:
- T_e = T_i ≈ 20 keV, R/L_T near threshold, q ≈ 1.2, ŝ ≈ 0.3;
- a Maxwellian H tail at T_tail/T_e = 5, 10, 15, 30 and 46 (alpha-like);
- W_f/W_th = 0.05-0.15.

Measure the shift of R/L_T,crit, with and without an alpha population of ARC density.

Reading the result:
- If the shift is below about 30 %, or alphas alone already give most of it, the mechanism is dead on physics as well as on accounting.
- On the experimental side, ICRF-power scans on JET, AUG or WEST at fixed minority and fixed q-profile already exist. Re-analysing them for the T_tail/T_e dependence of the stiffness costs nothing.

## Deeper simulation (not needed for this verdict)

No deeper simulation is needed. Even the ideal case (h → ∞) under the paper's own beta limit lands at 2.00-2.05 with no mechanism cost, and the tail's own power has to be paid on top of that.
