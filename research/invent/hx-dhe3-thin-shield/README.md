# HX: D-He3 thin-shield HTS tokamak

**Label: fails.** Nominal Q_eng **0.22**. Pessimistic 0.21, optimistic 0.23, against a bar of 2.0. ARC V0 scores 1.84 on the same ledger.

## Mechanism (the hybrid)

The hybrid chains five walls, where breaking each one is meant to unlock the next:

1. **Fuel.** D-He3 makes about 100 times fewer neutrons per second than ARC's D-T.
2. **Shield and magnet.** With fewer neutrons, most of the inboard shield and the inboard FLiBe can go. The HTS coil then sits closer to the plasma. At the same 23 T peak on the coil, the field on axis rises from 9.2 T to about 12.7 T.
3. **Reactivity and β.** At fixed β_N and q95, plasma pressure scales as B0² and fusion power as B0⁴. The thin shield therefore buys a factor (12.68/9.2)⁴ = 3.61 in fusion power density.
4. **Radiation.** The same higher field and higher temperature raise synchrotron loss. The model counts it with a reflecting wall.
5. **Direct heat.** Almost all of the fusion power is charged particles. In this concept that power goes to the walls and the turbine; no direct converter is assumed, and none would rescue the result (see Sensitivity).

The idea behind it: the D-He3 reactivity penalty might be paid back by the field gain that only an aneutronic fuel allows. It is not paid back.

## Physics chain with numbers (nominal, all printed by model.py)

1. **Calibration.** The 0-D model reproduces ARC V0 (Sorbom 2015 Table 1 geometry, 525 MW).
   - q95 is 6.90, the density is scaled ×0.96, and the volume-average density is 1.25e20.
   - W is 134 MJ, bremsstrahlung 8.6 MW, synchrotron 16.3 MW and transport 119 MW.
   - It needs **H98 1.94** for ARC itself, with β_N 2.60, β_p 1.90, and an LHCD efficiency of γ 0.48 (1e20 A/W/m²).
   - Every D-He3 case is scored at H relative to this 1.94, so the concept is not penalised for this model's pessimism.
2. **Radial build.**
   - The neutron rate is 0.0097 of ARC's, so the shield cut wanted is λ·ln(1/0.0097) = 0.46 m.
   - ARC's plasma-to-coil gap is 0.85 m. After removing the shield and 0.10 m of inboard FLiBe, the gap hits the 0.35 m floor.
   - B0 = 23 T × R_coil/R0 = **12.68 T**, and Ip rises to 10.8 MA at fixed q95.
3. **Plasma.** The point is at fixed β_N 2.60 with T0 chosen for the largest net electric, under f_GW ≤ 1.0.
   - T0 is 30 keV, ⟨n⟩ 2.60e20 (f_GW 0.97), Zeff 1.67 and W 255 MJ.
   - **P_fus is 16 MW**: D-He3 13, D-D(n) 1, D-D(p) 1, D-T from half the D-D tritons 2.
   - P_n is 2 MW (10.8%) and the charged power is 15 MW.
4. **Losses.**
   - Bremsstrahlung is 43 MW and synchrotron 61 MW (wall reflectivity 0.6).
   - Transport is 146 MW (IPB98 at H98 1.94).
   - The plasma therefore needs **235 MW of auxiliary heating**; Q_plasma = 0.069.
5. **Current drive.** f_bs is 0.63 at β_p 1.90. The remaining 4.0 MA is driven at ARC's γ for 72 MW, and ICRF supplies another 163 MW.
6. **Ledger.**
   - Gross 101 MW, recirculating 460 MW (heating and CD 432 MW), **Q_eng 0.22**, P_net −359 MW.
   - The plant burns about 1 kg of He-3 per year.
7. **Root cause.** This is the decisive number, printed at the end of model.py.
   - Take fusion power per (total kinetic pressure)² for 50:50 mixes with flat profiles. D-T at its best temperature beats D-He3 at its best (59 keV) by a factor of **81**.
   - The thin shield buys only ×3.61 in field-to-the-fourth.
   - Even at D-He3's best temperature and with zero losses, ARC's β gives at most 525 × 3.61/81 = **24 MW**.
   - Making 525 MW at this field and T needs β_N ≈ **14.7**.

## Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| ARC geometry R0, a, κ, δ, B0, Ip, ⟨n⟩, ⟨T⟩, f_bs, 23 T coil peak | 3.3 m, 1.13 m, 1.84/1.636, 0.33, 9.2 T, 7.8 MA, 1.3e20, 14 keV, 0.63 | Sorbom et al., Fus. Eng. Des. 100, 378 (2015), arXiv:1409.3540, Table 1 | [measured] (design values) |
| ARC heating 25 MW LHCD at 0.36, 13.6 MW ICRF at 0.70 | as listed | research/invent/common/ledger.py arc_reference() | [extrapolated] |
| Fusion reactivities D-T, D-He3, D-D(n), D-D(p) | Maxwellian ⟨σv⟩ | Bosch and Hale, Nucl. Fusion 32, 611 (1992), theta/xi Maxwellian parametrization as coded in common/physics.py sigv_bh | [measured] |
| Bremsstrahlung with e-e term | W/m³ | Rider form, Eq. 10 of arXiv:2601.00241, common/physics.py brems_rider | [measured] (fit to theory) |
| Synchrotron, wall reflectivity Rw | Rw 0.5 / 0.6 / 0.8 | Albajar et al., Nucl. Fusion 41, 665 (2001), as coded in common/physics.py; Rw values | Albajar [measured fit]; Rw [invented] |
| Transport | IPB98(y,2), H98 = (0.85 / 1.00 / 1.30) × 1.94 | ITER Physics Basis, Nucl. Fusion 39, 2175 (1999); multiplier relative to ARC's own need | [extrapolated] |
| β_N | 2.60 (ARC's own) | calibrated to ARC | [extrapolated] |
| Density limit | f_GW ≤ 1.0 | Greenwald, Plasma Phys. Control. Fusion 44, R27 (2002) | [extrapolated] |
| Profiles n ∝ (1−r²)^0.5, T ∝ (1−r²)^1.0 | | ARC-like peaking | [invented] |
| Fuel mix | nHe3/(nD+nHe3) = 0.5, He-4 and p ash 4% of n_e each | | [invented] |
| Shield e-folding length λ | 0.07 / 0.10 / 0.12 m | typical fast-neutron attenuation of WC/steel-water shields, not taken from a source | [invented] |
| Minimum plasma-coil gap (first wall, vessel, thermal shield, clearances) | 0.40 / 0.35 / 0.30 m | | [invented] |
| Inboard FLiBe removed | 0.10 m | Sorbom 2015 build, approximate | [extrapolated] |
| D-D tritons burned in place | 1.0 / 0.5 / 0.0 | | [invented] |
| CD efficiency | γ × (0.75 / 1.00 / 1.20) of ARC's 0.48 | calibrated to ARC's LHCD | [extrapolated] |
| CD wall-plug, ICRF wall-plug | 0.36 / 0.36 / 0.45; 0.60 / 0.70 / 0.70 | as ARC reference | [extrapolated] |
| Bootstrap | f_bs = 0.63 × β_p/β_p,ARC, cap 0.90 | | [extrapolated] |
| Energy multiplication M_n (no breeding blanket) | 1.0 / 1.05 / 1.10 | | [invented] |
| Extra coil nuclear cryo from the thinner shield | 1.0 / 0.5 / 0.3 MW (printed) | ledger cryo rule, shield sized so the coil sees ARC's neutron dose | [extrapolated] |
| He-3 supply | about 2-3 kg/yr on Earth, about 0.05 GW of D-He3 | research/novel r2 hot-ion-dhe3 (as cited there) | [extrapolated] |

## Ledger result

| Case | B0 (T) | T0 (keV) | P_fus (MW) | Aux needed (MW) | Gross (MW) | Recirc (MW) | Q_eng |
|---|---|---|---|---|---|---|---|
| Pessimistic | 12.12 | 30 | 15 | 324 | 137 | 665 | **0.21** |
| Nominal | 12.68 | 30 | 16 | 235 | 101 | 460 | **0.22** |
| Optimistic | 13.03 | 30 | 16 | 142 | 64 | 277 | **0.23** |

**Dominant load:** heating and current drive, at 632 / 432 / 254 MW. The plant is a driven amplifier with Q_plasma about 0.07. Its gross electric comes mostly from turning the heating power back into heat.

## Sensitivity

No single assumption moves the concept to the bar; the results sit an order of magnitude below it. The model prints the ceilings:

- **β_N × H.** At β_N 4, 6 and 10 with H up to 2× ARC's, the best case is **0.31**.
  - Q_eng plateaus because once heating dominates, the plant recycles heating power at about η_th × η_wallplug ≈ 0.4 × 0.5.
  - The plateau value is set by that recycling, not by fusion.
- **Field (gap floor).** The table runs from a 0.75 m to a 0.25 m floor: B0 9.9 to 13.4 T, and P_fus 5 to 24 MW.
  - Synchrotron loss rises from 18 to 101 MW, so Q_eng moves only from 0.21 to 0.23.
- **Temperature.** Above 30 keV, D-He3 fusion rises only to 27 MW, at 60-80 keV. Synchrotron then reaches 257-459 MW, so the heating needed grows from 235 MW to 612-978 MW.
- **Direct conversion.** No converter can rescue it. Even a perfect converter on all non-neutron power (15 MW charged fusion plus 235 MW of returned heating) gives at most about 250 MWe against 460 MW recirculating, so Q_eng stays below about 0.6.

## Decisive uncertainty

The decisive uncertainty is the **β limit, relative to the 81× D-T advantage in fusion power per pressure squared.**

- This result does not depend on shield physics, confinement or synchrotron details.
- To reach ARC's 525 MW at 12.7 T this design needs β_N ≈ 14.7.
- Tokamak β_N is about 3-4 in conventional aspect ratio. The best spherical tokamak values are about 6-7 (NSTX; Sabbagh et al., Nucl. Fusion 46, 635 (2006), not checked).

## Cheapest experiment to settle it

- **No new experiment is needed to establish the failure.** The decisive number comes from the Bosch-Hale fits and the ARC design point.
- A half-day desk check is enough: re-running model.py with another integrated 0-D/1-D code (for example TORAX with D-He3 reactivity) costs one person-week and no lab money.
- What would overturn it is a stable, steady tokamak equilibrium at β_N ≈ 15 with q95 about 7. A low-field spherical tokamak β-limit campaign (for example a MAST-U or NSTX-U run day, about $0.5-1 M of facility time) could test that, but existing data already bound β_N near 7.

## Honest label

**Fails.** The thin-shield field gain is real (×3.6 in fusion power density) but D-He3 starts ×81 behind. The resulting plant needs 235 MW of heating to make 16 MW of fusion.

## Physical-law check

- Energy is conserved in the ledger. Every heating watt ends as wall heat, and every loss channel (bremsstrahlung, synchrotron, transport) is counted.
- No sorting or non-thermal claim is made, so Rider's bounds do not apply beyond the bremsstrahlung e-e term, which is included.

Run: `.envs/sys/bin/python research/invent/hx-dhe3-thin-shield/model.py` (under 2 s).
