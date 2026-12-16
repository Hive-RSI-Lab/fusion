# c5-liwall-hifield-torus: a lithium-wall confinement multiplier on a bench high-field D-D tokamak

**Label: fails.** Q_eng **0.0429** nominal (range 0.0238 to 0.0828). Q_sci **3.64e-3** nominal (2.51e-4 to 4.28e-2).
Kind: multiplier (a lithium low-recycling wall that raises the H factor), applied to a compact HTS tokamak with
R 0.6 m, a 0.2 m, κ 1.7, so about 1.0 m across the plasma plus a 5 cm shield. Fuel: D-D. The D-T row is a physics
reference only.

Run: `.envs/sys/bin/python research/invent/c5-liwall-hifield-torus/model.py` (about 2 s).

## Mechanism

Wall C5 says that tokamak confinement scales as about R² (IPB98 has R^1.97), so a bench torus can never reach
the triple product. One known way to beat the scaling at fixed size is the wall. A lithium wall pumps hydrogen
(recycling below 0.5), which takes away the cold edge source. The edge temperature then stays near the core value
and the temperature profile goes flat. TFTR lithium-conditioned supershots gave confinement 2 to 3 times L-mode,
and LTX-β has shown flat electron temperature profiles out to the wall. The multiplier tested here is whether an
H factor of 2 to 4, or any H, put on a 12 T HTS tokamak of bench size closes the triple-product gap for D-D,
once current drive, coil cooling and a lithium loop are counted in the whole-plant ledger.

The answer is no, and it does not depend on H. At the β limit the D-D plasma radiates more than it makes. With
T_e = T_i, bremsstrahlung plus synchrotron exceed the charged-particle heating at every temperature, so even
perfect confinement leaves Q_sci at 0.29 at 12 T and 0.36 at 30 T. Confinement is not the wall that binds here;
the fuel's radiation ceiling is.

## Physics chain, nominal point

1. **Machine.** R 0.6 m, a 0.2 m, κ 1.7, δ 0.3, B 12 T. q95 3.5 gives I_p = **2.98 MA** (ITER q95 formula).
   V = **0.805 m³**.
2. **Density.** The Troyon limit at β_N = 3 gives β = **3.7 %**. At T = 7.5 keV with T_e = T_i this sets
   n_e = **8.87e20 m⁻³**, below the Greenwald limit of 2.37e21, so β sets the density. Lithium (Z_eff 1.1) dilutes the
   fuel: n_D = n_e (1 − (Z_eff − 1)/2).
3. **Fusion.** The D-D (both branches, Bosch-Hale) power is P_fus = **96.13 kW**, or 119 W per litre. The charged
   products deposit **44.71 kW** (f_dep 0.7 for 3 MeV protons and 1 MeV tritons in a 2.98 MA, 0.2 m plasma).
4. **Radiation.** Bremsstrahlung (Rider form) is **1.027 MW**, ten times P_fus. Synchrotron (Albajar, wall
   reflectivity 0.6) is **47.33 kW**.
5. **Confinement.** τ_E = H × IPB98 at the loss power, solved by brentq. At H 2 the result is τ_E = **0.1070 s**,
   with W = 2.511 MJ, n τ = **9.49e19 m⁻³ s** and n T τ = **7.12e20 keV s m⁻³**.
6. **Heating and current drive.** Power balance needs P_aux = **24.49 MW**. Steady-state current drive with
   f_bs 0.5 and γ_CD = 0.3 × 1e20 A W⁻¹ m⁻² needs P_CD = (1 − f_bs) I_p n20 R / γ = **26.40 MW**. The absorbed power
   is the larger of the two, **26.40 MW**, so **Q_sci = 3.642e-3**.
7. **Coil.** The HTS coils at 20 K take 500 W static plus 2 % of the neutron power = **1145 W**, which at 60 W/W
   is **68.7 kW** of cryocooler power. The centre post reaches the 3e18 n/cm² HTS fast fluence limit in
   **0.11 full-power years** behind a 5 cm shield.
8. **Ledger.** Gross is **3207.6 kW** and recirculating is **74823.5 kW**, so **Q_eng = 0.04287**.

The temperature at each point is the one that maximises Q_sci over 5 to 80 keV in 2.5 keV steps.

## Ledger at the nominal point (kW)

