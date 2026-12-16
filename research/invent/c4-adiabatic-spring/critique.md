# Critique: c4-adiabatic-spring (refuter, wall C4)

**Verdict: killed.** Corrected nominal Q_eng **0.014** (range 0.005 to 0.023), Q_sci **1.5e-6** (range 6e-10 to
1.5e-4). The proposer's own answer was 0.038, which also fails. As in the README, Q_eng is the fusion-off floor: the
ORC turning coil and bank heat back into electricity. The Q_eng due to fusion is **2e-8** nominal (3e-12 to 3e-6).
The README admits that the spring *lowers* Q_eng in every corner (0.0439 without it, 0.0381 with it). It also
admits that the best case for a reversible cycle is P_fus/P_brems 1.68 at 100 keV, against a needed gain of 13-49.
This refutation finds the spring worth even less than the proposer computed: it saves 5.8 % of the store loss at
the corrected nominal.

Reproduce: `.envs/sys/bin/python research/invent/c4-adiabatic-spring/refute.py` (about 1 s). It imports the
proposer's `model.py`, which is not edited.

## What was checked

- `model.py` reproduces the README: nominal Q_eng 0.0381 (no spring 0.0439), Q_sci 1.30e-5, W_pk 9.56 kJ, returned
  2.31 kJ, net store loss 13.3 kJ. Pessimistic 0.0145, optimistic 0.0590.
- The reversibility argument is sound thermodynamics. Isentropic pdV work on a magnetised plasma can return to the
  circuit as back-EMF. No law is broken. The README keeps the irreversible part separate (formation, shocks,
  radiation, skin loss, f_irr). The problems are the numbers that go into it.
- FRC physics was checked against research/novel/r2/frc-pulsed/README.md. That README carries the Slough scaling,
  the Spencer flux law (Ma 2022), the NIMROD tilt limits (Ma et al. 2025), the FRX-C/LSM compression record and the
  formation-efficiency range.
- Quoilin et al. 2013 (RSER 22, 168) exists but gives no 10 % figure for a 10-100 kW low-temperature unit
  (same finding as for c4-twin-bank-shuttle).

## Flaws and their effect on nominal Q_eng (applied in order)

| Step | Correction | Q_eng | Q_sci | Fusion-attributable | Coil radius | Bore field energy |
|---|---|---|---|---|---|---|
| R0 | proposer physics (reproduced) | 0.0381 | 1.30e-5 | 4.9e-7 | 1.43 cm | 13.2 kJ |
| R1 | η_th 0.10 → 0.05 | 0.0190 | 1.30e-5 | 2.5e-7 | 1.43 cm | 13.2 kJ |
| R2 | flux-consistent x_s at peak field | 0.0151 | 1.13e-5 | 1.7e-7 | 2.46 cm | 63.8 kJ |
| R3 | tilt cap CR 9 → 5.3 | 0.0165 | 1.18e-5 | 1.9e-7 | 2.09 cm | 42.5 kJ |
| R4 | formation efficiency 0.6 → 0.3 | 0.0134 | 1.16e-5 | 1.6e-7 | 2.09 cm | 42.5 kJ |
| R5 | τ_E = 0.5 τ_N | 0.0136 | 5.4e-6 | 7.3e-8 | 2.09 cm | 42.5 kJ |
| R6 | ramp losses, one-way loss on the return | 0.0148 | 2.1e-6 | 3.0e-8 | 2.09 cm | 42.5 kJ |
| R7 | peak T from measured formation T | 0.0136 | 1.5e-6 | 2.1e-8 | 2.09 cm | 42.5 kJ |

Q_eng moves up and down between steps because, on the floor, more lost energy means more ORC heat. The
fusion-attributable column is the honest one, and it falls 23× from start to end.

**R1: heat-to-electric efficiency (×0.5 on the headline).** Same reason as for the shuttle. The device gives off
about 25-50 kW of heat below 100 °C, and an ORC at that size makes 3-8 % net (Tocci et al., Energies 10 (2017) 413,
and the survey the proposer cites) [extrapolated]. Corrected 0.05 (0.03 to 0.08).

**R2: geometry is not flux-consistent (the largest hidden channel).** `model.py` holds the separatrix ratio
x_s = r_s/r_c at 0.7 at peak field, after a ninefold field compression in a fixed coil. With fixed trapped flux, x_s
falls as the external field rises. Spencer's law (as used in research/novel/r2/frc-pulsed, x_s1 0.8, ε 0.25):
x_s = 0.8·C_B^(−1/3.25), which is 0.41 at C_B 9. For the same 1 cm peak plasma radius the coil must be 2.46 cm, not
1.43 cm. The vacuum-field energy between plasma and coil rises from 13 kJ to 64 kJ. The circuit's round-trip loss
(1−η_rt) on that energy, and the copper skin loss (∝ coil area), rise with it. The Slough time scales as x_s^0.8 and
drops by 1.3×. This is energy the mechanism itself requires (the bore field is what does the compressing), and the
model left it out.

