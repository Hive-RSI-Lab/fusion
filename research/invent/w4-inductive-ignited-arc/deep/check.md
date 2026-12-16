# Fresh check of the deep simulation: inductive ignited ARC (W4)

Checker verdict: **speculative**. The sim is **not sound** as a basis for the 525 MW / f_bs 0.54 / li 0.50 operating point.
Q_eng after this check is **about 2.4**, range 1.55-2.95. The deep pass claimed 2.67.

All re-runs used `.envs/sys/bin/python` from the repo root. Scratch work stayed outside the repo, and no repo file was edited apart from this one.

## What was re-run

| Run | Result | Agrees with deep.md? |
|---|---|---|
| `deep/transport.py --validate` | 0.963 / -0.38% / 1.048, all PASS | yes |
| Nominal pulse, N=100 | H98 1.976, flat-top 1.503 h, flux to access 89.6 Wb, V_loop 19.15 mV, f_bs 0.538, P_fus 528.5 MW, li3 0.4985, 0 sawtooth crashes | yes, reproduced |
| Same, dt 5x smaller | about 4% change in the headline numbers | time step is acceptable |
| Same, N=50 | P_fus 522 MW | close |
| Same, N=200, same chi0 | collapses after access: P_fus 35 MW, flat-top 129 s, f_bs 0.06, li 0.82, 8 crashes | **no** |
| N=200, chi0 re-bisected to the H98 target | H98 hits the 3.0 search bound; P_fus 273 MW | **no** |
| Energy-only calibration at N=50/100/150/200 | P_fus 530 / 524 / 376 / 310 MW; at N>=100 chi0 sits at the 1e-3 floor and the W target is not met | **no** |
| Stiff-chi mask fixed (`<` changed to `<=`) at N=50/100/150/200 | P_fus 109 / 180 / 113 / 85 MW; lagged stiff chi shows a staircase instability | **no** |
| `deep/ledger_rerun.py` re-run with the sim dicts unchanged | Q_eng 2.671 (5.29 MW ECCD), 3.169 (no ECCD) | yes |

## Problems found

### 1. Grid convergence was never checked, and it fails

**Problem.** The headline point exists only at N=100 and N=50. Doubling the grid to N=200 loses the burn.

**Recalibration does not rescue it.** Re-bisecting chi0 so that W tracks H98 x IPB98 cannot reach the target without H98 at 3.0. Even then P_fus is only 273 MW.

**Missing check.** deep.md reports no grid scan. [measured, this check]

### 2. A numerical transport barrier at the pedestal clamp

**The mask.** The stiff-chi mask is strict, `g.rf < rho_ped`. As a result, the face at rho 0.92 carries chi_stiff = 0, and the total chi there is only about 0.026 m^2/s.

**The resulting jump.** At N=100 the final profile shows a one-cell jump at the clamp: T = 11.5 keV at rho 0.915 against the Dirichlet 6.5 keV at 0.92.

**Effect on the current.** The jump drives a bootstrap spike in the two edge cells: j_bs of 4.8 and 2.9 MA/m^2, about 0.7 MA beyond a smooth profile, or about 9% of Ip. About 25% of the current then sits outside rho 0.9.

**Why it matters.** The barrier is why f_bs is 0.54 and li3 is 0.50. Both numbers drive the ledger. The barrier width scales with the cell size, which is why the result moves with N.

**With the barrier removed.** When the mask is fixed, P_fus falls to 85-180 MW and does not converge either. [measured, this check]

### 3. The calibration sits on the floor

**Problem.** At N=100 the final chi0 is 0.0059, just above the 1e-3 floor.

**What carries the confinement.** Almost all the confinement comes from the clamp barrier and the pedestal boundary value, not from the stiff-core model. "H98 1.98" is therefore a property of the boundary condition plus the artefact. It is not a transport prediction.

**Pedestal value.** The 6.5 keV pedestal is an input, not an EPED-type result. The ARC design point is nearer 4 keV [unverified recollection].

### 4. The q profile and the NTM-ECCD sizing inherit the artefact

