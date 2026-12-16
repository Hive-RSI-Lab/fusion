# R3 reactor neutronics: breeding and coil shielding

*Reviewed by an agent that did not build it; each finding and how it was handled is in `review/R3-neutronics-review.md`.*

An OpenMC model of a compact HTS D-T tokamak with a molten-salt (FLiBe) blanket. It answers two questions: does the blanket breed more tritium than the plasma burns, and how long do the HTS coils last behind the shield?

**Result.**

- **Breeding.** The design point breeds TBR 1.186 ± 0.002 with no ports modelled. The design point is the ARC build with 3 cm of Be instead of 1 cm and a 51 cm WC+B4C inboard shield instead of TiH2. The ARC-like base gives 1.053, in line with Bae et al.'s 1.054.
- **Coil life.** At the design point the hottest inboard coil spot reaches the 3e18 n/cm² HTS limit (fast neutrons above 0.1 MeV) after 9.3 full-power years (FPY). That is 3.2e18 over 10 FPY, which matches ARC's 9-FPY design life. A 60 cm inboard shield, 9 cm more build, gives 51 FPY at the same breeding. That is the life of the plant, so the coils need never be replaced.
- **Energy multiplication.** M at the design point is 1.201. Of that, 1.189 is heat at blanket temperature if the first wall and vessel are cooled by the FLiBe channel, as in ARC. The FLiBe and Be alone give 0.919.
- **20 cm Be (blanket-gain variant).** With 20 cm of Be outboard and the design's 3 cm inboard, TBR is 1.404 and M is 1.446, with 1.435 at blanket temperature. Coil life stays 9.3 FPY, the same as the design point, because the inboard build is unchanged. With 20 cm all round, TBR is 1.465, M is 1.549 and the coils last 63 FPY, but the inboard build grows 17 cm.
- **Benchmarks.** Against Bae's three-code ARC model, TBR is 1.049 against 1.054 and every region's heating is within 10 %. The hot-spot coil fluence is ×0.83 of their value with the same uniform source.
- **What moves coil life.** Shield material and thickness move it far more than wall load: changing thickness from 30 to 70 cm moves the fluence by ×1700.

These are results from one model. Ports and the divertor, which it leaves out, will cost breeding (about ×0.93–0.955 at 4 % open area, from the blanket-gain review). That is why the design point carries the margin above 1.1.

## How to run

```
cd reactor/neutronics
PY=../../.envs/openmc/bin/python
$PY run_case.py cases/bae2022.json OUTDIR --particles 200000 --batches 10   # one case, coupled
$PY coil_fast.py cases/bae2022.json OUTDIR --batches 30                     # coil fluence for the same case
$PY scan.py SCRATCH && ./run_coil_fast.sh SCRATCH base shield_wc ...         # the scan, then its coil runs
$PY scan.py --summarise                                                     # runs/scan/summary.csv and .md
$PY compare_bae.py runs/bae2022/results.json                                # the benchmark table
$PY plots.py scan figures/scan                                              # the scan figures
$PY -m unittest test_neutronics                                              # geometry and source checks, no transport
```

A case is a small JSON file. The inputs are `R0`, `a`, `kappa`, `delta`, `p_fusion_mw`, `li6_pct`, `shield_kind` (tih2, zrh2, wc, b4c, wc_b4c, wc_water) and, under `layers_kw`, every layer thickness (`blanket_in`, `blanket_out`, `multiplier_cm`, `shield_in`, ...). Install notes are in `reactor/tools.md`.

## Benchmark: ARC as Bae et al. 2022 modelled it

Bae et al. ran one ARC model through OpenMC, MCNP and Shift. This model takes their radial build, source and temperatures (`cases/bae2022.json`). Tolerances: TBR ±3 %, each region's heating ±10 %, their sum ±5 %, coil fluence within a factor of 2.

The coil tolerance is wide on purpose. Bae report the fluence for a "magnet region" without giving its exact extent, and our hot-spot cell (first 3 cm of the inboard leg, |z| < 50 cm) is our own choice, so part of the factor of 2 covers a region that is not defined the same way. The judged coil row is the like-for-like run (`cases/bae2022_uniform.json`): a uniform volumetric 14.06 MeV source, as in Bae's Shift run, and Bae's TF coil fill (50 % copper-steel, 50 % SS316L, 8.48 g/cm³). The ring-source run with our own winding pack is shown as a sensitivity and not judged. The ring source puts every neutron at R = 325 cm, closer to the inboard leg than a source spread over the plasma, so it gives the higher fluence.

