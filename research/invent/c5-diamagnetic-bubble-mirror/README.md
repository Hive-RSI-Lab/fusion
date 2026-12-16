# c5-diamagnetic-bubble-mirror: a bench axisymmetric mirror run as a β → 1 diamagnetic bubble

**Label: fails.** Q_eng **0.199** nominal (range 0.105 to 0.339), Q_sci **1.34e-2** nominal (4.74e-4 to 0.171).
Fuel: D-D. Size: plasma 0.3 m across and 0.8 m long (0.6 to 1.0 m) between HTS throat coils, so about 1 m overall
with end tanks. The D-T row is a physics reference only.

Run: `.envs/sys/bin/python research/invent/c5-diamagnetic-bubble-mirror/model.py` (under 1 s).

## Mechanism

Wall C5 says that τ_E grows with size, so a bench device cannot confine. That is true of tokamak-like
cross-field transport. It is not true of a classical mirror: particles leave by Coulomb scattering into the loss
cone, τ ≈ τ_ii log10 R, and n·τ depends only on T_i and the mirror ratio. A 1 m mirror is then as good as a 10 m one.
The classical mirror floor is far too low (n τ ~ 1e18 to 1e19 at 50 keV). Beklemishev (2016) showed that if the plasma pressure
pushes the field out (β → 1, a "diamagnetic bubble"), the plasma core is nearly field-free. Particles then reach the
throats only by crossing a thin boundary layer, and the lifetime becomes the geometric mean τ ≈ √(τ_∥ τ_⊥). If
radial transport across the layer is near classical, τ_⊥ is seconds, and the bubble lifts a bench mirror above
its classical floor by a factor of 4 to 12 here. The concept is a bench version of this. HTS throat coils at
12 to 25 T, a 1.5 to 3 T centre field, NBI heating and an end-loss direct converter (as in the GDT and
the planned Novosibirsk machines) are scored through the whole-plant ledger with a bench balance of plant.

## Physics chain, nominal point

1. **Plasma.** B_throat = 17 T and B0 = 2 T give R = **8.5**. a = 0.15 m, L = 0.8 m, V = **56.5 L**. T_i = 50 keV
   and T_e = 0.3 T_i = 15 keV. Pressure balance at β = 0.9 gives n = **1.38e20 m⁻³**. The field inside the bubble is
   B0√(1−β) = **0.63 T**.
2. **Parallel lifetime.** τ_ii = **0.1205 s**. τ_∥ = R L/(2 v_Ti) + τ_ii log10 R = **0.112 s** (the classical
   mirror floor).
3. **Radial lifetime.** Classical resistive diffusion × 10 gives D_⊥ = **4.015e-3 m²/s**, and τ_⊥ = a²/4D =
   **1.401 s**.
4. **Bubble.** τ = √(τ_∥ τ_⊥) = **0.396 s**, against 0.104 s without the bubble: a gain of **3.8×**. n τ =
   **5.45e19 m⁻³ s**.
5. **Fusion products.** The 3 MeV proton gyroradius in B0 is **12.6 cm** against a = 15 cm, and inside the bubble
   the field is lower still. The model therefore credits no self-heating: all products leave.
6. **Power.** P_fus = **6573 W**. The losses are end loss **4.875e5 W** (each ion-electron pair carries T_i + 7 T_e,
   with the ambipolar potential), bremsstrahlung **2330 W** and synchrotron **1294 W**. P_abs = all three, so
   **Q_sci = 1.338e-2**.
7. **Pumping and cryo.** The end-loss flux plus beam gas is 0.210 Pa m³/s, which needs 21.0 m³/s at 1e-2 Pa:
   **7.3 kW**. The throat coils take 200 W at 20 K × 60 W/W = **12.0 kW**.
8. **Ledger.** Gross is 286.7 kW (268.2 kW of it direct conversion of the end loss) and recirculating is 1440.7 kW,
   of which NBI wall-plug is **1403 kW**. **Q_eng = 0.199.** The fusion-off floor on the same machine is **0.1987**,
   and fusion is only **1.85e-3** of the gross. The whole Q_eng is the converter handing back part of the beam
   power.

## Ledger at the three points

