# W2 multiplier: alpha-channelling torque for E×B shear on ARC

**Label: fails.** Nominal Q_eng is **1.91**, below the bar of 2.0. The pessimistic point gives 1.74 and the optimistic point 2.40. The optimistic point rests on two things nobody has shown:

- alpha channelling at 40 % in a tokamak;
- the channelling wave dumping its momentum outside the confined plasma.

| Point | Q_eng | net core torque | Mach (ρ = 0.5) | h |
|---|---|---|---|---|
| pessimistic | 1.74 | 1.6 N·m | 0.005 | 1.0005 |
| nominal | 1.91 | 14.6 N·m | 0.065 | 1.0195 |
| optimistic | 2.40 | 42.5 N·m | 0.251 | 1.1255 |
| control: same seed wave, no confinement gain | 1.79 / 1.74 / 1.80 | 0 | 0 | 1 |

Run from the repo root (under a second). It reuses the h → Q_eng solver in `../w2-tuned-tail-icrf/arc_h.py`:

```
.envs/sys/bin/python research/invent/w2-alpha-torque-shear/model.py
```

`rejected_calc.py` in this folder computes the rows of `research/invent/rejected/w2.md` (NBI torque, beam-target fusion, ICRF T tail, electrode, isotope mix, negative triangularity) with the same solver and ledger.

## The mechanism

ARC has no neutral beams, so it rotates only intrinsically and weakly. The rotation shear that helps present tokamaks, and is part of their measured H98, is missing.

Alpha channelling can supply a torque that does not come from the grid:

1. A channelling wave (Fisch & Rax 1992) moves each alpha outward while taking its energy.
2. Each expelled alpha carries charge 2e across the flux surfaces, so channelling is a radial current I_r = 2e·f_ch·Ṅ_α.
3. The bulk plasma carries the return current. The j_r × B_θ force on it is a toroidal torque of I_r·Δψ_p, where ψ_p is the poloidal flux per radian crossed.

Fetterman & Fisch proposed this channelling-driven rotation (2008 PRL 101 205003 for rotating plasmas; tokamak counter-current rotation 2010†). This folder scores it on the ARC plant and adds the angular-momentum bookkeeping that decides it.

**Conservation of angular momentum, and what it costs.**

- The wave can move an alpha across Δψ only if it takes up the alpha's change in canonical toroidal momentum, Z e Δψ. That is the Fisch-Rax condition n_φ ΔE/ω = Z e Δψ.
- The wave then returns that momentum to whatever absorbs it.
- If the wave damps inside the confined plasma, its momentum exactly cancels the j_r × B torque. The net torque is zero and only a weak torque dipole is left. Ochs & Fisch 2021† make the same point.
- A net core torque survives only for the share of the wave that damps outside the confinement zone (edge, SOL, antenna). The model carries this as f_core_damp, the fraction of the wave's momentum returned inside the core: 0.7 / 0.3 / 0.1 (pessimistic / nominal / optimistic).
- In the w4 alpha-channel LHCD design (`research/invent/w4-alpha-channel-lhcd`), the wave damps on core electrons, so f_core_damp ≈ 1 and that design gets **no** torque. The two folders therefore do not stack, and nothing is double-counted.

**Energy.**

- The channelled power P_ch = f_ch·P_α is re-deposited in the plasma wherever the wave damps. It stays as plasma heating, so it is not new power and not counted twice.
- The power the torque puts into the flow is computed as τ·Ω: 0.26 MW nominal. It comes out of the alpha energy and is dissipated back into the plasma.
- The seed wave is launched ICRF-band power, charged at the 0.70 wall-plug. It counts as heating and also serves as the ICRF burn-control floor.
- Alphas expelled before they give up their energy are lost heating: f_hot·P_α.

## Physics chain (nominal, as printed)

