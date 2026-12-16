# HX: 1 MeV neutral-beam current drive that is also the fusion amplifier and the fuel source

**Label: fails** at the nominal point.
- Nominal Q_eng **1.82**, pessimistic 0.89, optimistic 2.27. The bar is 2.0 and ARC V0 scores 1.84.
- The optimistic case clears the bar only on an unproven beam wall-plug efficiency of 0.60. That branch is speculative, not a win.

## Mechanism (the hybrid)

ARC buys 25 MW of LHCD at 0.36 wall-plug and 13.6 MW of ICRF at 0.70, for 88.9 MWe in total. This concept replaces both with a 1 MeV D negative-ion neutral beam. The one beam does three jobs that each belong to a different wall:

- **W4, current drive.** The beam drives the 2.89 MA that the bootstrap current does not supply.
- **W3, reactivity.** As it slows down on the thermal tritium, the beam makes beam-target D-T fusion. This energy is credited to the plant.
- **W5, fuel cycle.** The beam deposits deuterium in the core.

The cost lands on a fourth wall, **β**. The fast deuterons carry pressure, and above the β_N limit that pressure displaces thermal plasma.

**Prior art and earlier kills.** This combination re-opens two earlier rejections, so here is exactly why each died and what changes:

- **rejected/w4.md row 2 (NBI CD replacing LHCD).**
  - It died at Q_eng 1.24-1.73, using an ITER-class wall-plug of 0.25-0.35 and γ 0.35-0.45, with no fusion credit.
  - This version adds the beam-target credit and a photoneutralizer wall-plug.
  - Result: the beam-target credit is worth **+0.05** of Q_eng at nominal (1.77 without it, 1.82 with it). So the hybrid coupling does **not** escape the kill. Only the wall-plug assumption moves the answer.
- **rejected/w3.md row 2 and the r1 beam-target amplifier** (research/novel/r1/contrarian.critique.md).
  - Beam-target fusion was killed as a power source because the marginal electric return per wall-plug MW is below 1 (Q_tail at most about 1).
  - Here the beam is not added for fusion. It replaces current drive that must be paid for anyway, so the fusion is a by-product.
  - That framing is right, but the number is small. At 1 MeV, Q_bt is only **0.48**: the beam energy is far above the D-T cross-section peak, and 61% of it goes to electrons.
- **NBI current drive itself** is standard: ITER, JT-60U N-NB, and the DEMO studies all use it. The two-component torus is the original beam-target scheme (Dawson, Furth and Tenney, Phys. Rev. Lett. 26, 1156 (1971), not checked).

## Physics chain with numbers (nominal, all printed by model.py)

1. **Beam power.**
   - ARC's LHCD implies γ_LH = n20·R·I/P = 1.30 × 3.3 × 2.89/25 = 0.495.
   - At γ_NB 0.30 the beam needs P_NB = 1.30 × 3.3 × 2.89/0.30 = **41.3 MW** absorbed. This is above ARC's 38.6 MW of heating, so no ICRF is needed.
2. **Slowing down** (classical Stix, Te 16 keV, n_e 1.5e20 where the beam deposits).
   - E_c is 276 keV and τ_s 0.97 s; 39% of E_b goes to ions.
   - Each 1 MeV ion makes 0.0273 D-T fusions, so **Q_bt = 0.48** and beam-target power is 19.8 MW.
3. **Fast-ion β.**
   - W_fast = 0.8 × (P_NB/E_b) × ∫E dt = **9.9 MJ**, against 117 MJ thermal. β_N total = 2.59 × (117 + 9.9)/117 = 2.81.
   - That is below the assumed limit of 3.0, so thermal fusion stays at 525 MW. P_fus = 525 + 19.8 = 545 MW.
4. **Wall-plug.** H&CD electric is 41.3/0.45 = **91.7 MW**, against ARC's 88.9.
   - The extra 2.8 MW, plus 2.0 MW of beamline cryopumps, plus the 0.01 loss of M_n to the ducts, eat the gross gain from 20 MW more fusion.
