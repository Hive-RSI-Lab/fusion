# Critique: c1-pops-breathing (wall C1, refuter's report)

Run: `.envs/sys/bin/python research/invent/c1-pops-breathing/refute.py` (a few seconds). It imports the proposer's
`model.py` unchanged. All numbers below come from that run.

**Verdict: killed, and a law is broken in the geometry chosen.** The proposer is right that the concept fails,
but the reason given is too kind. The proposer sets the electron density by the Brillouin limit of a magnetised
(Penning) trap. Inside a magnetised electron plasma there is no axial ion well at all. Without an axial well the
isotropic 3-D harmonic well disappears, and the undamped breathing mode goes with it. The ions leave along B in
about one axial transit.

| | proposer Q_sci / Q_eng | corrected Q_sci (Penning) | corrected Q_eng, fusion-attributable | Q_sci, unmagnetised IEC version |
|---|---|---|---|---|
| pessimistic | 2.76e-9 / 8.27e-8 | 2.1e-15 | 2.6e-17 | 5.6e-22 |
| **nominal** | 1.1e-9 / 1.95e-7 | **3.0e-15** | **9e-17** | 6.9e-23 |
| optimistic | 1.26e-9 / 4.33e-8 | 2.3e-14 | 5.3e-17 | 7.0e-23 |

With the ion loss charged, the ledger reads Q_eng 0.013 / 0.029 / 0.0023. The no-fusion run gives the same three
numbers to every printed digit. All of it is the drive power turned into heat and converted at eta_th (flaw P5).
The count of cells packed into the bore sets it, and fusion plays no part. The fusion-attributable Q_eng is
therefore the figure to compare with 1, and it is about 1e-16.

## Flaws, each with its effect

**P1. There is no axial well inside a magnetised electron plasma. This is fatal, and it breaks the premise.**

