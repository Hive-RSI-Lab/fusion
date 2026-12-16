# c1-held-resonant-beam: the exact cost of holding a beam at its cross-section peak, with every drag channel recovered

Wall C1 (ion collisional relaxation, Rider's bound). Kind: concept. Fuel to build: D-He3 (He-3 bought from the
tritium-decay stockpile, the only stated source; a bench device burns micrograms per day). p-B11 and D-D are shown;
D-T is a physics reference row only.

**Label: fails.** Nominal Q_eng 0.173 (pessimistic 0.0863, optimistic 0.413), Q_sci 0.105 (0.009 / 0.298).
With the copper coil and bench plant made free, the best ceiling is 0.785 (optimistic D-He3).

Run: `.envs/sys/bin/python research/invent/c1-held-resonant-beam/model.py` (about 8 s). Every number below is printed by that run.

## 1. Mechanism

Rider's bound, in its tightest form, describes one mono-energetic beam held at the energy where the fusion
cross-section peaks. Something re-accelerates the beam (an RF bucket, induction or electrostatic re-acceleration)
exactly as fast as Coulomb drag slows it. That beam fuses against a target plasma. The ratio of fusion power to
the power needed to hold the beam is

    R(E) = n_t sigma(E) v E_f / (dE/dt)

This is the best any non-thermal ion distribution can do, because every other distribution spends part of its
time away from the peak. The concept removes the three gaps the classic argument leaves open:

1. **Ion-ion only.** The electrons are made hot, up to relativistic, so the beam drags mostly on target ions. The
   electron drag is computed from the Maxwell-Juettner f_e(0), which drags less than the Te^1.5 law predicts
   (g_rel 0.72 at 100 keV, 0.15 at 1 MeV).
2. **The beam heats its own electrons.** The beam's drag on electrons is what holds Te. Bremsstrahlung (with the
   e-e term), synchrotron radiation and an electron end loss all draw on it, and any shortfall is charged to
   external heating.
3. **Energy recycling.** Each drag channel ends in its own converter: target-ion outflow, electron outflow, the
   fusion products, and radiation into a small ORC. So the cost of holding the beam is
   (1 - eta_rec) x P_drag, not P_drag. This is the "recycle the relaxed energy" loophole, reduced to one number.

Geometry: a plasma 0.15 m in radius and 0.6 m long, in a copper solenoid 1.0 m long (size 1.0 m).

## 2. Physics chain (numbers from the run)

1. **Check the cross-sections.** The model's own Bosch-Hale sigma(E), averaged over a Maxwellian, agrees with
   `physics.sigv_bh` to within 3 % (ratio 0.968 to 1.005, D-He3 and D-T at 10-100 keV).
2. **Ion-only Rider ratio R_ii** at n_e 1e20 and Te 100 keV:

   | beam on target | max R_ii | at E_beam (lab) |
   |---|---|---|
   | D on T (reference) | 5.111 | 134 keV |
   | D on D | 0.818 | 4000 keV (grid edge, the fit limit; still rising slowly) |
   | D on He-3 | 0.831 | 514 keV |
   | p on B-11 | 3.316 | 3895 keV (the 3.5 MeV CM resonance) |

   p-B11 has the loosest ion-only bound, because the energy transferred to a heavy B-11 nucleus is small. r2's
   §4.7 cap (G 0.41 at lnL 10) counts the 90-degree momentum-transfer cross-section 8 pi b0^2 lnL, not the energy
   loss, which is why it is smaller. Angular scattering moves a held beam out of its bucket without draining its
   energy; the model charges that as k_sc x P_bi (step 5).
3. **Electron drag at the R_ii optimum.** P_be/P_bi for D-He3 is 2.405 / 0.198 / 0.061 / 0.007 / 0.000 at
   Te 10 / 50 / 100 / 300 / 1000 keV. For p-B11 it is 196 / 16.2 / 5.0 / 0.593 / 0.034. So D-He3 is ion-only
   above about 50 keV, but p-B11 needs Te of about 300 keV to 1 MeV before its 3.3 is usable.