| Quantity | This model | Bae 2022 | Ours/Bae | Tolerance | Verdict |
|---|---|---|---|---|---|
| TBR | 1.0494 ± 0.0006 | 1.05367 | -0.4% | ±3% | within |
| Heating, First wall, tungsten (MW) | 7.53 ± 0.01 | 7.96 | -5.4% | ±10% | within |
| Heating, Inner vacuum vessel (MW) | 34.52 ± 0.06 | 35.59 | -3.0% | ±10% | within |
| Heating, Cooling channel (MW) | 69.44 ± 0.04 | 72.39 | -4.1% | ±10% | within |
| Heating, Be multiplier (MW) | 20.81 ± 0.03 | 21.51 | -3.2% | ±10% | within |
| Heating, Outer vacuum vessel (MW) | 74.90 ± 0.04 | 75.22 | -0.4% | ±10% | within |
| Heating, Blanket tank (MW) | 258.41 ± 0.15 | 252.84 | +2.2% | ±10% | within |
| Heating, sum of the six regions (MW) | 465.6 | 465.5 | +0.0% | ±5% | within |
| Coil fast fluence, hot spot, uniform source, Bae coil fill (n/cm² per FPY) | 5.34e+17 ± 9% (halves 4.5e+17, 6.2e+17) | 6.46e+17 | ×0.83 | ×0.5 to ×2 | within |
|   … front 3 cm beyond z = ±50 cm, uniform source, Bae coil fill | 1.67e+17 |  | ×0.26 of Bae's value |  |  |
|   … rest of the inboard leg, uniform source, Bae coil fill | 6.77e+16 |  | ×0.10 of Bae's value |  |  |
| Coil life to 3e18 n/cm², uniform source, Bae coil fill (FPY) | 5.6 | 4.64 |  |  |  |
| Coil fast fluence, hot spot, ring source, winding-pack fill (n/cm² per FPY) | 1.23e+18 ± 20% (halves 9.5e+17, 1.5e+18) | 6.46e+17 | ×1.90 |  | sensitivity, not judged |
|   … front 3 cm beyond z = ±50 cm, ring source, winding-pack fill | 1.09e+17 |  | ×0.17 of Bae's value |  |  |
|   … rest of the inboard leg, ring source, winding-pack fill | 6.88e+16 |  | ×0.11 of Bae's value |  |  |
| Coil life to 3e18 n/cm², ring source, winding-pack fill (FPY) | 2.4 | 4.64 |  |  |  |
| TF coil nuclear heating, inboard + 35 % of outboard (kW) | 16.5 ± 1.1 | 14 (Sorbom 2015) | ×1.18 |  | different build, not judged |

Histories: 2e+06 analog, 6e+05 fast-neutron coil run (ring); wall time of the last invocation 0 min (finished stages are reused).
Heating outside Bae's six regions (MW): shield 8.72, tank_wall 3.63, coil_inboard 0.01, coil_front_inboard_rest 0.01

**Coil benchmark.** The like-for-like run gives 5.3e17 n/cm² per FPY at the hot spot, ±9 %, against Bae's 6.46e17 from Shift (×0.83), so a coil life of 5.6 FPY against their 4.64. Every other coil cell is lower still. The ring-source run gives ×1.9, which shows that the source shape alone moves the hot-spot fluence by about a factor of 2. The parametric scan uses a peaked plasma source, which spreads neutrons over the plasma like the uniform source, though more toward the centre.

Our geometry is not a copy of theirs: they used Paramak's shapes, and δ here is matched to their plot by eye. The library changes little: ENDF/B-VII.1, which they used, gives TBR 1.0476 ± 0.0010.

Sorbom et al. 2015, the original ARC paper, quotes TBR 1.1 and 9 full-power years to the same coil limit. Bae ran one shared model through three codes and got 1.054 and 4.64 years for their build. This model sides with Bae. The builds are not the same: Sorbom writes that "the ARC design uses a 1 cm tungsten first wall to achieve a TBR of 1.1", while Bae (and this model) use 0.1 cm of W armour, so part of the gap may be W (n,2n) multiplication.

Sorbom's Table 6 region heating does not match either model: inner VV 26, coolant channel 33, multiplier 81, outer VV 18 and shield 2.8 MW, against 34.5, 69.4, 20.8, 74.9 and 8.7 MW here (Bae's numbers sit within 6 % of ours). The multiplier and outer-VV values look swapped relative to ours, and Sorbom's layers are not fully specified, so it is not used as a benchmark. Sorbom's TF coil heating, 14 kW, is used only as a rough check in the table above, since the shield build differs.

