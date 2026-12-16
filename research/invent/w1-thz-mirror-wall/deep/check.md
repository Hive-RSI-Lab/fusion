# Check of the deep simulation: THz-mirror first wall (W1, r1)

**Verdict: speculative. Final Q_eng 1.858 (range 1.836-1.90). The simulation is sound for what it computes.**

The transport, the emissivity and the ledger hold up under re-run, a seed change and a finer table. The proposer's
1.952 does not survive. Even granting every point at once gives 1.904, which is still under the 2.0 bar.

The real 0.02 gain over ARC rests on an [invented] opening and absorber inventory and on an [invented] plug and polish
survival in service. Neither has been measured, so the result stays speculative rather than survives.

## What was re-run

All runs used a scratch copy of `deep/`, `model.py`, `research/invent/common` and `reactor/`, so nothing in the repo
was overwritten. The interpreter was `.envs/process/bin/python` (numba).

| Run | Result | Against deep.md |
|---|---|---|
| Full `run_deep.py` (398 s wall, 319 MB) | Every config P, V1-V4, S1 and the ledger are bit-identical to `deep/results.json` | Reproduces exactly (same seeds, deterministic code) |
| Ledger, `model.plant(dP)` | plant(0) 1.8359 = ARC reference. dP 1.32 → 1.8577, 2.0 → 1.869, 9.15 → 2.000, 13.6 (ICRF cap) → 2.094 | No channel dropped. ICRF is cut with η 0.70 and LHCD is kept. Mirror plugs, chokes and polish carry no recirculating power, which is reasonable. |
| Nominal unmodified / mirror, 3e5 rays, seeds 51, 99, 1234 | dP 1.27, 1.37, 1.30 MW → Q 1.857, 1.859, 1.857 | Seed scatter (0.05 MW) matches the stated errors |
| Same, with the EC table refined (31→61 angles, 30→45 temperatures), seed 51 | Unmodified 7.24 vs 7.34 (−1.3 %), mirror 5.98 vs 6.06 (−1.4 %), dP 1.26 vs 1.27 → Q 1.857 | The table resolution was not tested in deep.md. It moves the absolute P by about 1 % and the saving by under 1 %. |
| `ectable.larmor_check()` (all y, all angles, vs (2/3)⟨u⊥²⟩) | ratio 0.99987-0.99990 at 1, 10 and 27 keV | The emissivity normalisation is right to 1e-4 at the reactor temperature |
| `ectable.kirchhoff_ecrh_check()` (2nd-harmonic X, ⊥) | ratio 0.987 / 0.957 / 0.878 at 0.3 / 1 / 3 keV | It tends to 1 as T falls, as the docstring expects. The deficit grows about 20Θ (finite-Larmor-radius plus relativistic terms), so this check validates the absorption only in the cold limit. At 27 keV only Kirchhoff (exact by construction) and the Larmor check carry it. |
| Analytic thick limit, α 100 m⁻¹, black wall: ratio A_pl/(4αV) = 213.6/(4·100·153.0) | 0.00349 analytic vs backward 0.003463 | Agrees to under 1 %. Energy conservation holds in both the thin and thick limits. |

## Problems found

None changes the verdict or moves Q_eng by more than 0.002.

1. **V2b is weaker than "all |z| ≤ 0.97" suggests.**
   - In 5 of the 6 cases with α ≥ 0.3, the forward MC is above the backward (z −0.74, −0.47, −0.92, −0.97, −0.77). With
     forward errors of 2-9 %, the test resolves only about 5 %.
   - The forward MC shares the geometry, wall-sampling and region routines with the backward code. It is
     independent only in transport direction, and it uses a grey wall at uniform α. So it does not test the Fresnel
     and Jones reflections, the s/p polarisation sampling or the X/O mode split.
   - My analytic thick-limit check above agrees with the backward code to under 1 %. So the systematic sign points
     to forward-MC noise, not a backward bias.
