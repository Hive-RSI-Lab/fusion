# Critique: c2-penning-space-charge-cap (refuter, wall C2)

Verdict: **killed**.

Corrected nominal: Q_sci = 5.3e-14 (proposer 2.0e-13) and P_fus = 7.4e-11 W (proposer 2.9e-10 W). Q_eng is
3.6e-3, but none of that is fusion: the fusion-attributable Q_eng is 1.9e-16. The 3.6e-3 is the 1.4 kW of
electron-loss heat recycled through the ORC, set against a 15.8 kW copper coil.

| point | Q_eng | Q_sci | fusion-attributable Q_eng |
|---|---|---|---|
| pessimistic | 2.2e-2 | 3.2e-17 | below 1e-15 |
| optimistic | 2.1e-8 | 2.0e-6 | 4e-14 |

The optimistic row assumes classical electron confinement. With the nominal's 100 x Bohm it falls to Q_sci
1.3e-13.

The proposer's size-free cap at 300 kV and 10 T was 5.6e-4 W. With the ion space charge included it becomes
1.0e-4 W at the Brillouin density. Allowing the measured 35x excess over the Brillouin density raises it to
1.8e-4 W at C = 3, or 6.0e-4 W at the proposer's C = 10. That is 4e7 to 1.4e8 below the 25 kW needed.

Reproduce: `.envs/sys/bin/python research/invent/c2-penning-space-charge-cap/refute.py` (about 1 s). The
script imports the proposer's `model.py`. It first asserts that its own chain reproduces the proposer exactly
when the corrections are switched off.

## What holds

- The Brillouin density ε0 B²/(2 m_e) is correct (4.37e17 m^-3 at 0.3 T).
- The uniform-sphere well e n_e a²/(6 ε0) and the P_fus ∝ Φ^1.5 n_e^0.5 σv(Φ/x) scaling (about Φ^3.8 B) are
  correct.
- The NRL collision times (3.44e5 and 2.09e7 prefactors), the Bohm coefficient T/(16 eB) and the
  copper-solenoid power (15.7 kW at 0.3 T, checked by hand) are correct.
- Nominal P_fus of 2.9e-10 W was checked by hand.

No misquoted rate was found.

## Flaws and their effect

| # | Flaw | Effect |
|---|---|---|
| P1 | (In the proposer's favour.) **The Brillouin cap is not exact.** The README calls it exact and says it "rules out the whole family". In a non-equilibrium converging electron flow the central density can exceed n_B. Barnes, Mitchell & Schauer 1997 (Phys. Plasmas 4, 1745, "Beyond the Brillouin limit with the Penning fusion experiment") infer up to about 35 n_B in the PFX spherical focus. P_fus ∝ n_e^0.5, so the cap rises by up to 5.9x. | cap x5.9; verdict unchanged |
| P2 | **The ions fill the well they sit in.** A Gaussian ion cloud of peak density f_core n_e and radius a/sqrt(x) adds a central potential of e f_core n_e a²/(2 x ε0). That is a fraction 3 f_core/x of the electron well. The well left is Φ(1 - 3 f_core/x): 0.80, 0.625 and 0.52 at the three points. At the cap's f_core = 1 and x = 4 only 0.25 Φ is left. At the same Φ_eff/T_i the ions are colder: nominal T_i drops from 7.5 to 4.7 keV and σv falls by 0.26x. The cap is now best at f_core = 0.75, not at the proposer's 1. | nominal Q_sci 2.0e-13 -> 5.3e-14; P_fus x0.26; cap 5.6e-4 -> 1.0e-4 W |
| P3 | **POPS C = 10 is [invented].** The POPS oscillation has been observed in an electron well (Park et al. 2005, PRL 95, 015003). No measured ion-density compression factor on the fusion integral exists, let alone 10x. C is capped at 3 (the proposer's own nominal). POPS does not violate Liouville (the phase-space density is preserved while the cloud breathes), but it needs a well that stays harmonic to better than about 1e-3. The ion space charge of P2 makes the well anharmonic. | optimistic P_fus x0.3 (with P2: 2.0e-8 -> 1.1e-9 W); Q_sci 3.8e-5 -> 2.0e-6 |
| P4 | **Every reported Q_eng is recycled electron heat.** With fusion switched off, the gross output changes by less than 4e-5 at every point (2e-13 at nominal). A 0.3 T permanent magnet in place of the copper coil "raises" nominal Q_eng to 1.9e-2 with no change in fusion. | fusion-attributable Q_eng < 1e-15 to 4e-14 |
| P5 | **Classical electron confinement with 80 % ions is unjustified.** O'Neil's confinement theorem holds for a pure single-species plasma. With an ion population the ion resonance instability (Phys. Rev. Lett. 70, 295 (1993); authors not re-checked) drives the cloud off axis and out. The optimistic Q_sci 2.0e-6 needs classical electron confinement of 5.5 s at T_e = 15 keV and half the Brillouin density. That has not been shown. With the nominal's 100 x Bohm the electron loss is 8 kW. | optimistic Q_sci 2.0e-6 -> 1.3e-13 (sensitivity) |
| P6 | (Structural, not in the numbers.) **A thermal-equilibrium Penning cloud has no axial ion well.** In equilibrium, a uniform electron density means the total potential is flat along B inside the cloud. Beyond the cloud the electron-confining end electrodes are more negative, so they attract ions axially. Ions leave along B in a transit time unless the electrons are held in the non-equilibrium spherically converging mode (the PFX approach). That mode is the regime of P1, and its lifetime and stability at ion loading are unmeasured. The model's spherical harmonic well for the ions is therefore an unvalidated assumption at every point. | against the mechanism; not quantified |
| P7 | (Minor.) The end electrodes must sit a few T_e beyond -Φ to hold the electrons (T_e = 0.3 Φ). That adds about 30-90 kV of HV and its field emission. | small |

## Corrected numbers (refute.py)

| point | proposer Q_sci / Q_eng | corrected Q_sci / Q_eng | fusion-attributable Q_eng | corrected P_fus (W) |
|---|---|---|---|---|
| pessimistic | 6.1e-17 / 2.19e-2 | 3.2e-17 / 2.19e-2 | < 1e-15 | 8.2e-13 |
| nominal | 2.0e-13 / 3.61e-3 | 5.3e-14 / **3.61e-3** | 1.9e-16 | 7.4e-11 |
| optimistic | 3.8e-5 / 2.06e-8 | 2.0e-6 / 2.05e-8 | 4.1e-14 | 1.1e-9 |
| optimistic, 100 x Bohm | | 1.3e-13 / 5.4e-2 | 7e-15 | 1.1e-9 |

## Decisive uncertainty

There is none for the verdict. The best defensible cap is 1.8e-4 W at 300 kV and 10 T, and 6e-4 W even with
the invented C = 10. The fusion power is out by more than 1e7, and the electron loss outruns fusion by 1e6
at every bench point. The only open physics is whether a converging electron focus can hold ions at all
(P6). That decides whether the mechanism produces any fusion. It cannot decide Q_eng.

## Cheapest experiment

Load H2+ or He+ ions into an existing Penning-Malmberg electron trap at a known ion fraction. Measure the
electron loss rate against ion fraction, and the axial ion loss to the end electrodes. P5 and P6 predict that
both rise steeply from a few percent ions. A university non-neutral plasma lab could do this with existing
hardware.

## Deeper simulation

None needed (killed).
