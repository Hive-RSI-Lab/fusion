# W6 hot beryllide multiplier: check of the deep simulation

**Verdict: killed.** The simulation is sound and every number I checked reproduces. The corrected Q_eng is about **1.965 (1.93-2.02)**. That is below the bar of 2. It is also below the plain cold Be20 multiplier in the same module space, which gives 1.995 on the same 3-D basis.

The one channel the deep ledger leaves out can at most bring the hot bed level with the cold one. It does not lift it clear of the cold option.

## What I re-ran

- **`th2d.py` validations.** I called `th2d.check()` in memory, so the saved file was not rewritten. The results match `results/th2d_check.json` exactly:

  | check | result |
  |---|---|
  | conduction | 0.060 % of the rise |
  | wall heat fraction | 1.000 |
  | Ergun | 1.2e-14 |
  | erf wall heat | -0.074 % (profile error 4e-4) |
  | energy balance | 0.0002 K |

  All four pass. The 6 K absolute conduction error sits on a synthetic 10 900 K rise. It comes from the stretched grid, and is 0.06 % of the rise.
- **`ledger3d.py`** ran under heavy with `W6_RES` set to a scratch copy of `deep/results/`. No transport was repeated. The new `ledger3d.json` matches the saved one in every numerical field, to 1e-9 relative.
- **Grid convergence of the bed TH.** This was not in the deep work, so I added it. Bare walls, T_out 1250 K, three grids (nx x ny, with the first-cell width):

  | grid | wall-heat fraction | dp (peak row) | Li4SiO4 peak |
  |---|---|---|---|
  | 30 x 35, 0.8 mm | 0.01312 | 4445 Pa | 1261.0 K |
  | 60 x 70, 0.4 mm (used) | 0.01303 | 4424 Pa | 1260.8 K |
  | 120 x 140, 0.2 mm | 0.01298 | 4414 Pa | 1260.8 K |

  The production grid is converged to better than 0.5 % on leak and dp, and 0.1 K on the pebble peak.

## Conservation and channel accounting

- **Energy.** P_bed = 1.2 x 4.961 / 14.06 / 1.1366 x 419.9 MW = 156.4 MW. The TH run gets 156.3 MW.
  - Leaked bed heat stays in P_th at eta 0.40, because `plant()` puts only P_bed (1 - leak) in g. Nothing is lost or created.
  - The TH energy balance closes to 2e-4 K.
- **M_n mapping.** M_n = 1.2 x M_bb,hot / M_bb,ref = 1.2 x 1.2184 / 1.1366 = 1.2863, as in the ledger.
  - M_bb = (17.581 - 0.450 shield) / 14.06 = 1.2184. Shield heat is left out of the variant and the reference alike, so the ratio is consistent.
  - Vacuum leakage is 3e-4 per source neutron.
- **Boundaries.**
  - The bed inlet face is a Danckwerts convective inflow at T_in. The outlet is pure outflow.
  - The cold side wall is a series conductance to the 900 K FLiBe. The far side is a symmetry plane.
  - The back wall uses a 1-D series model.
  - No boundary injects heat. The leak comes from the side wall (1.3 % per half module) plus the back wall.
- **Numbers in deep.md and the README Deep simulation section.** All of them are in `results/ledger3d.json`, `intercept.json` and `th2d_check.json`:
  - Q_eng 1.836, 1.978, 1.982, 1.983, 1.964, 1.957, 1.913, 1.995, 2.051 and 2.017.
  - f_eq 0.391 and 0.386.
  - Intercept 44 %. TBR 1.215, 1.198, 1.210 and 1.206.
  - Li4SiO4 1261 K and 1287 K. Pressure wall 945-947 K. P_bed 156 MW, peaking 1.057, dp 4.7 kPa.
  - Leak 2.1 % and 0.5 %.
  - Li-6 296 kg, 6.8 %/FPY and 9.3 %/FPY.

  One small slip: the burnup shift is +0.0006, printed as "+0.001".

## Problems found

