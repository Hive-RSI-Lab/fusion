# HX (cross-wall hybrids): rejected mechanisms

**Reference ledger** (research/invent/common/ledger.py, ARC V0):
- gross 261.4 MW and recirculating 142.4 MW, giving Q_eng 1.836;
- loads: H&CD 88.9, BOP 28.2, site 9.6, pumps 6.5, fuel 4.0, cryo 3.2 and magnet supplies 2.0 MW.

The bar is 2.0. Every number below is printed by `research/invent/rejected/hx_calcs.py` (run from the repo root with `.envs/sys/bin/python`), except where a row names another model.py.

**Power per pressure squared.** Several rows rest on one comparison: fusion power per (total kinetic pressure)², for 50:50 mixes with flat profiles, counting all fusion energy.
- At ARC's β_N, the plasma pressure is set by the field, so this number decides how much fusion a fuel gives.
- D-He3 is 1/81 of D-T's best (D-He3 at 59 keV).
- Reactivities are from Bosch and Hale, Nucl. Fusion 32, 611 (1992), as coded in common/physics.py.

**Not re-proposed:**
- rejected/w7.md row 14 (hot helium first wall as reheat, at most 1.94);
- rejected/w4.md row 2 (NBI CD, 1.24-1.73);
- rejected/w3.md row 2 (beam-target tail).

The beam row below shows the number for the hybrid version that sits in research/invent/hx-beam-cd-amplifier.

