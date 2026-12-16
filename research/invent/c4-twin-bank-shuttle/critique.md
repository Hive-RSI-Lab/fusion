# Critique: c4-twin-bank-shuttle (refuter, wall C4)

**Verdict: killed.** Corrected nominal Q_eng **0.035** (range 0.018 to 0.039), Q_sci **6.2e-9** (range 1.6e-10 to 2.1e-6).
The proposer's own answer was 0.061, which also fails. That is not the decisive number, though. Every one of
these Q_eng values is the **fusion-off floor**: it is the small ORC turning bank and pinch heat back into
electricity. If you subtract the gross power the plant makes with fusion off, the Q_eng due to fusion is
**2e-10** nominal (3e-12 to 8e-8). The shuttle does what it says, but it recovers energy for a load that makes
almost no fusion. At about 1 m or less, no setting of the circuit brings the plant anywhere near 1.

Reproduce: `.envs/sys/bin/python research/invent/c4-twin-bank-shuttle/refute.py` (about 7 min on one core). It
imports the proposer's `model.py`, which is not edited.

## What was checked

- `model.py` reproduces the README: nominal Q_eng 0.0606 (floor 0.0606), Q_sci 1.69e-7. The crowbarred
  comparison is 0.0184. The pessimistic corner gives 0.0288, the optimistic 0.0722.
- FuZE calibration source: arXiv:2408.05171 does report 4×10^7 neutrons per discharge. It states the current as
  an **average** plasma current of 370 kA, not a peak. The proposer's calibration uses it as the column current,
  which is fair to within the factor implied, but the "FuZE-Q reached about 500 kA" row stays UNVERIFIED. I found
  no published 500 kA neutron yield.
- Quoilin et al., Renew. Sust. Energy Rev. 22 (2013) 168-186 (doi 10.1016/j.rser.2013.01.028) exists. It is a
  survey and gives no single efficiency for a 1-100 kW unit. Tocci et al., Energies 10 (2017) 413, note how little
  measured data there is for 10-100 kW ORCs. Low-temperature units in that range report net electric efficiency
  of a few percent to about 8 %.
- The energy balance of the shuttle with a fixed inductor is right. A thyristor turning off at current zero does
  keep ½ L I² in bank B, minus R and the switch drop. That part of the README is correct physics.

## Flaws and their effect on nominal Q_eng (applied in order)

| Step | Correction | Q_eng | Q_sci | Fusion-attributable Q_eng |
|---|---|---|---|---|
| R0 | proposer (`model.py`) | 0.0606 | 1.69e-7 | 9.8e-9 |
| R1 | η_th 0.10 → 0.05 | 0.0303 | 1.70e-7 | 4.9e-9 |
| R2 | column inductance built by plasma motion; the build work is lost | 0.0355 | 9.2e-8 | 3.2e-9 |
| R3 | DC-DC converter for the source residual, plus reverse recovery | 0.0349 | 9.2e-8 | 3.1e-9 |
| R4 | reactivity multiplier on the FuZE trend | 0.0349 | 6.2e-9 | 2.1e-10 |

**R1: heat-to-electric efficiency (main effect on the headline, ×0.5).** At 1 Hz the device gives off about
76 kJ/shot of heat, so 76 kW of thermal power at well under 100 °C (bank, bus, chiller loop). An ORC at that size and
temperature makes 3-8 % net, not 10-15 % (Tocci et al. 2017, above; the Quoilin survey is the proposer's
source and does not back 0.10 for this size) [extrapolated]. Since Q_eng is the heater floor, it scales directly
with η_th. Corrected 0.05 nominal (0.03 to 0.08).

**R2: the hidden channel the mechanism creates (the r1 lesson).** In `model.py` the column inductance L_col is
part of a fixed L from t = 0, so ½ L_col I² sits in a lossless "inductor" and returns to bank B at current zero.
A sheared-flow pinch does not work like that. The plasma builds the column inductance by moving: the gun runs down,
the column assembles and the pinch contracts. The circuit then does work ∫½ I² dL on the plasma. This work becomes
flow and shock energy, and it is not handed back when the current falls. The proposer charges this as
f_flow·W_p = 9.4 kJ [invented]. `refute.py` instead solves d(LI)/dt with L(t) ramping from L_ext to L_ext+L_col
over the rising quarter-cycle. The build work comes out at **36.1 kJ/shot** nominal, about 4× the proposer's
figure, and recovery falls from 0.726 to 0.595. To avoid counting it twice, f_flow·W_p is dropped where the build
work is added. Q_eng rises slightly, because the lost work becomes ORC heat. The fusion-attributable figure falls,
because the bank must be larger for the same peak current. Range: the pessimistic corner builds L over 0.1 to
0.5 of the half-cycle (10.2 kJ at 300 kA, recovery 0.52). The optimistic corner builds it over the first eighth and
gives back half (recovery 0.83) [invented window and return share]. The column is also not kept intact while the
current rings down; research/novel/r2/sfs-pinch notes that the ramp-down can disrupt it. So a full return is not
credible.