1. **First-wall heat is routed against the stated design (conservative, about +0.02 to +0.04).**
   - README "First wall" says the steel FW is cooled by the 810 K inlet helium. The 3-D stack also puts the 2 cm inlet plenum directly behind the FW.
   - Yet the ledger sends the outboard FW, armour and inlet-plenum nuclear heat (0.933 MeV/n, 29 MW) to the 0.40 FLiBe cycle. It does the same with the plasma surface heat on that wall.
   - In a recuperated Brayton cycle, heat added between the recuperator outlet and the turbine inlet converts at eta_hot.
   - I re-ran the same `plant()` arithmetic with this heat moved to the hot cycle, at the Li-limited orificed point:

     | heat moved to the hot cycle | Q_eng |
     |---|---|
     | none (deep nominal) | 1.964 |
     | FW nuclear only | 1.981 |
     | FW nuclear + 0.26 of the 143.7 MW surface heat (0.44 area share x 0.6 radiated) | 2.003 |
     | FW nuclear + 0.44 of the surface heat | 2.018 |

   - The upper cases put an ODS-class FW behind helium at roughly 810-900 K. That is the README's own caveat.
   - Even at the high case the hot bed only matches cold Be20 (1.995). The cold module's FW heat is FLiBe heat whatever happens.
2. **The high end of the claimed range breaks the Li4SiO4 limit.**
   - The 2.017 at Z_CUT 185 is run at T_out 1250 K (`NOMINAL`), where the Li4SiO4 peak is 1261 K.
   - With the same -0.018 Li-limit penalty seen at Z_CUT 156, it is about 1.999.
   - Cold Be20 was not run at Z_CUT 185, so the claim that wider coverage would pass is not compared against the simpler option. Cold scales with coverage too.
3. **The range is not a propagation.** The claimed 1.91-2.02 runs from "hot cycle abandoned" to "wider coverage at 1250 K". I ran the refuter's pessimistic inputs at the 3-D coverage with the `plant()` arithmetic:
   - Pessimistic (uniform flow 1159 K, dp 0.05, leak 8 %, purge 4 MW; the 2 cm Be anchor left out): 1.934.
   - Optimistic (orificed 1182 K, dp 0.035, leak 0.5 %, purge 2 MW): 1.981, or 2.021 with problem 1 included.
4. **Toroidal peaking is not in the TH.**
   - The peaking factor (1.057) is poloidal only, taken from the z-rows of the 3-D map.
   - Near the ICRF frames and the slot edges the local heat could be several percent higher.
   - At dQ/dT_out of about 0.00026 per K, a 20 K lower limit costs about 0.005. That is not decisive.
5. **The TBR anchor carries a systematic.** The 3-D reference gives TBR 1.137, against ARC's quoted about 1.08. Scaled by that ratio, the hot TBR is about 1.15, still enough. Q is unaffected, because M_n uses the ratio.
6. **The pressure-wall finding is real, but read it correctly.** The hot face at 945-947 K behind 3 cm of insulation is set by the 900 K FLiBe film and the wall's own nuclear heat, not by the bed gas. Insulation cannot fix it, and ARC's own vessel faces the same issue.

## Corrected result

- **Nominal Q_eng 1.965.** This is the deep nominal of 1.964, with FW heat routing as a one-sided upside of up to +0.04.
- **Range 1.93-2.02.**
- **Hot minus cold in the same space: -0.03.** It rises to about 0.00 only if the FW and its surface heat ride on the cycle helium.

The hot leg (+0.051 over multiplication only) does not pay back the multiplication it costs against cold Be20 (-0.082). The design does not beat the bar or the simpler cold alternative, so the verdict is **killed**.

## Decisive uncertainty and cheapest experiment

- **Decisive uncertainty.** Can the outboard first wall over the bed, with its share of the plasma radiation, be cooled by the cycle helium at about 810-900 K? This is the only channel that lifts the hot bed to a tie with cold Be20.
- **Cheapest experiment.** A helium-loop heat-flux test of a W-armoured ODS-steel FW panel at 8 MPa, with an 810-900 K inlet and 0.3-0.5 MW/m², for creep-fatigue over about 1000 cycles. Before that, a desk calculation of the radiated load on the outboard sector (Z_CUT 156) should be run, to fix the 0.26-0.44 share used above.