| # | Hybrid (walls) | Calculation | Number that rules it out | Q_eng | Citations |
|---|---|---|---|---|---|
| 1 | **Hot-ion D-He3 in the thin-shield tokamak.** Fusion products or ICRF channelled to ions so Te = Ti/2 (W1 radiation, W2 transport, fuel, magnet) | Lower Te cuts electron pressure at fixed Ti, so power per p² improves from 1/81 to 1/39 of D-T. Thin-shield field gain (12.68/9.2)⁴ = 3.61 | Lossless P_fus at ARC's β_N is 525 × 3.61/39 = **48 MW**, against 525 MW for ARC. The full model at Te = Ti made 16 MW and needed 235 MW of heating | < 0.3 (the full model's ceiling is 0.31 at β_N 6 and H 2× ARC) | Bosch and Hale 1992; Fisch and Rax, Phys. Rev. Lett. 69, 612 (1992), alpha channelling [not checked]; research/invent/hx-dhe3-thin-shield/model.py |
| 2 | **D-He3 thin-shield with a 30 T coil peak** instead of 23 T (magnet plus fuel) | B0 = 12.68 × 30/23 = 16.5 T; gain (16.5/9.2)⁴ = 10.4 | Lossless P_fus is **68 MW**. Synchrotron rises faster than fusion (the gap-floor scan in hx-dhe3-thin-shield: B0 9.9 to 13.4 T moves synchrotron from 18 to 101 MW, while Q_eng only goes from 0.21 to 0.23) | < 0.3 | Albajar et al., Nucl. Fusion 41, 665 (2001); research/invent/hx-dhe3-thin-shield/model.py |
| 3 | **Aneutronic plus direct conversion.** D-He3 thin-shield with a converter on all non-neutron power, including the returned heating power (fuel plus W7) | Ledger with f_dc = 1, waste to turbine, on the nominal thin-shield plant (P_fus 16, P_heat 235, H&CD electric 432 MW) | At η_dc 0.6, **Q_eng 0.42**. A perfect converter (η_dc 1.0) gives **0.56**. The heating loop, not the conversion, is the problem | 0.42-0.56 | research/invent/hx-dhe3-thin-shield/model.py; DCRM 34% measured on WHAM, research/invent/rejected/w7.md |
| 4 | **Transport or β gain that only pays with aneutronic fuel.** Improved H or β_N in the D-He3 thin-shield (W2 plus fuel) | β_N × H/H_ARC table at nominal build | Best case **0.31** (β_N 6, H 2× ARC). Q_eng plateaus because heating is recycled at about η_th × η_wallplug. 525 MW needs β_N ≈ 14.7 | 0.31 | research/invent/hx-dhe3-thin-shield/model.py; ITER Physics Basis, Nucl. Fusion 39, 2175 (1999) |
| 5 | **Catalysed D-D in the thin-shield tokamak** (no He-3 supply problem; fuel plus magnet) | 21.6 MeV per D-D reaction with T and He-3 burnt in place; pure D at its best (16 keV) | Power per p² is 1/39 of D-T, so lossless P_fus is **48 MW**. The neutron rate is also far above D-He3's, so the shield cannot thin as far | < 0.3 | Bosch and Hale 1992 |
| 6 | **Reflecting wall keeps Te high, so LHCD is cheaper** (W1 radiation, W4 current drive): run ARC hotter at fixed β | P_fus ∝ ⟨σv⟩/T² at fixed β; LHCD power ∝ 1/Te (generous: γ ∝ Te). No extra synchrotron counted | Best **1.97** at ⟨T⟩ 20 keV (P_fus 463 MW, LHCD 17.5 MW); 1.94 at 17 keV and 1.90 at 25 keV. D-T fusion at fixed pressure falls faster than LHCD cost does. This overlaps w1-thz-mirror-wall (speculative 1.95) | ≤ 1.97 | Bosch and Hale 1992; Fisch, Rev. Mod. Phys. 59, 175 (1987), γ scaling [not checked] |
| 7 | **Thin shield on D-T so the HTS runs warm and cryo vanishes** (magnet plus first wall) | Zero the whole 3.2 MW cryoplant load | **Q_eng 1.88** even with zero cryo | ≤ 1.88 | common/ledger.py |
| 8 | **Turbine reject heat drives absorption chillers for site cooling** (W7 plus site) | Bound: zero the whole 9.6 MW fixed buildings/site load (chillers only replace the HVAC chiller fraction of it) | **Q_eng 1.97** even with the whole fixed site load removed; 2.02 only if cryo is also zeroed, which nothing here does | ≤ 1.97 | common/ledger.py (site load from plant.py Assumptions) |
| 9 | **Li vapour-box divertor turns surface heat into line light for PV** (W1 radiation, W6 divertor, W7) | PV waste heat is rejected cold: gain = (η_pv − η_th) × 143.7 MW | At η_pv 0.30 (realistic for broadband line light), **−14.4 MW, Q_eng 1.73**. At η_pv 0.50, +14.4 MW and 1.94. Cells in the divertor neutron field also degrade (w1 row 7, w7 row 1) | 1.73-1.94 | Goldston, Hakim and Schwartz, Phys. Scr. T167, 014017 (2016), vapour box [not checked]; research/invent/rejected/w7.md |
| 10 | **A second beam at the beam-target optimum** (300 keV, Q_bt ≈ 1.0), on top of hx-beam-cd-amplifier's 1 MeV CD beam (W3 plus W4) | Marginal gross per wall-plug MW = η_NB(1 + Q_bt(0.8·1.2 + 0.2))·0.40 | **0.39** at η_NB 0.45 and 0.54 at 0.60, against ARC's average of 1.84. Adding 30 MW absorbed gives **Q_eng 1.37-1.50** | 1.37-1.50 | Stix, Plasma Phys. 14, 367 (1972); research/invent/hx-beam-cd-amplifier/model.py (Q_bt table); research/invent/rejected/w3.md row 2 |
| 11 | **Beam CD with fast-ion pressure charged at ARC's own β limit** (W4 plus β) | hx-beam-cd-amplifier nominal with β_N,max = 2.59 | Fast-ion W of 9.9 MJ displaces thermal plasma, so thermal P_fus falls to 440 MW and **Q_eng is 1.62** | 1.62 | research/invent/hx-beam-cd-amplifier/model.py |
| 12 | **Liquid-metal wall to raise power density** (W6 plus fuel) | ARC's fusion power is set by β_N·B⁴ at fixed size, not by wall load | No change in P_fus at fixed β and field: **+0** | 1.84 | Sorbom et al., Fus. Eng. Des. 100, 378 (2015) |
| 13 | **Fusion-fission blanket** (W6 multiplication) | Out of scope: the energy is fission, and the scheme is prior art | Excluded | n/a | Bethe, Phys. Today 32(5), 44 (1979) [not checked] |

## What the HX wall teaches

1. **The thin-shield aneutronic family fails by a large margin.** Rows 1-5 and the hx-dhe3-thin-shield folder all fail. No combination of field, hot ions, transport, β or direct conversion overcomes the 1/81 power per p² at a tokamak β.
2. **The ARC-multiplier hybrids that touch 2-3 walls all land at 1.6-1.97.** Each removed load or added channel is worth at most about 10-15 MW of gross or recirculating power. Only a wall-plug efficiency jump of a factor of 1.5 or more (row 11's parent folder) or a whole-cycle change (w7-sco2-flibe) crosses 2.0.