**R3: compression ratio above the tilt limit.** NIMROD gives a field-compression cap of 3.6 without rotation and
5.3 with it (Ma et al. 2025, as summarised in research/novel/r2/frc-pulsed). Experiments (FRX-C/LSM) reached up to
about 5, occasionally 7, with tilt observed. The proposer's nominal 9 and optimistic 16 are beyond anything measured
or simulated to be stable [invented]. Corrected 5.3 nominal (3.6 pessimistic, 7 optimistic, all [extrapolated]).
At a lower ratio the plasma is formed at higher field, so less of its energy goes through the spring. The spring's
best possible return, 1−C_B^-0.8, falls from 0.83 to 0.74.

**R4: formation efficiency.** 0.6 is tagged UNVERIFIED in the README. research/novel/r2/frc-pulsed uses 0.3 nominal
(0.15-0.6) for theta-pinch or merging formation [extrapolated]. The formation bank is the biggest irreversible
term. At 0.3 it is 9.8 kJ/shot, against 2.7 kJ in the proposer's nominal.

**R5: energy confinement shorter than particle confinement.** `model.py` loses energy only by particle loss at
fixed T plus bremsstrahlung, so τ_E = τ_N. In measured FRCs, τ_E is typically a fraction of τ_N, with conduction
and convection on top of particle loss (the pulsed-FRC literature summarised in research/novel/r2/frc-pulsed;
factor [extrapolated], 0.3-1). Nominal 0.5. Q_sci halves.

**R6: losses during the ramps, and the one-way loss on the returned work.** The model's plasma loses nothing during
the 5 µs compression and 5 µs decompression ramps, and the returned work W_ret reaches the store without circuit
loss. Corrected: over each ramp the plasma loses particles with time constant 2 τ_E (larger and cooler than at peak
[invented factor; 1-4 in the corners]). The returned work passes through the circuit once and pays √η_rt. Q_sci
falls 2.6×, and the returned work drops from 1.94 to 0.62 kJ.

**R7: peak temperature is invented.** T = 10 keV at peak (3/10/30 keV) carries the [invented] tag. Anchored instead
to a measured formation temperature: the C-2W merged FRC reached more than 1.5 keV total (research/novel/r2). That
is a beam-heated machine several metres long, so 0.75 keV per species is generous for a 3 cm bench plasma
(pessimistic 0.25). Adiabatic compression scales it as C_B^0.8, giving **2.85 keV** at CR 5.3. With β held fixed, the
cooler plasma is denser, and the ramp loss returns some inventory. The fusion yield still falls.

**Engineering (optimistic corner).** At 25 T the magnetic pressure is 249 MPa, which is the yield of hard-drawn
copper (about 250 MPa; annealed about 70 MPa). The skin layer heats about 160 K per shot. At 10 Hz the mean heat
flux on a 1.8 cm bore is about 7 MW m⁻². A single-turn coil would plastically fatigue within a few shots, and that
heat flux on a 1.8 cm bore is near the limit of water cooling. The optimistic corner is not a bench device as
drawn. Nominal 15 T (90 MPa, 59 K/shot, 0.12 MW m⁻² at 1 Hz) is buildable.

## Corrected numbers

| Corner | C_B | T_peak | x_s, coil radius | W_pk | Net store loss | Q_eng | Q_sci | Fusion-attributable |
|---|---|---|---|---|---|---|---|---|
| pessimistic | 3.6 | 0.70 keV | 0.52, 1.92 cm | 4.9 kJ | 18.8 kJ | 0.0051 | 5.8e-10 | 3.0e-12 |
| nominal | 5.3 | 2.85 keV | 0.48, 2.09 cm | 11.2 kJ | 25.2 kJ | **0.0136** | **1.5e-6** | 2.1e-8 |
| optimistic | 7 | 3.56 keV | 0.55, 1.81 cm | 29.8 kJ | 51.8 kJ | 0.0230 | 1.5e-4 | 3.4e-6 |

Corners keep the proposer's B, r_s, L, η_rt, f_irr, ramp time and rep rate (1, 1, 10 Hz). The optimistic corner
keeps the proposer's f_tau = 3 and τ_E = τ_N.

## Why no setting rescues it

The proposer's `spring_ceiling()` already shows the cap. In a fully reversible cycle the only irreversible loss is
radiation. Even then, D-D fusion power exceeds bremsstrahlung by at most 1.68× (at 100 keV), while a copper bench
plant needs a gain of 13-49 to pay its loads. Every correction above moves the device further from the ceiling, not
toward it: the measured-anchored T is 3 keV, where P_fus/P_brems is about 0.01. Moving to p-B11 or D-He3 makes the
fusion-to-bremsstrahlung ratio worse at these temperatures.

## Decisive uncertainty

For the plant, none: the fusion power is 6-12 orders of magnitude short. For the spring as a pulsed-power idea, the
decisive unknown is the irreversible fraction f_irr of the plasma's pdV work during a real decompression. That
includes tilt and rotational modes driven as the field falls, and the loss of the separatrix as x_s rises back. The
model sets f_irr at 0.1 [invented].

## Cheapest experiment

A bench theta-pinch FRC (a few kJ, the r2 frc-pulsed class, around USD 30-80k, UNVERIFIED) with two capacitor
circuits: one crowbarred, one resonant so that it decompresses back into the bank. Measure the bank's charge
recovered and compare it with the excluded-flux plasma energy at peak. That gives f_irr and the one-way circuit
loss directly. Even f_irr = 0 leaves the D-D yield below 1e-4 of the stored energy. So the experiment can only
answer the pulsed-power question, not the plant one.
