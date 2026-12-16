# C4 / adiabatic spring: return the plasma's compression work to the bank on re-expansion

**Label: fails.** Q_eng 0.038 nominal (0.014 to 0.059). Q_sci (net, against the irreversible plasma energy) 1.3e-5
nominal (9.9e-7 to 1.1e-4). Fuel D-D. This is a multiplier on a bench pulsed FRC compression of the
c3-electron-lag-pinch kind: a 0.3 m coil with a 1 cm separatrix and a capacitor bank, about 1 m overall.

Run from the repo root: `.envs/sys/bin/python research/invent/c4-adiabatic-spring/model.py` (about 2 s).
Every number below is printed by that script.

## The mechanism

Every pulsed ledger in this repo, c3 included, books the peak plasma energy W_pk as spent: the driver compresses
the plasma, the plasma burns, and the plasma energy is lost to the wall. But magnetic compression of a plasma is
pdV work, and adiabatic compression is reversible. Leave the compression coil in the circuit and let the field
down slowly instead of crowbarring it. The plasma then pushes back. Its pressure works against the falling field,
and that work comes back to the capacitor as back-EMF, through the same inductive coupling that put it in. The
plasma acts as a spring in series with the bank's own field energy (which a resonant circuit, like the
c4-twin-bank-shuttle, also returns).

If this worked perfectly, the wall plug would pay only for the irreversible part of the shot:
- formation;
- entropy made by shocks (f_irr);
- particles and energy that leave during the dwell;
- radiation;
- the coil's skin-diffusion loss;
- the circuit's round-trip loss.

Then the pulsed gain E_fus/W_pk becomes close to the steady-state ratio P_fus τ/W at the same nτ. The question
is whether that turns a bench pulsed FRC into something with Q_eng near 1.

How it squares with the laws:
- **Energy conservation.** What returns is at most the plasma energy left at the end of the dwell, times the
  isentropic expansion fraction 1 − C_B^-4/5 (from B_pk down to the formation field B_pk/C_B). The formation
  energy at B_pk/C_B is not returned.
- **Second law.** Only the isentropic part is returned. The entropy made by shocks and by the dwell losses stays
  as heat (f_irr).
- **No free sorting.** None is involved: the plasma does work as a whole, as a gas in a cylinder does.

## Physics chain (nominal point: 15 T peak, formed at 1.67 T (C_B 9), T = 10 keV, r_s 1 cm, L 0.3 m)

1. **Plasma at peak.**
   - Pressure balance with ⟨β⟩ = 1 − x_s²/2 at x_s 0.7 gives n = **2.11e22 m⁻³** in **94.2 cm³**.
   - W_pk = 3nTV = **9555 J**. The same entropy at the formation field holds W_p0 = W_pk C_B^-4/5 = **1648 J**.
2. **Confinement.** Slough eq. 3 gives τ = **14.58 µs** and nτ = **3.08e17 m⁻³ s**.
3. **Dwell.** The dwell is chosen to maximise E_fus per joule of store loss: **16.44 µs = 1.13 τ**.
   - E_fus is **9.424e-2 J** and bremsstrahlung **0.47 J**. Bremsstrahlung is not the loss; particle end loss is.
   - **3094 J** of plasma energy is left at the end of the dwell. The spring returns 3094 × (1 − 9^-0.8) × (1 − 0.1) = **2305 J**.
4. **Circuit per shot.**

   | Item | Energy |
   |---|---|
   | Coil field (bore plus 50 % in the feed) | 13173 J |
   | Formation bank | 2746 J |
   | Coil skin loss | 3258 J |
   | Store output | 23827 J |
   | Net loss with the spring | **13294 J** |
   | Net loss without the spring | **15599 J** |

   The spring saves 15 % of the store loss. The coil's skin loss alone is 1.4× what the spring returns.
5. **Gains.**
   - Q_sci net = E_fus/(W_pk − W_ret) = **1.300e-5**.
   - Gross E_fus/W_pk = 9.862e-6.
   - The steady-state Lawson ratio P_fus τ/W at peak is **2.204e-5**, the most a perfect spring could reach at this nτ.
   - Bar (zero bench BOP): **19.4**.