2. **Convergence was tested only in the plasma step (V3).**
   - The angle and temperature grid of the emissivity table was not tested. I did that above: it changes about 1 % of
     the absolute P and does not affect the saving.
   - The momentum grid (ntau 320 × nmu 160) and the y bin (0.01) were not refined by me or by deep.md. The Larmor
     check at 1e-4 bounds their effect on the total emission.
3. **Misdescription of the step.**
   - deep.md says "step 3 cm, 3 mm floor near resonances". In the code, the 3 mm (geo[6]) is the vacuum step floor.
     Inside the plasma the step is a fixed 3 cm, and the resonance optical depth is handled by bin-integrating G over
     the y range of the step.
   - V3 shows this is converged, so it is a wording error, not a bug.
4. **Vacuum refractive index at the fundamental.**
   - The y range starts at 0.7. At the axis, ω_pe²/ω_ce² ≈ 0.22, so X-mode is cut off below about 1.19 ω_ce and N = 1
     is poor for harmonic 1.
   - Harmonic 1 carries 0.019 of 7.35 MW (about 0.3 %), so the effect is negligible.
5. **Polarisation-kept specular reflection favours the mirror.**
   - The 8-26 % benefit below Albajar for a "specular_preserved" wall rests on linear X/O mode-following at the plasma
     edge. That approximation is [invented] and not validated here.
   - It favours the mirror, and the mirror is already below the bar, so it cannot rescue the claim.
6. **Black baseline ports.** In the unmodified wall, ports and gaps have 0 albedo. This may overstate the unmodified
   loss (0.48 + 0.37 MW) and so the saving. The effect is bounded by those 0.85 MW and is [invented] in size.
7. **Saving errors.** The saving errors combine the two walls in quadrature, but they share a seed and so are
   correlated. The quoted ±0.05 MW is therefore conservative. The three-seed scatter agrees with it.
8. **The spectrum truncation is harmless.** Harmonics above 20 carry under 0.6 % of P and are identical for both walls
   (optically thin). Stopping at y 29 loses nothing that matters.
9. **The Albajar excess (V4) is only partly explained.** About half of the 12-17 % excess at low R_w is volume (153 vs
   141 m³). The fit's own accuracy was not checked, by deep.md or by me. This does not enter the saving, because both
   walls are computed directly.
10. **The pessimistic/optimistic range does not span the real uncertainty.** It varies wall quality inside a fixed
    inventory, so the saving stays at 1.28-1.47 MW. The real spread comes from the cases below:

| Case | Saving (MW) | Q_eng |
|---|---|---|
| Plugs, chokes and polish fail in service (mirror reverts to the as-built wall) | 0 | 1.836 [extrapolated] |
| Deep nominal | 1.32 | 1.858 |
| Polish stays as new | 2.34 | 1.875 |
| Critique branch B (ARC's R_w 0.8 is real, from loss the model omits) | about 2.6 | about 1.88 [invented] |
| Everything granted at once (not physical) | 4.00 | 1.904 |

The model.py finding in deep.md is right. The good-conductor Fresnel limit is A = 2√(2ε0ωρ) = √(16π ε0 f ρ), so
model.py's √(8π ε0 f ρ) is low by √2. V1 confirms this to 0.5 %.

## Final numbers

- **Q_eng 1.858, range 1.836-1.90**, against the 2.0 bar, which needs 9.15 MW saved. No case reaches 2.0.
- Verdict **speculative**. The physics of the transport is validated, but the size of the gain rests on the [invented]
  inventory and in-service survival.
- **Decisive uncertainty.** The in-service THz reflectivity and opening inventory of the whole vessel, against what
  ARC's power balance assumed. That covers the throat albedo, the port-plug and gap albedo, and whether the plugs and
  polish survive.
- **Cheapest experiment.** Cavity ring-down (photon lifetime) at 0.3-1 THz in a metal vessel mock-up with 2-5 % open
  area, with ports plugged and unplugged. Add THz-TDS or FTIR reflectance of W coupons before and after plasma
  exposure. The cost is tens of kUSD.