| Point | B_throat / B0, a, L, T_i | D_⊥ | τ (bubble gain) | n τ | P_fus | Q_sci | Gross / recirc (kW) | Q_eng (fusion-off) |
|---|---|---|---|---|---|---|---|---|
| pessimistic | 12 / 1.5 T, 0.10, 0.6 m, 30 keV | classical ×100 | 2.119e-2 s (1.0×) | 2.43e18 | 720 W | 4.737e-4 | 653.7 / 6200.1 | **0.1054** (0.1054) |
| nominal | 17 / 2 T, 0.15, 0.8 m, 50 keV | classical ×10 | 0.396 s (3.8×) | 5.45e19 | 6573 W | 1.338e-2 | 286.7 / 1440.7 | **0.1990** (0.1987) |
| optimistic | 25 / 3 T, 0.15, 1.0 m, 100 keV | classical ×1 | 3.150 s (12.0×) | 5.15e20 | 26.9 kW | 0.1709 | 112.6 / 332.6 | **0.3387** (0.3305) |
| D-T reference | nominal machine | classical ×10 | 0.396 s | 5.45e19 | 652 kW | 1.327 | 338.8 / 1480.1 | 0.2289 (0.1987) |

The dominant load at every point is NBI wall-plug power: 1403 kW nominal. The ledger also books its cooling and
BOP at 0.0435 × P_wall (10.0 kW), coolant pumps (2.3 kW), the bench BOP (5.7 kW) and pumping (7.3 kW).

## What would the bar need? Nothing a bench mirror can give

- **Temperature (nominal geometry).** Q_sci is 3.19e-3 / 1.34e-2 / 3.08e-2 / 5.67e-2 / 7.77e-2 at T_i 20 / 50 /
  100 / 200 / 400 keV. Q_eng falls from 0.200 to 0.105, because hotter beams cost more and convert no better.
- **Perfect confinement.** Multiplying τ by f_tau on top of the bubble gives:

  | f_tau | Q_sci | Q_eng (fusion-off) |
  |---|---|---|
  | 10 | 0.1255 | 0.173 (0.170) |
  | 100 | 0.773 | 0.085 (0.074) |
  | 1e3 | 1.599 | 0.036 (0.019) |
  | 1e4 | 1.790 | 0.029 (0.011) |
  | 1e5 | 1.811 | 0.028 (0.010) |

  Q_sci saturates near **1.8** (bremsstrahlung plus synchrotron, with no product heating). Q_eng **falls**, because at
  β ≈ 1 in a 2 T, 57-litre volume D-D gives only about 6.6 kW of fusion. That is less than the fixed cryo and
  bench BOP (17.7 kW of cryocoolers, chiller, supplies, controls and gas handling; 37 kW of non-heating load in total at the nominal point once pumping and the ledger cooling terms are added), and the converter recycling disappears as the heating goes to zero. The
  radiation-only ceiling P_fus/P_br is 2.82 / 4.28 / 4.97 at T_i 50 / 100 / 200 keV with T_e/T_i = 0.3, and 1.29 /
  1.68 / 1.53 with T_e = T_i.
- **Power density** at fixed β scales as B0⁴. Reaching the ~100 kW needed just to pay the fixed loads would take
  B0 ≈ 4 T inside a 30 to 35 T throat. It would also need Q_sci ≫ 2, which the radiation ceiling forbids for D-D
  without self-heating.
- **Bohm boundary layer.** With Bohm diffusion the bubble gives nothing: τ = 1.2e-5 s, n τ = 1.65e15, heating
  16,098 MW, Q_sci = 4.08e-7.

## Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| D-D, D-T reactivity | Bosch-Hale | common/physics.py | [measured] |
| Bremsstrahlung | Rider form, Z_eff 1 | common/physics.py | [measured] |
| Synchrotron | 6.2e-17 B² n T_e W/m³ × √(1−0.8) wall reflection | single-particle form, Wesson, Tokamaks (UNVERIFIED); reflection factor [invented] | [extrapolated] |
| Bubble lifetime | τ = √(τ_∥ τ_⊥) for τ_⊥ > τ_∥ | Beklemishev, Phys. Plasmas 23, 082506 (2016) (UNVERIFIED) | [extrapolated]: theory, partly seen in GDT (UNVERIFIED) |
| τ_∥ | R L/(2 v_Ti) + τ_ii log10 R | Ivanov & Prikhodko, PPCF 55 (2013) 063001; Post, NF 27 (1987) 1579 (UNVERIFIED) | [measured] scaling |
| τ_ii | NRL formulary, lnΛ 20 | NRL Plasma Formulary | [measured] |
| D_⊥ | f_cl × η⊥ n (T_i+T_e)/B², f_cl 100 / 10 / 1 | NRL η⊥ = 1.03e-4 Z lnΛ T_eV^-1.5 Ω m; f_cl [invented] | [invented] |
| Bohm (scan) | T/(16B) | NRL Plasma Formulary | [measured] law |
| Throat field | 12 / 17 / 25 T | WHAM 17 T HTS throat coils (Wisconsin / CFS, 2024, UNVERIFIED); 25 T beyond any built mirror coil | nom [measured], opt [extrapolated] |
| Centre field | 1.5 / 2 / 3 T | chosen | [invented] |
| β | 0.8 / 0.9 / 0.95 | β ≈ 0.6 measured in GDT (UNVERIFIED); 0.9 needed for a bubble | [extrapolated] |
| T_e/T_i | 0.3 | GDT T_e ≈ 0.9 keV at E_beam 25 keV is lower still (UNVERIFIED) | [extrapolated] |
| Energy per lost pair | T_i + 7 T_e (5 T_e opt) | ambipolar potential ≈ 4 to 5 T_e plus 2 T_e electron energy, Post 1987 (UNVERIFIED) | [measured] scaling |
| η_NBI wall plug | 0.25 / 0.35 / 0.50 | positive-ion NBI at 20 to 50 keV, 0.3 to 0.4 (UNVERIFIED); 0.5 [invented] | [extrapolated] |
| η_dc | 0.40 / 0.55 / 0.70 | Moir & Barr, NF 13 (1973) 35 (UNVERIFIED) | [extrapolated] |
| η_th | 0.05 / 0.08 / 0.12 | small ORC at 10 to 300 kW_th, Quoilin et al., RSER 22 (2013) 168 (UNVERIFIED) | [extrapolated] |
| Pumping | 3 m³/s per kW + 0.3 kW, held at 1e-2 Pa | turbo plus backing data sheets | [invented] |
| q20 | 300 / 200 / 150 W | two HTS throat coils, leads and radiation | [invented] |
| Cryocooler | 100 / 60 / 40 W per W at 20 K | Cryomech AL-series data sheets (UNVERIFIED) | [measured] |
| Bench BOP (kW) | chiller 3.0, controls 1.0, NBI and magnet supplies idle 1.5, D2 0.2 | vendor-class figures | [invented] |
| Ledger site fractions | f_pump × P_wall, 0.0435 × P_wall, 0.0076 × P_fus | common/ledger.py | as in the kit |

## Sensitivity

No single assumption moves this concept across the bar, because the bar is out of reach in both directions:

- Improving confinement (f_tau up to 1e5, or classical radial transport in the optimistic point) takes Q_eng
  down. Q_sci saturates at about 1.8, and 7 to 27 kW of D-D fusion cannot carry the fixed loads (17.7 kW before pumping and cooling, 37 kW in total at the nominal point).
- Worsening confinement (classical × 100, or Bohm) takes Q_eng down to the fusion-off floor.
- The only knob that raises Q_eng is η_dc × η_NBI, and that raises the fusion-off floor, not fusion. At
  η_dc = 0.7 and η_NBI = 0.5 the floor is 0.33.

## Decisive uncertainty

Whether a β ≈ 0.9 bubble with classical boundary-layer transport (D_⊥ within 10× of classical) can be formed and
held in steady state. Even if it can, the bench D-D result fails on the radiation ceiling and the β-limited power
density, so the uncertainty decides Q_sci, not the label.

## Cheapest experiment

The physics premise (τ ≈ √(τ_∥ τ_⊥) at β → 1) is already being tested on GDT at the Budker Institute and is
in the plans for WHAM at Wisconsin. A dedicated bench test would add high-β NBI shots to an existing HTS-throat
mirror such as WHAM. The measurement is the particle lifetime against β from end-loss analysers and diamagnetic
loops, at roughly 0.3 to 1 M$ of run time and diagnostics. A garage version is not possible: a 17 T HTS throat pair
and an NBI system cost several M$.

## Physics-law check

- **Energy.** Every channel the concept creates is booked: NBI wall-plug power, the converter loss
  (1 − η_dc on the end-loss stream), pumping for the end-loss flux, cryo for the throat coils, and radiation.
- **Second law.** The converter acts on a directed end-loss stream at η_dc ≤ 0.7. It does not sort a thermal
  plasma.
- **Detailed balance and Rider.** T_e/T_i = 0.3 is held by the beam heating ions; the ion-electron exchange power
  is not modelled separately and is inside the end-loss and radiation budget [invented simplification].