**The q profile.** The edge-peaked current gives q0 = 1.16, q=1.5 at rho 0.095 and q=2 at rho 0.27, with T = 24 keV at q=2. For an inductive H-mode with li of about 0.8, q=2 normally sits much further out, near rho 0.7-0.8 [extrapolated, unverified].

**Effect on the ECCD numbers.** `deep/mre.py` sizes the continuous ECCD (5.29 MW) and the on-demand ECCD (0.33 MW) at that hot, central q=2 surface. There ECCD efficiency is highest and j_bs/j is low (0.29).

**Spread across runs.** Across the 20 MRE runs the continuous power already spans 0.9-17.2 MW. At a realistic q=2 location the power is likely toward the upper part of that range.

### 5. Validation check 2 does not test the production stepper

**Problem.** `transport.py --validate` check 2 tests a replica matrix, not `Pulse.step`. The PASS is genuine for the replica. It does not show that the production solver conserves energy or flux.

**Not a sign error.** Checks 1 and 3 are fine, and I found no sign error.

### 6. TORAX was never run

**Problem.** `deep/torax_pulse.py` is configured, but the heavy queue did not start it, as deep.md states. No independent transport code backs the burn point.

## Ledger check (channels)

**Script.** `deep/ledger_rerun.py` calls `refute.corrected()` with the sim values.

**Channels present.**
- access heating at 50 MW
- CS AC loss
- ECCD at 0.35 wall-plug
- ECCD thermal over-credit removed
- f_perp at 0.2

**Result.** No channel is dropped.

**Caveat on how the sim enters the ledger.**
- The Ejima constant C is fitted so that the flux to the end of access equals the sim value, with `burn_access_flux = 0`.
- The resistance factor is fitted to the sim V_flat.
- Because C absorbs li, a change in li alone barely moves Q.

What matters is f_NI (through V_loop), P_fus and the ECCD power.

**Sensitivity, with the deep.md ledger otherwise unchanged:**

| Case | Q_eng |
|---|---|
| as deep (li 0.50, f_NI 0.54, 5.29 MW ECCD) | 2.671 |
| no ECCD | 3.169 |
| li 0.8, f_NI 0.35 (V scaled), 5.29 MW | 2.574 |
| li 0.8, f_NI 0.35, 7.5 MW | 2.422 |
| li 0.8, f_NI 0.35, 10 MW | 2.272 |
| li 0.8, f_NI 0.35, 15 MW | 2.024 |
| li 0.9, f_NI 0.25, flux +10%, 15 MW | 1.983 |
| P_fus 450, li 0.8, f_NI 0.35, 7.5 MW | 2.207 |
| P_fus 400, same | 2.055 |
| P_fus 300, f_NI 0.25, 10 MW | 1.557 |

## Final numbers

**Q_eng_final.** About 2.4. This takes P_fus 525 MW as a design target, not a sim result, and uses a conventional inductive profile (li 0.8, f_NI about 0.35) with about 7.5 MW of continuous ECCD. [extrapolated]

**Range.**
- Low end, 1.55: P_fus 300 MW at the same field, with f_NI 0.25 and 10 MW of ECCD.
- High end, about 2.95: the deep profile holds and ECCD is on-demand only.

**Verdict.** The ledger stays above the bar over most of the range, but the operating point rests on an unconverged transport result. So the verdict is **speculative**, not survives.

## Decisive uncertainty

Two things decide it:
- Whether a grid-converged transport model with a physical pedestal (EPED-type) gives P_fus of about 500 MW at about 5 MW heating in the ARC envelope.
- How much ECCD NTM control needs with q=2 at its realistic radius.

## Cheapest next experiment

**Desk work first.**
1. Fix the mask, and make the stiff chi implicit or smoothed.
2. Replace the 6.5 keV clamp with an EPED-type pedestal.
3. Run N = 100 / 200 / 400 and show that P_fus, f_bs and li converge.
4. Run `deep/torax_pulse.py` through `heavy` as the independent cross-check.
5. Re-run `deep/mre.py` on the converged q profile.

**Then hardware.** Demonstrate sustained NTM suppression with ECCD at q=2 in a high-li inductive H-mode on an existing tokamak, and measure the ECCD power per MA of bootstrap drive.
