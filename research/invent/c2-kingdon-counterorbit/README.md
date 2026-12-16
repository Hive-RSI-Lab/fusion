# C2: Kingdon counter-orbit store (grid-free, one thin cathode wire, head-on ion orbits)

**Label: fails.** Q_eng = 1.5e-7 at the nominal point (pessimistic 1.1e-6, optimistic 4.0e-3). Each is the
fusion-off floor. The optimistic floor is 104 W of field-emission current that the supply pays for and the
ORC partly recovers as heat. Q_sci = 6.9e-8 at the nominal point (2.5e-11 pessimistic, 4.3e-5 optimistic).
In perfect vacuum, Coulomb scattering into the wire caps Q_sci at 4.8e-4 at the nominal point. With no
secondaries and no co-rotating spread the cap is 0.11 at 400 keV. The trap's space-charge limit holds
P_fus to 4e-10 W in a 0.3 m device.

Kind: concept. Fuel: D-D. Size: 0.3 m (wire length; chamber diameter 0.2 m).

## Mechanism

This removes the grid altogether. A Kingdon trap is a thin wire at -Phi on the axis of a grounded cylinder.
It holds positive ions on orbits round the wire, and no electrode crosses their path. The wire is the only
sink. An ion reaches it only if its angular momentum about the axis drops below about m v r_w, which is a
small loss cone in L when r_w is much smaller than the orbit radius. The new step is to inject two
populations with opposite angular momentum (two tangential ion guns, one aimed each way round). The two
populations meet head-on twice per orbit at E_cm = 2 E_ion, which maximises sigma_DD per stored ion. As far
as I know nobody has proposed a counter-rotating D-D Kingdon store. Electron Orbitrons (positive wire) and
single-sense ion Kingdon traps for spectroscopy exist; Kingdon 1923, Phys. Rev. 21, 408.

## Physics chain (nominal: Phi = 100 kV, r_w = 2 mm, R = 0.1 m, L = 0.3 m)

1. **Field at the wire.** E_s = Phi / (r_w ln(R/r_w)) = 12.8 MV/m. With a field-enhancement factor beta = 50
   at surface protrusions (0.64 GV/m local), Fowler-Nordheim emission is 2.6e-36 A, which is negligible.
   A thinner wire enlarges the loss-cone log, but the emission grows steeply: 0.11 W at 0.5 mm, 0.59 MW at
   0.25 mm. The optimistic point (0.5 mm, 200 kV, 75.5 MV/m, beta 30) emits 0.52 mA, which is 104 W.
2. **Space-charge cap.** The ions must not cancel the wire's line charge 2 pi eps0 Phi / ln(R/r_w). Allowing
   them f_sc = 0.3 of it gives N_l = 2.66e12 per metre, a mean density of 1.13e14 m^-3, and 8.0e11 stored
   ions. This cap is fixed by electrostatics. Fusion power per metre scales as Phi^2 / R^2. The size scan
   gives 1.3e-9 W/m at R = 0.1 m and 1.3e-7 W/m at R = 1 cm, where field emission is already 20 GW.
3. **Head-on fusion.** E_ion = kappa Phi = 50 keV on the orbit, and sigma_DD(100 keV CM) = 7.0e-30 m^2.
   Each ion takes part in 1.7e-9 reactions per second.
4. **Losses.**
   - (a) Coulomb deflection. Off the counter-rotating partners it is 6.4e-6 per second, scaled to the lab
     frame for equal masses. Off same-sense partners it is 6.4e-5 per second: relative speed f_s v with
     f_s = 0.2 raises the rate by 2/f_s. Dividing by the loss-cone factor ln(r_orbit/r_w) = 3.2 gives
     tau_coul = 4.5e4 s.
   - (b) Residual-gas charge exchange at 1e-8 Pa gives tau_cx = 6.6 s. At this pressure it dominates by 7000x.
   - (c) Gas ionisation, 0.08 per second per ion: each event creates a slow ion that falls to the wire and an
     electron that falls to the wall.
   - Each loss costs the supply e Phi (1 + gamma) for an ion that lands on the wire (gamma = 2 secondaries
     per ion leave the cathode across the full gap). A charge exchange or ionisation costs
     e Phi (1 + gamma (1 - kappa)).
