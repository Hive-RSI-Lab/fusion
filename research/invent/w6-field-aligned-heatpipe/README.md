# w6-field-aligned-heatpipe: toroidal lithium heat-pipe outboard blanket

**Wall:** W6 (first wall, neutrons and materials). **Kind:** multiplier on the ARC bar.
**Label:** speculative. The ledger gives 2.07 at the nominal point. But it rests on a lithium heat pipe with volumetric nuclear heating, working in 6 T at 1400 K with TZM walls under irradiation. Nobody has built one.

## Mechanism

ARC's blanket gives all its heat to FLiBe at 800-900 K, and the cycle converts it at 0.40.
This mechanism replaces the outboard blanket with sealed lithium heat pipes. The pipes run **toroidally**, along the main field B_t.
- Each pipe bank runs from the middle of one toroidal sector to a condenser in the gap between two ports.
- Neutrons and gammas heat the wicked TZM plates and the thin lithium films inside, volumetrically.
- The lithium evaporates at about 1400 K. The vapour is neutral, so it feels no MHD force. It flows toroidally to the port-gap condensers, which heat a separate helium Brayton cycle.
- The condensate returns by capillarity in screen wicks.

The only liquid-metal flow is this slow wick return. It runs parallel to B_t, so the Lorentz drag sees only the poloidal field B_p (0.6 T), or only the misalignment angle if the pipes are laid helically along the field line.
- A classical heat pipe would run radially or poloidally. It would cross B_t = 6 T and could not return its liquid (capillary margin 0.07 and 0.02, see below).
- So the orientation is the invention, not the heat pipe.

The result is a pump-free 1400 K heat source carrying 45 % of plant heat, in front of an otherwise unchanged ARC.

**Relation to a killed idea.** research/invent/w7-hot-zone-topping (W7, label fails; row 15 of rejected/w7.md) died for one reason: a thin, insulated front layer in ARC captures at most g = 0.31 of the neutron heat.
- At 1200 K it needed g = 0.51. Even at 1373 K it needed 0.35.
- Its README names the only way out: make the hot layer the blanket itself, which it assigned to W6.
- This mechanism takes that way out. The whole 1 m outboard breeding zone is the hot zone, so g = 0.446 of all plant heat at a 1350 K turbine inlet. On the sCO2 cold cycle it still adds +0.08, where the hot zone added +0.01.
- It escapes the old MHD objection to liquid-lithium blankets by routing the only liquid flow along B_t.

Li heat pipes for fusion first walls have been studied before, in Los Alamos-era blanket concepts. They ran radially, and the MHD return problem was one reason they were dropped. We have not found the toroidal, field-aligned routing to port-gap condensers in the literature [unverified literature claim].

## Physics chain (numbers printed by `model.py`, nominal point unless stated)

1. **Field at the blanket.** The bank middle sits at R = 4.98 m. There B_t = 9.2 x 3.3 / 4.98 = 6.10 T. The poloidal field, from I_p = 7.8 MA on the elongated minor radius and scaled to the bank, is B_p = 0.63 T.
2. **Heat per pipe end.**
   - The heat pipes cover f_cov = 0.52 of the blanket neutron heat, plus 25 % of the surface (radiation + charged-particle) heat.
   - That collects 290 MW. Over 18 sectors x 2 ends, this is 8.05 MW per bank end.
   - A bank has a toroidal cross-section of 5.26 m² (half the poloidal perimeter, 5.26 m x 1 m deep), so the axial flux is 1.53 MW/m².
   - The evaporator is 0.65 m per end (25 % of the toroidal length is port gap), and the effective length is L_eff = 0.48 m.
3. **Lithium at 1400 K.** p_sat 21.4 kPa, vapour density 0.0127 kg/m³, liquid density 422 kg/m³, h_fg 20.36 MJ/kg, viscosity 2.43e-4 Pa s, conductivity 1.75 MS/m, surface tension 0.259 N/m.
4. **Wick return.** Condensate flow 0.40 kg/s per end, at a superficial speed of 1.78 mm/s through a wick that fills 10 % of the section. Pressure budget against a capillary head 2γ/r_c = 8626 Pa (r_c = 60 µm):

   | routing | B_perp | Darcy | MHD | gravity | capillary margin |
   |---|---|---|---|---|---|
   | toroidal | B_p 0.63 T | 2058 Pa | 582 Pa | 0 | **3.27** |
   | field-aligned helix, misalignment 0.03 rad | 0.18 T | 2058 Pa | 50 Pa | 403 Pa | **3.43** |
   | radial to a rear condenser | B_t 6.10 T | | 115341 Pa | | 0.07 |
   | poloidal to top/bottom | B_t 6.10 T | | 512196 Pa | | 0.02 |

   The MHD drop uses the conducting-wall limit dp/dx = σ u B_perp². It falls as B_perp² once the flow lies along B_t. Pessimistic (1300 K, r_c 80 µm, K 0.6e-10 m²) margin 2.21; optimistic 4.28.