1. **Alphas:** Ṅ_α = 1.863e20 /s at P_fus 525 MW. Birth profile n_D n_T ⟨σv⟩ (Bosch-Hale, checked: ⟨σv⟩(10 keV) = 1.136e-22 m³/s); mean birth ρ 0.46.
2. **Channelling:** f_ch = 0.20, so P_ch = 21.0 MW and the radial current I_r = **11.9 A**.
3. **Flux crossed:** with j ∝ (1 − ρ²)^0.5, ψ_p(edge) = 2.43 Wb/rad, and the birth-weighted mean flux crossed to the edge is 1.75 Wb/rad.
4. **Torque:**
   - gross j_r × B torque **20.8 N·m**;
   - 30 % of the wave momentum is returned inside the core, leaving a net core torque of **14.6 N·m**;
   - for scale, 1 MW of 1 MeV tangential D beam gives 0.67 N·m (momentum flux 2P/v at R_tan = R0), so this equals about 22 MW of such a beam.
5. **Rotation:**
   - bulk-ion moment of inertia 6.80e-4 kg·m²;
   - τ_φ = τ_E·h = 0.82 s;
   - Ω = 1.76e4 rad/s, v_φ 58 km/s, c_s(ρ = 0.5) 895 km/s, so **Mach 0.065**.
   - The E×B shear rate is about 4.0e3 /s, against an ITG growth rate of about 1.6e5 /s (ratio 0.03).
6. **Confinement:** h = 1 + c_M·M = 1 + 0.30 × 0.065 = **1.0195**.
7. **Plant:**
   - I_p 7.77 MA, β_N 2.60, f_bs 0.63;
   - P_LH 24.6 MW;
   - P_IC 10.2 MW (seed included);
   - hot-alpha loss 3.2 MW.
8. **Ledger:** **Q_eng 1.91**. P_net 124 MW, gross 260 MW, recirculating 136 MW.

| Load (nominal) | MW |
|---|---|
| heating and current drive | 83.0 |
| cooling water, air, BOP | 28.0 |
| buildings, site, control | 9.6 |
| coolant pumps | 6.4 |
| fuel cycle, vacuum | 4.0 |
| cryoplant | 3.2 |
| magnet supplies | 2.0 |

**The dominant load is heating and current drive (83.0 MWe), mostly the 24.6 MW of LHCD.** The torque is large by beam standards. The reactor plasma is just very heavy in momentum terms: the fuel ion sound speed at 20 keV is about 900 km/s. Twenty newton-metres buys only about Mach 0.07.

## Inputs

† = reference recalled, not re-checked against the paper in this round.

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| ARC geometry, I_p, n, T, β_N, f_bs, P_fus, P_LH, P_IC | as in `arc_h.py` | Sorbom et al. 2015, Fus. Eng. Des. 100 378 (arXiv:1409.3540), Table 1; common/ledger.py | measured (design) |
| LH and ICRF wall-plug efficiency | 0.36, 0.70 | reactor/plant.py | extrapolated |
| D-T reactivity | Bosch-Hale parametrisation | Bosch & Hale 1992, NF 32 611, Eq. 12-14, Table VII | measured |
| T(ρ), n(ρ) | T0 = 27 keV, (1 − ρ²); n peaking 1.15 | Sorbom 2015; Angioni et al. 2007 NF 47 1326† | measured (design) / extrapolated |
| current profile j ∝ (1 − ρ²)^ν | ν = 0 / 0.5 / 1 | cylindrical estimate, Wesson *Tokamaks* Sec. 3.3; a broad current suits high-f_bs ARC | extrapolated |
| channelled fraction f_ch | 0.10 / 0.20 / 0.40 | Fisch & Rax 1992 PRL 69 612; Herrmann & Fisch 1997 PRL 79 1495† (theory up to ~0.6); never measured in a tokamak | invented |
| exit radius of channelled alphas | 0.85 / 1.0 / 1.0 | the channelling design puts alphas out at the edge | invented |
| f_core_damp (wave momentum returned in core) | 0.7 / 0.3 / 0.1 | momentum balance above, Ochs & Fisch 2021† | invented |
| seed wave power | 20 / 10 / 5 MW absorbed | w4-alpha-channel-lhcd uses a 5 MW seed plus 5 MW IBW | invented |
| hot-alpha loss f_hot | 6 / 3 / 2 % of P_α | same as the w4 folder | invented |
| momentum confinement τ_φ/τ_E | 0.7 / 1.0 / 1.2 | τ_φ ≈ τ_E in JET and DIII-D: de Vries et al. 2008 NF 48 065006† | extrapolated |
| c_M = dh/dM | 0.10 / 0.30 / 0.50 | DIII-D hybrid torque scan: H98 falls about 20 % from co-NBI (core M ≈ 0.5-0.6) to balanced, Politzer et al. 2008 NF 48 075001† | extrapolated |
| Mach evaluated at ρ = 0.5, rigid Ω | | | invented |
| β_N cap, ICRF control floor | 2.8 / 3.0 / 3.5; 13.6 / 5 / 5 MW | as in the tuned-tail folder | extrapolated / invented |

