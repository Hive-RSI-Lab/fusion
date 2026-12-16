# W6 deep simulation: field-aligned Li heat-pipe outboard blanket

> **After the check ([check.md](check.md)): Q_eng 1.97 (1.86-2.06), still speculative.** The check's number stands
> over the ones below, which are kept as first written.
> - The headline layout (`hp100_gapFLiBe`, Q 2.02 with TBR_eq 1.214) has no condensers behind 40 cm, yet it sells the
>   heat from there as hot heat. Booked cold it gives 1.956. The consistent layout is `hp100_gapHe`: Q 2.016, TBR_eq 1.182.
> - Shield heat is sold here at 0.40 although the README counts it as lost. Lost in both plants, Q is 1.965.
> - The wick margin of 1.5 rests on a pore-drag factor of 1.35 that nobody has measured. It is 1.05 at a factor of 2 and
>   0.72 at 3. Poloidal peaking (about 1.2 at the outboard midplane) is not included and lowers it to about 1.2-1.3.
> - The full-torus 1.0505, the "lambda 0.20 run" column and "needed 0.308" have no results file behind them.
> - Coil heat is 6-9 times ARC's, and magnet lifetime was not assessed.

**Verdict: partly holds (speculative).**
- TBR >= 1.08 at f_cov >= 0.5 holds in a 3-D sector, with margin to spare.
- Front-pipe wick operation fails as drawn, because the first 5 cm plate dries out. It works only with a graded front wick, and that rests on an unvalidated MHD drag law for porous wicks.
- Q_eng in the claim layout is **2.02** nominal (1.97-2.06), with every energy channel and the coil nuclear cryo load counted. The README's 2.07 is not reached. ARC is 1.836.