4. **Hot electrons cost confinement.** The electron end loss 1.5 n_e Te / tau_e grows with Te. With
   tau_e = 10 ms (nominal), the optimiser chooses Te 6 keV for D-He3, where electron drag is about 7 times ion
   drag (P_be 1728 kW vs P_bi 250.5 kW). The tau_e scan (§4 of the output, other inputs nominal) gives these
   D-He3 results:

   | tau_e | best Q_sci | Te | Q_eng |
   |---|---|---|---|
   | 1e-3 s | 0.030 | 2 keV | 0.274 |
   | 1e-2 s | 0.105 | 6 keV | 0.173 |
   | 1e-1 s | 0.262 | 15 keV | 0.099 |
   | 1 s | 0.430 | 37 keV | 0.053 |
   | 10 s | 0.479 | 42 keV | 0.076 |
   | infinite | 0.491 | 48 keV | 0.064 |

   For p-B11 the same scan gives a Q_sci of 0.009 rising to 0.318. Even with perfect electron confinement, Q_sci
   is capped near R_ii / (1 + k_sc) = 0.831 / 1.5 = 0.55, less bremsstrahlung and synchrotron. Q_eng falls as
   tau_e rises, because at short tau_e a large externally heated electron flow passes through the end converter
   (eta_rf x eta_e = 0.3 per pass), and that pass-through pulls the ratio toward 0.3. Q_eng never reaches 1 at
   any tau_e.
5. **Ledger at the nominal point, D-He3.** E_beam 483 keV (E_cm 290), Te 6 keV, n_b/n_t 1.0,
   n_e 1.72e20 m^-3, B 3.96 T, lnL_ii 22.9. Per device: P_fus 220.9 kW, P_bi 250.5, P_be 1728, P_sc 125.3,
   P_abs 2103 kW. Gross electric 1312 kW (1198 direct); recirculating 7591 kW: copper coil 3903 kW, RF drive
   3506 kW, coil cooling 117.1, plant-fraction cooling 48.98, coolant pumps 11.26, bench 3.2 kW. **Q_eng 0.173.**
6. **What the bar needs.** With the coil and bench plant free, Q_eng = eta_rec x eta_rf x (1 + Q_sci). Q_eng = 1
   therefore needs eta_rec x eta_rf >= 1/(1 + Q_sci): 0.991 / 0.905 / 0.770 at the pessimistic / nominal /
   optimistic D-He3 points. Uniform recovery of 0.95 at eta_rf 0.80 still gives only 0.840.
7. **Second law.** The drag heat sits at Te 6.1 keV. The Carnot loss for recovering it against a 300 K sink is
   T0/Te = 4.26e-6. Rider's cost is therefore not a thermodynamic floor: it is set by how well real converters
   (beam re-acceleration, ion and electron direct converters) work, and those are 0.5-0.8 [extrapolated], not
   0.99.

## 3. Inputs

| input | value (pess / nom / opt) | source | tag |
|---|---|---|---|
| sigma D-He3, D-T, D-D | Bosch-Hale fit | Bosch & Hale, Nucl. Fusion 32 (1992) 611, Table IV; checked against physics.sigv_bh within 3 % | measured |
| sigma p-B11 | S-factor fit | physics.sigma_pb, arXiv:2601.00241 | measured |
| ion-ion drag | 4 pi (e^2/4 pi eps0)^2 Zb^2 Zt^2 n_t lnL/(m_t v) | Spitzer 1962, *Physics of Fully Ionized Gases* ch. 5; NRL Plasma Formulary 2019 | measured |
| electron drag | 2E/tau_s, tau_s = 6.27e8 A Te^1.5/(Z^2 n_e lnL) | Stix, Plasma Phys. 14 (1972) 367 | measured |
| relativistic f_e(0) correction g_rel | 0.96 to 0.15 at 10 keV to 1 MeV | Juettner 1911; Trubnikov 1965 Rev. Plasma Phys. 1; Braams & Karney, Phys. Fluids B 1 (1989) 1355 | extrapolated |
| lnL_ii | Debye / max(b_classical, b_quantum), about 23 | standard | measured |
| bremsstrahlung | Rider fit with e-e | physics.brems_rider (Rider 1995 PoP 2, 1853) | measured |
| synchrotron | Albajar fit, R 0.5 m stand-in | Albajar et al., Nucl. Fusion 41 (2001) 665, used outside its fit | extrapolated |
| wall reflectivity Rw | 0.6 / 0.8 / 0.95 | | invented |
| electron confinement tau_e | 1e-3 / 1e-2 / 1e-1 s | mirror-class bench device | invented |
| scatter-out refill k_sc (x P_bi) | 1.0 / 0.5 / 0.2 | | invented |
| beta | 0.3 / 0.5 / 0.8 | | invented |
| B_max (copper) | 2 / 4 / 6 T | | invented |
| beam drive efficiency eta_rf (wall to beam) | 0.4 / 0.6 / 0.8 | RF/induction linac class | extrapolated |
| fusion-product direct conversion eta_p | 0.3 / 0.5 / 0.7 | Moir & Barr, Nucl. Fusion 13 (1973) 35 class | extrapolated |
| target-ion and beam-scatter converter eta_i | 0.4 / 0.6 / 0.8 | same | extrapolated |
| electron end-loss converter eta_e | 0.3 / 0.5 / 0.7 | | invented |
| small ORC eta_th | 0.05 / 0.10 / 0.15 | Quoilin et al., Renew. Sust. Energy Rev. 22 (2013) 168 | measured |
| copper coil | rho 2.0e-8 ohm m, fill 0.8, 0.10 m build, 1.0 m long | CRC Handbook (rho); fill invented | measured / invented |
| coil cooling water | 3 % of coil heat | | invented |
| bench plant | turbo+scroll 1.5, controls 0.5, supply idle 1.0, gas 0.2 kW | vendor-class figures, as in c3-electron-lag-pinch | invented |
| geometry | a 0.15 m, L 0.6 m | | invented |