5. **Q_sci** = (fusion power per ion) / (loss power per ion) = 6.9e-8. With perfect vacuum the ceiling is
   0.5 nu_fus tau_coul E_fus / (e Phi (1 + gamma)) = 4.8e-4. That ceiling does not depend on density: both
   rates scale as n.
6. **Ledger.** P_fus = 4.0e-10 W. The ion, secondary and gas loss is 5.9 mW. Recirculating power is 1.95 kW,
   all of it balance of plant.

| point | Phi kV | r_w mm | p Pa | gamma | n m^-3 | tau_coul s | tau_cx s | P_fus W | Q_sci | Coulomb ceiling | Q_eng |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pessimistic | 50 | 1.0 | 1e-6 | 3 | 1.6e13 | 5.2e4 | 0.046 | 1.7e-12 | 2.46e-11 | 2.38e-5 | 1.05e-6 |
| nominal | 100 | 2.0 | 1e-8 | 2 | 1.13e14 | 4.5e4 | 6.6 | 4.0e-10 | 6.87e-8 | 4.79e-4 | 1.52e-7 |
| optimistic | 200 | 0.5 | 1e-10 | 1 | 2.78e14 | 2.2e5 | 1759 | 6.9e-9 | 4.31e-5 | 1.17e-2 | 4.05e-3 |

Coulomb ceiling against ion energy, with f_s = 1, gamma = 0 and perfect vacuum (the most generous case):

| E_ion keV | 25 | 50 | 100 | 200 | 400 |
|---|---|---|---|---|---|
| Q_sci ceiling | 1.2e-3 | 5.3e-3 | 1.7e-2 | 4.7e-2 | 0.11 |

This is the Rider and Nevins result for a non-thermal electrostatic ion store, rewritten for the Kingdon
geometry: ions scatter faster than they fuse (Rider 1995, Phys. Plasmas 2, 1853; Nevins 1995, Phys.
Plasmas 2, 3804). The loss cone in angular momentum gains only the log factor, about 3.

## Inputs

| input | value | source | tag |
|---|---|---|---|
| D-D cross-section | Bosch-Hale S-factor | Bosch & Hale 1992, Nucl. Fusion 32, 611, Table IV | [measured] (fit) |
| Coulomb 90-degree rate | n e^4 lnL / (4 pi eps0^2 m^2 v^3) per partner population, lnL = 20 | NRL Plasma Formulary (2019), collision rates; factor-2 normalisation uncertainty | [extrapolated] |
| loss-cone factor | ln(r_orbit / r_w) | analogue of the mirror loss-cone log; no Kingdon-trap Fokker-Planck result exists for this | [extrapolated] |
| co-rotating relative speed f_s | 0.1 / 0.2 / 0.5 of v | energy and angle spread of the injected beam | [invented] |
| space-charge fraction f_sc | 0.1 / 0.3 / 0.5 | must be below 1 for the well to survive; ion Kingdon traps run well below this | [invented] |
| cloud area | 3/4 of pi R^2; orbit radius R/2 | geometry | [invented] |
| D+ + D2 charge exchange | Barnett curve | Barnett 1990, ORNL-6086, read to +-30 % | [extrapolated] |
| D+ + D2 ionisation | 1.5e-16 cm^2 | Rudd et al. 1983, Phys. Rev. A 28, 3244 (H+ + H2), +-50 % | [extrapolated] |
| Fowler-Nordheim | J = 1.54e-6 E^2/W exp(-6.83e9 W^1.5/E), W = 4.5 eV, beta 100 / 50 / 30 | Latham 1995, High Voltage Vacuum Insulation, ch. 5; beta 30 to 100 is typical for unconditioned electrodes | [measured] (law), beta [extrapolated] |
| secondary electrons per ion, gamma | 3 / 2 / 1 | Baragiola 1993, NIM B 78, 223 (kinetic emission 1 to 5 for 50 to 200 keV ions on metals) | [extrapolated] |
| residual pressure | 1e-6 / 1e-8 / 1e-10 Pa | 1e-8 Pa needs a baked UHV system; 1e-10 Pa is the best bench practice | [extrapolated] |
| HV supply efficiency | 0.85 | commercial switch-mode HV supplies | [extrapolated] |
| heat to electric | 0.03 / 0.05 / 0.08 | small ORC or Stirling; Quoilin et al. 2013, Renew. Sust. Energy Rev. 22, 168 | [extrapolated] |
| ion pump + turbo | 0.6 kW | UHV pump set with backing pump | [extrapolated] |
| chiller and bake-out (average) | 0.5 kW | 1 to 2 kW of bake heaters at a low duty cycle | [extrapolated] |
| controls, DAQ | 0.5 kW | bench PC, gauges, counter | [extrapolated] |
| RF ion source | 0.2 kW | small RF D+ source with extraction | [extrapolated] |
| HV supply idle, gas handling | 0.1 kW, 0.05 kW | standby figures | [extrapolated] |