![Geometry of the benchmark case](neutronics/figures/geometry.png)
![Nuclear heating, benchmark case](neutronics/figures/bae2022_heating.png)
![Fast flux, benchmark case](neutronics/figures/bae2022_fast_flux.png)

## Results: parametric scan

Base case: R0 3.3 m, a 1.13 m, κ 1.84 (Sorbom 2015 Table 1; Bae do not list κ), 525 MW fusion, 90 % Li-6, 1 cm Be, 51 cm TiH2 inboard shield, 18.87 cm inboard and 116.32 cm outboard tank. Each group changes one thing.

### Breeding

| Case | TBR | Energy multiplication M |
|---|---|---|
| Base (90 % Li-6, 1 cm Be, 116 cm outboard) | 1.053 | 1.14 |
| Li-6 at 7.5 % (natural) | 0.958 | 1.17 |
| Li-6 at 20 % | 1.024 | 1.16 |
| Li-6 at 40 % | 1.053 | 1.15 |
| Li-6 at 60 % | 1.060 | 1.14 |
| Outboard tank 40 cm | 1.012 | 1.15 |
| Outboard tank 60 cm | 1.039 | 1.14 |
| Outboard tank 80 cm | 1.048 | 1.14 |
| Outboard tank 100 cm | 1.051 | 1.14 |
| Outboard tank 140 cm | 1.054 | 1.14 |
| Inboard tank 10 cm | 1.022 | 1.15 |
| Inboard tank 30 cm | 1.069 | 1.14 |
| Be multiplier 2 cm | 1.119 | 1.17 |
| Be multiplier 3 cm | 1.181 | 1.21 |
| Be multiplier 5 cm | 1.287 | 1.27 |
| **Design point: Be 3 cm, WC+B4C shield** | 1.186 | 1.20 |
| Design point with a 60 cm inboard shield | 1.186 | 1.20 |
| 20 cm Be all round, WC+B4C | 1.465 | 1.55 |
| 20 cm Be outboard, 3 cm inboard, WC+B4C | 1.404 | 1.45 |

The 1σ error on TBR is 0.001 to 0.002.

- **The ARC-like base does not reach TBR 1.1.** It gives 1.053, in line with Bae's 1.054.
- **Beryllium is the strong lever.** Going from 1 to 2 cm takes TBR to 1.12, and 3 cm to 1.18. It also raises M, since each extra neutron captured in lithium releases heat.
- **High enrichment buys nothing here.** 40 % Li-6 breeds as much as 90 %, and 60 % slightly more: probably because less Li-7 in the salt means less breeding from fast neutrons (the two isotopes were not tallied apart). Enriched lithium is costly, so 40 to 60 % is the better choice.
- **An outboard tank thicker than about 80 cm adds almost nothing.**
- A real machine loses breeding to ports and the divertor, which this model leaves out. Hence the margin at the design point.


### Coil fluence and life

| Case | Fast fluence per FPY (n/cm²) | Rel. error | 10-FPY fluence | FPY to 3e18 | Rest of inboard front per FPY | Inboard coil heating (kW) |
|---|---|---|---|---|---|---|
| **Design point: 3 cm Be, 51 cm WC+B4C** | 3.23e17 | 10% | 3.23e18 | 9.3 | 5.10e16 | 0.69 |
| Design point, 60 cm WC+B4C | 5.84e16 | 8% | 5.84e17 | 51 | 1.20e16 | 0.65 |
| 20 cm Be all round, 51 cm WC+B4C | 4.79e16 | 7% | 4.79e17 | 63 | 9.67e15 | 0.13 |
| 20 cm Be outboard, 51 cm WC+B4C | 3.22e17 | 6% | 3.22e18 | 9.3 | 5.34e16 | 0.59 |
| Base: 51 cm TiH2 | 6.39e17 | 11% | 6.39e18 | 4.7 | 1.22e17 | 14 |
| 51 cm ZrH2 | 1.18e18 | 7% | 1.18e19 | 2.5 | 2.58e17 | 6.8 |
| 51 cm WC | 2.75e17 | 6% | 2.75e18 | 11 | 6.18e16 | 1.4 |
| 51 cm WC+B4C | 3.44e17 | 5% | 3.44e18 | 8.7 | 8.74e16 | 1 |
| 51 cm WC+borated water | 4.50e17 | 11% | 4.50e18 | 6.7 | 1.85e17 | 1.2 |
| 51 cm B4C | 3.02e18 | 7% | 3.02e19 | 0.99 | 5.35e17 | 39 |
| 30 cm TiH2 | 1.26e19 | 6% | 1.26e20 | 0.24 | 2.45e18 | 1.7e+02 |
| 70 cm TiH2 | 5.39e16 | 18% | 5.39e17 | 56 | 8.42e15 | 0.94 |
| 30 cm WC+B4C | 1.68e19 | 5% | 1.68e20 | 0.18 | 3.55e18 | 45 |
| 70 cm WC+B4C | 1.00e16 | 8% | 1.00e17 | 3e+02 | 2.37e15 | 0.029 |
| Inboard tank 10 cm | 1.79e18 | 10% | 1.79e19 | 1.7 | 2.63e17 | 54 |
| Inboard tank 30 cm | 4.85e17 | 42% | 4.85e18 | 6.2 | 5.84e16 | 5 |
| R0 2.8 m, a 0.96 m | 1.10e18 | 10% | 1.10e19 | 2.7 | 1.29e17 | 16 |
| R0 4.0 m, a 1.37 m | 4.87e17 | 13% | 4.87e18 | 6.2 | 1.00e17 | 11 |
| κ 1.6 | 8.63e17 | 17% | 8.63e18 | 3.5 | 1.05e17 | 12 |
| κ 2.0 | 8.65e17 | 22% | 8.65e18 | 3.5 | 1.03e17 | 18 |

