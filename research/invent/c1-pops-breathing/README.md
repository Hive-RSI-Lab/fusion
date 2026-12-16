# c1-pops-breathing: a collision-proof breathing ion cloud in a uniform electron sphere

Wall C1 (ion collisional relaxation, Rider's bound). Kind: concept. Fuel: D-D.

**Label: fails.** Q_sci 1.1e-9 nominal (2.76e-9 pessimistic, 1.26e-9 optimistic). Q_eng 1.95e-7 nominal
(8.27e-8 pessimistic, 4.33e-8 optimistic). Fusion power is picowatts to nanowatts.

Run: `.envs/sys/bin/python research/invent/c1-pops-breathing/model.py` (under 1 s). Every number below is printed by that run.

## 1. Mechanism and why it is a real loophole

Rider's bound charges the power needed to stop ion-ion collisions from relaxing a non-thermal distribution.
There is one ion state that collisions do not relax at all. In an exactly harmonic, isotropic well, a cloud can
**breathe**: it contracts to a hot, dense core and expands to a cold halo, at twice the trap frequency, and it
stays a local Maxwellian the whole time. This breathing mode is an exact solution of the Boltzmann equation
*with* collisions, so it is undamped (Boltzmann 1876; Guery-Odelin, Phys. Rev. A 66 (2002) 033613 for trapped
gases). A uniform-density electron sphere makes exactly such a well, and the POPS concept uses it
(Barnes & Nebel, Phys. Plasmas 5 (1998) 2498; Park et al., Phys. Rev. Lett. 95 (2005) 015003). The ions fuse
at the hot core twice per period, and the cycle costs no Rider relaxation power.

This loophole does not break detailed balance or the second law: the ions *are* thermal at every instant. What
it costs is set by the things that make the well, which the model charges in full:

1. **The electrons are a drag medium.** Their density sets the well. Ion energy lost to them uses the full
   Chandrasekhar formula at any v/v_te.
2. **The well is harmonic only while the ion charge is small.** At peak compression the ion density must stay
   below eps_sc x n_e, otherwise the core field is no longer linear in r. n_e itself is capped at f_B times
   the Brillouin density, eps0 B^2/(2 m_e). So compression raises the ion *temperature*, but never the ion
   density above the electron density.
3. **Residual anharmonicity** (ion space charge, the electron Debye edge) damps breathing at
   eps_anh x nu_ii. **Tail evaporation** over the well edge runs at nu_ii eta e^-eta / sqrt 2
   (Ketterle & van Druten 1996).
4. **The electrons' temperature is self-consistent.** Ion drag heats them and cyclotron radiation cools them,
   with tau_c = 3 pi eps0 m_e^3 c^3/(e^4 B^2), about 2.6 s at 1 T. Holding them hotter is charged as extra
   heating.
5. The magnet, the RF breathing drive and the bench plant.

Geometry: cells of radius a (2.5-13 mm) packed into 0.1 m^3 of bore inside a magnet about 1 m across
(size 1.0 m). At the nominal point the magnet is an NdFeB 1 T Halbach array with no power draw; the optimistic
point uses a 3 T copper solenoid.

## 2. Physics chain (nominal point)

1. B 1.0 T gives n_Brillouin 4.86e18 m^-3. With f_B 0.1, n_e is 4.86e17 m^-3.
2. A core temperature of 50 keV with a well-to-core ratio eta of 5 needs a 250 kV well. The sphere radius is
   then a = 13.06 mm, with Debye length/a 0.002, so the well is harmonic.
3. The ions breathe at 5.96e7 Hz between a halo of rms 0.316 a and a core of rms 137.7 um (C 30).
4. Harmonicity (eps_sc 0.1) caps the peak ion density at 4.86e16 m^-3, giving N_i 2e6 per cell.
5. <sigma v>_DD at 50 keV is 2.12e-23 m^3/s. Averaged over the breathing cycle (density ~ sigma^-3, local
   T ~ sigma^-2) it is 0.0125 of the peak. Per cell, P_fus is 2.66e-15 W.
6. Electron drag. The mean ion kinetic energy over a cycle is (3/4) T_c (1 + 1/C^2) = 37.5 keV. The electrons
   settle at Te 8.55 eV, where ion drag equals cyclotron cooling, so the ions move at about the electron
   thermal speed, close to maximum drag. P_e is 2.41e-6 W per cell, 100 % of P_abs. **Q_sci 1.1e-9.**
7. Ion-only ceiling, with the electrons made free: P_fus/(P_anh + P_ev) = 1.28e-4. The ion-ion collision rate,
   about 3e-3 /s, does not change during breathing (n/T^1.5 is constant when n ~ sigma^-3 and T ~ sigma^-2),
   but the fusion rate per ion is far lower still. Q_sci = 1 from the ions alone would need anharmonicity
   eps_anh of about 1.9e-5 (1.1e-5 optimistic), with no evaporation. That is an electron sphere uniform to
   about 1e-5 while carrying a 10 % ion load.
8. Array: 1.68e3 cells in 0.03 m^3 give P_fus 4.47e-12 W. The ledger is the 2.1 kW bench plant against
   4.09e-7 kW gross: **Q_eng 1.95e-7.**

## 3. Scans (the inputs that matter)

- **Hotter electrons** (held hot, with the extra heat against cyclotron cooling charged; optimistic point):
  Q_sci is 1.38e-9 at 1 eV, 4.16e-10 at 10 eV, 4.16e-11 at 100 eV, 4.16e-12 at 1 keV and 4.16e-13 at 10 keV.
  Hot electrons do remove the drag (its share of P_abs falls to 1.8e-8 at 10 keV), but the power to hold them
  hot against cyclotron emission grows faster. At 1 eV the electrons would need active cooling, which is not
  free either.
- **Ion load eps_sc:** Q_sci is 1.38e-10 / 4.62e-10 / 1.26e-9 / 5.54e-9 at 0.03 / 0.1 / 0.3 / 1.0. At 1.0
  the well is no longer harmonic.
- **Magnetic field:** Q_sci is nearly independent of B (1.07e-9 at 0.5 T to 1.32e-9 at 30 T), because both
  the fusion density and the drag scale with n_e ~ B^2. Fusion power per m^3 of cells rises as B^4
  (1.49e-10 W/m^3 at 1 T, 1.21e-4 at 30 T), still far below a watt.

## 4. Inputs

| input | value (pess / nom / opt) | source | tag |
|---|---|---|---|
| D-D reactivity | Bosch-Hale | physics.sigv_bh; Bosch & Hale, Nucl. Fusion 32 (1992) 611 | measured |
| undamped breathing mode in a harmonic well | exact | Boltzmann 1876; Guery-Odelin, PRA 66 (2002) 033613 | measured (neutral gases) |
| POPS concept | | Barnes & Nebel, PoP 5 (1998) 2498; Park et al., PRL 95 (2005) 015003 | extrapolated |
| Brillouin limit | eps0 B^2/(2 m_e) | Davidson 2001, *Physics of Nonneutral Plasmas* | measured |
| fraction of Brillouin f_B | 0.05 / 0.1 / 0.5 | Penning traps reach 0.01-0.1 routinely (Dubin & O'Neil, RMP 71 (1999) 87) | extrapolated |
| ion/electron charge at core eps_sc | 0.05 / 0.1 / 0.3 | | invented |
| anharmonic damping factor eps_anh | 0.3 / 0.1 / 0.03 | | invented |
| compression C = r_halo/r_core | 10 / 30 / 100 | | invented |
| core temperature T_c | 30 / 50 / 70 keV | | invented |
| well depth / T_c (eta) | 4 / 5 / 6 | | invented |
| evaporation rate | nu_ii eta e^-eta / sqrt 2 | Ketterle & van Druten, Adv. At. Mol. Opt. Phys. 37 (1996) 181 | extrapolated |
| ion-ion collision time | 2.09e7 T^1.5 A^0.5/(n lnL) s, lnL 20 | NRL Plasma Formulary 2019 | measured |
| ion-electron drag | Chandrasekhar form, any v/v_te | Chandrasekhar 1943; NRL Plasma Formulary 2019 | measured |
| electron cyclotron cooling | tau_c = 3 pi eps0 m_e^3 c^3/(e^4 B^2) | Jackson 1999, *Classical Electrodynamics* ch. 14 (Larmor) | measured |
| breathing drive efficiency eta_rf | 0.3 / 0.5 / 0.7 | | invented |
| small ORC eta_th | 0.05 / 0.10 / 0.15 | Quoilin et al., RSER 22 (2013) 168 | measured |
| magnet | NdFeB 1 T, 0 W / same / 3 T copper | copper model from c1-held-resonant-beam | measured / invented |
| cell packing in bore | 0.2 / 0.3 / 0.5 of 0.1 m^3 | | invented |
| bench plant | UHV pumps 1.0, controls 0.5, drive idle 0.5, gas 0.1 kW | vendor-class | invented |

## 5. Ledger result and dominant load

| point | Q_sci | Q_eng | P_fus (array) | dominant recirculating load |
|---|---|---|---|---|
| pessimistic | 2.76e-9 | 8.27e-8 | 9.49e-12 W | bench plant 2.1 kW |
| nominal | 1.1e-9 | 1.95e-7 | 4.47e-12 W | bench plant 2.1 kW |
| optimistic | 1.26e-9 | 4.33e-8 | 1.33e-9 W | 3 T copper coil 3581 kW |

Inside the plasma, electron drag takes 100 % of P_abs at all three points.

## 6. Sensitivity

No single assumption comes within six orders of magnitude of the bar. Removing the electrons entirely (an
assumption no well-maker allows) still leaves Q_sci at 1.28e-4 to 1.95e-4, set by anharmonic damping at
eps_anh 0.03-0.1. The background that makes the well harmonic is the same population that drags on the ions,
and harmonicity caps the ion density below the electron density. Together these are the result: the breathing
loophole beats ion-ion relaxation, but not the electrons it needs.

## 7. Decisive uncertainty

How uniform (how harmonic) a non-neutral electron sphere can be made while it carries an ion load. The ion-only
ceiling needs eps_anh below about 1e-5. Park et al. (2005) showed that POPS oscillations exist; no measurement
of their damping anywhere near the 1e-5 level is known to this proposer (literature not checked for this point).

## 8. Cheapest experiment

The question is the breathing quality factor of an ion cloud in an electron-sphere well, not fusion.

- Set-up: an existing Penning-Malmberg trap, of the kind held by university non-neutral plasma groups, loaded
  with an electron spheroid near 0.1 Brillouin, plus a pulse of H2+ or D+ ions at a few hundred eV.
- Measurement: the decay of the breathing (2 omega) signal on a sector electrode, which gives Q = omega/gamma
  against the ion-ion collision rate.
- Cost: about 10-30 kUSD on borrowed time.

Breathing that decays faster than about 1e-5 of the ion collision rate keeps the ion-only ceiling below 1, and
the electron-drag number above already rules out net gain.
