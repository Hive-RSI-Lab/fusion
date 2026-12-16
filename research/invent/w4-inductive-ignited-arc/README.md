# W4: Inductive near-ignited ARC (no steady current drive)

**Label: credible.** This is a known-variant: a pulsed ARC-class tokamak, the EU-DEMO logic applied to an HTS ARC. The wall is the recirculating power, and this design removes its biggest item. It beats the bar at the nominal point (Q_eng 3.24), the pessimistic point (2.41) and the optimistic point (4.10). It also beats the bar if confinement gets no better at all and ARC's full 38.6 MW of heating stays on through the flat-top (2.07).

Run from the repo root:

```
.envs/sys/bin/python research/invent/w4-inductive-ignited-arc/model.py
```

It runs in under a second. Every number below is printed by that script.

## The mechanism

ARC V0 spends 88.9 MW of electricity on heating and current drive, out of 142 MW recirculating. Most of it is 25 MW of LHCD absorbed in the plasma, at a wall-plug efficiency of 0.36 (69.4 MWe). That LHCD exists only to hold the 37% of the 7.8 MA plasma current that bootstrap does not carry.

The invention removes the current drive:

- the non-bootstrap current is carried inductively by an HTS central solenoid;
- the plasma is held near ignition, so it needs only a small ICRF burn-control actuator (5 MW absorbed nominal, 0 MW optimistic);
- the price is a pulsed cycle, with ramp-up, flat-top, ramp-down and dwell;
- the CS needs enough flux for a long flat-top, so it gets bigger and the major radius grows with it;
- the larger machine costs more site load and more cryo, and the pulsed cycle costs thermal-store loss, CS recharge, AC loss, and pumps and BOP running during the dwell.

All of those costs are in the ledger.

**Why the r1 kill does not apply.** r1 killed the "Li-wall compact pulsed tokamak" (research/novel/r1/contrarian.critique.md, section 3.2) because CS flux for a 30-min flat-top pushes R0 to 2.9-3.3 m. That kill is of the *compact* claim: the critique itself says "what survives is a pulsed ARC-class machine, which is known." This design does not claim compactness:

- it accepts R0 = 4.35 m (nominal) and pays for it, with site and BOP scaled as R0² and cryo as R0²;
- the full ledger still gives 3.24;
- the loop voltage computed here (16.8 mV) agrees with that critique's 20-40 mV, which used more inductive current (f_bs 0.5).

## Physics chain (nominal point, numbers as printed)

1. **The ARC plasma** (Sorbom 2015 Table 1):
   - R0 3.3 m, a 1.13 m, areal κ 1.636, B0 9.2 T, Ip 7.8 MA, n 1.3e20 m⁻³, <T> 14 keV;
   - this gives W = 110 MJ, V = 136 m³, P_brem 7.0 MW and P_α 105 MW at P_fus 525 MW.
2. **Inductive current.** With f_bs 0.63, I_ind = 2.89 MA.
3. **Resistance.** The Spitzer resistance with the Sauter 1999 neoclassical trapped-particle correction, integrated over T = 2<T>(1-ρ²), is ×2.09 Spitzer. At R0 4.35 this gives R_p = 5.84 nΩ, V_loop = 16.8 mV and P_ohm = 0.049 MW.
4. **Ramp flux** = (L_int + L_ext)·Ip + C_Ejima·μ0·R0·Ip, with L_p = 8.64 µH, giving **87 Wb**.
5. **Flux supply.**
   - CS swing +12.5 T to -12.5 T: r_o 1.90 m, r_i 0.53 r_o, height 5.4 m, giving **171 Wb**. 10% of it is kept as reserve.
   - Vertical field B_v 0.61 T (Shafranov, β_p 1.31) over π(R0² - r_o²) gives **29 Wb**.
6. **Flat-top** = (0.9·171 + 29 - 87)/16.8 mV = **1.59 h**.
   - The cycle is 1.83 h: ramp-up 78 s + 60 s burn access, ramp-down 100 s, dwell 600 s.
   - Burn duty is 0.891, which means 143,995 cycles in 30 years.
   - CS stored energy is 1.84 GJ.
7. **ARC as built (dR = 0) has no flat-top:** CS 34.3 + PF 23.5 Wb < ramp 56.8 Wb.
   - Every 0.2 m of CS growth adds about 0.2 m to R0.
   - The scan finds the best Q_eng at dR = +1.05 m.
   - Beyond that, site load grows faster than duty improves: 3.24 at R0 4.35 m, falling to 3.08 at 5.10 m.
