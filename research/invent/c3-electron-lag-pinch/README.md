# C3 / electron-lag pinch: burn D-D while the electrons are still cold

**Label: fails.** Q_eng 0.073 nominal (0.034 to 0.129). Q_sci 1.4e-5 nominal. Fuel D-D. The device is a 0.3 m
coil plus a bench capacitor bank, about 1 m overall.

Run from the repo root: `.envs/sys/bin/python research/invent/c3-electron-lag-pinch/model.py` (about 1 s).
Every number below is printed by that script.

## The mechanism

The usual argument for bremsstrahlung at small size goes like this. P_br scales as n_e² Z_eff √Te. A pulsed
compression heats the ions with shocks and adiabatic work in microseconds. The electrons are heated only by
collisions with the ions, on the ion-electron equilibration time. So if the burn ends before that time, it happens
at Te << Ti. The plasma then radiates √(Te/Ti) times less than a thermal plasma at the same Ti, and the energy
put into the electrons is saved as well. A pulsed FRC fits this: Helion has claimed "> 8 keV ions and 1 keV
electrons" on Trenta, and C-2 reported Ti ≈ 5.5 Te. The question is whether "Te << Ti, held by the pulse being
short" gives a bench D-D device a usable Q_sci, and what Q_eng it gives once the bank is in the ledger.

The model is a 0-D, two-temperature burn at peak compression. Density comes from FRC pressure balance. Confinement
is the Slough FRC scaling. Ion-electron exchange is the NRL rate, bremsstrahlung is the Rider form with the
electron-electron term, and D-D reactivity is Bosch-Hale. A 3 MeV proton has a Larmor radius larger than the
separatrix (1.67 cm against 1.0 cm at 15 T), so the charged products are not deposited. The ions are not
self-heated. The plasma burns out on its initial energy.

## Physics chain (nominal point: B 15 T, Ti0 5 keV, Te0 0.6 keV, r_s 1 cm, L 0.3 m)

1. **Density.** The average beta is ⟨β⟩ = 1 − x_s²/2 = 0.755 at x_s 0.7. Pressure balance then gives n = ⟨β⟩B²/(2μ0 (Ti+Te)) = **7.53e22 m⁻³**. Plasma volume is 94.2 cm³.
2. **Confinement.** Slough eq. 3 gives τ_E = **31.29 µs**.
3. **The drain the mechanism creates.** The ions lose energy to cold electrons on τ_eq = 1.5 n (Ti − Te)/P_ie = **10.99 µs**, three times faster than they lose it to transport. Te << Ti does not hold itself: the hot ions keep heating the electrons, and the electrons lose that heat by transport.
4. **Exchange against radiation.** Over the shot the ions give **2691 J** to the electrons. The electrons radiate only **25.35 J** of bremsstrahlung. The exchange loss that cold electrons create is about 106 times the bremsstrahlung they save. At bench density and size, bremsstrahlung is not the loss channel; the electrons as a heat sink are.
5. **Fusion.** E_fus is **0.1317 J** per shot, against a plasma energy of **9555 J**. Q_sci = E_fus/W_p = **1.378e-5**. With Te0 = Ti0 instead it is 1.523e-5. Per joule of plasma energy, the lag is 0.91 times as good as no lag.
6. **Ceiling at perfect confinement.** With τ_E = ∞ and charged products lost, the plasma burns until it has radiated or equilibrated. That ceiling does not depend on n:

   | Ti0 (keV) | Te0 = Ti0/8 | Te0 = Ti0 |
   |---|---|---|
   | 5 | 0.002 | 0.012 |
   | 10 | 0.017 | 0.065 |
   | 20 | 0.086 | 0.230 |
   | 50 | 0.388 | 0.711 |
   | 100 | 0.842 | 1.216 |
   | 200 | 1.429 | 1.645 |

   The maximum over the scan is **1.65**. The lag is worse at every temperature. With perfect confinement the cold electrons simply absorb ion energy and then radiate it.
