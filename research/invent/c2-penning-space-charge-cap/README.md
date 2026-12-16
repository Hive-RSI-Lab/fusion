# C2: Penning-trap electron virtual cathode with POPS ions, and its Brillouin power cap

**Label: fails.** Q_eng = 3.6e-3 at the nominal point (pessimistic 2.2e-2, optimistic 2.1e-8). All three are
fusion-off floors: electron-loss heat goes through a small ORC. Q_sci = 2.0e-13 at nominal (6.1e-17
pessimistic, 3.8e-5 optimistic). The electron cloud that replaces the grid has an exact cap: the Brillouin
limit n_e <= eps0 B^2 / (2 m_e) fixes the smallest cloud for a given well depth. Fusion power then depends
only on the well depth and B. It is about 2.9e-8 W at 30 kV and 1 T, and 5.6e-4 W at 300 kV and 10 T, even
with POPS compression of 10. A bench device needs about 25 kW.

Kind: concept. Fuel: D-D. Size: 0.3 m (solenoid length; the electron sphere is 5 to 50 mm across).

## Mechanism

The physical cathode grid is replaced by a cloud of trapped electrons. An axial field B confines them
radially, and end electrodes at -Phi confine them along the axis (a Penning trap). In a uniform spherical
electron cloud the potential is a harmonic well of depth Phi = e n_e a^2 / (6 eps0). Deuterons in that well
oscillate through the centre without ever meeting an electrode, so there is no grid to hit and nothing to
melt. Ions in a harmonic well can also be driven in a periodically oscillating plasma sphere (POPS), in which
the whole Maxwellian cloud breathes in and out in phase and compresses at the centre on every period.
References: Nebel & Barnes 1998, Fusion Technol. 34, 28; Park et al. 2005, Phys. Rev. Lett. 95, 015003.
The electron spherical focus in a Penning trap has been observed: Mitchell, Schauer & Barnes 1997, Phys. Rev.
Lett. 78, 58 (the Los Alamos Penning Fusion Experiment). The new part here is the cap. Written in terms of
Brillouin density, the scaling gives a fusion power that depends only on (Phi, B). That rules out the whole
family at bench scale, whatever the size.

## Physics chain (nominal: Phi = 30 kV, B = 0.3 T copper solenoid, n_e = 0.2 n_Brillouin)

1. **Electron cloud.** n_B = eps0 B^2 / (2 m_e) = 4.37e17 m^-3. At f_B = 0.2, n_e = 8.7e16 m^-3. Then
   a = sqrt(6 eps0 Phi / (e n_e)) = 10.7 mm, holding 4.4e11 electrons. The smallest radius allowed is
   a_min = 1.43 mm x (1 T / B) at 30 kV.
2. **Ions.** With T_i = Phi/4 = 7.5 keV, the ions form a Gaussian of radius a/sqrt(4) = 5.3 mm. Their peak
   density is held to f_core = 0.5 n_e = 4.4e16 m^-3 (more ions fill in the well), which is 3.7e10 ions.
   <sigma v>_DD(7.5 keV) = 5.8e-25 m^3/s (Bosch-Hale).
3. **Fusion.** P_fus = 0.5 C <sigma v> E_DD x integral of n_i^2 dV = 2.9e-10 W, with POPS factor C = 3. At
   fixed fractions n proportional to Phi/a^2, so P_fus ~ Phi^2 sigma v / a. The smallest a is the Brillouin
   radius, which is proportional to sqrt(Phi)/B. So the cap is P_fus,max ~ Phi^1.5 <sigma v>(Phi/x) B. The
   model gives d ln P / d ln Phi = 3.8 (including the reactivity) and d ln P / d ln B = 1.00.
4. **Electron loss.** The electrons are hot, T_e about 0.3 Phi = 9 keV. Bohm diffusion
   (D = T_e/(16 e B), tau = a^2/(4D)) gives 1.5e-8 s. Classical e-i transport gives 50 s. At nominal I take
   100 x Bohm = 1.5e-6 s. Each lost electron is replaced from the cathode at -Phi, so the electron loss is
   N_e e Phi / tau_e = 1.41 kW.
5. **Ion losses.** tau_ii = 22 s. Pastukhov escape over a well with Phi/T = 4 takes 4.2e3 s, a loss of
   5.2e-8 W. Charge exchange on residual gas at 1e-7 Pa costs 2.6e-4 W (counted as 3 T_i per event).
   Bremsstrahlung is 5.3e-9 W.