8. **Confinement price.** At fixed W and P_fus, dropping the heating from 38.6 to 5 MW lowers the loss power. IPB98(y,2) τ ∝ P^-0.69 then requires H98 to go from 1.60 (ARC V0) to **1.75 (×1.091)**. This is evaluated at ARC geometry. At R0 4.35 m and fixed a, τ98 ∝ R^1.97 ε^0.58 is about 1.5× larger, so this is conservative.
9. **Ledger** (common/ledger.py, extra_recirc as below). The result is **Q_eng 3.24**: P_net 152 MW, gross 220 MW, recirc 68 MW. reactor/plant.py's pulsed power_ledger independently gives Q_eng 3.24, P_net 152 MW, duty 0.891.

| Load (nominal) | MW |
|---|---|
| cooling water, air, BOP | 23.7 |
| buildings, site, control (R0² = 4.35²) | 16.7 |
| heating (ramp ICRF 13.6 MW + 5 MW burn control, /0.70, cycle-averaged) | 6.7 |
| coolant pumps | 5.4 |
| cryoplant (scaled (R0/3.3)²) | 4.8 |
| pumps, BOP and fuel plant sized for flat-top, running all cycle | 4.2 |
| fuel cycle, vacuum | 3.6 |
| magnet supplies | 2.0 |
| CS/PF recharge (2 W_cs / 0.9 per cycle, nothing recovered) | 0.6 |
| cryo, CS AC loss (1e-3 of swing energy into 20 K, ×70 W/W) | 0.0 |
| **total recirculating** | **68** |

**Dominant load.** Heating is no longer the dominant load. BOP (23.7 MW) and site (16.7 MW) dominate, and both are fixed-fraction and R0² rules from the ledger. Gross electric falls from 261 to 220 MW because burn duty is 0.891 and the thermal store loses 5% of the energy carried through the dwell.

## Inputs

| Input | Nominal (pess / opt) | Source | Tag |
|---|---|---|---|
| R0, a, B0, Ip, n, <T>, P_fus | 3.3 m, 1.13 m, 9.2 T, 7.8 MA, 1.3e20, 14 keV, 525 MW | Sorbom et al., Fusion Eng. Des. 100, 378 (2015), Table 1 | [measured] design values |
| areal κ | 1.636 | reactor/cases/ARC/input.yaml | [measured] design value |
| f_bs | 0.63 (0.50 / 0.70) | Sorbom 2015 Table 1. An inductive q-profile may lower it. | [extrapolated] |
| Z_eff | 1.5 (2.0 / 1.3) | typical reactor H-mode | [extrapolated] |
| neoclassical conductivity | Sauter Eqs. 13a-b, 18a | Sauter, Angioni, Lin-Liu, Phys. Plasmas 6, 2834 (1999) | [measured] (validated on many tokamaks) |
| trapped fraction | 1-(1-ε)²/(√(1-ε²)(1+1.46√ε)) | standard fit used with Sauter 1999 | [extrapolated] |
| l_i(3) | 0.8 (1.0 / 0.7) | ITER inductive baseline, ITER Physics Basis NF 39, 2175 (1999) | [extrapolated] |
| Ejima coefficient | 0.45 (0.45 / 0.30) | Ejima et al., Nucl. Fusion 22, 1313 (1982) | [measured] |
| B_v formula | Shafranov | Mukhovatov & Shafranov, Nucl. Fusion 11, 605 (1971) | [measured] |
| CS peak field, swing ±B | 12.5 T (12 / 18) | HTS CS, ARC-class. The SPARC CSMC pulsed test is not yet public at these ramp rates. | [extrapolated] |
| CS r_i/r_o | 0.53 | keeps the hoop stress near ARC's CS | [invented] |
| CS outer radius at R0 3.3 | 0.85 m | reactor/plant.py radial build | [extrapolated] |
| flux reserve | 10% | for ramp-down, shape and vertical control | [invented] |
| dI/dt | 0.1 MA/s (0.05 / 0.1) | ITER-class | [extrapolated] |
| burn access, ramp-down | 60 s, 100 s | | [invented], [extrapolated] |
| dwell | 600 s (1200 / 300) | EU-DEMO, Federici et al., Nucl. Fusion 59, 066013 (2019) | [extrapolated] |
| ramp heating | 13.6 MW ICRF absorbed during ramp and burn access | ARC V0 ICRF system kept | [measured] design value |
| flat-top burn control | 5 MW (13.6 / 0) | | [invented] |
| ICRF wall-plug | 0.70 | ARC V0 13.6/19 MW, reactor/plant.py | [measured] design value |
| IPB98(y,2) τ ∝ P^-0.69 | | ITER Physics Basis NF 39, 2175 (1999), Eq. 20 | [measured] |
| CS AC loss fraction | 1e-3 (1e-2 / 1e-3) | reactor/plant.py has 1 MJ per pulse, unsourced | [invented] |
| thermal store efficiency, PS efficiency | 0.95, 0.9 | reactor/plant.py | [extrapolated] |
| ledger rules (BOP 4.35% P_wall, pumps 1%, site ∝ R², cryo 70 W/W) | | research/invent/common/ledger.py | as tagged there |

## Pessimistic and optimistic points