The ledger is `common/ledger.py` with `Assumptions(P_site_ref=0.0)`, so the power-plant site load is removed and
the bench plant is listed explicitly. The ledger's own plant fractions (cooling 4.35 % and pumps 1 % of thermal
power) are kept, which counts some cooling twice; that is small and conservative.

## 4. Ledger result

| point | fuel | Q_sci | Q_eng | ceiling (coil, bench free) |
|---|---|---|---|---|
| pessimistic | D-He3 | 0.009 | 0.0863 | 0.134 |
| nominal | D-He3 | 0.105 | 0.173 | 0.368 |
| optimistic | D-He3 | 0.298 | 0.413 | 0.785 |
| nominal | p-B11 | 0.032 | 0.127 | 0.338 |
| optimistic | p-B11 | 0.132 | 0.222 | 0.667 |
| nominal | D-D | 0.002 | 0.0336 | 0.325 |
| optimistic | D-T (reference) | 2.450 | 0.886 | 1.040 |

The dominant loads are the copper coil (3903 kW nominal; 8401 kW at 5.81 T optimistic) and the beam/RF drive
(3506 kW nominal). Behind the drive sits the electron channel: electron drag, P_be 1728 kW out of P_abs 2103 kW,
feeds the electron end loss.

## 5. Sensitivity

No single assumption lifts the device above the bar. Even the coil-free ceiling stays below 1 unless
eta_rec x eta_rf >= 1/(1 + Q_sci) (0.905 nominal). The single most important input is electron energy
confinement tau_e. It sets Te, and Te decides whether drag is ion-only. Perfect confinement still caps D-He3 at
Q_sci 0.491. The physics reference shows the same thing: D-T, with R_ii 5.1, reaches a coil-free ceiling of only
1.040 at the optimistic point.

## 6. Decisive uncertainty

Whether the two recovery efficiencies, beam re-acceleration from the wall (eta_rf) and ion and electron outflow
back to the grid (eta_i, eta_e), can both exceed about 0.95 at the same time on MeV-scale beams. No converter of
either kind has been shown above about 0.6-0.8. The second law allows 0.99999, so this is an engineering limit,
not a physical one.

## 7. Cheapest experiment

The bar depends on the product eta_rf x eta_rec, not on fusion. The cheapest test is a bench round trip:

- A 30-100 keV H+ beam from an existing ion implanter or a university accelerator lab.
- The beam crosses a thin gas or plasma target, then a multi-stage electrostatic decelerator collects the
  beam-plus-target-ion outflow, and the recovered current drives the same supply.
- Measured: wall-plug-to-wall-plug round-trip efficiency.

Rough cost: 20-50 kUSD for the decelerator stages and diagnostics on a borrowed beamline. A measured round-trip
efficiency below 0.9 kills the class at any Q_sci below 0.1. The ITER-NBI and TMX-U direct-recovery literature
already points to 0.6-0.7.