## Ledger and the dominant load

At nominal, the 1.95 kW bench balance of plant is the whole recirculating load. The HV supply delivers 6.9 mW,
and fusion gives 4e-10 W. Gross output is 3.0e-7 kW, all of it loss heat passed through the ORC.
Q_eng = 1.5e-7. At the optimistic point, field emission (123 W at the supply) is the largest load the
mechanism itself creates. Only the pumps, chiller, controls and ion source are larger. Fusion is 7e-11 of the gross.

## Sensitivity

- The bar is out of reach in every direction. Q_eng needs P_fus of about 2 kW. The space-charge cap gives
  P_fus/L of about 1.3e-9 W/m x (0.1 m / R)^2 at 100 kV. Even at R = 1 cm that is 1e-7 W/m, and field
  emission there is 20 GW.
- Q_sci at nominal is limited by residual-gas charge exchange. A 100x better vacuum takes it to the Coulomb
  ceiling of 4.8e-4. Removing the co-rotating spread (f_s = 1) and the secondaries (gamma = 0) gives 5.3e-3.
  Going to 400 keV ions gives 0.11. That is still below 1, and Q_eng stays at the floor because of the power
  cap.
- The single largest uncertainty in the ceiling is the loss-cone factor, ln(r_orbit/r_w), about 3. Even if
  the true factor were 10x larger, the 400 keV ceiling would reach about 1 but the power would still be 1e-8 W.

## Decisive uncertainty

How fast do counter-rotating ion populations in a Kingdon field diffuse in angular momentum into the wire,
compared with the simple log-factor estimate? This sets the Q_sci ceiling. It cannot rescue Q_eng, which is
fixed by the space-charge power cap (P_fus of order 1e-9 W at bench scale).

## Cheapest experiment

Build a Kingdon trap from a baked 0.2 m stainless tube, a 2 mm tungsten wire on a 30 kV feedthrough and two
tangential ion guns with an ion pump. A university ion-trap lab could do it for about CAD 15 000 to 25 000.
Run it with H+ or He+ at 10 to 30 kV. Measure the stored-ion lifetime against density from the wire current
after the injectors are switched off, then compare the single-sense and counter-rotating fills. The
prediction is that the lifetime is set by the vacuum (tau_cx) above 1e-8 Pa. At lower pressure it should
follow 1/n with a slope within x3 of the log-factor Coulomb rate. A slope 30x slower than predicted would be
the only result worth following up.

## Physical laws

None are evaded. The ions form a non-neutral plasma held by a static field, so they are not a thermal plasma
being sorted. Scattering toward thermal equilibrium is exactly the loss channel modelled. The beam
populations relax, as Rider requires. The cost of keeping them non-thermal is the e Phi (1 + gamma) paid for
every ion that relaxes into the loss cone, and it is in the ledger.
