# Critique: c2-current-shielded-grid (refuter, wall C2)

Verdict: **killed**. Corrected nominal Q_eng is 6.5e-4 with Q_sci 4.5e-9, and all of that Q_eng is beam heat
the supply put in and the ORC took back out. The fusion-attributable Q_eng is 2.9e-12. Range: 1.1e-14
(fusion-attributable, pulsed) to 2.6e-3 (optimistic, steady, still recycled heat). Q_sci is never above
8.4e-9 at any point, and the charge-exchange bound of 7.6e-9 at 60 keV still applies. The shielding current
lowers Q_eng compared with switching the coil off (plain fusor: Q_eng 1.5e-2, Q_sci 2.2e-9, also recycled heat).

Reproduce: `.envs/sys/bin/python research/invent/c2-current-shielded-grid/refute.py` (about 1 s). It imports
the proposer's `model.py` and first asserts that its own chain, run with the proposer's linear intercept law,
gives the proposer's numbers exactly.

## What holds

- The insulation current I_crit = 2π p/(e μ0 ln(L/a)) is right (Hull-type canonical-momentum cutoff). So
  are 109.6 kA at 60 keV, a coil power of 8.85 MW, and the 0.81 ms melt time from the copper action integral.
- The proposer already rated it a failure, and the Q_sci figure is about right. The flaws below change the
  reason it fails and show that the ledger Q_eng is not fusion. They do not rescue anything.

## Flaws and their effect on Q_eng

| # | Flaw | Effect (nominal) |
|---|---|---|
| F1 | The intercept law `T_eff = 1-(1-T)(1-f_I)` is [invented] and too generous at partial insulation. Angular momentum about the wire is also conserved, so an ion with impact parameter b reaches radius a only if b <= a·sqrt(1-f_I²). The intercept fraction is (1-T)·sqrt(1-f_I²). At f_I = 0.5 that is 0.87 of the bare value, not 0.5. | Q_sci 4.32e-9 -> lower by itself; offset by F2 |
| F2 | (In the proposer's favour.) Secondary electrons have about p_D/60 the momentum of the deuterons, so the same wire field insulates them above I_crit,e of about 1.9 kA (relativistic, 60 kV). Above that the γ(1-f_I) electron loss term should be close to zero. This is an upper bound: sheath electrons E×B-drift along the wire to the poles and can still land there. | F1+F2 net: Q_sci 4.75e-9, Q_eng 6.84e-6 (unchanged; coil-dominated) |
| F3 | **The nominal point cannot run steady.** The wire melts in 0.8 ms at 55 kA. A water-cooled bore removing at most 10 MW/m² (ITER divertor class; Raffray et al. 2010, Fusion Eng. Des. 85, 93 [extrapolated], citation not re-checked) holds about 5.5 kA in the proposer's tube, i.e. f_I = 0.05. | steady: Q_sci 4.46e-9, Q_eng 6.5e-4 (fusion-attributable 2.9e-12), coil 89 kW |
| F4 | **Self-pinch stress.** The meridian wires cross at the poles, so each wire sits in the others' field. The hoop/pinch stress μ0 (n_w-1) I²/(4π A_cu) is 382 MPa at the nominal 55 kA. That is above the yield of hard copper (about 300 MPa, CDA C10100 data [extrapolated]). At full insulation it is 1.0-1.5 GPa. The stress does not depend on the grid radius, so it cannot be scaled away. The current that keeps stress at yield is f_I = 0.44 (nominal). | stress-capped: Q_sci 4.68e-9, Q_eng 8.7e-6 |
| F5 | Pulsed full insulation (f_I = 1) with the duty set by the cooling cap (2.5e-3) gives the best Q_sci, 8.4e-9. The pulse needs 35 MW and a 1.5 GPa wire, and 0.44-0.88 MA must reach the grid through the HV stalk. | Q_eng 1.7e-6 (fusion 1.4e-14) |
| F6 | **The ledger Q_eng is recycled input heat.** The ion beam (1.2-3 kW) lands on the wall, and the 0.05 ORC returns it. Fusion power is nW. With fusion switched off, the gross output changes by less than 1e-8 at the nominal and pessimistic points. Every Q_eng in the README is an energy-recovery figure, not a fusion gain. | fusion-attributable Q_eng 1e-14 to 3e-11 |
| F7 | (Minor, not in the numbers.) The kA wire field (about 1 T over 1 cm, against p/e = 0.05 T m at 60 keV) bends each crossing ion by about 0.2 rad. That defocuses the converging beam the passes are meant to build. It matters little in this gas-target model, but it lowers the beam-beam term in any converged-core model. | small, against the mechanism |
| F8 | (Minor.) The charge-exchange bound Y_cx = 2σ_DD(E/2)/σ_cx(E) uses σ_cx at full energy. Fast neutrals made at lower energy have larger σ_cx, so the bound is generous. | none on verdict |

The cited inputs check out: the Barnett 1990 ORNL-6086 cx data, Bethe stopping, a resistivity of 1.72e-8 Ω m,
a copper action of about 8e16 A² s/m⁴, Baragiola 1993 for γ, and the Quoilin 2013 ORC efficiency range. No
misquoted rate was found.

## Corrected numbers (refute.py)

| point | proposer Q_sci / Q_eng | plain coil-off | F3 steady (realisable) | F4 stress-capped | F5 pulsed f_I=1 |
|---|---|---|---|---|---|
| pessimistic | 4.79e-9 / 5.07e-5 | 4.53e-9 / 4.1e-3 | 6.22e-9 / 1.32e-4 | 6.25e-9 / 1.74e-6 | 6.40e-9 / 4.99e-7 |
| nominal | 4.32e-9 / 6.84e-6 | 2.19e-9 / 1.54e-2 | 4.46e-9 / **6.53e-4** | 4.68e-9 / 8.71e-6 | 8.41e-9 / 1.67e-6 |
| optimistic | 5.80e-8 / 1.12e-5 | 5.22e-10 / 5.19e-2 | 5.23e-10 / 2.59e-3 | 6.09e-10 / 4.15e-5 | 5.80e-8 / 1.11e-5 |

(Q_sci / Q_eng in each cell.) Fusion-attributable Q_eng is 1.1e-14 to 3.4e-11 in every column.

## Decisive uncertainty

There is none for the verdict. The gap is about 8 orders of magnitude in Q_sci, and the charge-exchange bound
caps any gas-target fusor at Q_sci of about 1e-8 whatever the grid does. The only open physics is the intercept
law at partial insulation (linear vs sqrt) and whether insulating the secondary electrons works. Each moves Q_sci
by less than 2x.

## Cheapest experiment

The proposer's own test is the right one, extended by one channel. Pulse 5-10 kA for about 1 ms through one
water-cooled grid wire on the garage fusor (fusor/BUILD.md). Record the grid current and the neutron rate
against wire current. There are two predictions. (1) The grid secondary-electron current should drop sharply
near 2 kA (F2), long before any ion shielding shows. (2) The neutron rate should rise by under 10% at 5-10 kA
(f_I of about 0.05-0.1). A capacitor bank of about 10 kJ and a shunt are enough.

## Deeper simulation

None needed (killed).
