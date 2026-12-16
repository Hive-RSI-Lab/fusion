# Critique: c2-kingdon-counterorbit (refuter, wall C2)

Verdict: **killed**. Corrected nominal: Q_sci = 3.4e-9 (proposer 6.9e-8) and P_fus = 2.8e-11 W (proposer
4.0e-10 W). Q_eng is 2.2e-7, all of it recycled supply heat; the fusion-attributable Q_eng is 7e-16. Range:
pessimistic Q_eng 8.9e-7 (Q_sci 5.1e-13), optimistic Q_eng 4.0e-3 (Q_sci 1.3e-6). The optimistic Q_eng is
104 W of field-emission current that the supply pays for and the ORC partly returns; fusion-attributable it is
1.7e-14. Even in perfect vacuum, with no secondaries and no co-rotating spread, the density-free Coulomb
ceiling stays below 1e-2 up to a 1.6 MV wire. The proposer quoted 0.11 at 400 keV.

Reproduce: `.envs/sys/bin/python research/invent/c2-kingdon-counterorbit/refute.py` (about 1 s; it imports
the proposer's `model.py`).

## What holds

- The space-charge cap on the line charge, the Fowler-Nordheim numbers (A = 1.54e-6, B = 6.83e9 with W = 4.5 eV
  are the standard constants), the Rudd 1983 ionisation cross-section, the gas cx channel and the bench balance
  of plant are all reasonable. The proposer's own conclusion (fails, power-capped at nW) stands. The corrections
  make it worse.

## Flaws and their effect

| # | Flaw | Effect (nominal) |
|---|---|---|
| K1 | **Orbit energy kappa = 0.5 is impossible.** The vacuum potential energy of a deuteron is U(r) = eΦ ln(r/R)/ln(R/r_w), so r dU/dr = eΦ/ln(R/r_w) is the same at every radius. The virial theorem then fixes the time-averaged kinetic energy of *every* bound orbit: <E_kin> = eΦ/(2 ln(R/r_w)) (Goldstein, Classical Mechanics, 3rd ed., sec. 3.4; the circular-orbit force balance m v² = eΦ/ln(R/r_w) checks it). This gives kappa = 0.128 at nominal (ln 50 = 3.91), 0.109 pessimistic and 0.094 optimistic, not the [invented] 0.4/0.5/0.6. An ion only has a large fraction of eΦ as kinetic energy when it is near the wire, i.e. when it is being lost. The orbit energy at 100 kV is 12.8 keV, not 50 keV. σ_DD at 25.6 keV CM is 7x smaller, and the Coulomb rate rises as v^-3. | Q_sci 6.9e-8 -> 3.4e-9 (x0.05); P_fus 4.0e-10 -> 2.8e-11 W; Coulomb ceiling 4.8e-4 -> 4.3e-6 |
| K2 | **No wall loss channel.** A circular orbit at r_o is bound to the grounded wall by only E_b = eΦ(ln(R/r_o) - 1/2)/ln(R/r_w). At the proposer's r_o = R/2 that is 0.049 eΦ, against a mean kinetic energy of 0.128 eΦ (ratio 0.39). Energy exchange between equal-mass ions runs at the 90-degree deflection rate, so ions random-walk over that barrier to the wall and end plates in about (E_b/<E_kin>)² / ν ≈ 0.15/ν. The proposer's wire loss time is ln(25)/ν = 3.2/ν. refute.py moves r_o inward to the radius that maximises the combined lifetime (r_o = 0.165 R, E_b/<E_kin> = 2.6), which is the most favourable choice. The combined lifetime is then half the wire-only value. The scaling of tau_wall is [extrapolated], order unity. | Coulomb ceiling 4.3e-6 -> 2.2e-6; Q_sci unchanged at nominal (cx-limited) |
| K3 | **Each loss costs eΦ, about 8 E_ion.** With kappa from K1, the eΦ(1+γ) paid per lost ion is 2/kappa = 7.8 times the orbit energy, not 2. The proposer's ceiling table (Q_sci 0.11 at 400 keV) assumed 400 keV orbits from an 800 kV wire. A 400 keV orbit actually needs a 3.1 MV wire. Corrected ceiling at f_s = 1, γ = 0, perfect vacuum: 2.4e-5 at 100 kV, 7.0e-4 at 400 kV, 6.2e-3 at 1.6 MV (204 keV orbits). | ceiling never above about 1e-2 at any bench voltage |
| K4 | **The ledger Q_eng is not fusion.** Fusion-off gross matches the reported gross to within 1e-8 at all three points. The 4.0e-3 optimistic Q_eng is field-emission heat. | fusion-attributable Q_eng 5e-19 to 2e-14 |
| K5 | (Not in the numbers, against the mechanism.) **Loading and end confinement.** An orbit always returns to the radius where the ion entered. A tangential gun inside the trap is therefore hit within roughly 2π r_o/(gun width) passes, which is milliseconds against a 1e3 s lifetime. Ions made in place by electron impact are born with zero angular momentum and fall straight onto the wire. A working fill needs a ramped wire voltage (the Orbitrap "electrodynamic squeezing" route), and that sets the two senses' energies unequal. Axial confinement needs end electrodes above E_ion, i.e. a second HV supply with its own field emission and secondaries, which the model omits. | small extra recirc; no change in verdict |
| K6 | (Minor.) The cloud area is held at 0.75πR² while K2 moves the orbit radius inward. A smaller cloud is denser, which raises nu_fus and the cx rate together. The Coulomb ceiling does not depend on density, so the verdict is unaffected. | none |

## Corrected numbers (refute.py)

| point | proposer Q_sci / Q_eng | K1 virial Q_sci | K1+K2 Q_sci / Q_eng | fusion-attributable Q_eng | P_fus (W) | corrected Coulomb ceiling |
|---|---|---|---|---|---|---|
| pessimistic | 2.46e-11 / 1.05e-6 | 5.15e-13 | 5.15e-13 / 8.88e-7 | 4.6e-19 | 2.9e-14 | 3.1e-8 |
| nominal | 6.87e-8 / 1.52e-7 | 3.37e-9 | 3.36e-9 / **2.17e-7** | 7.3e-16 | 2.8e-11 | 2.2e-6 |
| optimistic | 4.31e-5 / 4.05e-3 | 1.37e-6 | 1.33e-6 / 4.05e-3 | 1.7e-14 | 4.5e-10 | 2.5e-5 |

The nominal Q_eng rises slightly over the proposer's 1.5e-7 because, with a smaller kappa, each charge exchange
costs more supply energy (eΦ(1 + γ(1 - kappa))), and that extra heat goes through the ORC. It is recycled heat
either way.

## Decisive uncertainty

There is none for the verdict. The space-charge cap holds P_fus at 1e-11 to 1e-9 W in a 0.3 m device, against
the about 2 kW needed, and the virial theorem is exact for the vacuum field. The only open question is the
angular-momentum and energy diffusion rate. The ceiling would have to be wrong by more than 100x to reach
Q_sci 1 at 1.6 MV, and P_fus would still be nW.

## Cheapest experiment

The proposer's H+/He+ Kingdon lifetime experiment is right, with two added measurements. (1) Measure the
stored-ion energy with a retarding-field analyser through a wall port: K1 predicts a mean of eΦ/(2 ln(R/r_w)),
i.e. about 4 keV at 30 kV with a 2 mm wire in a 0.2 m tube. (2) Measure the wall current as well as the wire
current after the injectors switch off. K2 predicts that the wall/end-plate loss is comparable to the wire loss
at r_o = R/2.

## Deeper simulation

None needed (killed).