6. **Ledger.** Gross is **0.7316 kW**, recirculating **19.219 kW**, so **Q_eng = 0.0381**.
   - The fusion-off floor is the same, 0.0381.
   - The net electric drawn falls from **20.984 kW** without the spring to **18.487 kW** with it.
   - Q_eng itself *falls* with the spring, from 0.0439 to 0.0381. At these gains the plant is a heater with an ORC,
     and the energy the spring returns to the bank is energy the ORC no longer sees. The honest measure of the
     multiplier is the net draw, and E_fus per joule of store loss: **7.089e-6 with the spring, 6.041e-6
     without**, a ×1.17 multiplier.
7. **Ceiling (the law that kills it).** Assume a perfect spring, perfect confinement and free formation. Then
   only bremsstrahlung is lost, and the best net gain is P_fus/P_brems for D-D with Te = Ti and the charged
   products escaping (a 3 MeV proton orbit is wider than the 1 cm separatrix). That ratio is **1.68 at its best
   (100 keV)**: 0.20 at 10 keV, 0.87 at 30 keV, 1.29 at 50 keV. The bar is 13-49. **A reversible driver turns a
   pulsed scheme into a steady one, and steady bench D-D cannot pass 1.68.** This repeats the c3 radiation
   ceiling (1.65) by a different route.
8. **Confinement scan.** Holding the plasma longer does not help the ledger. Each dwell is longer, which grows
   the coil's skin loss (∝ √t) and the plasma loss, so the bar rises faster than Q_net.

   | Point | f_tau (Slough × f) | Q_net | Bar |
   |---|---|---|---|
   | Nominal, 10 keV | 1 | 1.30e-5 | 19.4 |
   | Nominal, 10 keV | 1e3 | 1.20e-2 | 129.2 |
   | Nominal, 10 keV | 1e5 | 9.00e-2 | 332.8 |
   | Optimistic at 100 keV | 1e5 | 0.536 | 481.3 |

## Ledger at the three points

| | pessimistic | nominal | optimistic |
|---|---|---|---|
| B peak / C_B / T | 10 T / 4 / 3 keV | 15 T / 9 / 10 keV | 25 T / 16 / 30 keV |
| f_tau, f_irr, η_rt, rep, η_th | 0.5, 0.3, 0.85, 1 Hz, 0.05 | 1, 0.1, 0.92, 1 Hz, 0.10 | 3, 0.03, 0.96, 10 Hz, 0.15 |
| n, τ, nτ | 3.12e22, 9.23 µs, 2.88e17 | 2.11e22, 14.58 µs, 3.08e17 | 1.95e22, 41.77 µs, 8.16e17 |
| W_pk / W_p0, J | 4247 / 1401 | 9555 / 1648 | 26543 / 2888 |
| Dwell | 14.70 µs (1.59 τ) | 16.44 µs (1.13 τ) | 33.34 µs (0.80 τ) |
| E_fus per shot | 3.822e-3 J | 9.424e-2 J | 1.740 J |
| Returned by the spring | 405 J | 2305 J | 10327 J |
| Coil skin loss | 1400 J | 3258 J | 11040 J |
| Store loss, spring vs none | 8648 vs 9053 J | 13294 vs 15599 J | 31592 vs 41919 J |
| **Q_sci net** | **9.947e-7** | **1.300e-5** | **1.073e-4** |
| Lawson P_fus τ/W at peak | 1.878e-6 | 2.204e-5 | 1.645e-4 |
| Bar (zero BOP) | 49.0 | 19.4 | 13.4 |
| Gross / recirculating | 0.1938 / 13.393 kW | 0.7316 / 19.219 kW | 24.5453 / 416.090 kW |
| **Q_eng** | **0.0145** | **0.0381** | **0.0590** |
| Q_eng, same shot without the spring | 0.0154 | 0.0439 | 0.0746 |
| Net draw, spring vs none | 13.199 vs 13.659 kW | 18.487 vs 20.984 kW | 391.545 vs 498.251 kW |
| Dominant load | pulsed driver 9.61 kW | pulsed driver 14.77 kW | pulsed driver 351.02 kW |
| Next load | chiller 1.60 kW | chiller 2.01 kW | chiller 51.25 kW |

The pulsed-driver recharge dominates. Inside it, the coil field round-trip loss, the skin loss and the formation
bank are each comparable to the irreversible plasma energy.

## Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| FRC adiabatic scalings n ∝ B^6/5, T ∝ B^4/5, W ∝ B^4/5 | | Spencer, Tuszewski & Linford, Phys. Fluids 26 (1983) 1564; Tuszewski, Nucl. Fusion 28 (1988) 2033 (UNVERIFIED) | [extrapolated] |
| ⟨β⟩ = 1 − x_s²/2, x_s = 0.7 | 0.755 | Tuszewski 1988 (rigid rotor); x_s as in research/novel/r2/frc-pulsed | [measured] |
| Particle confinement τ = 3.2e-15 (L/2r_s)^0.5 x_s^0.8 r_s^2.1 n^0.6 | × f_tau 0.5 / 1 / 3 | Slough et al. FRC scaling, as coded in c3-electron-lag-pinch | [measured] at 1, [invented] at 3 |
| Peak field | 10 / 15 / 25 T | single-turn copper coils reach these at µs (UNVERIFIED) | [extrapolated] |
| Compression ratio C_B | 4 / 9 / 16 | FRC compression experiments reach C_B of a few to ~10 (UNVERIFIED) | [extrapolated] |
| Temperature at peak (Te = Ti) | 3 / 10 / 30 keV | | [invented] |
| Irreversible share of re-expansion f_irr | 0.3 / 0.1 / 0.03 | | [invented] |
| Circuit round-trip efficiency η_rt | 0.85 / 0.92 / 0.96 | twin-bank shuttle recovery, c4-twin-bank-shuttle (0.92 at 3 mΩ) | [extrapolated] |
| Feed and bus field energy | 0.5 × bore field | | [invented] |
| Coil skin loss 1.13 δ (B²/μ0) A_coil, δ = (ρt/μ0)^½ | ρ_Cu 1.7e-8 Ω m | magnetic diffusion into a half-space, Knoepfel, Pulsed High Magnetic Fields (1970) (UNVERIFIED) | [extrapolated] |
| Formation efficiency | 0.4 / 0.6 / 0.6 | FRC theta-pinch formation efficiencies (UNVERIFIED) | [extrapolated] |
| Rise and fall time | 5 / 5 / 3 µs each | | [invented] |
| D-D reactivity | | Bosch & Hale, Nucl. Fusion 32 (1992) 611 | [measured] |
| Bremsstrahlung with e-e term | | Rider, Phys. Plasmas 4 (1997) 1039, via common/physics.py | [measured] |
| Charger 0.90, chiller COP 3, bench BOP 1.9 kW, ORC fans 0.02 | | same as c4-twin-bank-shuttle and c3 | [extrapolated] / [invented] |
| η_th | 0.05 / 0.10 / 0.15 | small ORC, Quoilin et al. 2013 (UNVERIFIED) | [extrapolated] |
| Rep rate | 1 / 1 / 10 Hz | | [invented] |

## Sensitivity

- **No single assumption reaches the bar.** The spring can at most raise Q_sci to the Lawson value at peak, which
  is 2.2e-5 nominal and 1.6e-4 optimistic, against bars of 19.4 and 13.4.
- Even perfect confinement and a perfect spring stop at the bremsstrahlung ceiling of 1.68.
- f_irr, η_rt and the skin loss move the store loss by tens of percent. Q_sci moves by less than 2×.
- The multiplier on fusion energy per joule of store loss is ×1.05 (pessimistic), ×1.17 (nominal) and
  ×1.33 (optimistic).

## Decisive uncertainty

The fraction of the plasma energy that is still in the plasma, and isentropic, at the start of decompression.
Slough end loss empties a bench FRC in about 1 τ, so only about a third of W_pk is left to return. That
fraction, and f_irr, have never been measured for an FRC. Nobody has measured an FRC's reversible pdV return.

## Cheapest experiment

On an existing theta-pinch or FRC compression bank, crowbar the coil. Then repeat with a resonant (non-crowbarred)
decompression. Measure the capacitor voltage after the shot, with plasma and without (a vacuum shot), using a
diamagnetic loop and B-dot probes. The difference in recovered bank energy is W_ret directly. University FRC
labs could do this in a few days of machine time with an extra recovery switch, roughly USD 10-30k (UNVERIFIED).

## Honest label

**Fails.** The plasma does give some of its compression work back. The ledger gains ×1.05-1.33 on fusion per
joule of store loss and saves 3-21 % of the net electric draw. But a reversible driver at best turns pulsed gain
into steady gain, and steady bench D-D is capped at P_fus/P_brems = 1.68, against a bar of 13-49. At the real
Slough confinement it is about 1e-5.
