# W4 convergence check: does the operating point survive?

**Verdict: killed at convergence.** The converged flat-top P_fus is **4.9 MW** at N = 100, 200 and 400 (the 200 to 400 change is 0.9 %). On the 5 MW control power the plasma falls back to L-mode within about 1.5 s of the flat-top starting. Even with the H-L back-transition switched off, the converged burn is **148 MW**, which is 28 % of 525 MW. Its plant ledger gives Q_eng **1.05** with no ECCD and 0.83 with 7.5 MW of ECCD, against a bar of about 2.4. TORAX, run with the same EPED pedestal, never reaches H-mode at all and gives a flat-top P_fus of about 4.6 MW. [speculative design, desk model]

All numbers come from `transport_conv.py` (this folder). That solver is deep/transport.py with the two fixes below and nothing else changed. Code and raw output are all in this folder:

- `eped.py`
- `transport_conv.py`
- `run_conv.py`
- `make_table.py`
- `sens.py`
- `ledger_conv.py`
- `torax_read.py`, `torax_pulse_small.py`
- `runs/*.json`, `runs/*_hist.npy`, `runs/*_final.npz`
- `torax/`

## 1. Solver fixes

- **Mask.** The stiff term is now applied on every face with rf ≤ rho_ped, plus the boundary face. The old code used a strict `<` on cell centres and left the clamp cell's face non-stiff. That gap is the one-cell barrier that deep/check.md found.
- **Implicit stiff chi.**
  - chi_f = chi0 + 0.02 + chi_stiff · w · ln(1 + exp((R/L_T,f − R/L_Tc)/w)), with w = 0.25. This is a softplus in place of the step.
  - R/L_T is evaluated on faces from the new-time T.
  - Each time step is solved by Newton on the full nonlinear backward-Euler system, with an analytic tridiagonal Jacobian and damped steps.
  - There is no lag, no 9-point smoothing and no 0.3 relaxation.
  - Newton failures: 0 in every run.
- **Pedestal boundary.** The pedestal is a Dirichlet condition at the exact rho_ped, applied over the distance from the last core cell centre. It is no longer pinned to a cell index, so its position does not move with N.
- **Unchanged from deep/DEFAULT:** chi_stiff 5, R/L_Tc 6, the schedule, the 5 MW flat-top control power and the H-L hysteresis of 0.8·P_LH.
- **Calibration rule, identical at every N.** This is deep's rule. chi0 is bisected so that W follows H98 × IPB98 with H98 = 1.976, deep's calibrated value, held fixed.
  - In every H-mode step at every N, chi0 sits on its 1e-3 floor (floor_frac_H = 1.0).
  - So the stiff core plus the EPED pedestal already confine less than H98 1.976 asks for.
  - The rule therefore has no effect, and the "floor" case (chi0 = 1e-3 fixed) gives the same numbers.

## 2. EPED-type pedestal (`eped.py`)

| Step | Formula | Source / status |
|---|---|---|
| Width | Δψ_N = 0.076 β_p,ped^0.5, with β_p,ped = 2μ0 p_ped / B̄_p², B̄_p = μ0 Ip / L and L = 2πa √((1+κ²)/2) | EPED1 KBM constraint, Snyder et al., PoP 16 056118 (2009) and NF 51 103016 (2011). Quoted in Anastopoulos Tzanis et al., NF 2026, doi 10.1088/1741-4326/ae7b56 |
| PB limit | α = 2μ0 R0 q95² p_ped / (B0² Δr) ≤ C_PB · α_crit, with α_crit = 0.64 κ^2.2 (1+δ)^0.9 | Shape of α_crit: Dunne et al., NF 64 124003 (2024), doi 10.1088/1741-4326/ad89da. Using it as a pedestal-average limit with q95 in place of local q is an **[assumption]** |
| C_PB | 3.38, a one-point calibration so that the same proxy returns SPARC V2's EPED p_ped of 0.30 MPa | Hughes et al., JPP 86 865860504 (2020). **[assumption]** SPARC is peeling-limited. ARC at f_G,ped 0.52 is likely nearer the ballooning limit, where EPED gives less, so this calibration is **optimistic** for ARC |
| ψ_N to ρ | Δρ = 0.75 Δψ_N | **[assumption]** |
| T_ped | p_ped / (2 n_e,ped) | EPED convention (Hughes 2020) |

