# w6-hot-beryllide-multiplier: a hot, helium-cooled Be12Ti + 1 % Li4SiO4 pebble bed in front of ARC's FLiBe tank

**Wall:** W6 (first wall, neutrons and materials). **Kind:** multiplier on the ARC bar.
**Label:** speculative. The ledger gives 2.18 at the nominal point (2.04 to 2.40). But the bed runs at 1250 K. That is above every irradiation dataset for Be12Ti pebbles and above the HCPB temperature limit for Li4SiO4. Its gain over r2's cold 20 cm beryllium layer at the same coverage is only +0.046.

## Mechanism

r2/blanket-gain promoted a 15-20 cm beryllium layer in front of ARC's FLiBe tank (M_bb 1.59 for 20 cm). About 40 % of all blanket heat lands in that layer (r2 `flibe90_bz100_Be20`, mult share 0.409). In r2 the layer sits at FLiBe temperature and its heat goes to ARC's 0.40 cycle.

This mechanism makes the multiplier its own high-temperature heat source:
- The multiplier is **titanium beryllide Be12Ti**, as 1 mm pebbles in SiC/SiC canisters, 30 cm thick, behind the 2 cm steel first wall. Be12Ti is the high-temperature form of beryllium: it melts near 1800 K and swells and retains tritium less than Be.
- Helium at 8 MPa flows radially **through** the bed, from about 810 K to 1250 K, straight into its own recuperated Brayton turbine.
- The FLiBe tank behind it is unchanged, at 800-900 K on ARC's cycle.

**Found on the way, and the core of the design.** A pure Be12Ti bed thicker than about 15 cm starves the FLiBe tank of neutrons. The bed moderates neutrons to thermal energies, and the titanium in it (6.09 b thermal capture) eats them.
- In the 30 cm bed, 0.637 neutrons per source neutron are captured (n,γ) in the bed itself, and TBR falls to 0.792.
- The fix is to make **1 % of the pebbles Li4SiO4 (Li-6 90 %)**. At thermal energies Li-6 then out-absorbs the Be12Ti by 7.6 to 1. Bed capture falls to 0.117, the bed itself breeds 0.816 tritons per source neutron, and TBR rises to 1.452.
- The multiplier bed has turned into the main, hot blanket: 61 % of the covered blanket heat is deposited in it. The FLiBe tank becomes a cooler second breeder and shield.

Mixed Be/Li4SiO4 pebble beds are known from helium-cooled pebble-bed (HCPB) work. What we have not found in the literature is the combination [unverified literature claim]:
- the bed run at about 1250 K into its own cycle,
- placed in front of a FLiBe tank,
- with only 1 % breeder, used as a capture-suppressor rather than as the main breeder.

**Relation to killed ideas.**
- **r2's 30 cm Be layer** (rejected/w6.md row 2) died on tritium breeding: 3-D TBR 0.942. Pure Be12Ti is worse (3-D 0.821, row 9) because of Ti capture. The 1 % breeder pebbles take the 30 cm Be12Ti bed to 3-D TBR 1.246 at f_cov 0.70, so the thick multiplier no longer fails on breeding.
- **research/invent/w7-hot-zone-topping** (rejected/w7.md rows 14-15) died because a thin front layer captures at most g = 0.31 of the heat, while a 1200 K hot zone needed g ≥ 0.51.
  - Here the hot layer carries 61 % of the covered blanket heat, and g = 0.354 of all plant heat at 1250 K.
  - The topping argument no longer has to carry the result alone: multiplication gives 2.028 by itself, and the hot leg adds +0.155.

## Physics chain (numbers printed by `model.py`, nominal point unless stated)

1. **Neutronics** (`neutronics.py`, OpenMC sphere with the r2 builders, 10^4 particles × 5 batches, std on M about 0.003, on TBR about 0.005).
   - Stack: W armour 0.2 cm, steel FW 2 cm, bed 30 cm (0.90 × packing of solids, 8 % SiC, rest He), FLiBe-90 tank 100 cm, back wall, shield.
   - Pure Be12Ti, packing 0.64:

     | bed | M_bb | TBR | bed (n,γ) |
     |---|---|---|---|
     | 10 cm | 1.2647 | 1.256 | 0.034 |
     | 15 cm | 1.3436 | 1.193 | 0.127 |
     | 20 cm | 1.4230 | 1.068 | 0.279 |
     | 30 cm | 1.5716 | 0.792 | 0.637 |

   - 30 cm bed with breeder pebbles:

     | breeder fraction | M_bb | TBR |
     |---|---|---|
     | 0.5 % | 1.4398 | 1.347 |
     | **1 %** | **1.4156** | **1.452** |
     | 2 % | 1.3968 | 1.527 |
     | 5 % | 1.3758 | 1.586 |
     | 10 % | 1.3461 | 1.569 |
     | 20 % | 1.3143 | 1.520 |

   - Other beds: 40 cm at 1 % gives M_bb 1.4566, TBR 1.495. Packing 0.85 at 30 cm and 1 % gives 1.4694 and 1.524.
   - Reference: FLiBe-90 with no Be (`flibe90_bz100`) has M_bb 1.1216, TBR 1.126.