## Sensitivity (one input moved from nominal)

| Change | Mach | h | Q_eng |
|---|---|---|---|
| f_ch 0.10 | 0.032 | 1.0097 | 1.85 |
| f_ch 0.40 | 0.133 | 1.0398 | 1.98 |
| c_M 0.10 | 0.064 | 1.0064 | 1.83 |
| c_M 0.50 | 0.066 | 1.0329 | 1.95 |
| τ_φ/τ_E 0.5 | 0.032 | 1.0097 | 1.85 |
| seed 20 MW | 0.065 | 1.0195 | 1.81 |
| seed 5 MW | 0.065 | 1.0195 | 1.92 |
| f_hot 10 % | 0.065 | 1.0195 | 1.80 |
| exit at ρ = 0.8 | 0.036 | 1.0109 | 1.86 |
| f_core_damp 0.7 | 0.028 | 1.0083 | 1.84 |
| f_core_damp 1.0 (wave damps in the core, as in w4) | 0 | 1 | 1.79 |
| flat current | 0.053 | 1.0158 | 1.90 |
| β_N ≤ 2.8 | 0.065 | 1.0195 | 1.91 |
| control floor 13.6 MW | 0.065 | 1.0195 | 1.87 |

Thresholds, other inputs nominal:

- the nominal reaches the bar at **f_ch = 0.464**, or at **c_M = 0.696**;
- no seed power in 0-40 MW, and no f_core_damp in 0-1, brings the nominal to the bar;
- on the optimistic point, a single assumption drops it to the bar: **f_ch below 0.102** or **c_M below 0.127**.

## Decisive uncertainty

**Can a channelling wave be made to give up its toroidal momentum outside the confined plasma, while still channelling a large fraction (≳ 0.4) of the alpha power?**

Both halves are open:

- tokamak alpha channelling has never been demonstrated at any fraction;
- angular-momentum conservation cancels the torque whenever the wave is absorbed where it does its work.

A secondary uncertainty is whether a Mach of 0.1-0.25 at reactor ρ* gives the c_M ≈ 0.3-0.5 seen in DIII-D, where turbulence and rotation shear were measured at ρ* about three times larger.

## Cheapest experiment

**A channelling-sign torque test with fast ions in place of alphas.**

- Use the mode-converted IBW or the "three-ion" ICRF scheme on ASDEX Upgrade or JT-60SA to drive a well-defined radial fast-ion flux with NBI or ICRF fast ions.
- Measure the radial fast-ion loss current (FILD, scintillator probes) together with the change in core toroidal rotation (CXRS) as the antenna phasing (n_φ sign) flips.
- This settles two things: whether net torque survives momentum return, and its size per ampere of radial fast-ion current.
- The TFTR IBW channelling experiments (Darrow et al. 1996 NF 36 509†) are the precedent.
- Rough cost: two or three run days plus modelling, about €1-2 M [invented].

**Cheaper first step:** a full-orbit calculation with ORBIT or ASCOT of the canonical-momentum exchange for an ARC IBW spectrum, to get f_core_damp. That is a few person-months.

## Why "fails"

- At nominal inputs the torque is real but small against the plasma's angular momentum. Mach 0.065 gives h = 1.02, which is below the 1.024 that ARC needs. After the 10 MW seed (14.3 MWe) and 3.2 MW of hot-alpha loss, the plant reaches 1.91.
- With the wave damped in the core, as every channelling design so far assumes, the torque is exactly zero by momentum conservation, and Q_eng is 1.79 (worse than ARC).
- The optimistic 2.40 needs f_ch = 0.40 *and* the wave momentum dumped at the edge. That combination is unshown, so it is speculative at best.