Full-power years (FPY) count operating time at 525 MW. The heating column comes from the shorter coupled run and is good to an order of magnitude.


![Scan results: TBR against enrichment, tank and Be thickness; coil fluence against shield thickness and material; size and shape](neutronics/figures/scan.png)

### Energy multiplication by region

From `region_split.py`. M is nuclear heat per source neutron, neutrons and photons together, divided by 14.06 MeV, and the regions sum to it. Vessel means the inner and outer Inconel vacuum vessel plus the tank wall. Blanket means the FLiBe channel, the Be multiplier and the FLiBe tank. Coil heat is the inboard leg plus 35 % of the outboard shell, and is removed at cryogenic temperature.

| Case | TBR | M, first wall | M, vessel | M, blanket | M, shield | M, coils | M total | M, blanket + FW + VV |
|---|---|---|---|---|---|---|---|---|
| base | 1.053 | 0.019 | 0.274 | 0.829 | 0.019 | 3.5e-05 (15 kW) | 1.140 ± 0.001 | 1.121 |
| design_be3_wcb4c | 1.186 | 0.019 | 0.252 | 0.919 | 0.011 | 1.6e-06 (0.69 kW) | 1.201 ± 0.001 | 1.189 |
| design_be3_wcb4c_60 | 1.186 | 0.019 | 0.252 | 0.919 | 0.011 | 1.5e-06 (0.65 kW) | 1.201 ± 0.001 | 1.189 |

For the plant's 0.40 cycle, only heat at blanket temperature counts. Two totals are given because the answer turns on where the vessel heat goes. The blanket column counts the FLiBe and Be heat alone. "Blanket + FW + VV" adds the first wall and vessel, which ARC cools with the FLiBe channel. Shield heat stays out of both.

The `be20` cases put 20 cm of Be in front of the tank, as the blanket-gain track proposes. In `be20_wcb4c` it goes all round, which moves the inboard coil 17 cm toward the axis. In `be20out_wcb4c` the inboard Be stays at 3 cm, so the inboard build matches the design case.

| Case | TBR | M, first wall | M, vessel | M, blanket | M, shield | M, coils | M total | M, blanket + FW + VV |
|---|---|---|---|---|---|---|---|---|
| design_be3_wcb4c | 1.186 | 0.019 | 0.252 | 0.919 | 0.011 | 1.6e-06 (0.69 kW) | 1.201 ± 0.001 | 1.189 |
| be20_wcb4c | 1.465 | 0.019 | 0.245 | 1.281 | 0.003 | 3.2e-07 (0.13 kW) | 1.549 ± 0.001 | 1.546 |
| be20out_wcb4c | 1.404 | 0.019 | 0.246 | 1.169 | 0.011 | 1.4e-06 (0.59 kW) | 1.446 ± 0.001 | 1.435 |