- **Pessimistic** (f_bs 0.5, Z_eff 2, l_i 1.0, B_cs 12 T, dwell 1200 s, 13.6 MW flat-top ICRF, dI/dt 0.05 MA/s, AC loss 1e-2):
  - V_loop 30.0 mV, R0 4.95 m (+1.65), flat-top 1.66 h, duty 0.819;
  - **Q_eng 2.41**, recirc 85 MW (site 21.6, BOP 22.0, heating 16.3);
  - H98 must rise ×1.066 (1.72 vs 1.61);
  - plant.py gives 2.43.
- **Optimistic** (f_bs 0.7, Z_eff 1.3, l_i 0.7, B_cs 18 T, Ejima 0.30, dwell 300 s, no flat-top heating):
  - R0 3.75 m (+0.45), flat-top 1.64 h, duty 0.935;
  - **Q_eng 4.10**, recirc 56 MW;
  - H98 ×1.107 (1.77), full ignition;
  - plant.py gives 4.10.

## Sensitivity (one input changed from nominal; the best CS radius is re-found each time)

| Change | Q_eng |
|---|---|
| f_bs 0.50 | 3.13 |
| f_bs 0.30 | 2.98 |
| Z_eff 2.0 | 3.17 |
| B_cs 10 T | 3.12 |
| dwell 1800 s | 2.86 |
| flat-top ICRF 13.6 MW | 2.82 |
| flat-top ICRF 38.6 MW (all of ARC's heating, H98 unchanged at 1.60) | **2.07** |
| dI/dt 0.03 MA/s | 3.19 |
| <T> 10 keV | 3.04 |

**Single assumptions that drop it below the bar:**

- **Flat-top heating above 41.8 MW absorbed (60 MWe).** That would mean the burn cannot be held without more auxiliary power than ARC itself uses.
- **A dwell longer than 8042 s (2.2 h).**

No single plasma-side input in the scan does it. f_bs, Z_eff, l_i, B_cs and ramp rate move the CS size and R0, and the R0² cost is gentle.

## Decisive uncertainty

Can an ARC-class D-T H-mode run a 1.6 h inductive flat-top at Q_plasma ≳ 40-100, with burn controlled by at most about 40 MW of ICRF? Behind that question sit three engineering items:

- an HTS central solenoid that swings ±12.5 T about 144,000 times in 30 years. That is fatigue in the REBCO tapes and joints, plus the AC loss;
- divertor and first-wall thermal cycling on the same count;
- a thermal store that bridges a 10-min dwell.

The plasma side is the best-proven piece in the field: JET and TFTR D-T ran inductively. The HTS CS fatigue at reactor swing and count is not proven.

## Cheapest experiment that settles it

Cyclic fatigue test of a REBCO CS-conductor sub-scale coil (VIPER- or PIT-VIPER-class cable, about 0.3 m bore) in background field at 20 K:

- 10⁵ swings of ±12 T at about 0.1 T/s;
- measure critical-current degradation and AC loss per cycle;
- rough cost USD 1-3 M at an existing high-field cable test facility (for example SULTAN at PSI, or the MIT PSFC cable test stand). Time is mostly test-stand time: 10⁵ cycles at 2 min each is about 140 days.

The plasma-side question (Q_p ≳ 40 burn control) has no cheap test before a burning plasma. SPARC is the nearest.

## Honest notes

- The design is pulsed, so the gross electric is a cycle average through a thermal store. That is the source of the 220 vs 261 MW.
- P_fus is held at 525 MW while R0 grows at fixed a. A bigger machine could make more fusion power, so the scored point is conservative on the plasma side. It is optimistic only in assuming that the TF coil, which also grows, adds nothing beyond the (R0/3.3)² cryo and site scaling.
- Novelty is low: EU-DEMO is a pulsed inductive tokamak. What this folder adds is the HTS/ARC-specific number: removing LHCD lifts the ARC ledger from 1.84 to 3.24.

## Deep simulation

A whole-pulse 1.5-D transport and current-diffusion run (own validated numpy solver; TORAX needed more than 1 GB and did not run), Porcelli sawteeth, modified Rutherford equations for the 3/2 and 2/1 islands (checked against DIII-D 149388), and a reduced ECCD model (not TORBEAM-class) are in [deep/deep.md](deep/deep.md). Result: partly holds. Flux to the end of burn access 89.6 of 191.7 Wb, inductive f_bs 0.54, li3 0.50, flat-top 1.5 h. Holding the 2/1 island below locking takes 5.3 MW of continuous ECCD (0.9-17 MW over the scan), or 0.3 MW if on-demand control can react in 1-2 s. Re-run ledger Q_eng is 2.67 with continuous ECCD and 3.13 on demand, 1.98-3.43 over the scan. This is speculative: it needs H98 of about 2 at 5 MW of heating, and the L-H transition only just happens at 50 MW of access power.
