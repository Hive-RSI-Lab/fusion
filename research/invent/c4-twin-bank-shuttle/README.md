# C4 / twin-bank shuttle: fire a bench pinch from one capacitor bank into another and keep the field energy

**Label: fails.** Q_eng 0.061 nominal (0.029 to 0.072). Q_sci 1.7e-7 nominal (9.5e-11 to 1.3e-2). Fuel D-D.
The device is a 0.5 m sheared-flow Z-pinch column with a 5 cm electrode, plus two capacitor banks, about
0.5-0.6 m for the vacuum vessel.

Run from the repo root: `.envs/sys/bin/python research/invent/c4-twin-bank-shuttle/model.py` (about 30 s).
Every number below is printed by that script.

## The mechanism

A pinch bank puts far more energy into the load inductance than the plasma absorbs. In the nominal case below,
the bank must hold 187 kJ to drive 500 kA through 0.52 µH, but the plasma absorbs only 37.5 kJ. In a normal
pinch the rest is lost. The bank is crowbarred and the field energy rings down in the crowbar and the bus.
Or the bank rings and reverses, which kills the capacitors, and a lossy circuit then damps the energy. The wall
plug pays for the whole bank on every shot.

The shuttle keeps the field energy. Two equal banks, A and B, sit on either side of the load. A thyristor stack
connects them. A is charged to V0 and B is empty. When the stack fires, A discharges through the load into B.
The series pair (C/2) rings with L for half a cycle. At current zero a lossless circuit has moved all the charge
from A to B, so A is at 0 V and B is at V0. The thyristors turn off at current zero by themselves. There is no
reversal, no crowbar and no opening switch. The next shot fires B back into A through an anti-parallel stack. The
charger only tops up what the shot lost: plasma absorption, loop resistance (ESR, bus, electrodes), the switch
on-state drop and the electrode sheath drop. This is a classical resonant charge-transfer circuit, used in
command-charging and magnetic-pulse-compression resets. We found no write-up of it as the main driver of a
fusion pinch whose recovered energy is booked in a whole-plant ledger. The question is how much of the
"driver gain" problem it removes for a bench D-D pinch.

Pinch physics: the plasma is the sheared-flow-stabilised Z-pinch, calibrated on FuZE. The column follows the
FuZE adiabat at fixed Bennett line density, T ∝ I² and a ∝ I^-1.5. Its yield is a Bennett-ideal thermal rate
times a reactivity multiplier y, and y is fitted to measured FuZE neutron yields (the r2 sfs-pinch method).

## Physics chain (nominal point: 500 kA, 30 µs half-cycle, 0.5 m column, 1 Hz)

1. **Column.** On the FuZE adiabat (200 kA, Te+Ti 1.8 keV, a 3 mm, N = 6.94e18 /m), 500 kA gives
   Te+Ti **11.25 keV**, a **0.759 mm**, n **3.83e24 m⁻³** and Bennett thermal energy W_p **9375 J**.
2. **Circuit.**
   - L_col = μ0/2π ln(b/a) l = **419 nH**, plus 100 nH of bus.
   - A 30 µs half-cycle needs **351.5 µF in each bank at 32.6 kV (186.7 kJ)**. Z is 54.3 mΩ and di/dt is 52 kA/µs.
   - The stack is 13 press-pack thyristors in series, derated to 60 % of 4.5 kV, with a **52 V** on-state drop.
3. **What the plasma takes.** The energy absorbed is W_p(1 + k_rep) + f_flow W_p, which gives **37.5 kJ**. Here
   - formation is 1 W_p;
   - k_rep = 2 W_p is energy replaced over the pulse (radiation, end loss, transport);
   - f_flow = 1 W_p is the sheared-flow gun work.

   The plasma is modelled as an effective resistor, R_p = **9.99 mΩ**. V0 is raised until the damped current
   still peaks at 500 kA. Heavy absorption damps the shuttle: a cap-to-cap circuit can never give the load more
   than about E0/2.
4. **Shot energy budget.**

   | Item | Energy |
   |---|---|
   | Absorbed by the plasma | 37500 J |
   | Loop R (3 mΩ) | 11265 J |
   | Switch | 498 J |
   | Electrode drop (200 V) | 1916 J |
   | **Bank energy recovered** | **0.7258** (A ends at 5.34 kV, B at 27.24 kV) |

   Measured against the absorbed energy, the driver overhead is (lost − absorbed)/absorbed = **0.365** with the
   shuttle and **3.978** when crowbarred. The shuttle cuts the overhead about 11×.
5. **Fusion.** The burn lasts the middle third of the half-cycle, **10.1 µs at 475 kA**.
   - The Bennett-ideal rate is 1.26e6 W/m. With y = 1e-3, E_fus is **6.355e-3 J** and the shot gives **5.47e9 neutrons**.
   - Q_sci = E_fus/E_abs = **1.695e-7**.