- **20 cm Be outboard, 3 cm inboard (`be20out_wcb4c`).** TBR 1.404 ± 0.001, M 1.446. Heat at blanket temperature is 1.435 if the first wall and vessel share the FLiBe coolant, or 1.169 for the FLiBe and Be alone. The shield's 0.011 is separate and is lost to the cycle. The inboard build is the design point's, so the coils see the same: 3.2e17 n/cm² per FPY at the hot spot (±6 %), **9.3 FPY** to the HTS limit, or about 51 FPY with the 60 cm shield, going by the design case's 60 cm run.
- **20 cm Be all round (`be20_wcb4c`).** TBR 1.465 ± 0.001, M 1.549, of which 1.546 is at blanket temperature (1.281 for the blanket alone) and 0.003 in the shield. The extra 17 cm of inboard Be also shields the coil: 4.8e16 n/cm² per FPY (±7 %), **63 FPY**. The cost is 17 cm more inboard build, so the coil sits closer to the axis and the field on the plasma drops, or R0 grows.
- **Ports.** Both are port-free. The blanket-gain review gives factors for 4 % open area of TBR ×0.93–0.955 and M ×0.93–0.94 (not checked here). With them, `be20out_wcb4c` gives TBR 1.31–1.34 and 1.33–1.35 at blanket temperature (1.09–1.10 for the blanket alone). `be20_wcb4c` gives TBR 1.36–1.40 and 1.44–1.45.
- **Against the plant's break-even.** The plant scan needs about 1.39 at blanket temperature (`reactor/results/what_if_blankets.md`). Port-free, `be20out_wcb4c` clears it at 1.435. With 4 % ports it falls short at 1.33–1.35. `be20_wcb4c` clears it with ports, but only by paying the 17 cm of inboard build.
- **Uncertainty.** These are statistical errors only. Be-sphere benchmarks put Be-driven multiplication within C/E 0.97–1.04 (from the blanket-gain review), so allow about ±4 % on top.

Both cases breed far above 1.1, so the 20 cm Be layer is an energy lever, not a breeding one. The trend is smooth: TBR 1.12 at 2 cm Be, 1.18 at 3 cm, 1.29 at 5 cm and 1.40–1.47 at 20 cm.

### What it means for the rest of the track

- **Plant model (`plant.md`, `scan/`).** The plant model takes the blanket energy multiplication M_n as an input. Use 1.189 at blanket temperature if the first wall and vessel share the FLiBe coolant, as ARC does. Use 0.919 if they are cooled some other way. The shield's 0.011 goes to cooling water and is lost to the cycle. For the blanket-gain option, `be20out_wcb4c` (20 cm Be outboard, 3 cm inboard, no inboard build penalty) gives 1.435 port-free and about 1.33–1.35 with 4 % ports.
- **Coil life (`scan.md`).** The R2 scan scales coil life as 1/wall load from ARC V0's 9 FPY. That scaling fixes the shield at ARC V0's, and the shield is the stronger lever:
  - Doubling the wall load (R0 4.0 m to 2.8 m, 1.31 to 2.62 MW/m²) multiplies the fluence by 2.25.
  - Changing the shield material at 51 cm (WC+B4C to B4C) multiplies it by 9.
  - Changing the WC+B4C thickness from 30 to 70 cm changes it by ×1700.

  The scan should carry the inboard shield thickness as an input and take coil life from this model. It falls by about ×6 for every 10 cm of WC+B4C removed near 51–60 cm.

## Method

**Code and data.** OpenMC 0.16.0 (conda-forge build), ENDF/B-VIII.0 in OpenMC's HDF5 format, neutron and photon sublibraries. Transport is coupled neutron-photon, fixed source, except for the fast-neutron coil run below. Rebuild notes are in `reactor/tools.md`.

**Geometry** (`neutronics/tokamak.py`). The plasma boundary is a Miller D shape (R0, a, κ, δ). Every layer outside it is the normal offset of that curve, with its own inboard and outboard midplane thickness, blended with poloidal angle. Each layer is a revolved polygon (`openmc.model.Polygon`, RZ basis) of 72 points, so the layers follow the D shape rather than an ellipse. The radial build is ARC's, from Bae et al. 2022 Table 1 (itself after Sorbom 2015):

| Layer | Material | Inboard (cm) | Outboard (cm) |
|---|---|---|---|
| First wall armour | W | 0.1 | 0.1 |
| Inner vacuum vessel | Inconel 718 | 1 | 1 |
| Cooling channel | FLiBe | 2 | 2 |
| Neutron multiplier | Be | 1 | 1 |
| Outer vacuum vessel | Inconel 718 | 3 | 3 |
| Blanket tank | FLiBe | 18.87 | 116.32 |
| Tank wall | Inconel 718 | 3 | 3 |
| Gap | void | 3 | 3 |
| TF shield | TiH2 (base) | 51 | 25 |
| Gap | void | 1 | 1 |
| TF coil front (tally layer) | winding pack | 3 | 3 |
| TF coil | winding pack | 61 | 61 |

The gaps from plasma edge to first wall are 2 cm inboard, 5 cm outboard and 15 cm at top and bottom (room for the divertor, left void).