5. **Vapour side.**
   - Vapour flux 3.83 MW/m² through 40 % of the section.
   - Sonic limit 159 MW/m² (Busse) and entrainment limit 107 MW/m², at Mach 0.009.
   - At 1300 K the sonic limit falls to 60 MW/m² against 2.9 MW/m² of flux. That is still a factor of 20.
6. **Volumetric heating inside the liquid.**
   - Power density at the front is 12.8 MW/m³ (exponential profile, e-fold 0.20 m, over 113 m²).
   - Across a 1 cm Li layer that gives a conduction superheat of 12 K. Liquid-metal incipient boiling superheats are tens of K, so the wick must hold Li as layers of 1 cm or less. It cannot be a pool.
7. **Non-condensable gases.**
   - Li-6(n,α)t in the covered zone makes 0.197 mmol/s each of He and T. At p_sat and T_sat that is 0.11 l/s, swept by the vapour to the 36 condenser ends.
   - They must be drawn off continuously there (gas-loaded end volumes and a getter / permeator). This load is charged as 2 MW.
8. **Neutronics.** OpenMC sphere with the r2 blanket builders (`neutronics.py`). Stack: W 2 mm, TZM 4 mm, a 1 m heat-pipe zone (Li-6 90 % liquid fraction 0.5, TZM 0.08, rest vapour), 5 cm back plate, 30 cm shield. The shield heat is counted lost (M_bb, as in r2 verdicts).

   | case | M_bb | heat in armour+FW+zone (/14.06 MeV) | 1-D TBR |
   |---|---|---|---|
   | r2 FLiBe-90 reference (`flibe90_bz100`) | 1.1216 | | 1.126 |
   | li90_hp100_f30 | 1.0275 | 0.9892 | 1.127 |
   | **li90_hp100_f50 (nominal)** | 1.1071 | 1.0868 | 1.223 |
   | li90_hp130_f50 (optimistic) | 1.1507 | 1.1413 | 1.292 |
   | li7.5_hp100_f50 | 1.0635 | 1.0124 | 0.985 |
   | li90_hp100_f70 | 1.1484 | 1.1378 | 1.263 |

   - Lithium multiplies less than FLiBe: 14 MeV neutrons find no F or Be (n,2n). So the covered region has M = 1.2 x 1.1071 / 1.1216 = 1.184. Plant M_n falls to 1.192 from the ledger's 1.2.
   - **The gain is all temperature, none multiplication.**
   - Mixed 1-D TBR 1.177, times 0.92 for 3-D (r2 B2 benchmark): 1.083. That is below the usual 1.10. The 1.3 m zone (optimistic case) gives 1.115.