| Load | kW |
|---|---|
| heating and current drive (26.40 MW absorbed / η 0.36) | 73321.0 |
| cooling water, air, BOP (ledger, 0.0435 × P_wall) | 1152.4 |
| coolant pumps (ledger) | 264.9 |
| 20 K cryocoolers (HTS TF and PF) | 68.7 |
| cooling-water chiller | 5.0 |
| lithium evaporator / loop | 5.0 |
| turbo and scroll pumps | 2.0 |
| HTS supplies idle and quench protection | 2.0 |
| controls, DAQ, diagnostics | 1.5 |
| fuel cycle, vacuum (ledger) | 0.73 |
| D2 gas handling | 0.2 |
| **total recirculating** | **74823.5** |
| gross electric (η_th 0.12 on wall heat) | 3207.6 |

**Dominant load: heating and current drive, 98 % of the total.** The nominal Q_eng is the fusion-off floor.
The plant turns the heating power back into heat on the wall at η_th, so Q_eng ≈ η_th × η_CD = 0.12 × 0.36 =
0.043 whether or not any fusion happens. Fusion adds 96 kW to a 26.4 MW stream.

## Three points

| Point | B (T) | H | β_N | Z_eff | Drive | T (keV) | n_e (m⁻³) | P_fus (kW) | P_br (kW) | τ_E (s) | P_abs (MW) | Q_sci | Q_eng |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pessimistic | 10 | 1 | 2.5 | 1.3 | LHCD, f_bs 0.3, γ 0.20 | 5.0 | 7.70e20 | 18.29 | 734.8 | 0.01909 | 72.95 | 2.508e-4 | 0.02383 |
| nominal | 12 | 2 | 3.0 | 1.1 | LHCD, f_bs 0.5, γ 0.30 | 7.5 | 8.87e20 | 96.13 | 1027 | 0.1070 | 26.40 | 3.642e-3 | 0.04287 |
| optimistic | 14 | 4 | 4.0 | 1.05 | inductive (no CD power) | 10.0 | 1.21e21 | 384.3 | 2128 | 0.6642 | 8.981 | 4.279e-2 | 0.08281 |
| D-T reference | 12 | 2 | 3.0 | 1.1 | LHCD | 10.0 | 6.65e20 | 25740 | 675.7 | 0.08385 | 27.08 | 0.9507 | 0.0621 |

The other parameters at each point are listed below.

| Point | f_dep | η_CD (wall plug) | η_th | Cryo W/W | q20 static | f_coil_nuc | Li loop |
|---|---|---|---|---|---|---|---|
| pessimistic | 0.5 | 0.30 | 0.08 | 100 | 1000 W | 0.03 | 10 kW |
| nominal | 0.7 | 0.36 | 0.12 | 60 | 500 W | 0.02 | 5 kW |
| optimistic | 0.9 | 0.45 | 0.18 | 40 | 300 W | 0.01 | 3 kW |

The optimistic point reaches n T τ = 8.02e21 keV s m⁻³ at H 4, but its Q_sci is still 0.043. Its centre post
reaches the fluence limit in 0.027 years (10 days at full power). The D-T reference reaches Q_sci 0.95 but needs
24.7 MW of cryocooler power, because the 5 cm shield lets 2 % of 20.6 MW of 14 MeV neutrons into the 20 K coil.
Its centre post lasts 0.00099 years (9 hours).

## H scan on the nominal machine

| H | LHCD: T (keV) | P_fus (kW) | P_abs (kW) | Q_sci | Q_eng | Inductive: T (keV) | P_fus (kW) | P_abs (kW) | Q_sci | Q_eng |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 5.0 | 68.2 | 130261.6 | 5.24e-4 | 4.28e-2 | 5.0 | 68.2 | 130261.6 | 5.24e-4 | 4.28e-2 |
| 2 | 7.5 | 96.1 | 26395.6 | 3.64e-3 | 4.29e-2 | 5.0 | 68.2 | 15583.6 | 4.38e-3 | 4.29e-2 |
| 4 | 20.0 | 117.1 | 9898.3 | 1.18e-2 | 4.31e-2 | 7.5 | 96.1 | 3537.6 | 2.72e-2 | 4.35e-2 |
| 10 | 57.5 | 71.9 | 3442.9 | 2.09e-2 | 4.33e-2 | 15.0 | 119.6 | 780.3 | 0.153 | 4.72e-2 |
| 100 | 80.0 | 55.8 | 2474.6 | 2.25e-2 | 4.33e-2 | 20.0 | 117.1 | 409.6 | 0.286 | 5.06e-2 |
| 1e4 | 80.0 | 55.8 | 2474.6 | 2.25e-2 | 4.33e-2 | 20.0 | 117.1 | 409.3 | 0.286 | 5.06e-2 |