**R3: residual charge ratchet.** After an A→B shot, A still holds 9.2 kV and B 23.4 kV. If nothing moves the
remainder, the next shot (B→A) starts into a pre-charged sink, and the source voltage needed for the same current
climbs shot by shot: 32.6 → 37.9 → 43.3 → 48.6 kV over four shots (printed by `refute.py`). That runs through the
13-device stack rating within a few shots. A DC-DC converter (η 0.90-0.96 [extrapolated, high-voltage
resonant-converter class]) must empty the residual each shot. It costs about 1 kJ/shot nominal. Reverse recovery of
the anti-parallel stack (Q_rr 2-10 mC [invented, press-pack class]) adds about 0.07 kJ. Small effect on Q_eng
(−0.0006), but the README's "no extra switch" claim does not hold.

**R4: reactivity multiplier.** The proposer's own two FuZE calibration points (200 kA, 1.25e5 n; 370 kA, 4e7 n)
give y(200 kA) = 1.08e-3 and y(370 kA) = 1.68e-4, a trend y ∝ I^-3.0. The proposer sets y = 1e-3 at 500 kA, which
is 15× above the trend value of 6.75e-5. The optimistic corner sets y = 1 (thermal Bennett-pinch yield at 800 kA)
[invented]. No pinch has shown that. `refute.py` uses the trend (pessimistic and nominal). In the optimistic corner
it holds y at the 370 kA measured value of 1.68e-4, which is already generous. Q_sci falls 15× nominal. Q_eng does
not move, which again shows that Q_eng here measures the heater, not fusion.

**Engineering limits (not in Q_eng; each one alone stops the 1 Hz bench).**
- End-electrode heat flux. Half the absorbed pinch energy plus the electrode drop lands on a disc of the column
  radius in one pulse. The heat-flux factor q√t comes out at **430-815 MJ m⁻² s^-½**. Tungsten surface melting
  begins near 50 (class figure for ELM and disruption tests, UNVERIFIED). That is 10-16× over, every shot.
  research/novel/r2/sfs-pinch already names the end electrode as the decisive pinch engineering problem. The
  shuttle does nothing for it.
- Switch current. The nominal shot needs 500 kA at about 52 kA/µs through one series stack. Press-pack pulse
  thyristors in the 4.5 kV class carry tens of kA at a few kA/µs (datasheet class, UNVERIFIED). So the stack is
  about 10 strings in parallel, each with its own sharing inductance, and that adds to the 100 nH bus. This is
  cost and complexity rather than a change to the loss ledger.

## Corrected numbers

| Corner | Bank | I_pk | Recovery | Lost per shot | Q_eng | Q_sci | Fusion-attributable |
|---|---|---|---|---|---|---|---|
| pessimistic | 92.6 µF, 39.8 kV, 73 kJ | 300 kA | 0.52 | 35.3 kJ | 0.0180 | 1.6e-10 | 2.8e-12 |
| nominal | 351.5 µF, 32.6 kV, 186 kJ | 500 kA | 0.59 | 76.6 kJ | **0.0349** | **6.2e-9** | 2.1e-10 |
| optimistic | 1328 µF, 26.5 kV, 466 kJ | 800 kA | 0.83 | 79.7 kJ | 0.0387 | 2.1e-6 | 7.6e-8 |

All three corners use the proposer's rep rates (0.2, 1, 5 Hz) and BOP list. The numbers are the fusion-off floor
to four decimals.

## Decisive uncertainty

For Q_eng there is none. Even with every circuit loss set to zero, the fusion power is 7-9 orders of magnitude
below the recirculating power. The pulsed-power recovery is not what limits this concept. The pinch yield is. For
the shuttle as a pulsed-power idea, the decisive unknown is the fraction of the column-build work ∫½ I² dL that
comes back at current zero with a real plasma load (0 assumed nominal, 0.5 optimistic).

## Cheapest experiment

The README's dummy-load test, a fixed copper coaxial inductor, would confirm the 0.92 bench recovery. But it cannot
test the claim that matters, because a fixed inductor has dL/dt = 0. The cheapest useful test puts the same twin
bank and thyristor stacks (or a 10 kJ scale-down, around USD 20-50k, UNVERIFIED) into a **moving-armature or coaxial
plasma-gun load**, where the inductance is built by motion. Measure bank B's voltage after current zero and the
residual on A. Recovery from 0.5 to 0.6 confirms R2. Recovery near 0.9 would show that the build work does come
back. Even that would not rescue the plant: the fusion yield would still be 2e-10 of the recirculating power.