5. **Ledger.** Gross 270, recirculating 149, P_net 121, **Q_eng 1.82**.

The beam-target curve (also printed) shows why the hybrid is weak:

- Q_bt peaks near 1.0 at E_b 300 keV and Te 18 keV.
- But γ_NB falls at low beam energy, and a 300 keV beam does not reach ARC's core at 1.3e20.
- At the 1 MeV needed for core current drive, Q_bt is 0.34-0.58 over Te 10-22 keV.

## Inputs

| Input | Pess / nom / opt | Source | Tag |
|---|---|---|---|
| ARC R0, a, Ip, f_bs, ⟨n⟩, ⟨T⟩, volume 141 m³, β_N 2.59, 525 MW | as listed | Sorbom et al., Fus. Eng. Des. 100, 378 (2015), arXiv:1409.3540, Table 1 | [measured] (design values) |
| ARC heating 25 MW LHCD at 0.36, 13.6 MW ICRF at 0.70 | as listed | common/ledger.py arc_reference() | [extrapolated] |
| Beam energy E_b | 1000 keV | ITER heating beam design energy (Hemsworth et al., Nucl. Fusion 49, 045006 (2009), not checked) | [extrapolated] |
| NB current-drive figure of merit γ_NB (1e20 A/W/m²) | 0.20 / 0.30 / 0.40 | JT-60U N-NB measured about 0.155 at Te0 about 14 keV with 360 keV beams (Oikawa et al., Nucl. Fusion 40, 435 (2000), not checked); ITER 1 MeV predictions 0.2-0.4 (ITER Physics Basis ch. 6, Nucl. Fusion 39, 2495 (1999), not checked); γ ∝ Te | [extrapolated] |
| Beam wall-plug efficiency η_NB | 0.28 / 0.45 / 0.60 | ITER gas-neutralizer system about 0.28-0.30 (Hemsworth 2009); Siphore laser photoneutralizer 0.64 projected at 1 MeV (arXiv:1911.12210, as cited in research/novel/r1/contrarian.critique.md) | 0.28 [extrapolated]; 0.45 and 0.60 [invented] (no photoneutralizer has run on a beam) |
| Slowing down: E_c, τ_s, dE/dt = −(2E/τ_s)(1 + (E_c/E)^1.5) | formula | Stix, Plasma Phys. 14, 367 (1972); common/physics.py stix_Ec, stix_ion_fraction | [measured] (classical theory, matched on JT-60U and DIII-D NBI) |
| D-T cross-section | σ(E_cm) | Bosch and Hale, Nucl. Fusion 32, 611 (1992), Table IV. Fit range ends at 550 keV; 1 MeV D on cold T is 600 keV c.m., so slightly beyond | [measured] |
| Te and n_e where the beam deposits | Te 12 / 16 / 20 keV; n_e 1.5e20 | ARC core with peaking | [invented] |
| Ion mix | D 0.425, T 0.425, He 0.04, Ne-like 0.01 of n_e | Zeff about 1.5 | [invented] |
| Fast-ion β weight (anisotropy, orbit losses) | 1.0 / 0.8 / 0.7 | | [invented] |
| β_N limit (thermal + fast) | 2.70 / 3.00 / 3.50 | ARC runs at 2.59; a Troyon-type limit of about 3-3.5 is usual in H-mode | [extrapolated] |
| Thermal fusion against pressure | P ∝ W_th² at fixed T | | [extrapolated] |
| M_n loss to beam ducts | −0.02 / −0.01 / −0.005 from 1.2 | | [invented] |
| Beamline cryopumps, cooling water, controls | 3 / 2 / 1 MWe | | [invented] |
| ICRF top-up if P_NB < 38.6 MW | at 0.70 wall-plug | ARC reference | [extrapolated] |

## Ledger result