2. **Why breeder pebbles cost M (hand check, printed).**
   - Thermal absorption per cm of pebble solid: Be12Ti 0.054 /cm (Ti is 0.985 of it), Li4SiO4(90) 40.8 /cm. At 1 % breeder the ratio is 7.64, so Li-6 takes 0.88 of thermal captures. OpenMC gives 82 % less bed (n,γ), which is consistent.
   - Each capture moved from Ti-48 (S_n of Ti-49, 8.142 MeV) to Li-6(n,t) (4.783 MeV) loses 3.36 MeV. 0.521 fewer bed captures per source neutron is 0.124 of M. FW heat also falls by 0.86 MeV/n (fewer thermal neutrons reflected into the steel), which is 0.061 of M.
   - The total M_bb fall is 0.156. The two terms (0.185) slightly over-account it; the rest is redistributed capture in the FLiBe.
   - So the M of a pure Be12Ti bed partly comes from burning neutrons on Ti, which a plant that must breed cannot afford.
3. **Plant multiplication.** The ledger's M_n = 1.2 is mapped onto `flibe90_bz100`. The bed covers f_cov of the blanket.
   - M_n = 1.2 × ((1 − 0.70) + 0.70 × 1.4156 / 1.1216) = **1.420**.
   - Mixed 1-D TBR is 1.354; ×0.92 for 3-D (r2 benchmark B2) gives **1.246**.
4. **Bed heat.** The bed takes 12.17 MeV per source neutron, a share of 0.612 of the case heat. Scaled to ARC's P_n 419.9 MW and f_cov 0.70, that is **272 MW over 153 m²** of first wall (1.78 MW/m² of bed heat per FW area).
5. **Helium through the bed.**
   - Inlet 810 K (recuperator hot outlet of the same cycle), outlet 1250 K: 119 kg/s at superficial 0.21 m/s.
   - The Ergun (1952) drop over a 0.30 m radial pass of 1 mm pebbles at void 0.36 is 5.1 kPa. The circulator power is 0.19 MW, inside the cycle's own 4 % pressure-loss allowance (320 kPa).
6. **Hot cycle** (the w7-sco2-flibe `helium_brayton` function).
   - TIT 1230 K gives η_hot 0.5032 at PR 2.69.
   - 3 % of the bed heat is assumed to leak to the cold side, so P_hot is 264 MW of P_th 747 MW: **g = 0.354**.
   - Plant η_th = 0.354 × 0.5032 + 0.646 × 0.40 = **0.4365**.
7. **New loads in the ledger.** Helium purge and tritium recovery from the bed coolant: 2.0 MW nominal (3.0 / 1.0) [invented]. The circulator is inside the cycle dp allowance.
8. **Bed inventory.** 46 m³ of bed, holding **59 t Be12Ti (41 t of Be)** and 0.63 t Li4SiO4.
9. **Ledger:** Q_eng = 326 / 149 = **2.183**. With the bed held at FLiBe temperature on ARC's cycle (multiplication only) it is 2.028.

## Inputs