6. **Q_sci** = 2.9e-10 / 1.41e3 = 2.0e-13. If the electrons cost nothing, Q_sci would be 1.1e-6, limited by
   charge exchange.
7. **Ledger.** The 0.3 T copper solenoid draws 15.8 kW. The electron supply draws 1.66 kW at the wall
   socket, and the balance of plant 2.1 kW. Q_eng = 3.6e-3, all of it electron heat recycled through the ORC.

| point | Phi kV | B T | f_B | a mm | C | tau_e s | electron loss W | P_fus W | Q_sci | Q_sci if electrons free | magnet kW | Q_eng |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pessimistic | 20 | 0.1 Cu | 0.05 | 52.2 | 1 | 1.8e-7 (Bohm) | 2.56e4 | 1.6e-12 | 6.1e-17 | 3.5e-11 | 1.76 | 2.19e-2 |
| nominal | 30 | 0.3 Cu | 0.2 | 10.7 | 3 | 1.5e-6 (100 Bohm) | 1.41e3 | 2.9e-10 | 2.0e-13 | 1.1e-6 | 15.8 | 3.61e-3 |
| optimistic | 50 | 0.5 NdFeB | 0.5 | 5.2 | 10 | 5.5 (classical) | 5.3e-4 | 2.0e-8 | 3.8e-5 | 5.7e-3 | 0 | 2.06e-8 |

At the pessimistic and nominal points, Q_eng is higher than at the optimistic point. That is only because
more electron-loss heat is being recycled. Fusion contributes 0 and 2e-13 of the gross respectively.

## The Brillouin cap (f_B = 1, f_core = 1, Phi/T_i = 4, POPS C = 10, printed by model.py)

| B T | Phi 30 kV | Phi 100 kV | Phi 300 kV |
|---|---|---|---|
| 0.1 | 2.9e-9 W (a 14.3 mm) | 2.2e-7 W | 5.6e-6 W |
| 0.5 | 1.4e-8 W | 1.1e-6 W | 2.8e-5 W |
| 1.0 | 2.9e-8 W (a 1.43 mm) | 2.2e-6 W | 5.6e-5 W |
| 3.0 | 8.6e-8 W | 6.7e-6 W | 1.7e-4 W |
| 10.0 | 2.9e-7 W (a 0.14 mm) | 2.2e-5 W | 5.6e-4 W (a 0.45 mm) |

Q_eng = 1 on a 2 kW bench balance of plant with eta_th = 0.08 needs P_fus of about 25 kW. The best entry is
4.5e7 below that, and the electrons there must be held at full Brillouin density at 10 T. No pure electron
plasma has done that.

## Inputs