6. **The bar.** For zero bench balance of plant, η_th (E_fus + wall heat) = E_lost/0.9 sets the Q_sci needed.
   That bar is **14.1** with the shuttle and **54.3** when crowbarred. The shuttle lowers the bar about 4×, but the
   plasma reaches 1.7e-7. **Q_sci falls short of its bar by 8.3e7×, and by 8.3e4× even at y = 1** (a perfectly
   thermal, perfectly confined column).
7. **Ledger.** Gross is **3.977 kW**, recirculating **65.583 kW**, so **Q_eng = 0.0606**.
   - The fusion-off floor is also 0.0606. The device is a heater with an ORC behind it.
   - The same shot crowbarred gives 0.0184.

## Ledger at the three points

| | pessimistic | nominal | optimistic |
|---|---|---|---|
| Current / half-cycle / rep | 300 kA / 15 µs / 0.2 Hz | 500 kA / 30 µs / 1 Hz | 800 kA / 60 µs / 5 Hz |
| Te+Ti, a | 4.05 keV, 1.633 mm | 11.25 keV, 0.759 mm | 28.80 keV, 0.375 mm |
| Each bank | 92.6 µF, 42.4 kV, 83.2 kJ | 351.5 µF, 32.6 kV, 186.7 kJ | 1328.1 µF, 25.5 kV, 432.2 kJ |
| Absorbed / loop R / switch / electrode, J | 27000 / 4070 / 278 / 869 | 37500 / 11265 / 498 / 1916 | 43200 / 28808 / 917 / 3058 |
| Bank energy recovered | 0.6127 | 0.7258 | 0.8242 |
| Overhead, shuttle vs crowbarred | 0.193 vs 2.081 | 0.365 vs 3.978 | 0.759 vs 9.005 |
| y | 1.68e-4 (FuZE 370 kA) | 1e-3 | 1 |
| E_fus per shot, neutrons | 2.572e-6 J, 2.18e6 | 6.355e-3 J, 5.47e9 | 5.798e2 J, 5.11e14 |
| **Q_sci** | **9.526e-11** | **1.695e-7** | **1.342e-2** |
| Q_sci bar, shuttle vs crowbarred | 25.5 vs 67.4 | 14.1 vs 54.3 | 12.0 vs 73.0 |
| Gross / recirculating | 0.2812 / 9.759 kW | 3.977 / 65.583 kW | 35.4447 / 490.809 kW |
| **Q_eng** | **0.0288** | **0.0606** | **0.0722** |
| Fusion-off floor | 0.0288 | 0.0606 | 0.0714 |
| Crowbarred Q_eng | 0.0133 | 0.0184 | 0.0144 |
| Dominant load | pulsed driver 7.16 kW | pulsed driver 56.86 kW | pulsed driver 422.13 kW |
| Next loads | turbo pump 0.80 kW | chiller 3.92 kW, site BOP 1.71 kW | chiller 49.54 kW |

The dominant channel is the recharge of what the shot lost. Plasma absorption is most of it, and loop R is next.
In the optimistic case, loop R (28.8 kJ) rivals absorption (43.2 kJ). A long half-cycle means a large ∫I²dt, so
the 60 µs pulse that buys burn time also buys resistive loss. The "cooling water, air, BOP" line is the ledger's
built-in 4.35 % of wall heat. It is kept as a stand-in for the ORC's own parasitics.

## Recovery against loop resistance (the dummy-load test)

Nominal circuit, 50 V drop, no plasma. Loop R and the fraction of bank energy recovered:

| Loop R | Recovered |
|---|---|
| 0.5 mΩ | 0.982 |
| 1 mΩ | 0.968 |
| 3 mΩ | 0.917 |
| 10 mΩ | 0.777 |
| 30 mΩ | 0.581 |

A garage spark-gap ladder sits at 3-25 mΩ (the research/novel/r2 prior), and there the shuttle keeps 0.6-0.9 of
the bank. The circuit side works. It is the plasma side that fails.

## Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| FuZE anchor: 200 kA, Te+Ti 1.8 keV, a 3 mm | fixed | Zhang et al., Phys. Rev. Lett. 122 (2019) 135001, arXiv:1806.05894 | [measured] |
| FuZE yields 1.25e5 n at 200 kA, 4e7 n at 370 kA | fixed | Zhang 2019; as cited in research/novel/r2/sfs-pinch/README.md | [measured] |
| Adiabat T ∝ I², a ∝ I^-1.5, fixed N | | Bennett relation; FuZE scaling used in r2 sfs-pinch | [extrapolated] |
| Reactivity multiplier y | 1.68e-4 / 1e-3 / 1 | 1.08e-3 (200 kA) and 1.68e-4 (370 kA) from this model's fit to FuZE; 1 is ideal | [extrapolated] / [invented] at 1 |
| D-D reactivity | | Bosch & Hale, Nucl. Fusion 32 (1992) 611, via common/physics.py | [measured] |
| Current | 300 / 500 / 800 kA | FuZE-Q reached about 500 kA (UNVERIFIED); 800 kA [invented] | [extrapolated] |
| Half-cycle | 15 / 30 / 60 µs | FuZE pulses are tens of µs | [extrapolated] |
| Bus inductance | 150 / 100 / 60 nH | low-inductance parallel-plate bus | [invented] |
| Loop R | 6 / 3 / 1.5 mΩ | ESR plus bus plus electrodes; research/novel/r2 garage ladder prior 3-25 mΩ | [extrapolated] |
| Thyristor 4.5 kV per device, 60 % series derating | | press-pack pulse thyristor class (datasheet class, UNVERIFIED) | [extrapolated] |
| On-state drop per device | 6 / 4 / 3 V at 0.3-0.8 MA | datasheet class at high di/dt (UNVERIFIED) | [extrapolated] |
| Electrode sheath drop | 300 / 200 / 100 V | arc electrode fall voltages are tens to hundreds of V | [invented] |
| k_rep: energy replaced over the pulse, in W_p units | 5 / 2 / 0.5 | | [invented] |
| f_flow: sheared-flow gun work, in W_p units | 2 / 1 / 0.3 | | [invented] |
| Charger efficiency | 0.90 | switch-mode capacitor chargers, as used in c3-electron-lag-pinch | [extrapolated] |
| Chiller COP | 3.0 | water-chiller class | [extrapolated] |
| Bench BOP: turbo + scroll 0.8, controls 0.5, charger idle 0.5, D2 gas 0.1 kW | 1.9 kW | same as c3-electron-lag-pinch | [invented] |
| ORC fans | 0.02 W per W of heat | | [invented] |
| Heat to electric η_th | 0.05 / 0.10 / 0.15 | small ORC, Quoilin et al., Renew. Sust. Energy Rev. 22 (2013) 168 (UNVERIFIED) | [extrapolated] |
| Rep rate | 0.2 / 1 / 5 Hz | Zap Century 0.2 Hz (company release, UNVERIFIED); 1 and 5 Hz | [measured] / [invented] |
| Neutron energy share F_N | 0.336 | D-D branch energies | [measured] |

## Sensitivity

- **No single assumption reaches the bar.**
  - y enters linearly. The nominal point needs y about 8.3e7, against a thermal ceiling of 1.
  - At y = 1 the nominal point is still 8.3e4× short.
  - The optimistic point stacks y = 1, 800 kA, 60 µs and 15 % ORC efficiency, and reaches Q_sci 1.3e-2 against
    a bar of 12.0.
- **Q_eng sits on the fusion-off floor** at all three points. What moves Q_eng is heater efficiency, not fusion.
  - η_th sets the floor: 0.05 to 0.15 gives 0.029 to 0.072.
  - Recovery moves it 2-5× over crowbarring, but can never lift it past 0.9 η_th (0.09 at η_th 0.10), because the
    device then runs only on wall heat.
- **Even with perfect recovery** (loop R and switch drop zero), the bar stays at about (1/0.9η_th − 1) ≈ 10 at
  η_th 0.10. The plasma itself must return 10× the energy it absorbs. Pulsed-power efficiency cannot fix that.

## Decisive uncertainty

The reactivity multiplier y of a 500 kA bench column. FuZE data imply y of 1.7e-4 to 1e-3, falling with current.
If y stayed near 1 (a thermal, stable column), Q_sci would still be about 1e-4 at 500 kA. The shuttle recovery
itself is ordinary circuit engineering and is not the uncertainty.

## Cheapest experiment

Build the shuttle with a dummy load: two banks of about 100-350 µF at 30-40 kV, two anti-parallel press-pack
thyristor stacks, and a copper coaxial inductor in place of the pinch. Measure the bank-to-bank recovery and loop
R. The model predicts 0.92 at 3 mΩ. This fits any university pulsed-power lab, roughly USD 50-150k (UNVERIFIED).
The number that matters, y at 500 kA, needs a FuZE-class experiment, and the FuZE-Q programme is already
measuring it.

## Honest label

**Fails.** The shuttle is a real gain on the driver. It cuts the driver overhead 5-12× and the Q_sci bar about 4×,
and it is buildable at bench scale with no new physics. But a bench D-D pinch's Q_sci is 1e-10 to 1e-2, and the
bar is 12-25. This wall is not where the bench pinch loses.