**Materials.**
- FLiBe (Li2BeF4): density 2.413 − 4.884e-4·T g/cm³ (Janz).
- Inconel 718: 8.19 g/cm³.
- W: 19.3 g/cm³.
- Be: 1.85 g/cm³.
- Shields: TiH2 3.75, ZrH2 5.61, WC 15.63 and B4C 2.52 g/cm³. Two mixes: WC+B4C at 80/20 vol%, and WC+borated water at 70/30 vol% (B/H2O = 0.0047 by atoms, about 0.28 wt% B, water at cold-water density, so the shield coolant is assumed below 100 °C).
- TF winding pack, smeared: 50% SS316, 35% Cu, 10% Hastelloy C-276, 5% He (vol%). The REBCO layer itself is left out, because its mass is negligible. Sorbom 2015 gives 45.9 % Cu, 8.0 % REBCO tape and 46.1 % steel; the benchmark uses Bae's fill (option `coil_mix: bae2022`).

**Source.**
- *Benchmark case:* the Bae 2022 OpenMC source, a 14.06 MeV monoenergetic isotropic ring at R = 325 cm.
- *Parametric cases:* a peaked D-T source, S(ρ) ∝ (1−ρ²)², on nested Miller rings, with the D-T neutron spectrum at T_i = 14 keV (`openmc.stats.fusion_neutron_spectrum`).

The neutron rate is P_fus / 17.59 MeV, which is 1.86e20 n/s at 525 MW.

**Tallies** (cell tallies give every number in the tables).
- TBR is the sum of the `H3-production` score over all cells.
- Nuclear heating is the `heating` score (neutron and photon KERMA, collision estimator) summed per cell.
- Energy multiplication M is total deposited heating divided by 14.06 MeV.
- Coil fast fluence uses the track-length flux above 0.1 MeV in the coil-front hot-spot cell: the first 3 cm of the inboard TF leg, R < R0, |z| < 50 cm. The tally is divided by the cell volume, multiplied by the source rate, and summed over a full-power year (3.156e7 s).
- Nuclear heating at the coil is reported as total heating in the inboard leg (kW). The hot-spot fluence is a cell average over the 3 cm × 1 m front layer, not a point peak; a finer mesh would give a somewhat higher peak.

**Variance reduction.** The coil sits behind about 80 cm of blanket and shield. Analog statistics there are poor (Bae et al. needed 2e10 Shift histories), so each case with a coil result has three runs:

1. **Analog** (`run_case.py`): TBR, heating, M, wall load and the maps.
2. **Coupled coil run** (`run_case.py`): nuclear heating in the coil. It is neutron-photon, with MAGIC weight windows generated over a few short batches on a 10 cm cylindrical mesh, then frozen and kept only on the inboard leg (R < R0, |z| ≤ 2 m). The generation histories reach only part of the way through the shield, so `extrapolate_inward` carries the fitted exponential fall-off on to the coil front. `--ww-fill none` turns that off.
3. **Fast-neutron coil run** (`coil_fast.py`): the fluence that sets coil life. The limit counts neutrons above 0.1 MeV only, and a neutron below that cannot get back above it here: there is no fissile material, no photonuclear transport, and elastic up-scatter is an eV-scale effect. So this run stops every neutron that drops under 0.1 MeV and leaves photons out. It scores the same quantity as the coupled run without spending its time on slow neutrons and photons in the shield. Its weight windows are one smooth function of radius, w(R), built from the fast flux in 5 cm radial bins averaged over |z| < 1 m and refined in three short passes before the scoring run starts (the first pass starts from no windows, which costs time but not accuracy). 600,000 histories a case. Each `coil_fast.json` also gives the other coil cells: the rest of the front layer (|z| > 50 cm) and the rest of the inboard leg, which come out 4 to 20 times below the hot spot in every case.

Check of method 3 against method 2 on the base case: 6.39e17 ± 11 % per FPY from 600,000 fast-neutron histories, 6.24e17 ± 35 % from the coupled run. They agree within their errors. `first_half_second_half` in each `coil_fast.json` compares the two halves of the batches, the test for a result that rests on a few heavy particles.

**HTS fluence limit.** 3×10¹⁸ n/cm², E > 0.1 MeV. This is the value Sorbom 2015 and Bae 2022 both use, citing Bromberg et al. (FED 54, 2001). It is the onset of critical-current loss in Nb3Sn. Sorbom calls it a lower bound for REBCO ("expected to be at least as good, if not better"). I did not find a REBCO measurement to replace it, so it is a convention, not a REBCO datum.

