# W6 hot beryllide multiplier: deep simulation

Status: **killed after the check**. This is a deep simulation of a paper design, not a measurement. Every number below comes from a file in `results/`.

> **After the fresh check ([check.md](check.md)): killed. Q_eng is 1.965 (1.93-2.02).** The simulation is sound. The ledger re-run reproduces to 1e-9, the four TH validations pass, and a new grid study converges to under 0.5 %. Corrections:
> - **First-wall heat.** The ledger sends the first-wall heat to the 0.40 cycle, though the design cools the first wall with the inlet helium. Moving it to the hot cycle gives 1.981 for the nuclear heat alone, or 2.00-2.02 if the wall also takes 26-44 % of the plasma surface heat. Even the top case only ties cold Be20 (1.995).
> - **The 2.017 high end** breaks the Li4SiO4 limit. Held to the limit, it is about 1.999.
> - **Range.** The refuter's pessimistic and optimistic inputs at the 3-D coverage give 1.934 and 1.981 (2.021 with the first-wall correction).
> - **Small items.** The burnup shift is +0.0006, not +0.001. Toroidal peaking near the slots is worth about 0.005. The 947 K pressure wall is set by the FLiBe film and the wall's own nuclear heat, so insulation cannot fix it.
> - **Against cold Be20** in the same space, the hot bed comes out about 0.03 worse, or level at best. It is not a material gain, so the mechanism is killed.

## Result

On the refuter's corrected basis, with the outboard bed coverage taken from a 3-D torus instead of the assumed 0.55, the plant gives **Q_eng about 1.96 (1.91-2.02)**. That is below the bar of 2 and below a plain cold Be multiplier in the same space, which gives 1.995.

| case (results/ledger3d.json) | Q_eng | M_n | TBR (3-D) |
|---|---|---|---|
| ARC reference, 1 cm Be (sanity) | 1.836 | 1.200 | 1.137 |
| hot bed, T_out 1250 K, leak from TH (bare walls) | 1.982 | 1.286 | 1.215 |
| hot bed, T_out 1250 K, refuter's 5 % leak | 1.978 | 1.286 | 1.215 |
| hot bed, Li4SiO4 held at or below 1190 K, flow orificed per row (**nominal**) | 1.964 | 1.286 | 1.215 |
| hot bed, Li4SiO4 held at or below 1190 K, uniform flow | 1.957 | 1.286 | 1.215 |
| hot bed, multiplication only (hot cycle lost) | 1.913 | 1.286 | 1.215 |
| cold Be20, FLiBe-cooled, same slotted space | 1.995 | 1.382 | 1.198 |
| refuter's 1-D nominal at f_cov 0.55 (reproduced) | 2.051 | | |
| sector cut Z_CUT 185 cm (largest bed share tried), T_out 1250 K | 2.017 | | 1.238 |

The nominal is the row that keeps every Li4SiO4 pebble at or below about 1190 K, the limit the critique set. The 1250 K rows break that limit: the peak Li4SiO4 temperature there is 1261 K, or 1287 K with uniform flow. The range runs from 1.913, if the hot helium cycle has to be abandoned, to 2.017, if the outboard module can cover the poloidal extent up to |Z| = 185 cm.

**What decides it is coverage.** The 3-D torus intercepts 44 % of uncollided source neutrons in the bed. Expressed as a 1-D equivalent, that is f_cov 0.391 by multiplication or 0.386 by bed heat. The critique needed 0.438 to reach 2. Slots, ICRF ports, the inboard (18.5 %) and the divertor and top (32 %) take the rest.

**The hot bed buys tritium margin, not Q.** Cold Be20 in the same space multiplies more (M_n 1.382 against 1.286) and comes out slightly ahead in Q. The hot bed's advantage is TBR: 1.215 against 1.198.

## Geometry and method