7. **The bar.** E_field/W_p = 1.80 for this FRC. Take η_rec 0.9, η_form 0.6, a 0.9 charger, eta_th 0.1 and zero bench balance of plant. Q_eng = 1 then needs Q_sci = E_fus/W_p ≥ **18.7**. That is 11 times the perfect-confinement ceiling and 1.4e6 times the nominal point.
8. **Confinement needed.** Q_sci against n·τ_E at fixed temperatures:

   | Ti0 / Te0 (keV) | n·τ_E 1e17 | 1e20 | 1e22 |
   |---|---|---|---|
   | 5 / 0.6 | 1.03e-6 | 1.56e-4 | 1.61e-3 |
   | 20 / 2.5 | 1.22e-5 | 4.50e-3 | 6.85e-2 |
   | 50 / 6 | 2.77e-5 | 1.49e-2 | 2.85e-1 |

   None of these approaches 18.7.

## Ledger (research/invent/common/ledger.py, R_eq 0.5 m, P_site_ref 0, explicit bench BOP)

| Point | B (T) | Ti0 / Te0 (keV) | f_τ | η_rec | η_form | rep (Hz) | eta_th | Q_sci | Gross (kW) | Recirc (kW) | Q_eng | Fusion-off floor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pessimistic | 10 | 1 / 0.2 | 0.5 | 0.8 | 0.4 | 1 | 0.05 | 1.967e-8 | 0.613 | 18.047 | 3.396e-2 | 3.396e-2 |
| Nominal | 15 | 5 / 0.6 | 1 | 0.9 | 0.6 | 1 | 0.10 | 1.378e-5 | 1.781 | 24.453 | 7.282e-2 | 7.282e-2 |
| Optimistic | 25 | 20 / 2.5 | 3 | 0.95 | 0.6 | 10 | 0.15 | 3.657e-4 | 70.59 | 546.962 | 1.291e-1 | 1.290e-1 |

The driver is modelled as E_del = E_field + W_p/η_form per shot. The recovered share is f_recover =
η_rec·E_field/E_del, recharged at η 0.90. Everything not recovered becomes wall heat (driver_to_heat 1).

**Dominant load.** At nominal, the pulsed driver is 19.61 kW of 24.45 kW. It is followed by the chiller (2.0 kW),
the plant-fraction site load (0.77 kW), the turbo and scroll pumps (0.8 kW), controls (0.5 kW) and charger idle
(0.5 kW). Gross electric comes almost entirely from running the unrecovered bank energy through the small heat
engine. The fusion share of gross is 7.5e-6 at nominal and 2.1e-4 at optimistic. **Q_eng is the fusion-off
floor:** this device is a resistive heater with an ORC behind it.

## Inputs

| Input | Value | Source | Tag |
|---|---|---|---|
| D-D reactivity | Bosch-Hale fit | Bosch & Hale, Nucl. Fusion 32 (1992) 611, via common/physics.py | [measured] |
| Bremsstrahlung | Rider form with e-e term | arXiv:2601.00241 eq. 10, via common/physics.py | [measured] fit |
| Ion-electron exchange | NRL rate, NRL ln Λ | NRL Plasma Formulary, via common/physics.py `p_ie` | [measured] |
| FRC confinement | τ = f_τ · 3.2e-15 E^0.5 x_s^0.8 r_s^2.1 n^0.6 | Slough scaling, OSTI 1038663 eq. 3, as used in research/novel/r2/frc-pulsed | [extrapolated] to r_s 1 cm |
| f_τ | 0.5 / 1 / 3 | multiplier on the scaling | [invented] |
| x_s | 0.7 | research/novel/r2/frc-pulsed | [measured] for FRCs |
| ⟨β⟩ | 1 − x_s²/2 | rigid-rotor FRC pressure balance (Tuszewski, Nucl. Fusion 28 (1988) 2033, UNVERIFIED) | [measured] |
| Te/Ti at peak | 0.2/1, 0.6/5, 2.5/20 keV | Helion Trenta claim "> 8 keV ions, 1 keV electrons" (company blog, cited in research/novel/r2/frc-pulsed); C-2 Ti ≈ 5.5 Te (Binderbauer et al., PRL 105 (2010) 045003, UNVERIFIED) | [extrapolated] |
| B at peak | 10 / 15 / 25 T | bench pulsed coil | [invented] |
| r_s, L | 1 cm, 0.3 m | bench geometry | [invented] |
| η_rec (field energy recovered) | 0.8 / 0.9 / 0.95 | research/novel/r2/frc-pulsed (up to 0.98 claimed) | [extrapolated] |
| η_form (plasma energy per driver J) | 0.4 / 0.6 / 0.6 | research/novel/r2/frc-pulsed | [extrapolated] |
| Charger efficiency | 0.90 | capacitor-charger class | [extrapolated] |
| eta_th (small ORC on 1-500 kW of heat) | 0.05 / 0.10 / 0.15 | Quoilin et al., Renew. Sust. Energy Rev. 22 (2013) 168, small-ORC range (UNVERIFIED) | [extrapolated] |
| Turbo + scroll pump | 0.8 kW | vendor-class figure | [invented] |
| Chiller for coil and bank | 2.0 kW | COP about 3 on about 6 kW of bank and coil heat | [invented] |
| Controls, DAQ, diagnostics | 0.5 kW | | [invented] |
| Charger idle, trigger | 0.5 kW | | [invented] |
| D2 gas handling | 0.1 kW | | [invented] |
| Plant fractions kept | coolant pumps 0.01 P_wall, site 0.0435 P_wall, fuel 0.0076 P_fus | common/ledger.py defaults | [extrapolated] to bench |
| D-D neutron energy share | 0.336 | branch Q-values 3.27 and 4.03 MeV, equal branches | [measured] |