**Geometry check: an OpenMC 0.16 surface bug.** The first scan showed the 140 cm blanket breeding less than the 100 cm one (TBR 1.029 against 1.051). That cannot be physics. `openmc -g` reported "Overlapping cells 7, 8" (tank and tank wall). A plot with overlap checking at 1 cm and a 0.005 cm `find_cell` scan both found no overlap and no sliver. A collision-estimator map, however, showed that 5.0 of the 5.8 units of tank-wall flux were scored at points where the static geometry holds no tank wall, deep inside the tank.

The cause is in `openmc.model.Polygon`. It splits a non-convex polygon into convex pieces and builds new surfaces for each piece, with no sharing. A facet shared by two pieces therefore exists twice, with coefficients that differ at about 1e-14. A particle that crosses one copy can be placed by the other. Counting duplicate surfaces in each model: 32 pairs at 140 cm, 28 for the 10 cm inboard blanket and the Bae 2022 model, 2 for the base and Li-6 cases, 0 for the 40–100 cm blankets, the multiplier cases and the design point.

The fix is `openmc.Geometry(..., merge_surfaces=True)` in `tokamak.py`, which merges coincident surfaces to 10 significant digits. On the 140 cm model it removes 32 surfaces, the tank-wall flux falls from 5.82 to 0.74, and the misplaced flux goes to zero. Every case with duplicates was rerun on the fixed geometry; the tables above are from those runs. Cases with no duplicates are unchanged.

## Limits

- **2-D axisymmetric, no ports or divertor.** The model has no divertor cassettes, ports, or TF coil gaps. Nothing from the poloidal space at top and bottom is credited as blanket or shield. A Serpent model of ARC built from CAD with divertor legs (Aimetta 2022) gives TBR 1.085, about 3% above Bae's 1.054. Its build differs from Bae's (for example a 25 cm ZrH2 shield), so the gap is not a measure of what ports cost. What ports, divertor cassettes and coil gaps cost in TBR and coil shielding is not computed here and is the first thing a 3-D model should add.
- **Smeared materials.** The coil winding pack, the shields and the borated water are homogeneous mixes. Real coil packs have structure, and a real shield has cooling channels, which open streaming paths that a smeared model hides.
- **The HTS limit is a convention.** 3e18 n/cm² above 0.1 MeV is an Nb3Sn-derived bound that the ARC papers carry over to REBCO. Irradiation data on REBCO tapes vary with temperature, spectrum and dose rate. A real design needs its own limit, and the coil-lifetime column moves in proportion to it.
- **Coil hot spot.** Coil fluence and heating come from the first 3 cm of the inboard leg near the midplane, which is the worst spot. Bae 2022 reports a "magnet region" value. Where both are quoted, the hot-spot number should be the higher of the two.
- **Statistics.** Scan cases use 1e6 analog histories (TBR σ about 0.001; 2e6 for the benchmark) and 6e5 fast-neutron histories for coil fluence (relative error in the table). Coil heating comes from the shorter coupled run (3e4 histories), so it carries that run's larger error: read it as an order of magnitude. Trends smaller than about 2σ are not resolved.
- **Mesh maps.** The heating maps are tallied on a regular RZ mesh. A few voxels that lie wholly inside the plasma chamber show a little heating. On the corrected benchmark geometry it is 3.5e-5 of the total, in two voxels that sit within 0.5 cm of the outboard first wall near the midplane. It was there before the surface fix too, so it is not the duplicate-surface bug. The geometry was checked: 11,592 grid points agree between the Python model and OpenMC's own cell search, and 47,000 random points in the affected voxels all fall in the void chamber cell. The effect is in how the mesh tally places the heating score; its exact cause was not pinned down. The figures blank voxels wholly inside the first wall. No reported number uses the mesh tally (the cell tallies carry every number).
- **No activation, no damage.** No dpa, He production, shutdown dose or waste class is computed. Those need a depletion run (OpenMC can do one) and come at a later rung.
- **No thermal scattering laws.** No S(α,β) data are used (for H in TiH2, ZrH2 and water, or for Be), as in Bae 2022. It affects thermal neutrons, so TBR from Li-6 and coil heating can shift a little; the fast fluence above 0.1 MeV is not affected.
- **Temperature.** In the parametric cases FLiBe, Be, W and Inconel are at 900 K (FLiBe density at 900 K), shields at 600 K, steel at 300 K and the winding pack at 20 K, each taken from the nearest library temperature. The benchmark puts every material at 293.6 K, as Bae 2022 did.