Files (repo-relative, run from the repo root):
- research/invent/w6-field-aligned-heatpipe/deep/sector.py: OpenMC 3-D CSG 20-degree sector.
- research/invent/w6-field-aligned-heatpipe/deep/wick2d.py: 2-D Darcy-Brinkman porous-MHD wick.
- research/invent/w6-field-aligned-heatpipe/deep/ledger_rerun.py: the refuter's ledger chain with sector numbers.
- research/invent/w6-field-aligned-heatpipe/deep/results/*.json: all outputs.

## 1. Method

### (a) OpenMC sector (sector.py)

- **Code and data.** OpenMC 0.16 from .envs/openmc (Romano et al., Ann. Nucl. Energy 82 (2015) 90), ENDF/B-VIII.0 HDF5 library (.envs/nucdata).
- **Particles.** 300 000 per production case, 10 batches. In total about 2.6e6 histories were run, including the validation, a few superseded runs, and the graded check.
- **Geometry.** A 20-degree sector cut by two reflecting planes at +-10 deg.
  - The Miller-D plasma chamber and the ARC radial build come from reactor/neutronics/tokamak.py: R0 3.30 m, a 1.13 m, kappa 1.84, delta 0.33.
  - The ARC build follows Bae, Peterson & Shimwell, Nucl. Fusion 62 (2022) 066016, Table 1. The 1 cm Be multiplier is ARC's, from Sorbom et al., FED 100 (2015) 378 [measured, as published designs].
- **Source.** D-T rings over the Miller section with (1-rho^2)^2 peaking (tokamak.py) [extrapolated].
- **Inboard (R < 3.30 m).** The ARC stack is kept unchanged: W first wall, Inconel vacuum vessel, FLiBe channel, 1 cm Be, Inconel, FLiBe tank (90 % Li-6), TiH2 shield, HTS winding pack.
- **Outboard (R > 3.30 m).** The heat-pipe bank, layered as follows. All of these layer choices are [invented]; they follow the README.
  - W 0.2 cm, then TZM 0.4 cm.
  - The Li-90/TZM/He zone, 1.0 m or 1.3 m deep, with Li volume fraction 0.5, as in the README's neutronics.py.
    - It is tallied in sub-layers 0-5, 5-10, 10-20, 20-40, 40-70 and 70-100 (or 70-130) cm.
    - Group "hp_front" is the front 20 cm and "hp_rest" is the remainder.
  - A 5 cm EUROFER back plate (50 %), then a 3 cm gap.
  - A TiH2 shield that fills up to ARC's outboard shield outer surface. That gives 46.8 cm behind the 1.0 m bank and only 16.8 cm behind the 1.3 m bank, because the outboard build is held at ARC's.
  - A 1 cm gap, then a 64 cm HTS winding-pack shell.
- **Port gap.** One gap, 0.43 m wide toroidally (|y| < 21.5 cm), so the reflecting planes repeat it 18 times. It sits inside the bank depth and holds, per side:
  - a 10 cm adiabatic pipe section (TZM 0.10, Li 0.10);
  - a 10 cm TZM condenser (TZM 0.25, Li 0.05, He);
  - a 3 cm central He manifold (Inconel 0.30, He).

  The gap is run in three variants:
  - "He": condensers over the full depth.
  - "FLiBe": condensers only in the front 40 cm, with FLiBe 90 % Li-6 behind them.
  - "nogap": the gap filled with bank.
- **Divertor slot.** |Z| > 1.95 m, 2.5 < R < 3.3 m, filled with W 0.15, Inconel 0.25, FLiBe 0.30 and void [invented].
- **Tallies.** By cell: (n,Xt) for tritium and total heating. Heating is mapped to these groups:
  - hp_fw (W + TZM wall)
  - hp_front (0-20 cm)
  - hp_rest
  - hp_back
  - gap_adia, gap_cond, gap_man, gap_flibe
  - tank (inboard FLiBe)
  - arc_fw (inboard ARC front layers)
  - arc_back
  - div
  - shield
  - coil, split into "coil" and "coil_gapzone" (the coil shell directly behind the port gap)
- **Ledger normalisation [extrapolated].** The arc_ref sector (the same model with ARC outboard) stands for the ledger's ARC plant at M_n 1.2 (ledger.py default, from Sorbom 2015). The scale is therefore 1.2/E_arc MeV per source neutron, which is 31.36 MW per MeV/n at P_n 419.9 MW.

### (b) 2-D wick model (wick2d.py)

- **Plane.** One pipe end in the plane (s along the pipe, x radial depth):
  - evaporator 0.65 m, adiabatic 0.10 m, condenser 0.10 m;
  - a 1 m bank, or single 2-20 cm plates;
  - 200 x 200 MAC grid, solved with one sparse direct (SuperLU) solve of the velocity-pressure system.
- **Momentum.** `M v = -grad p + mu_e lap v + rho g sin(tilt) e_s`, with `M = (mu/K) * darcy_factor * I + sigma (|B|^2 I - B B)`.
  - Darcy (1856).
  - Brinkman, Appl. Sci. Res. A1 (1949) 27, with mu_e = mu/porosity [extrapolated].
  - The MHD term is the conducting-wall limit dp/dx = sigma u B_perp^2 of Mueller & Buehler, *Magnetofluiddynamics in Channels and Containers* (Springer 2001), ch. 6. It is applied to a wick [extrapolated, unvalidated in porous media; an upper bound for a shorted matrix].
- **Continuity.** `div(rho f_w(x) v) = -mdot'''`, with evaporation in the evaporator and condensation spread over the condenser.
- **Heat profile.** The nuclear heat follows exp(-x/lambda) through the depth.
  - lambda is **fitted to the OpenMC hp100_gapFLiBe sub-layer tallies**: 0.417 m. The README's invented value is 0.20 m.
  - Surface heat enters the first 1 cm [invented].
- **Field.** B_t 6.10 T and B_p 0.63 T at R 4.98 m (model.py). Three routings are run:
  - "toroidal": B_perp = B_p.
  - "helix in-surface" and "helix out-of-surface": the pipe follows the field line, with residual misalignment delta 0.03 rad (README) or 0.08 rad.
  - The out-of-surface case puts B_perp on the radial flow component.
- **Fixed inputs.**
  - Pore-scale MHD factor 1.35 on the Darcy term (critique C6) [invented].
  - Wick share f_w 0.10, r_c 60 um, K and Li properties at 1400 K, all from model.py, with the tags there.
  - Screen porosity 0.6: Faghri, *Heat Pipe Science and Technology* (1995), ch. 3, Table 3.1 [extrapolated].
- **Margin.** The capillary head 2 gamma/r_c = 8626 Pa divided by the liquid pressure span.
- **Grading.** For each 5 cm plate, the f_w needed for margin 1.5. The graded front plate is then re-solved in full 2-D at 200 x 200.
- **Vapour check.** The vapour flux is compared against the sonic and entrainment limits, using the same formulae as model.py.

### (c) Ledger (ledger_rerun.py)

The ledger is refute.py's chain (research/invent/common/ledger.py, evaluate), with the neutronics replaced by sector numbers:
- `M_n = 1.2 E_case / E_arc`, where E is all heat except the coil.
- Hot loop (Li 1400 K, then He Brayton at 1350 K, eta_hot 0.530, model.helium_brayton): hp_fw + hp_front + hp_rest + gap_adia + gap_cond + f_surf * P_surf - leak.
- Cold loop (ETA_COLD 0.40, Sorbom 2015 sec. 4) takes everything else: hp_back, gap_man, gap_flibe, tank, arc_fw, arc_back, div, shield, the rest of the surface heat, the leak, and pump heat.
- `TBR_eq = 0.92 * 1.179 * TBR_case / TBR_arc`. This is the refuter's ARC anchor, 1.085.
- `f_cov_sim` = pipe heat / blanket heat.
- Settings kept from the refuter: f_surf 0.10 / 0.15 / 0.20 [extrapolated], leak 10 / 5 / 3 % [invented], and Li purification plus T/He draw-off of 6 / 4 / 2 MW [invented].
- **New channel: coil nuclear heat.** The ledger already carries f_coil_nuc * P_n (3.3e-5, ARC Table 4: 14 kW). The excess of each case over that is lifted at the ledger's own 20 K cost: (300-20)/20/0.20 = 70 W/W (reactor plant.Assumptions; f_carnot 0.20 [extrapolated]).
  - It is added as extra_recirc, "coil nuclear heat above ARC".
  - It is reported both with the coil shell behind the port gap ("all") and without it ("ngap"), because real ports sit between TF legs.

## 2. Validation (self-written code)

1. **Sector against Bae 2022 (published ring-source benchmark).** The sector in "bae" mode (ring source, 14.1 MeV, Bae Table 1 build) gives:
   - TBR 1.0487 +- 0.0019 (240k histories);
   - the same geometry as a full torus: 1.0505 +- 0.0047;
   - Bae et al. 2022 published 1.05367 +- 0.00014 (OpenMC; MCNP 1.05382).

   So the sector is -0.47 % (2.6 sigma) from the published value, and the reflecting planes are consistent with the full torus. **Unresolved discrepancy:** the repo's own benchmark (research/novel/r2/blanket-gain/results/bench.json and reactor/neutronics/runs/bae2022/compare.md) records 1.0263-1.0270, i.e. -2.5 %. That was not reproduced here. A geometry change in tokamak.py since then is a possible cause, but it is not verified. bench.json was not edited.
2. **Coil nuclear heat against ARC.** The arc_ref sector gives 0.00042 +- 0.00007 MeV/n at the winding pack. At ledger scale that is 13.3 kW, against 14 kW in Sorbom et al. 2015, Table 4 (5 % off, inside the 1-sigma tally error of about 17 %). This is the basis for counting coil heat in the ledger.
3. **wick2d, Brinkman channel against the analytic cosh profile.** The flow-rate error is second order: -7.4e-3, -1.9e-3, -4.9e-4, -1.2e-4 at Nx 20-160. A Darcy-only model would be off by -20 %. PASS.
4. **wick2d, manufactured solution with a full anisotropic drag tensor** (Mss 1, Mxx 27, Msx -4) plus Brinkman. The pressure error is 1.80e-3, 4.51e-4, 1.13e-4, 2.83e-5 at n 25-200, i.e. order 2.00. PASS.
5. **wick2d, uniform-heat 1-D limit against the existing budget model.** At 200^2, model.wick_return gives a span of 2646 Pa against 2641 Pa (0.2 %), and a margin of 3.260 against 3.266. PASS.

## 3. Sector results (300 000 histories each; heat in MeV per source neutron)

| case | TBR (abs) | TBR_eq (ARC-anchored) | E (no coil) | hp_front 0-20 cm | hp_rest | gap (adia+cond+man+FLiBe) | tank | coil (+gapzone) |
|---|---|---|---|---|---|---|---|---|
| arc_ref | 1.0417 +- 0.0020 | 1.085 | 16.070 | - | - | - | 9.805 | 0.00042 |
| hp100_nogap | 1.1511 +- 0.0016 | 1.199 | 16.745 | 4.210 | 6.115 | 0 | 2.037 | 0.0033 |
| hp100_gapHe | 1.1346 +- 0.0015 | 1.182 | 16.799 | 3.204 | 4.997 | 1.898 | 2.111 | 0.0032 + 0.0008 |
| **hp100_gapFLiBe** | **1.1659 +- 0.0015** | **1.214** | 16.603 | 3.200 | 4.586 | 2.542 | 2.112 | 0.0023 + 0.0003 |
| hp100_gapFLiBe_graded | 1.1721 +- 0.0017 | 1.221 | 16.604 | 3.347 | 4.461 | 2.516 | 2.125 | 0.0023 + 0.0003 | |
| hp130_gapHe | 1.1840 +- 0.0015 | 1.233 | 16.657 | 3.203 | 5.388 | 1.967 | 2.111 | 0.0519 |
| hp130_gapFLiBe | 1.1990 +- 0.0015 | 1.249 | 16.507 | 3.200 | 4.841 | 2.603 | 2.111 | 0.0296 |

- **TBR.** Every heat-pipe layout beats ARC's sector TBR by 9-15 %. The sphere results agree (Li-90 bank 1.22 against FLiBe 1.13).
  - A likely reason is that the Li bank removes ARC's Inconel double vacuum vessel and the FLiBe channel in front of the outboard tank (arc_fw falls from 4.14 to 1.04 MeV/n). This is not separately tested.
  - On the refuter's anchor, the claim layout reaches **TBR_eq 1.214**, against the README's 1.083 and the refuter's 0.996. The refuter's lower number came from invented gap penalties (M_gap 1.10, tbr_gap 0.4). The sector shows that the gap costs only 0.016 (He) or gains 0.015 (FLiBe behind) against nogap.
- **f_cov.** The pipe share of blanket heat is f_cov_sim 0.652 (nogap), 0.526 (gapHe), **0.502 (gapFLiBe)**, 0.548 (hp130 He) and 0.517 (hp130 FLiBe). The claim layout sits just at the 0.5 threshold.
- **Depth profile.** hp100_gapFLiBe, bank column only, MeV/n per m of depth:

  | depth (cm) | 2.5 | 7.5 | 15 | 30 | 55 | 85 |
  |---|---|---|---|---|---|---|
  | MeV/n per m | 18.6 | 16.7 | 14.3 | 10.6 | 5.7 | 2.6 |

  The e-fold is **lambda 0.417 m** (0.48 m over the first 30 cm), twice the README's invented 0.20 m. The heat is less front-peaked than assumed.
- **Coil heating, the new finding.** The heat-pipe outboard shields the TF coil less well than ARC's 1.16 m FLiBe tank plus 25 cm TiH2. The table gives MW nuclear at 20 K and MW electric at 70 W/W:

  | case | coil heat (MW nuclear) | x ARC | cryo cost (MW electric) |
  |---|---|---|---|
  | ARC | 0.013 | 1 | - |
  | hp100_nogap | 0.10 | 7x | 6.2 |
  | hp100_gapHe | 0.13 | - | 7.9 (6.1 without the gap zone) |
  | hp100_gapFLiBe | 0.08 | - | 4.9 (4.1) |
  | hp130_gapHe | 1.63 | 120x | 113 |
  | hp130_gapFLiBe | 0.93 | - | 64 |

  Coil tally errors are 7-10 % for hp100 and 2 % for hp130, and the gap-zone part is +-40 %.
  - The 1.3 m bank, which the README names as its TBR fix, leaves only 16.8 cm of shield in ARC's build. That costs 64-113 MW of cryo power and sinks Q_eng to 1.45 / 1.20.
  - It is **not needed**, since the 1.0 m bank already gives TBR_eq 1.21. Any deeper bank needs a matching outboard build increase. That is not modelled.
- hp130_gapFLiBe_r300 and hp130_gapFLiBe_graded were not run, to stay near the particle budget.

## 4. Wick results (2-D, 200 x 200)

Inputs:
- lambda 0.417 m (sector fit).
- Claim-layout heat from the sector: P_nuc on the bank 257 MW, plus surface 22 MW (f_surf 0.15). Per pipe end per m of poloidal width, that is 1290 kW/m nuclear and 184 kW/m surface.

The two right-hand columns repeat the run with the README's invented lambda 0.20 m and the critique point, for comparison.

| case (sector point) | margin | lambda 0.20 run |
|---|---|---|
| 1 m bank, uniform heat (1-D model check) | 2.86 | 3.00 |
| 1 m connected wick, exp heat, toroidal (B_perp = B_p) | **0.25** | 0.18 |
| same, no field | 2.82 | 2.52 |
| same, sigma x0.5 | 0.46 | - |
| front 5 cm plate, toroidal | 0.59 | 0.47 |
| front 5 cm plate, toroidal, pore x1.35 | 0.48 | 0.39 |
| front 5 cm plate, helix out-of-surface, delta 0.03 | 0.84 | 0.68 |
| **front 5 cm plate, helix out, delta 0.03, pore x1.35** | **0.64** | 0.51 |
| front 5 cm plate, helix out, delta 0.08 | 0.73 | 0.58 |
| front 2 / 10 / 20 cm plate, toroidal | 0.33 / 0.79 / 0.89 | - |

- **Real dry-out margin.** The front plate dries out at the README's uniform wick share (f_w 0.10). Its margin is 0.64 at the design point (helix, delta 0.03, pore MHD), and between 0.48 and 0.84 across the variants.
  - A connected 1 m-deep wick fails worse (0.25), because liquid must cross 1 m radially against B. The bank must be built as separate thin plates, each with its own wick.
  - Plates from 5 cm depth onward pass at f_w 0.10: 1.48 at 5-10 cm, 1.66 at 10-15 cm, 1.85 at 15-20 cm, 2.06 at 20-25 cm.
- **Grading needed for margin 1.5** (5 cm plates, helix out, pore x1.35):
  - Sector point: **f_w 0.246 in the 0-5 cm plate**, 0.101 at 5-10 cm, 0.100 behind that. The 2-D re-solve of the graded plate gives margin 1.495.
  - Claim point (f_cov 0.50, f_surf 0.15): 0.221.
  - Proposer nominal (f_cov 0.52, f_surf 0.25): 0.281.
  - With lambda 0.20 the earlier run needed 0.308.
  - The cost is extra TZM wick solid of 0.012-0.018, averaged over the front 20 cm.
  - The front-plate vapour then carries 20 MW/m^2, against a sonic limit of 159 and an entrainment limit of 107 (Mach 0.046). Vapour is not limiting.
- **Neutronic cost of the grading.** hp100_gapFLiBe_graded uses the largest extra, 0.0183: nothing measurable. TBR is 1.1721 +- 0.0017 against 1.1659 +- 0.0015 ungraded (+0.006, 2.7 sigma combined), E is unchanged (16.604 against 16.603 MeV/n), and the front 20 cm takes 3.347 against 3.200 MeV/n.

## 5. Ledger re-run (every channel; claim layout hp100_gapFLiBe, nominal point)

All values in MW.

| channel | value |
|---|---|
| P_fus / P_n / alpha / aux heating | 525.0 / 419.9 / 105.1 / 38.6 |
| hot: hp_fw / hp_front / hp_rest / gap_adia / gap_cond | 13.2 / 100.4 / 143.8 / 14.1 / 22.1 |
| hot: surface (0.15 x 143.7) / leak to cold | 21.5 / -15.8 |
| cold: hp_back / gap_man / gap_FLiBe / tank / arc_fw / arc_back / div / shield | 4.2 / 3.6 / 40.0 / 66.2 / 32.6 / 3.3 / 52.1 / 25.1 |
| cold: surface / leak in / pump heat | 122.1 / 15.8 / 6.0 |
| coil nuclear at 20 K: coil / gap zone (ledger base 0.014) | 0.072 / 0.011 |
| **P_th** (blanket 520.6 + surface 143.7 + pump) | **670.2**; hot 299.3 at eta 0.530, cold 371.0 at eta 0.40 |
| eta_th / hot share g | 0.458 / 0.447 |
| gross electric | 307.1 |
| loads: H&CD | 88.9 |
| loads: cryoplant (base) | 3.2 |
| loads: magnet supplies | 2.0 |
| loads: coolant pumps | 6.6 |
| loads: fuel cycle and vacuum | 4.0 |
| loads: site | 9.6 |
| loads: BOP | 28.9 |
| loads: Li purification, T/He draw-off | 4.0 |
| loads: **coil nuclear heat above ARC, 20 K cryo** | **4.9** |
| recirc / net | 152.1 / 155.0 |
| **Q_eng** | **2.019** |

Q_eng by case (pessimistic / nominal / optimistic). The nominal column with the gap-zone coil excluded is shown in brackets.

| case | Q_eng | nominal, gap-zone coil excluded | without the coil channel |
|---|---|---|---|
| hp100_nogap | 2.003 / 2.044 / 2.083 | - | 2.130 |
| hp100_gapHe | 1.970 / 2.016 / 2.054 | [2.040] | 2.124 |
| **hp100_gapFLiBe** | **1.974 / 2.019 / 2.057** | [2.029] | 2.086 |
| hp100_gapFLiBe_graded | 1.974 / 2.019 / 2.058 | [2.029] | 2.086 |
| hp130_gapHe | 1.181 / 1.202 / 1.218 | | 2.124 |
| hp130_gapFLiBe | 1.425 / 1.453 / 1.475 | | 2.085 |

For comparison:
- ARC: 1.836.
- README nominal: 2.07.
- Refuter corrected nominal: 1.980 (1.82-2.17).
- Refuter's TBR-restored 1.3 m point: 2.006.

The sector moves Q up slightly against the refuter, because M_n is 1.24 (against 1.166) and the gap costs less than invented. The coil channel takes back 0.07.

## 6. Verdict on the decisive claim

The claim is "TBR >= 1.08 at f_cov >= 0.5, plus front-pipe wick operation". It **partly holds**.

- **Holds:** TBR_eq 1.214 (absolute sector TBR 1.166 +- 0.0015) at f_cov_sim 0.502, in the 1.0 m bank with the FLiBe-backed port gap. The margin over 1.08 is large and survives the 3-D gap, the divertor slot and the inboard. The ARC anchor (0.92 x 1.179) is inherited and [extrapolated], and the unresolved -2.5 % repo benchmark discrepancy applies to all cases alike.
- **Fails as drawn:**
  - The front wick at the README's uniform f_w 0.10 dries out (front plate margin 0.64; connected wick 0.25).
  - The README's own TBR fix (1.3 m bank inside ARC's build) fails on coil heating (Q 1.20-1.45).
- **Restored, speculative:**
  - Separate 5 cm plates with f_w about 0.25 in the first plate give margin 1.5, at a small TZM cost.
  - This rests on the conducting-wall MHD drag law applied inside a wick, the pore factor 1.35 [invented], and helix misalignment <= 0.03 rad [invented]. None of these is validated, so the wick result is labelled **speculative**.
  - The README's cheapest experiment (a TZM/Li wick heat pipe in a 5-6 T solenoid) is the test that would settle it.
- **Q_eng after the deep simulation: 2.02** (1.97-2.06), for the claim layout with every channel including coil cryo. It is still above ARC's 1.836, but by less than the README's 2.07. It stays **speculative**: a 1400 K Li heat pipe with volumetric heating and irradiated TZM has never been built.