The bench BOP figures are guesses at vendor-class nameplate power. They do not affect the label, because setting
them all to zero still leaves the bar at Q_sci 18.7, against a ceiling of 1.65.

## Sensitivity

No single assumption lifts the device to the bar. Even infinite confinement (f_τ → ∞), Te0 = Ti0 and Ti0 at
200 keV give Q_sci 1.65, against the 18.7 needed with zero BOP. The single change that would matter is depositing
the charged products: 66% of D-D power, which would open self-heating. That needs B·r_s well above the 3 MeV
proton rigidity (0.25 T·m), for example 25 T on a 5 cm separatrix. That is 1.2 MJ of field energy per shot in a 7 cm bore 0.3 m long, and 6 MJ at the same elongation (1.5 m long): a utility-scale bank, not a bench.
Pulling eta_th down or the bank efficiency down only lowers the floor.

## Decisive uncertainty

The kill does not depend on an uncertain number. It rests on two facts. First, Ti → Te exchange at bench
densities (n·τ_eq 8.3e17 m⁻³ s) is faster than FRC confinement. Second, without charged-product deposition, D-D
burnout yields at most 1.65 × W_p. The one uncertain input is the Te/Ti ratio actually reached at peak compression
in a 1 cm FRC. It moves Q_sci by less than 1.4× either way (0.91 at nominal, 1.32 at optimistic), so it cannot
change the label.

## Cheapest experiment

Use a 10-20 kJ theta-pinch or FRC bench: about 30-60 k$ in capacitors, switches and coil. Add a D2 fill, a
calibrated He-3 or activation neutron counter, and a filtered-diode X-ray Te diagnostic (foil-ratio method). Measure
Te(t) and the neutron yield against the fill pressure. The model predicts that the ions lose their energy to the electrons within about
τ_eq ≈ 11 µs at 7e22 m⁻³, and that yield per joule of plasma energy is not improved by a colder initial Te. Many
university pulsed-power labs already own such a bank. Rough cost of a campaign: 10-20 k$ in diagnostics.

## What this result says about wall C3

At bench scale, "Te << Ti held by a short pulse" is not a radiation saving. Cold electrons drain the ions through
Coulomb exchange about 100 times faster than they would radiate. The pulse ends with the energy in the electrons,
or lost by transport, not in fusion. The only regimes where bremsstrahlung itself matters for D-D are Ti ≳ 50 keV
at n·τ_E ≳ 1e21. There, the optimum Te is close to Ti (research/invent/rejected/c3-compact.md rows 1-2), and
synchrotron in a 1 m magnet is 10-14 times the fusion power (row 2).