Two ceilings show up.

- **With LHCD**, current drive costs about 2.5 MW even at 80 keV (where the β-limited density is lowest), so
  Q_sci stops at 0.0225.
- **With inductive drive** (no current-drive power, dwell time ignored, which favours it), H above 100 changes
  nothing. Q_sci stops at 0.286, where the absorbed power is bremsstrahlung plus synchrotron less the deposited
  charged power.

## B scan at perfect confinement (H 1e4, inductive)

| B (T) | P_fus (kW) | Q_sci | Q_eng |
|---|---|---|---|
| 12 | 117.1 | 0.2860 | 0.05063 |
| 16 | 370.0 | 0.3080 | 0.05258 |
| 20 | 903.4 | 0.3252 | 0.05351 |
| 25 | 2205.6 | 0.3425 | 0.05423 |
| 30 | 4573.6 | 0.3565 | 0.05475 |

P_fus grows as B⁴ at the β limit, but so does bremsstrahlung (both go as n²). The ratio of fusion to radiation is
set by T and Z_eff alone. Raising B only shrinks the share of synchrotron, so Q_sci creeps from 0.29 to 0.36.
At the ceiling Q_eng is still the heating-recycling floor plus a few per cent.

## Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| D-D and D-T reactivity | Bosch-Hale | Bosch and Hale 1992, Nucl. Fusion 32, 611 (common/physics.py sigv_bh) | [measured] |
| Bremsstrahlung | Rider form with e-e term | arXiv:2601.00241 eq. 10 (common/physics.py brems_rider) | [measured] |
| Synchrotron | Albajar fit, wall reflectivity 0.6, profile peaking 0.5 / 1.5 | Albajar et al. 2001, Nucl. Fusion 41, 665 (common/physics.py) | [extrapolated] to 0.2 m, 1e21 m⁻³ |
| Energy confinement | H × IPB98(y,2) | ITER Physics Basis 1999, Nucl. Fusion 39, 2175 (common/physics.py tau_ipb98) | [extrapolated] to R 0.6 m and 12 T, outside the database |
| H factor from the Li wall | 1 / 2 / 4, scanned to 1e4 | TFTR Li supershots, H about 2 to 3 over L-mode (Mansfield et al. 1996, Phys. Plasmas 3, 1892, UNVERIFIED); LTX-β flat T_e (Boyle et al. 2017, PRL 119, 015001, UNVERIFIED) | [extrapolated] at 2, [invented] at 4 and above |
| Plasma current | ITER q95 formula, q95 3.5 | Uckan / ITER Physics Basis 1999 (common/physics.py ip_from_q95) | [measured] scaling |
| β limit | β_N 2.5 / 3 / 4 (Troyon) | Troyon et al. 1984, Plasma Phys. Control. Fusion 26, 209 (UNVERIFIED) | [measured] for β_N 3, [extrapolated] for 4 |
| Density limit | Greenwald n = I_p / π a² | Greenwald et al. 1988, Nucl. Fusion 28, 2199 (UNVERIFIED) | [measured] |
| Lithium dilution | Z_eff 1.3 / 1.1 / 1.05, Li³⁺ | [invented] (Li walls are known for low Z_eff, figures not taken from a measurement) | [invented] |
| Charged-product deposition | 0.5 / 0.7 / 0.9 | [invented] (orbit losses of 3 MeV protons at 2 to 3.5 MA and a = 0.2 m are large) | [invented] |
| Bootstrap fraction | 0.3 / 0.5 / 0.7 | [invented], typical of β_N 3 tokamaks | [invented] |
| Current-drive figure of merit | γ = 0.20 / 0.30 / 0.40 × 1e20 A W⁻¹ m⁻² | LHCD on present tokamaks γ about 0.2 to 0.4 (ITER Physics Basis 1999 ch. 6, UNVERIFIED) | [extrapolated] |
| Wall-plug efficiency of heating and CD | 0.30 / 0.36 / 0.45 | klystron plus transmission, [invented] from typical klystron 0.5 to 0.6 and line loss | [invented] |
| Heat to electric | η_th 0.08 / 0.12 / 0.18 | small ORC at 100 to 200 °C source, 5 to 20 % (Quoilin et al. 2013, Renew. Sust. Energy Rev. 22, 168, UNVERIFIED) | [extrapolated] |
| Cryocooler specific power at 20 K | 100 / 60 / 40 W/W | commercial GM cryocoolers at 20 K, about 50 to 100 W/W (Cryomech data sheets, UNVERIFIED) | [measured] range |
| Static 20 K heat load | 1000 / 500 / 300 W | [invented] for a 12 T, 1 m HTS set with current leads | [invented] |
| Neutron heating share in the 20 K coil | 3 / 2 / 1 % of P_n | [invented] for a 5 cm shield | [invented] |
| HTS fast fluence limit | 3e18 n/cm² | Fischer et al. 2018, Supercond. Sci. Technol. 31, 044006 (UNVERIFIED); shield halves the flux [invented] | [measured] limit, [invented] shield |
| Bench BOP: turbo and scroll pumps | 2.0 kW | typical 1 kW turbo plus 1 kW scroll for a 1 m³ vessel [invented] | [invented] |
| Bench BOP: chiller | 5.0 kW | [invented] | [invented] |
| Bench BOP: controls, DAQ, diagnostics | 1.5 kW | [invented] | [invented] |
| Bench BOP: D2 gas handling | 0.2 kW | [invented] | [invented] |
| Bench BOP: HTS supplies idle | 2.0 kW | [invented] | [invented] |
| Lithium evaporator / loop | 10 / 5 / 3 kW | [invented], heated Li reservoir and wall at 200 to 400 °C | [invented] |
| Ledger terms: coolant pumps, 0.0435 × P_wall BOP, fuel cycle | as coded | common/ledger.py and reactor/plant.py | as coded |