| item | value (pess / nom / opt) | citation | tag |
|---|---|---|---|
| ARC R0, a, κ, B0, P_fus | 3.3 m, 1.13 m, 1.84, 9.2 T, 525 MW | Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, Table 1 | [measured] (design values) |
| ARC cycle on the FLiBe part | 0.40 | same, sec. 4 | [extrapolated] |
| ledger M_n 1.2 ↔ r2 `flibe90_bz100` (M_bb 1.1216) | anchor | research/novel/r2/blanket-gain/results/sphere_scan.json | [extrapolated] |
| Be12Ti density | 2.26 g/cm³ | Kawamura et al., FED 69 (2003) 263 | [measured] |
| Be12Ti melting point | about 1800 K | Be-Ti phase diagram (Massalski, Binary Alloy Phase Diagrams, 2nd ed. 1990) [not re-checked] | [measured] |
| Li4SiO4 density | 2.40 g/cm³ | r2 `blanket.li4sio4` | [measured] |
| Ti, Be-9 thermal capture | 6.09 b, 7.6 mb | Mughabghab, Atlas of Neutron Resonances (Elsevier 2006) | [measured] |
| Li-6(n,t) thermal | 940 b | ENDF/B-VIII.0, Brown et al., Nucl. Data Sheets 148 (2018) 1 | [measured] |
| capture Q: S_n(Ti-49), Li-6(n,t) | 8.142, 4.783 MeV | AME2020, Wang et al., Chin. Phys. C 45 (2021) 030003 | [measured] |
| transport | OpenMC sphere, r2 builders and nuclear data | research/novel/r2/blanket-gain; this folder `neutronics.py` | [extrapolated] (1-D) |
| 3-D TBR factor | 0.92 | r2 benchmark B2 | [measured] (against r2's 3-D model) |
| bed thickness | 30 / 30 / 30 cm | design choice | [invented] |
| breeder-pebble fraction | 2 / 1 / 1 % | design choice from the scan above | [invented] |
| pebble packing | 0.64 / 0.64 / 0.85 | 0.64 single-size HCPB beds; 0.85 needs binary beds or blocks | [measured] / [extrapolated] |
| f_cov (share of blanket behind the hot bed) | 0.55 / 0.70 / 0.85 | outboard plus part of inboard, minus ports | [invented] |
| He outlet temperature | 1150 / 1250 / 1300 K | no Be12Ti pebble irradiation data above about 1023 K [unverified] | [invented] |
| He pressure, pebble size, void | 8 MPa, 1 mm, 0.36 | HCPB practice (Hernández et al., FED 124 (2017) 882) [not re-checked] | [measured] |
| Ergun pressure drop | 150/1.75 form | Ergun, Chem. Eng. Prog. 48 (1952) 89 | [measured] |
| He viscosity | 1.865e-5 (T/273.15)^0.7 Pa s | Petersen, Risø-R-224 (1970) | [measured] |
| He Brayton | ec = et = 0.95, recuperator 0.87, CIT 308 K, dp 5 / 4 / 3.5 % | w7-sco2-flibe `helium_brayton` (fit to ARC's quoted points) | [extrapolated] |
| bed heat leaking to the cold side | 5 / 3 / 2 % | design choice | [invented] |
| He purge and tritium recovery load | 3 / 2 / 1 MW | no design | [invented] |
| SiC/SiC canister | 2.7 g/cm³, 8 vol % | Katoh et al., J. Nucl. Mater. 448 (2014) 448 [not re-checked] | [extrapolated] to 1250 K |
| everything else | ARC V0 ledger | research/invent/common/ledger.py | as there |

## Ledger result

| case | M_n | η_th | g | Q_eng | mult only | P_net (MW) | gross (MW) | recirc (MW) | 3-D TBR |
|---|---|---|---|---|---|---|---|---|---|
| ARC V0 bar | 1.2 | 0.40 | 0 | 1.84 | | 119 | 261 | 142 | |
| pessimistic (2 % breeder, f_cov 0.55, 1150 K) | 1.362 | 0.4206 | 0.287 | **2.04** (2.038) | 1.978 | 155 | 304 | 149 | 1.239 |
| nominal (1 % breeder, f_cov 0.70, 1250 K) | 1.420 | 0.4365 | 0.354 | **2.18** (2.183) | 2.028 | 177 | 326 | 149 | 1.246 |
| optimistic (packing 0.85, f_cov 0.85, 1300 K) | 1.516 | 0.4583 | 0.497 | **2.40** (2.398) | 2.107 | 210 | 361 | 150 | 1.347 |

- Bed at the pessimistic point: 218 MW, He 763 → 1150 K, 109 kg/s, Ergun 5.5 kPa, 36 m³ with 46 t Be12Ti.
- Bed at the optimistic point: 400 MW, He 833 → 1300 K, 165 kg/s, 6.3 kPa, 56 m³ with 95 t Be12Ti (66 t Be).
- **Dominant load:** heating and current drive, 88.9 of 149 MW. This mechanism does not touch it. Next come BOP and cooling 32.2 MW, site 9.6 MW, pumps 7.4 MW and fuel 4.0 MW. The new purge and T-recovery load is 2.0 MW.
- **Dominant channel:** multiplication (M_n 1.2 → 1.420) is worth 2.028 − 1.836 = +0.19. The hot leg (264 MW at η 0.503) adds +0.155.

## Sensitivity (nominal, one input at a time)

- **He outlet temperature:** 1000 K → 2.051, 1100 K → 2.110, 1150 K → 2.136, 1300 K → 2.204. The temperature alone cannot push it below the bar, because multiplication alone gives 2.028.
- **Coverage:** 0.30 → 1.973, 0.45 → 2.053, 0.55 → 2.105, 0.85 → 2.260. **The bar needs f_cov ≥ 0.350.**
- **Bed design:**

  | case | Q_eng | 3-D TBR |
  |---|---|---|
  | 10 cm, no breeder | 1.960 | 1.120 |
  | 15 cm, no breeder | 2.039 | 1.079 |
  | 20 cm, no breeder | 2.118 | 0.999, not a plant |
  | 30 cm, no breeder | 2.265 | 0.821, not a plant |
  | 30 cm, 0.5 % breeder | 2.195 | 1.178 |
  | 30 cm, 2 % breeder | 2.175 | |
  | 30 cm, 5 % breeder | 2.167 | |
  | 30 cm, 10 % breeder | 2.150 | |
  | 30 cm, 20 % breeder | 2.130 | |
  | 20 cm, 10 % breeder | 2.073 | |
  | 40 cm, 1 % breeder | 2.246 | |
  | 40 cm, 2 % breeder | 2.234 | |
  | 40 cm, 10 % breeder | 2.199 | |
  | packing 0.85 | 2.253 | |
  | pure Be, 30 cm, no breeder | 2.225 | 1.034, not a plant |

- **Leak 10 %:** 2.170.
- **Ledger anchor:** if the ledger's 1.2 is mapped to an ARC-like 5 cm Be case (M_bb 1.2536) instead of plain FLiBe-90, Q is 2.072, and multiplication only is 1.932. Under this stricter anchor the hot leg is what keeps it above the bar.
- **Against its predecessor, r2's cold Be layer in the FLiBe** (multiplication only, same mapping):

  | layer | f_cov 0.70 | f_cov 1.00 |
  |---|---|---|
  | Be 15 cm | 2.081 (3-D TBR 1.159) | 2.180 |
  | Be 20 cm | 2.137 (3-D TBR 1.107) | 2.256 (3-D TBR 1.137) |

  - At equal coverage the hot Be12Ti bed gains only +0.046. If a cold Be layer can cover the whole blanket while the hot bed cannot, r2's cold Be is the better route.
  - Making r2's 20 cm pure-Be layer hot would give 2.243, but Be at 1250 K is not a credible material (swelling, low melting margin).
  - So the honest value of this mechanism is narrow. It is a multiplier that keeps working as a 1250 K heat source, and a breeding fix that makes a 30 cm bed possible.
- **Against W7:** stacked with the w7-sco2-flibe cycle on the FLiBe part (η 0.4677), Q is **2.402**; multiplication only on sCO2 gives 2.371. With sCO2 on the cold side, the hot leg is worth only +0.03.
- **Single assumption that moves it below the bar:**
  - coverage under 0.35; or
  - a bed thinner than about 12 cm (10 cm gives 1.960); or
  - 1-D M overestimated by about 0.2 in M_n. ΔQ/ΔM_n is about 0.9, and 2.183 − 2.0 = 0.18 [hand estimate from the ledger slope].
  - No single temperature or leak assumption does it.

## Decisive uncertainty

Does a mixed Be12Ti + 1 % Li4SiO4 pebble bed survive years at 1150-1300 K under fusion neutrons, with helium flowing through it straight into a turbine loop?
- **Be12Ti pebbles.** Irradiation data (HIDOBE, HFR Petten) reach only about 1023 K [unverified]. Swelling, tritium retention and sintering at 1250 K are unmeasured.
- **Li4SiO4.** HCPB limits it to about 1193 K (920 °C) because of grain growth and lithium vapour loss (Hernández et al., FED 2018 [not re-checked]). The nominal 1250 K is above that limit. The pessimistic 1150 K is below it and still gives 2.038.
- **Tritium.** The bed breeds about 42 % of the plant's tritium (0.70 × 0.816 / 1.354 [hand estimate from printed numbers]) straight into the 119 kg/s turbine helium. Recovery from the main loop, and permeation through a 1250 K recuperator, are not designed. The 2 MW load is [invented].
- **First wall.** The steel FW is cooled by the 810 K inlet helium. That is at the creep limit of RAFM steel (about 823 K); ODS steel would be needed.

## Cheapest experiment

An out-of-pile anneal of the binary bed.
- Bed: Be12Ti pebbles (1 mm) mixed with 1 % Li4SiO4 pebbles. Pre-implant both with He, or use pebbles from an earlier HFR campaign.
- Conditions: 1000 h at 1150, 1250 and 1300 K under flowing He + 0.1 % H2 purge, in a pebble-bed test section at about 1 MPa mechanical load.
- Measure: sintering and pressure-drop change (Ergun), Li loss from Li4SiO4, Be12Ti-Li4SiO4 interaction at pebble contacts, and tritium/He release on heating.
- Where: the KIT pebble-bed laboratories (HELOKA/pebble-bed test rigs) or the QST Rokkasho beryllide group, both of which make Be12Ti pebbles.
- Rough cost: $0.3-0.5M and about 1 year [unverified].
- Second step: a 14 MeV benchmark of Ti capture and tritium production in a Be12Ti/Li4SiO4 mock-up at JAEA FNS or ENEA Frascati FNG. This checks step 2 directly; cost about $0.5M [unverified].
- Irradiation at temperature in HFR or HFIR is the real test, but it is several $M and years, so not cheap.

## Honest notes

- **Multiplication does most of the work.** At the FLiBe-90 anchor, the same bed at FLiBe temperature already passes (2.028). The hot leg adds +0.155. Against r2's cold 20 cm Be at equal coverage the gain is only +0.046, and r2's cold Be at full coverage (2.256) beats it.
- **Mixed beds are known.** Be + Li4SiO4 mixed pebble beds are HCPB-known. The new parts are the Ti-capture diagnosis, the 1 % breeder used as a capture-suppressor in a 30 cm multiplier in front of a FLiBe tank, and the 1250 K operation.
- **Li4SiO4 above its limit.** At the nominal point the breeder runs above the HCPB limit. Li2TiO3 is more stable at high temperature and could replace it; that case was not run.
- **Beryllium inventory.** 41 t of Be at nominal, 66 t at the optimistic point, against a world mine output of a few hundred t/yr (USGS Mineral Commodity Summaries [unverified]). This is a supply and cost issue, and a toxicity handling issue.
- **Excess TBR.** 3-D TBR 1.246 is far above need. Spare neutrons breed at 4.78 MeV. Going down to 0.5 % breeder gives 2.195 at 3-D TBR 1.178. A thinner FLiBe tank would trade breeding for shielding, which was not modelled.
- **1-D sphere.** The bed covers the whole sphere, and coverage is mixed linearly. Ports, canister walls and the inboard (where ARC has no room for 30 cm) are reduced to f_cov.
- **Packing 0.85** in the optimistic point needs binary pebble beds or sintered blocks, which have their own thermal-stress issues.
- **Pure-bed results.** Thick beds without breeder pebbles (Be12Ti or Be) give higher Q on paper but cannot breed. They are listed in research/invent/rejected/w6.md.

## Deep simulation

The deep simulation is in [deep/deep.md](deep/deep.md). It is a 3-D OpenMC torus (outboard bed modules with slots and ICRF ports, plus the inboard and divertor), a 2-D thermal-hydraulic model of the bed, and the plant ledger run on the refuter's corrected basis.
- **Q_eng is about 1.96 (1.91-2.02), below the target of 2.** Speculative; the claim does not hold as drawn.
- The 3-D bed intercepts 44 % of source neutrons. That is a 1-D equivalent coverage of 0.39, against the 0.438 the refuter found was needed to reach 2.
- A cold 20 cm Be multiplier in the same space scores 1.995. The hot bed buys TBR (1.215 against 1.198), not Q.
- Keeping Li4SiO4 at or below 1190 K costs about 0.02 (1.964 against 1.982 at 1250 K). The pressure wall's hot face reaches about 947 K behind 3 cm of insulation, above the EUROFER limit.
- Li-6 burnup with 5 % breeder pebbles is small: TBR 1.215, then 1.206 at 4 FPY.
- **The fresh check ([deep/check.md](deep/check.md)) kills it: Q_eng 1.965 (1.93-2.02).** The simulation is sound. Routing the first-wall heat to the hot helium, as the design intends, at best ties the cold Be20 option. The hot bed is not a material gain over cold beryllium.