- *Why.* Along B the electrons are Boltzmann. If their density is uniform, the potential is constant along every
  field line, so E_z = 0 throughout the plasma. For the uniform rigid rotor,
  -e phi + m_e w_r (W_e - w_r) r^2 / 2 = const (Dubin & O'Neil, Rev. Mod. Phys. 71 (1999) 87, sec. II).
  An axial field applied from outside cannot change this. The proposer's own run gives lambda_D / a = 0.002, so
  the electrons screen any such field within 1/w_pe, about 3e-11 s, which is much faster than the breathing.
- *What the ions see.* A 2-D radial well w_r^2 = w_pi^2 / 2 (4.6e8 rad/s at nominal) and zero axial restoring
  force. Outside the plasma the trap quadrupole pushes ions toward the end electrodes, and those are biased
  negative to hold the electrons. This is why antihydrogen traps need nested wells to hold positive and negative
  species together (Gabrielse et al., Phys. Lett. A 129 (1988) 38).
- *Why breathing fails.* The Boltzmann / Guery-Odelin undamped breathing mode needs an isotropic 3-D harmonic
  well, and that does not exist here.
- *Effect.* Each ion is lost once per axial transit 2a / v_i, which is 14 ns at nominal. Replacing the ions costs
  0.87 W per cell, against the proposer's 2.4e-6 W. Q_sci falls from 1.1e-9 to 3.0e-15. This is generous: the
  fusion rate is kept at the proposer's value, although without axial compression the peak density gains C^2,
  not C^3.

**P2. The unmagnetised version, the original POPS, is worse.**

- *Setting.* Barnes & Nebel (Phys. Plasmas 5 (1998) 2498) and the Park et al. observation (Phys. Rev. Lett. 95
  (2005) 015003) are gridded IEC devices with injected electrons, not Penning traps. A web check confirms this:
  Park et al. drove resonant ion oscillation in an IEC virtual cathode. They did not measure an undamped
  breathing quality factor. Space-charge neutralisation is still the open issue (Evstatiev et al., Phys.
  Plasmas 14 (2007) 042701). So "Park et al. uses it" refers to a different machine from the one modelled.
- *Cost.* With no B there is no Brillouin cap and no cyclotron cooling. The electrons that make the well cross
  the grid, though, and are lost at (1 - T_g) per pass, each carrying about e Phi. Take T_g = 0.90 / 0.95 / 0.98
  [extrapolated; Miley & Murali 2014, IEC Fusion, Springer, ch. 2]. At the proposer's n_e and a, the injection
  loss is 1.4e7 to 4.9e7 W per cell.
- *Effect.* Q_sci is 7e-23 at nominal, even with electron drag removed. Q_sci scales as n_e^0.5 at fixed well
  depth, so reaching Q_sci 1 would need n_e of about 1e62 m^-3.

**P3. The Larmor anisotropy is second-order, and moot after P1.** Suppose an axial well equal to w0 could be
made. In the frame rotating at w_ci / 2, the radial frequency is then sqrt(w0^2 + w_ci^2 / 4). The anisotropy
delta is 2.0e-3 at nominal, so the axial and radial breathing dephase after about 78 breathing periods (0.65 us).
That is 9 orders of magnitude sooner than the ion-ion time (341 s). The proposer's eps_anh of 0.1 [invented]
describes collisional damping. It does not describe this collisionless dephasing, and the dephasing destroys the
3-D compression on its own.

**P4. Electrode fields exceed vacuum insulation.**

- *Field.* The surface of a uniform sphere sits 2 Phi above infinity. At nominal that is 500 kV across a gap of
  order a = 13 mm, or 38 MV/m. At optimistic it is 840 kV across a = 2.5 mm, or 333 MV/m.
- *Limit.* The practical cm-gap limit is about 10 MV/m (Latham 1995, High Voltage Vacuum Insulation). At that
  limit each cell needs a 50 mm gap (84 mm optimistic), but the cell pitch is 26 mm (5 mm). The packed array is
  impossible as drawn. An array of 1.7e3 to 3.9e5 independent 0.25-0.42 MV traps is not a bench device in any case.

**P5. Ledger artefact.** Once the real absorbed power is charged, the ledger converts it to heat and then to
electricity at eta_th 0.1. That makes Q_eng about eta_th x eta_rf, divided down by the 2.1 kW bench plant, with
no fusion at all: 0.029 at nominal, identical to the no-fusion run. A number of this kind must never be read as
gain.

**P6. A label slip in the README, with no effect on Q.** It quotes 5.96e7 Hz as "breathing". That figure is the
ion trap frequency w0 / 2pi. Breathing runs at 2 w0, which is 1.19e8 Hz.

**Checked and correct.** The fusion integral 1/2 N n_pk / 2^1.5 <sv>, the cycle-average factor, the use of
Chandrasekhar drag at any v / v_te, the Brillouin density, the cyclotron cooling time and the NRL tau_i are all
right as coded. The proposer's own electron-drag kill (Q_sci 1e-9) stands on its own terms. P1 and P2 make it a
geometry kill, not only an efficiency kill.

## Corrected numbers

- Nominal: Q_sci 3.0e-15. Q_eng fusion-attributable 9e-17 (ledger 0.029, all of it non-fusion recirculation).
- Range: Q_sci 2e-15 to 2e-14 (Penning) or about 1e-22 (IEC). Q_eng fusion part 3e-17 to 9e-17.

## Decisive uncertainty

None is left at the level of gain. The physics question the concept raises is whether any trap can give ions an
isotropic 3-D harmonic well made by a uniform electron cloud while also confining those electrons cheaply. A
magnetised trap gives no axial well (Boltzmann electrons along B). A gridded trap loses the electrons to the
grid at about e Phi each. No third option is known.

## Cheapest experiment

None is needed for the kill. Anyone who wants to check P1 directly can do it with an existing Penning-Malmberg
electron plasma: load a small pulse of H+ into the electron column and watch the ion end-loss signal on the end
electrodes. The prediction is ion loss within a few axial transits, with no 2 w0 breathing signal. This costs
about a day of beam time on an existing machine.

## Deeper simulation

None. The concept is killed.