9. **Hot cycle.**
   - Turbine inlet 1400 - 50 = 1350 K. The W7 helium Brayton (95 % machines, recuperator 0.87, the fit to ARC's own quoted 0.40/0.46/0.50 points, 4 % pressure loss) gives η = 0.5304 at PR 2.87.
   - The hot share is g = 290 / 651 = 0.446, so plant η_th = 0.446 x 0.5304 + 0.554 x 0.40 = 0.4581.
10. **Ledger.** M_n 1.192, η_th 0.4581, extra recirculating load 2 MW (Li purification and T/He draw-off). The ledger already charges coolant pumping on all P_th, although the heat-pipe part needs no pump. That is conservative by about 2.8 MW.

## Inputs

| item | value (pess / nom / opt) | citation | tag |
|---|---|---|---|
| ARC R0, a, κ, B0, I_p | 3.3 m, 1.13 m, 1.84, 9.2 T, 7.8 MA | Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, Table 1 | [measured] (design values) |
| ARC cycle on the cold part | 0.40 | same, sec. 4 | [extrapolated] |
| Li vapour pressure | log10(p/atm) = 5.055 - 8023/T | Alcock, Itkin, Horrigan, Can. Metall. Q. 23 (1984) 309, Table 1 (Li liquid) | [measured] to ~1000 K, [extrapolated] above |
| Li liquid density, viscosity | 562 - 0.1 T kg/m³; Arrhenius fit | Davison, NASA TN D-4650 (1968); Ohse (ed.), Handbook of Thermodynamic and Transport Properties of Alkali Metals (1985) | [extrapolated] above 1000 K |
| Li h_fg, surface tension, resistivity | 22.6 - 1.6e-3 T MJ/kg; 0.398 - 1.47e-4 (T-453) N/m; 24.6 µΩcm + 0.0345/K | Ohse (1985) | [extrapolated] above 1000 K |
| Li thermal conductivity | 55 W/m/K | Ohse (1985) | [extrapolated] |
| sonic limit | q = 0.474 h_fg (ρ_v p_v)^½ | Busse, Int. J. Heat Mass Transfer 16 (1973) 169; Faghri, Heat Pipe Science and Technology (1995) eq. 4.40 | [measured] form |
| entrainment limit | q = h_fg (γ ρ_v / 2 r_h)^½ | Faghri (1995) eq. 4.53 | [extrapolated] |
| MHD drop of the return | dp/dx = σ u B_perp² (conducting-wall limit, Hartmann ≫ 1) | Müller and Bühler, Magnetofluiddynamics in Channels and Containers (Springer 2001), ch. 6 | [extrapolated] to wicks |
| wick pore radius r_c | 80 / 60 / 50 µm | typical screen wicks, Faghri (1995) ch. 3 | [invented] |
| wick permeability K | 0.6 / 1.0 / 1.5 e-10 m² | Faghri (1995) ch. 3 range for screens | [invented] |
| wick, vapour share of section | 0.10, 0.40 | design choice | [invented] |
| T_sat | 1300 / 1400 / 1500 K | Li-Mo heat pipes run 1300-1800 K (Faghri 1995 ch. 1 working-fluid table) | [extrapolated] to fusion conditions |
| condenser approach | 60 / 50 / 40 K | design choice | [invented] |
| f_cov (share of blanket neutron heat on heat pipes) | 0.45 / 0.52 / 0.58 | outboard share minus port gaps | [invented] |
| surface heat on heat pipes | 0.15 / 0.25 / 0.30 | outboard FW radiation share | [invented] |
| port-gap share for condensers | 0.25 | design choice | [invented] |
| helix misalignment | 0.08 / 0.03 / 0.01 rad | field-line pitch tolerance | [invented] |
| nuclear-heating e-fold depth | 0.20 m | FLiBe-like blankets | [invented] |
| thickest liquid layer | 1 cm | design rule from step 6 | [invented] |
| He Brayton | ec = et = 0.95, recuperator 0.87, CIT 308 K, dp 5 / 4 / 3.5 % | w7-sco2-flibe `helium_brayton` (fit to ARC's quoted points) | [extrapolated] |
| neutronics | OpenMC sphere, r2 builders, FENDL/ENDF data as r2 | research/novel/r2/blanket-gain; this folder `neutronics.py` | [extrapolated] (1-D) |
| 3-D TBR factor | 0.92 | r2 benchmark B2 | [measured] (against r2's 3-D model) |
| Li purification, T/He draw-off | 4 / 2 / 1 MW | no design | [invented] |
| TZM structure at 1300-1500 K under neutrons | usable | no fusion-spectrum data | [invented] |
| everything else | ARC V0 ledger | research/invent/common/ledger.py | as there |

## Ledger result

| case | M_n | η_th | Q_eng | P_net (MW) | gross (MW) | recirc (MW) |
|---|---|---|---|---|---|---|
| ARC V0 bar | 1.2 | 0.40 | 1.84 | 119 | 261 | 142 |
| pessimistic (1300 K, f_cov 0.45, f30 case) | 1.155 | 0.4354 | **1.90** | 131 | 276 | 145 |
| nominal (1400 K, f_cov 0.52) | 1.192 | 0.4581 | **2.07** (2.065) | 154 | 298 | 144 |
| optimistic (1500 K, f_cov 0.58, 1.3 m zone) | 1.218 | 0.4801 | **2.21** (2.208) | 174 | 317 | 144 |

- **Dominant load:** heating and current drive, 88.9 of 144 MW. This mechanism does not touch it. Next come BOP and cooling 28.0 MW, site 9.6 MW and pumps 6.4 MW.
- **Dominant channel:** the 290 MW hot leg at η 0.53.

## Sensitivity (nominal, one input at a time)

- **Coverage:** 0.30 → 1.971, 0.40 → 2.014, 0.45 → 2.035, 0.60 → 2.100. **The bar needs f_cov ≥ 0.367.**
- **Saturation temperature:** 1200 K → 1.969, 1250 K → 1.996, 1300 K → 2.020, 1500 K → 2.105. **The bar needs T_sat ≥ 1259 K.**
- **Neutronics case:** f30 → 2.007, f50 → 2.065, 1.3 m zone → 2.097, Li-6 7.5 % → 2.029 (but TBR 0.985), f70 → 2.096.
- **No surface heat on the heat pipes:** 2.033.
- **Single assumption that moves it below the bar:**
  - a saturation temperature under 1259 K (TZM creep or Li corrosion limits); or
  - coverage under 0.37 (a heat pipe that only works on the midplane outboard).
  The pessimistic point combines 1300 K with f_cov 0.45 and lands at 1.90.
- **Against W7:** w7-sco2-flibe reaches 2.15 by changing only the cycle on ARC's FLiBe. This mechanism alone (2.07) is not the better route to the bar.
  - The two stack: the cold FLiBe part on the W7 sCO2 cycle (η 0.4677) plus the heat-pipe hot leg gives **2.234**. That is +0.08 over sCO2 alone.
  - Read the heat pipe as the wall that lets a second, hotter cycle exist, not as a stand-alone win.

## Decisive uncertainty

Can a lithium wick return liquid at mm/s along a 6 T field while the liquid itself is heated volumetrically at about 13 MW/m³, without boiling in the wick?
- The MHD numbers assume the conducting-wall drag law holds in a porous wick, with misalignment of 0.03 rad or less.
- The superheat estimate assumes Li layers of 1 cm or less.
- Behind this sits whether TZM keeps enough ductility and creep strength at 1400 K under about 10 dpa/yr, and whether He and T can be drawn off at the condenser ends without blanketing them.

## Cheapest experiment

Build a 0.6 m TZM/Li screen-wick heat pipe and run it inside a warm-bore superconducting solenoid of 5-6 T (bore at least 15 cm, a high-field user facility such as the US NHMFL). Heat it by RF induction on a TZM susceptor along the evaporator.
- In a solenoid the field lies along the pipe axis, which is exactly the toroidal geometry.
- Tilting the pipe 0-0.1 rad maps the MHD penalty against B_perp. Running at 0° vs 90° reproduces the 3.27 vs 0.07 contrast of step 4.
- Rough cost: $0.5-1M and 12-18 months, including a vacuum furnace insert and Li handling.
- A second step adds He injection, to test non-condensable draw-off.
- The TZM irradiation question needs a separate high-temperature capsule in HFIR (ORNL). That costs several $M and is not cheap.

## Honest notes

- The neutronics zone holds liquid Li at volume fraction 0.5 (Li films, flooded wicks and pools across the 1 m zone). The flow wick that carries the return is a 10 % share. Step 6 says the Li must sit as layers of 1 cm or less, so the real zone is many thin plates. The breeding numbers need that much Li, and the geometry has to hold it as thin layers. A lower Li fraction lowers M and TBR (compare f30, TBR 1.127).
- The condensers sit in the gaps between ports. That space also serves maintenance and diagnostics, and a real layout may give less than the 25 % assumed.
- The nominal 3-D TBR of 1.083 is below 1.10. The 1.3 m zone (TBR 1.115) fixes this at a larger outboard build.
- Li-7.5 % helps M_all but not M_bb, and kills TBR, so enrichment is not a lever here (as r2 found for FLiBe).
- Radial and poloidal routings fail on MHD. They are listed in research/invent/rejected/w6.md.

## Deep simulation

The deep simulation is in [deep/deep.md](deep/deep.md). It combines a 3-D OpenMC sector of the 1.0 m and 1.3 m heat-pipe banks (gap zone, manifold and coil included) with a 2-D wick model that uses the simulated heating map.
- TBR with ports, scaled to the sector, is about 1.21-1.22, so breeding holds.
- The front wick dries out as drawn: the margin is 0.64 at a uniform 10 % wick. A front wick graded to about 25 % in the first 5 cm brings the margin back to 1.5, with no measurable cost in TBR or Q_eng. That relies on an unvalidated drag law for liquid metal in a porous wick across a magnetic field.
- The 1.3 m bank heats the coil too much and drops Q_eng to 1.20-1.45. Only the 1.0 m bank works.
- The deep run gave Q_eng 2.02 (1.97-2.06). **The fresh check ([deep/check.md](deep/check.md)) corrects it to 1.97 (1.86-2.06), just under the target of 2.** Speculative. The claim partly holds.
  - The headline layout sold hot heat from a depth where it has no condensers. The consistent layout (condensers over the full depth) has TBR_eq 1.182.
  - Shield heat was sold although step 8 above counts it as lost.
  - The wick margin of 1.5 falls to about 1 if the pore drag is twice the plain Darcy value (the design assumes 1.35 times).