| input | value | source | tag |
|---|---|---|---|
| D-D reactivity | Bosch-Hale <sigma v>, both branches | Bosch & Hale 1992, Nucl. Fusion 32, 611 (common/physics.py) | [measured] (fit) |
| well depth of a uniform sphere | Phi = e n_e a^2 / (6 eps0) | Gauss's law | [measured] (law) |
| Brillouin limit | n_B = eps0 B^2 / (2 m_e) | Davidson 2001, Physics of Nonneutral Plasmas, ch. 3; Dubin & O'Neil 1999, Rev. Mod. Phys. 71, 87 | [measured] (law) |
| Brillouin fraction f_B | 0.05 / 0.2 / 0.5 | pure electron plasmas in Penning-Malmberg traps usually run at f_B of 0.01 to 0.1 (Dubin & O'Neil 1999) | [extrapolated] |
| Phi / T_i | 3 / 4 / 5 | must exceed about 3 for Pastukhov confinement; higher lowers <sigma v> | [invented] |
| peak ion / electron density f_core | 0.2 / 0.5 / 0.8 | must stay below 1, or the ions cancel the well | [invented] |
| POPS compression C | 1 / 3 / 10 | Nebel & Barnes 1998, Fusion Technol. 34, 28 (theory); observed oscillation but no measured compression of n^2 at these values, Park et al. 2005, PRL 95, 015003 | [invented] |
| electron temperature | 0.3 Phi | electrons injected from the end cathode reach about e Phi at the centre | [invented] |
| electron confinement | Bohm D = T/(16 e B) up to classical rho_e^2 / tau_ei, tau = a^2/(4D) | Bohm 1949; NRL Plasma Formulary (2019) tau_e = 3.44e5 T^1.5 / (n lnL) | [extrapolated], choice of multiple [invented] |
| ion collision time | NRL tau_i = 2.09e7 T^1.5 mu^0.5 / (n lnL), lnL = 20 | NRL Plasma Formulary (2019) | [measured] |
| Pastukhov loss time | tau_ii (sqrt(pi)/2) x e^x | Pastukhov 1974, Nucl. Fusion 14, 3 (leading order) | [extrapolated] |
| energy per escaping ion | Phi + T_i | upper bound | [invented] |
| D+ + D2 charge exchange | Barnett curve at 1.5 T_i | Barnett 1990, ORNL-6086, +-30 % | [extrapolated] |
| energy per charge exchange | 3 T_i (fast neutral lost, new ion reheated) | accounting | [invented] |
| bremsstrahlung | Rider form | common/physics.py brems_rider (arXiv:2601.00241 Eq. 10) | [measured] (law) |
| copper solenoid | r 0.15 m, length 0.3 m, wall 0.05 m, fill 0.7, rho 1.72e-8 ohm m | finite-solenoid centre field B = mu0 NI / sqrt(L^2 + 4 r^2) | [measured] (law), geometry [invented] |
| NdFeB magnet at 0.5 T | 0 W | ring or Halbach permanent magnets give 0.3 to 1 T in a 10 mm bore (commercial) | [extrapolated] |
| HV and electron-gun supply efficiency | 0.85 | switch-mode supplies | [extrapolated] |
| heat to electric | 0.03 / 0.05 / 0.08 | small ORC or Stirling; Quoilin et al. 2013, Renew. Sust. Energy Rev. 22, 168 | [extrapolated] |
| bench balance of plant | turbo 0.8, chiller and bake 0.5, controls 0.5, supply idle 0.15, filament 0.1, gas 0.05 kW | bench UHV practice | [extrapolated] |

## Ledger and the dominant load

- Nominal: the copper solenoid (15.8 kW) dominates, followed by the electron supply (1.66 kW) and the bench
  balance of plant (2.1 kW). Recirculation is 19.7 kW against a gross of 7.1e-2 kW.
- Pessimistic: Bohm electron loss of 25.6 kW is the largest load (30.1 kW at the socket).
- Optimistic: classical electrons and a permanent magnet. The 2.1 kW bench balance of plant is the whole
  load, and P_fus = 2e-8 W.

## Sensitivity

- No single assumption reaches the bar. The fusion power is capped before any loss channel is counted. Even
  with every fraction at 1 (f_B = 1, f_core = 1), C = 10, 300 kV and 10 T, P_fus is 5.6e-4 W.
- Q_sci depends on the electron confinement. Moving from 100 x Bohm to classical lengthens the electron
  lifetime by 3.3e7 at the nominal geometry (1.5e-6 s to 50 s). The electron loss falls to about 4e-5 W, so
  Q_sci rises from 2e-13 to about 1e-6, where charge exchange takes over as the limit.
- Even if the electrons cost nothing, Q_sci is at most 5.7e-3 at the optimistic point (limited by charge
  exchange at 1e-9 Pa). With a perfect vacuum it would reach 2.05e-8 / (1.66e-7 + 4.6e-8) = 0.1, limited by
  Pastukhov ion loss and bremsstrahlung. P_fus would still be 2e-8 W.

## Decisive uncertainty

How close to the Brillouin limit can an electron cloud deep enough for fusion (tens of kV) be held while hot
ions sit inside it? Every factor in the cap is at most linear in f_B and f_core. Even at f_B = 1 the bench
power is 1e7 to 1e10 short, so this uncertainty decides Q_sci but cannot decide Q_eng.

## Cheapest experiment

Re-run the Penning Fusion Experiment measurement with the existing hardware of a university non-neutral
plasma lab: a Penning-Malmberg trap with a 1 T magnet and a phosphor-screen density diagnostic. Inject a
10 kV electron beam, measure n_e/n_B and the electron loss current against B, then add a D2 puff. The cost
is a few weeks of beam time, about CAD 10 000 in consumables and staff. A measured f_B above 0.3 at
Phi > 10 kV, with an electron lifetime above 1 ms, would move the Q_sci estimate. Nothing would move Q_eng.

## Physical laws

None are evaded. The well comes from Gauss's law, and its depth is paid for by electrons that drift out and
must be replaced at e Phi each. That cost is in the ledger. The Brillouin limit is the condition for radial
force balance of a rigid-rotor non-neutral plasma, which is exact. POPS is a coherent oscillation of a
Maxwellian in a harmonic well and does not sort a thermal plasma. Its compression factor is the one
[invented] number that has not been measured.