## Sensitivity

The result is below the bar at every point, and no single input moves it above.

- **H factor.** From 1 to 1e4, Q_eng moves from 0.0428 to 0.0506 (inductive). Confinement is not the lever.
- **Current drive.** Removing all current-drive power (the optimistic point) raises Q_sci tenfold but leaves Q_eng
  at 0.083.
- **Field.** At perfect confinement, B from 12 to 30 T moves Q_sci from 0.286 to 0.357 and Q_eng from 0.0506 to
  0.0548.
- **What would be needed.** D-D Q_sci above about 3 to 5 is needed before Q_eng can exceed 1 at η_th ≤ 0.2. That
  needs fusion power to beat bremsstrahlung by that factor. For Maxwellian D-D with T_e = T_i it does not happen at
  any temperature. That route needs catalysed D-D or T_e well below T_i, which a tokamak with τ_E ≫ τ_ei does not
  give (see c5-catdd-classical-beta1).
- **Size.** P_fus is about 0.1 MW against a heating stream of 9 to 70 MW. Even at the ceiling, 117 kW of fusion
  power at η_th 0.12 is about 14 kW of electricity, against about 1.1 MW of wall-plug power for the 409 kW absorbed.

## Decisive uncertainty

Whether a lithium wall keeps H ≥ 2 at n_e ≈ 1e21 m⁻³ and 12 T in a 0.2 m minor radius. This does not change the
label: the H scan shows that even H = 1e4 leaves Q_sci at 0.286 and Q_eng at 0.05. The decisive physics is the
D-D radiation ceiling at T_e = T_i, which is textbook (Rider 1995 bounds; the bremsstrahlung and reactivity fits
above).

## Cheapest experiment

None is needed to settle the label; the calculation does it. The one open number, H at high density with a
lithium wall, is being measured on LTX-β (PPPL). Re-analysing its published profiles for H98 against density
is a desk task of about 1 person-month (under 20 k$). A profile check of the ceiling with a 1.5-D transport code
(TORAX, open source) with peaked density and temperature would take about 1 person-week. Peaking raises the core
reactivity and bremsstrahlung together, so it cannot lift the ratio by the factor 10 needed.

## Law check

No law is bent. The multiplier works on transport only. Bremsstrahlung is set by the electron temperature and
density, which are fixed by β and the fuel. Running T_e < T_i would cut it, but in a torus with τ_E ≫ τ_ei the two
equilibrate (common/physics.py equilibration). Holding them apart costs the equilibration power, which is on the
order of the fusion power (Rider 1997 non-equilibrium bounds).