| Case | P_NB (MW) | Q_bt | P_fus (MW) | H&CD electric (MW) | Gross (MW) | Recirc (MW) | Q_eng | Without beam-target credit |
|---|---|---|---|---|---|---|---|---|
| Pessimistic | 61.9 | 0.39 | 475 | 221.1 | 244 | 275 | **0.89** | 0.85 |
| Nominal | 41.3 | 0.48 | 545 | 91.7 | 270 | 149 | **1.82** | 1.77 |
| Optimistic | 31.0 (+7.6 ICRF) | 0.55 | 542 | 62.5 | 268 | 118 | **2.27** | 2.23 |

**Dominant load:** heating and current drive in every case, at 221 / 92 / 63 MWe.

In the pessimistic case, fast-ion pressure pushes β_N to 2.89 against a 2.70 limit. Thermal W drops to 108.5 MJ and thermal fusion to 450 MW. With no β cost, that case would score 0.99.

## Sensitivity

The table of Q_eng over (γ_NB, η_NB), with other inputs nominal:

| γ_NB \ η_NB | 0.28 | 0.36 | 0.45 | 0.55 | 0.64 |
|---|---|---|---|---|---|
| 0.15 | 0.82 | 1.01 | 1.20 | 1.39 | 1.54 |
| 0.20 | 1.01 | 1.23 | 1.44 | 1.65 | 1.82 |
| 0.30 | 1.32 | 1.57 | 1.82 | 2.05 | 2.23 |
| 0.40 | 1.50 | 1.74 | 1.96 | 2.16 | 2.31 |
| 0.50 | 1.61 | 1.83 | 2.03 | 2.19 | 2.31 |

What it takes to cross the bar:

- **Nominal case:** η_NB must be at least **0.528**.
- **Optimistic case** (γ 0.40, Te 20 keV): η_NB must be at least 0.457.
- **Pessimistic case:** it needs 0.906, which is impossible.
- **At the only measured-class η_NB (0.28):** no γ up to 0.5 reaches even 1.7.

The β tax also matters. ARC already runs at β_N 2.59. If that is the real limit, the fast ions displace thermal plasma and the nominal case drops to **1.62**; at a 2.70 limit it scores 1.72.

## Decisive uncertainty

The decisive uncertainty is the **wall-plug efficiency of a 1 MeV negative-ion beam with a non-gas neutralizer**, which must be at least 0.53, together with γ_NB at least 0.30 at ARC's density.

- Gas-neutralizer beams sit at about 0.3, and the result scales almost one-for-one with η_NB.
- The beam-target and fuelling channels are real but small (+0.05).

## Cheapest experiment to settle it

Run a cavity photoneutralizer on an existing negative-ion test stand at reduced energy.

- Example: a high-finesse optical cavity around a 100-200 keV D⁻ beam at an existing negative-ion facility, such as the ELISE or BATMAN-class sources in Garching or the Cadarache negative-ion stands.
- It would measure neutralization fraction against stored-cavity power and give the plug-to-neutral efficiency.
- Rough cost: **$3-6 M and 2-3 years** [invented estimate].
- A neutralization above 0.9 with cavity losses under about 10% of beam power would put η_NB at 0.5-0.6. That is the only branch where this concept clears 2.0.
- γ_NB at Te ≥ 16 keV is already partly settled by JT-60U data and will be by JT-60SA N-NB runs at no extra cost.

## Honest label

**Fails** at nominal: 1.82, below ARC's own 1.84. The hybrid coupling (beam-target plus fuelling on top of current drive) is worth only +0.05 in Q_eng.

Above the bar is reached only with η_NB ≥ 0.53, which no beam system has demonstrated. That branch (optimistic 2.27) is speculative.

## Physical-law check

- The beam-target gain uses classical slowing down with no claim of non-thermal sorting.
- The 61% of beam energy that goes to electrons is counted as plasma heating, ending on the walls through the ledger's P_heat.
- Fast-ion pressure is charged against the β limit.
- Energy is conserved in the ledger: the beam power enters as P_heat, and beam-target fusion enters with its 80% neutron share.

Run: `.envs/sys/bin/python research/invent/hx-beam-cd-amplifier/model.py` (under 1 s).