- **Not the R2 machine.** The tables are for an ARC-size machine (R0 3.3 m, 525 MW). The R2 scan in `scan.md` prefers a larger one, and its headline is withdrawn while it is rescanned. Run the final R2 machine through `run_case.py` once that lands.

## Decisions

These are reversible choices made without asking, recorded so they can be changed.

- Decided: ARC-like geometry is the base, because it has a published benchmark and the R2 machine is not settled.
- Decided: ENDF/B-VIII.0, the current OpenMC library. Bae 2022 used ENDF/B-VII.1. The benchmark case was also run on ENDF/B-VII.1 (`runs/bae2022_endfb71/`), and its TBR came out 0.2% below the VIII.0 run (1.0476 ± 0.0010 against 1.0494 ± 0.0006), so the library is not the cause of the gap to Bae.
- Decided: the benchmark case uses δ = 0.45 (Bae 2022 gives κ and the radial build; δ is set to match their plotted shape). The parametric default is δ = 0.33.
- Decided: the TF winding pack in the scan is 50% SS316, 35% Cu, 10% Hastelloy C-276 and 5% He by volume, a generic smeared REBCO pack. Sorbom 2015 gives 45.9 % Cu, 8.0 % REBCO tape, 46.1 % steel, and Bae 2022 a 50/50 copper-steel and SS316L fill at 8.48 g/cm³; the benchmark uses Bae's.
- Decided: the TF coils are a continuous toroidal shell in the model. The inboard legs nearly touch in a compact tokamak, so that is fair there. The outboard legs cover only about 35 % of the circumference (`coil_outboard_fill 0.35`), so outboard coil heating is multiplied by 0.35; the shell itself is not thinned or cut. The outboard coil sits behind the 116 cm tank and plays no part in the fluence result.
- Decided: coil fluence comes from a neutron-only run with a 0.1 MeV cutoff and radial weight windows (`coil_fast.py`). The coupled run with (r, z) MAGIC windows was too slow to converge: at the benchmark it ran into its two-hour limit twice. It is kept for coil heating, with windows on the inboard leg only, because global windows were about 200 times slower.
- Decided: the coil hot spot is the first 3 cm of the inboard leg within ±50 cm of the midplane.
- Decided: scan statistics are 1e6 analog, 3e4 coupled coil and 6e5 fast-neutron coil histories per case, set by the throughput of one 20-core workstation.
- Decided: the shield mixes are WC+B4C at 80/20 vol% and WC with 30 vol% borated water. Other shield materials (TiH2, ZrH2, WC, B4C) are pure, at theoretical density.
- Decided: the plant's 0.40 cycle takes "blanket + FW + VV" heat for the design point, since ARC cools the first wall and vessel with the FLiBe channel. If the plant cools the vessel another way, "blanket only" applies.
- Decided: the blanket-gain variant runs both ways: 20 cm of Be all round (literal), and 20 cm outboard with 3 cm inboard (`multiplier_in_cm`), which keeps the inboard build, the coil position and the field on axis.
- Decided: added `design_be3_wcb4c_60`, the design case with a 60 cm inboard shield, to state a coil life past 10 FPY.
- Decided: the multiplier, the 140 cm outboard tank and the design case were added to the scan because the ARC-like base gives TBR about 1.05, short of the 1.1 in `goals.md`.

## References

- [Sorbom 2015] B.N. Sorbom et al., "ARC: A compact, high-field, fusion nuclear science facility and demonstration power plant with demountable magnets", Fusion Eng. Des. 100 (2015) 378-405. arXiv:1409.3540.
- [Bae 2022] J.W. Bae, E. Peterson, J. Shimwell, "ARC reactor neutronics multi-code validation", Nucl. Fusion 62 (2022) 066016. doi:10.1088/1741-4326/ac5450. Accepted manuscript at OSTI: https://www.osti.gov/servlets/purl/1866704.
- [Aimetta 2022] A. Aimetta, N. Abrate, S. Dulla, A. Froio, "Neutronic analysis of the fusion reactor ARC: Monte Carlo simulations with the Serpent code", Fusion Sci. Technol. 78:4 (2022) 275-290. doi:10.1080/15361055.2021.2003151.
- [Bromberg 2001] L. Bromberg, M. Tekula, L.A. El-Guebaly, R. Miller, "Options for the use of high temperature superconductor in tokamak fusion reactor designs", Fusion Eng. Des. 54 (2001) 167-180. Not opened here; cited for the 3e18 limit as Sorbom and Bae cite it.
- OpenMC: P.K. Romano et al., "OpenMC: A state-of-the-art Monte Carlo code for research and development", Ann. Nucl. Energy 82 (2015) 90-97.