- **3-D neutronics** (`torus3d.py`, OpenMC with r2 materials):
  - Miller-D plasma: R0 330 cm, a 113 cm, kappa 1.84, delta 0.33.
  - D-T source at 14 keV, peaked as (1-rho²)².
  - Gap to the first wall: 2 cm inboard, 5 cm outboard, 15 cm at the top.
  - Sectors:
    - Outboard: R > 330 cm and |Z| < Z_CUT (156 cm nominal).
    - Inboard: W 0.2 / FW 2 / Be 1 / FLiBe 19 / back 3 / shield 51 cm (Bae 2022).
    - Divertor and top: W 0.2 / FW 2 / body 20 / FLiBe 60 / back 5 / shield 30 cm (invented).
  - Hot outboard stack: W 0.2 / FW 2 / inlet plenum 2 / **bed 30 cm** (Be12Ti + 5 % Li4SiO4 by pebble, with 8 % EUROFER, 4 % SiC and 0.82 fill, in 6 layers) / pressure wall 2 / outlet plenum 5 / FLiBe 100 / back 5 / shield 30 cm.
  - Openings: 18 poloidal slots 10 cm wide and 4 ICRF ports of 1 m x 1 m (both invented).
  - Variants: cold Be20, and the ARC-like reference with 1 cm of Be.
  - Leakage is 0.0002-0.0003 per source neutron; the 1-sigma error on TBR is 0.001-0.002.
- **Interception** (`intercept.py`): an uncollided ray count. The bed share is 0.397, 0.441, 0.480 and 0.521 at Z_CUT 140, 156, 170 and 185 cm.
- **2-D bed thermal hydraulics** (`th2d.py`): a finite-volume slice of the bed.
  - Physics: Ergun pressure drop; Zehner-Schlünder conductivity plus radiation and dispersion; Martin & Nilles wall conductance; Wakao & Kaguei film; helium at 80 bar (KTA 3102.1).
  - Validations in `th2d_check.json`: conduction 0.06 % of the rise; Ergun 1e-14; erf wall -0.074 %; energy balance 0.0002 K.
  - Results at T_out 1250 K: P_bed 156 MW, poloidal peaking 1.057, dp 4.7 kPa.
  - Side and back leak: 2.1 % with bare walls, 0.5 % insulated.
- **Ledger** (`ledger3d.py`): the 3-D numbers go into the proposer's `model.plant()` on the refuter's corrected basis, with no new physics.
  - **M_n = 1.2 x M_bb,variant / M_bb,ref**, using the ledger's 1.2 anchor for the ARC reference.
  - Bed heat goes to the hot helium cycle. All other heat (first wall, plenums, pressure wall, slot walls, ICRF plugs, inboard, divertor, tank) goes to the FLiBe cycle at eta 0.40.
  - Leaked heat is recovered at 0.40.
  - **Shield heat** (2.6 % of the total) is not sold separately. It enters only through the M_bb ratio, as for the reference.
  - TBR is taken straight from 3-D, with no 0.92 port factor.
  - Hot rows include the +0.001 shift from 2 FPY of burnup.
- **Li-6 burnup**: 296 kg of Li-6 in the bed, burning at 6.8 %/FPY on average and 9.3 %/FPY at the local peak. TBR goes from 1.215 to 1.210 at 2 FPY and 1.206 at 4 FPY, so 5 % breeder pebbles fix the critique's burnout flaw B2. The x-profile of the burn is extrapolated from the refuter's 1-D run.

## Open problems this design still carries

- **Mixed-bed temperature.** Li4SiO4 above about 1170-1190 K is outside data. Holding it there costs about 0.02 in Q, the difference between 1.982 and 1.964.
- **Compatibility.** Be12Ti in contact with Li4SiO4 at 1150-1250 K under irradiation has not been measured.
- **Pressure wall.** Its hot face reaches 945-947 K even behind 3 cm of insulation, above the critique's limit of about 820-870 K for EUROFER. No fix is modelled.
- **Beryllium.** The bed holds 59 t of Be12Ti, which is 41 t of Be.
- **Invented geometry.** The slots, ICRF ports, divertor stack and bed height are invented. Coverage, which decides the result, depends directly on them.

## Decisive uncertainty and cheapest experiment

- **Decisive uncertainty:** whether a mixed Be12Ti + 5 % Li4SiO4 bed survives at 1180-1250 K under irradiation. Even if it does, the 3-D coverage puts Q at about 1.96-1.98, below 2. The design passes the bar only if the outboard module can be made to intercept roughly 0.47 or more, as at Z_CUT 185.
- **Cheapest experiment:** the critique's out-of-pile test. Put a mixed pebble bed (5 % Li4SiO4) in a EUROFER/SiC canister at 1250 K under flowing helium at 8 MPa for 1000-3000 h with thermal cycles, then measure sintering, interaction layers and changes in pressure drop. A paper study of how much coverage the module can reach, with real ports and divertor, costs even less and should come first.