Inputs: R0 4.40, a 1.13, B0 9.2, κ 1.84, δ 0.375, Ip 7.8 MA, n_e,ped = 1.30e20 × n_shape(ρ_ped) = 1.02e20 (f_G,ped 0.525).

Results:

- q95 5.04
- α_crit 3.26
- p_ped **132 kPa**
- β_p,ped 0.382
- Δψ_N 0.047, ρ_ped 0.965
- **T_ped = 4.04 keV**

deep/ took 6.5 keV as an input. The solver holds p_ped fixed and sets T_ped(t) = p_ped / (2 n_e(ρ_ped, t)).

Sanity check: the same proxy gives 72 kPa for ITER. EPED1 for ITER is about 80-100 kPa, but that figure is recalled, not sourced [UNVERIFIED]. So the proxy is not obviously low.

## 3. Convergence table (same physics at every N; flat-top means)

| case | N | P_fus MW | f_bs | li3 | H98 (out) | flat-top s | V_loop V | H-mode fraction | P_fus peak in H at 50 MW aux |
|---|---|---|---|---|---|---|---|---|---|
| H98 rule (the test) | 100 | 4.9 | 0.034 | 0.939 | 0.43 | 113 | 0.823 | 0.013 | 175.0 |
| H98 rule | 200 | 4.9 | 0.034 | 0.940 | 0.43 | 113 | 0.821 | 0.013 | 174.9 |
| H98 rule | 400 | 4.9 | 0.034 | 0.939 | 0.43 | 113 | 0.820 | 0.013 | 174.9 |
| chi0 floor | 100/200/400 | 4.9 | 0.034 | 0.939 | 0.43 | 113 | 0.82 | 0.013 | 175 |
| H-mode locked (diagnostic) | 100 | 147.7 | 0.225 | 0.818 | 1.47 | 1134 | 0.082 | 1 | 175.0 |
| H-mode locked | 200 | 147.6 | 0.224 | 0.820 | 1.47 | 1131 | 0.082 | 1 | 174.9 |
| H-mode locked | 400 | 147.6 | 0.223 | 0.821 | 1.47 | 1128 | 0.082 | 1 | 174.9 |

Changes from N = 200 to 400:

| case | P_fus | f_bs | li |
|---|---|---|---|
| H98 rule | +0.9 % | +0.1 % | −0.03 % |
| H-mode locked | 0.0 % | −0.4 % | +0.15 % |

Both are **converged**, well inside the 5 % criterion. The old N-dependence came from the mask artefact.

### What happens in the pulse (the same at every N)

1. L-H transition at 79 s.
2. Burn access on 50 MW aux. The stiff core plus the 4.04 keV pedestal gives T0 ≈ 24 keV and a P_fus peak of 175 MW. It never reaches 0.95 × 525, so access ends on the 60 s timer.
3. At flat-top P_aux drops to 5 MW, which leaves P_loss ≈ 35 + 5 + ohmic. Martin-08 P_LH is about 67 MW, and holding H-mode needs 0.8·P_LH ≈ 54 MW. The plasma goes back to L-mode, P_fus collapses to about 1-5 MW, and the pulse is resistive (V_loop 0.82 V). The flux budget runs out after 113 s of flat-top.

### Sensitivities at N = 200 (`sens.py`, `runs/sens.json`). Diagnostics, not claims

| change | P_fus MW | f_bs | li3 | H98 | flat-top s |
|---|---|---|---|---|---|
| H held by 50 MW aux all through flat-top | 168 | 0.24 | 0.83 | 1.07 | 1228 |
| T_ped forced back to deep's 6.5 keV (not EPED) | 368 | 0.40 | 0.70 | 1.85 | 3074 |
| R/L_Tc 8 instead of 6 (retuned stiffness) | 280 | 0.31 | 0.89 | 1.70 | 1928 |
| T_ped 6.5 and R/L_Tc 8 | 486 | 0.48 | 0.65 | 1.98 | 4717 |

With the mask fixed and converged, P_fus reaches about 500 MW only if two things hold together:

- a pedestal 60 % above this EPED-type estimate;
- a stiffness threshold that deep/ never used.

Even then f_bs is 0.48 and li is 0.65, not 0.54 and 0.50.

## 4. TORAX cross-check

**Script.** `conv/torax_pulse_small.py` is a copy of deep/torax_pulse.py with two changes:
- n_rho 25 instead of 100;
- HERE points at deep/.

Everything else is unchanged:
- transport: Bohm-gyroBohm, bgb 1;
- L-H formation: Martin-08 with hysteresis 0.8;
- pedestal: set_T_top_n_top.

The pedestal is set to the EPED values: T_ped 4.04 keV, n_e,top 0.785 × 1.3e20 = 1.02e20, ρ_top 0.965. The run went through heavy with t_final 1500 s and dt 1 s, and finished in 24 s with SimError.NO_ERROR. Output: `torax/pulse_eped_n25.nc` and `.log`; `torax_read.py` reads it.

**Earlier attempts.** I tried the full n_rho 100, t_final 6200 run twice.
- The first was killed with rc 143 when the heavy jobs slice ran out of memory.
- The second waited about 40 min in the heavy queue: heavy reserves 7.4 GB for it, based on a past peak. I cancelled it.

**What TORAX does:**
- During access, 50 MW aux plus alpha heating gives P_SOL ≈ 57 MW. Martin-08 P_LH is 66-75 MW at the rising density, so **TORAX never enters H-mode**. The edge T_e stays at 0.3 keV and the pedestal is never applied.
- P_fus peaks at 33 MW at t = 129 s.
- When aux drops to 5 MW, P_fus falls to 4.2-4.9 MW and stays there to 1500 s.

| quantity, flat-top | conv solver, N = 400 | TORAX, n_rho 25 |
|---|---|---|
| P_fus | 4.9 MW | 4.3-4.9 MW (4.56 at 1500 s) |
| f_bs | 0.034 | 0.032 |
| li3 | 0.94 | 0.70 |
| V_loop | 0.82 V | 1.08 V |
| H98 | 0.43 | 0.31 |
| H-mode reached | yes, 79 s to 194 s on 50 MW aux, lost at flat-top | never |

TORAX independently agrees that the flat-top is an L-mode, non-burning plasma (P_fus about 5 MW, f_bs about 0.03). It is more pessimistic than the conv solver during access, because it never reaches H-mode at all.

The li3 gap (0.70 against 0.94) is a current-profile difference. The geometries differ: TORAX uses circular-with-elongation geometry, and the time histories differ too. That gap does not touch the verdict.

The n_rho 25 grid is coarse. But the H-mode shortfall is 57 MW against more than 66 MW, about 15-25 %, and is not a resolution effect [inference].

## 5. Plant ledger (`ledger_conv.py` calls deep/ledger_rerun.q_eng unchanged)

| input (N = 400) | P_ec 0 | P_ec 7.5 MW |
|---|---|---|
| H98 rule, the real converged pulse (P_fus 4.9 MW, 113 s flat-top) | Q_eng 0.12 | 0.12 |
| H-mode locked, diagnostic (P_fus 148 MW, f_NI 0.22, li 0.82) | Q_eng **1.05** | 0.83 |

No converged point lies near 525 MW, so I did not size ECCD at the converged q = 2 radius with deep/mre.py. It cannot lift either row to the 2.4 bar, because ECCD only subtracts from Q_eng.

## 6. Limits of this check (honest labels)

- The pedestal proxy has an assumed calibration (C_PB from one SPARC point) and an assumed ψ to ρ factor. A true EPED run could move T_ped. The direction is likely downward for ARC on the ballooning branch [inference, UNVERIFIED].
- Stiffness (chi_stiff 5, R/L_Tc 6) is deep's choice and is kept unchanged as the "same physics" test. It is not validated for ARC.
- The verdict does not depend on N. It depends on two things:
  - (a) the 5 MW flat-top heating being far below the H-mode threshold (54 MW);
  - (b) EPED-level pedestals giving about 150-175 MW, not 525 MW.
- Either one alone kills the operating point as stated.
- Everything here is a desk model of a speculative design. Nothing here counts as a win.
