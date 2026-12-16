# C1 (ion collisional relaxation, Rider's bound): mechanisms that do not reach the bar

Bar: whole-plant Q_eng > 1 for a device about 1 m or smaller, built for D-D or aneutronic fuel.

Numbers come from `.envs/sys/bin/python research/invent/rejected/c1_compact_calcs.py` (about 5 s). The script
imports the held-beam model in research/invent/c1-held-resonant-beam/model.py. That model provides:
- Bosch-Hale cross-sections (Bosch & Hale, Nucl. Fusion 32 (1992) 611, Table IV), checked against the kit;
- the p-B11 S-factor of arXiv:2601.00241;
- ion drag in Bethe/Spitzer form (Spitzer 1962, ch. 5; NRL Formulary p. 31);
- electron drag from Stix, Plasma Phys. 14 (1972) 367, with a Maxwell-Juttner correction;
- copper-coil power for a long solenoid.

Bremsstrahlung is the Rider form in research/invent/common/physics.py. Rider's bound itself is from Rider,
Phys. Plasmas 2 (1995) 1853 and 4 (1997) 1039. Citations marked UNVERIFIED were given from memory and not
reopened this round.

**The wall's three delivered mechanisms all fail.**
- research/invent/c1-held-resonant-beam (D-He3, Q_eng 0.173, range 0.0863-0.413): a beam held at the resonance
  by an RF bucket, with every drag channel recovered. The ion-only Rider ratio is below 1 for D-D (0.818) and
  D-He3 (0.831) and 3.3 for p-B11 at 3.9 MeV. Q_eng = 1 needs a round-trip recovery efficiency (re-acceleration
  times outflow conversion) of 0.77-0.99.
- research/invent/c1-pops-breathing (D-D, Q_eng 2e-7): a collisionless breathing mode in a harmonic electron well
  is undamped, but the well's ion density limit gives P_fus of picowatts.
- research/invent/c1-velocity-matched-channeling (p-B11 multiplier): letting the 2.9 MeV alphas drive the
  matching 0.6-0.7 MeV proton beam is capped at 1/(1 − Q_sci). It lowers Q_eng (0.1266 to 0.1265 nominal),
  because the alpha power already makes electricity in the direct converter.

The common lesson: Rider's bound is not a second-law floor. At Te 6 keV the Carnot loss of the drag heat is
4.26e-6 (research/invent/c1-held-resonant-beam, step 7). What binds is that every drag watt passes through a
real converter and a real driver. Every route that removes the electrons (rows 1-2) loses density by 10³-10⁵.

## Rejected mechanisms

| # | Mechanism | Calculation | Ruling-out number | Sources |
|---|---|---|---|---|
| 1 | **Electron-free holding** (pure-ion non-neutral plasma, Migma-type self-colliding orbits, unneutralised colliding beams). Removes electron drag, the largest Rider term, so only ion-ion relaxation is left. | A non-neutral plasma in field B is limited to the Brillouin density n ≤ ε0B²/(2m_i). Take the best case: half beam and half target at the resonance (p-B11 E_cm 600 keV, D-He3 290 keV), in the held-beam volume of 0.042 m³, with the held-beam copper solenoid. | p-B11: n_max 1.06e16 at 2 T and 9.53e16 at 6 T, giving P_fus 2.0 mW and 0.165 W against coil power of 995 kW and 8952 kW. P_fus/P_coil is 2e-9 and 1.8e-8. D-He3: 0.47 mW and 38 mW, ratio 4.7e-10 to 4.3e-9. Adding electrons to pass the limit brings back electron drag, which is the c1-held-resonant-beam case. | Davidson, *Physics of Nonneutral Plasmas* (1990) ch. 3 (Brillouin limit, UNVERIFIED chapter); Maglich, Migma concept (UNVERIFIED); held-beam coil model |
| 2 | **Electrostatic orbital trap / turning-point recycling** (Avalanche-type Orbitron, Kingdon orbitrap, IEC with ideal grids). Ions keep their energy at the turning points, so in principle only Coulomb scattering costs energy. | Space-charge limit: the ion charge in the trap cannot exceed the applied potential, n ≈ ε0V/(e r²). Fusion uses the resonance-energy σv. The ion-only Rider ratio comes from c1-held-resonant-beam. r2 computed the fusion energy per ion energy against 90° Coulomb scattering. | 100 kV, r 5 cm: n 2.2e15, P_fus 1.1 µW (p-B11) and 0.10 µW (D-D). 1 MV, r 10 cm: n 5.5e15, P_fus 55 µW (p-B11) and 4.9 µW (D-D). Both are 10⁷-10⁹ below a 1 kW supply idle. Even with unlimited density, the ion-only ratio is 0.818 (D-D), 0.831 (D-He3) and 3.3 (p-B11 at 3.9 MeV). r2 finds G = 0.20-0.82 and a required recirculation efficiency of 0.63-0.91. Ions also thermalise out of a well on the ion-ion time (Nevins 1995). | research/novel/r2/hot-ion-dhe3/README.md (Orbitron/IEC row); Nevins, Phys. Plasmas 2 (1995) 3804 (UNVERIFIED); Avalanche Orbitron APS DPP 2024 abstract (no performance numbers) |
| 3 | **Colliding beams neutralised by co-moving electrons**. Each beam carries electrons at its own velocity (energy me/mi × E_b, a few hundred eV), so its own electrons cause no drag. | The counter-beam crosses those electrons at the full relative speed, which is Bethe stopping on cold free electrons (ln Λ 10) plus ion-ion drag (ln Λ 20). R = n_t σv E_f / (dE/dt), at n_t 1e20 (R is independent of n). | D-He3 at E_cm 290 keV (v_rel 6.8e6 m/s): electron drag is 1370 times ion drag, R = 7.4e-4. p-B11 at 600 keV: 2010 times, R = 5.2e-4. Cold electrons at the full relative velocity are the worst case for Rider's ratio, since drag goes as 1/m. | Bethe stopping (Jackson, *Classical Electrodynamics* 3rd ed. eq. 13.44, UNVERIFIED number); held-beam σ |
| 4 | **Lower the Coulomb log by density**, so there are fewer small-angle scatterings per fusion. R_ii scales as 1/ln Λ, so going from 21 to 5 would be ×4. | Scan n_e for the p-B11 held beam (E_b 661 keV, Te 25 keV) until ln Λ_ii, with the Debye length set by electrons, falls. | ln Λ_ii 10 needs n_e 8.1e31 m⁻³: 124 times the electron density of solid boron, pressure 3.2e17 Pa at Te 25 keV. At 1e33 m⁻³ (1540 times solid, 4e18 Pa) ln Λ is still 8.7. This is ICF-class compression, not a bench device, and at that density bremsstrahlung and electron degeneracy (E_F 0.7-3.7 keV) take over. | NRL Formulary (ln Λ); held-beam lnlam_ii |
| 5 | **Spin-polarised D-He3** (σ × 1.5) on the held beam. | Rerun the c1-held-resonant-beam nominal point with σ × 1.5. The polariser, the He-3 supply and depolarisation are not charged. | Q_sci 0.105 to 0.158; Q_eng 0.173 to 0.181. The coil and RF loads do not depend on σ. The bar needs ×5.5 in Q_eng. | Kulsrud et al., PRL 49 (1982) 1248 (UNVERIFIED); held-beam model |
| 6 | **Beam on a solid deuterated-metal target with electron screening** (U_e about 300 eV in metals). Ion-only stopping is impossible in a solid, so the hope is a larger σ. | Screening factor exp(½√(E_G/E)·U_e/E) with the D-D Gamow energy E_G = 986 keV. The thick-target fusion energy per beam energy comes from c3-compact row 3. | Enhancement 1.524 at E_cm 5 keV, 1.161 at 10 keV, 1.013 at 50 keV. Thick-target D-D yield is 1.10e-6 of the beam energy. Even with the 10 keV factor on every reaction it is 1.28e-6, about 10⁶ short. | Assenbaum, Langanke & Rolfs, Z. Phys. A 327 (1987) 461; Raiola et al., Eur. Phys. J. A 19 (2004) 283 (both UNVERIFIED); research/invent/rejected/c3-compact.md row 3 |
| 7 | **Ride the loosest point of Rider's ratio**: p-B11 at E_cm 3-4 MeV, where the ion-only ratio is 3.3. Electron drag falls below ion drag only at Te ≳ 300 keV (P_be/P_bi 0.593 at 300 keV). | At E_cm 3.6 MeV, n_e 1e20, n_b = n_t (Zeff 4.33): compare P_fus with Rider bremsstrahlung at the Te needed to tame electron drag. | P_fus/P_br is 2.66 at Te 100 keV (where P_be/P_bi is still 5.0), 0.846 at 300 keV and 0.104 at 1 MeV. Where electron drag is tamed, bremsstrahlung alone exceeds fusion. Synchrotron and electron confinement come on top (c3-compact row 2 finds synchrotron 10-14 times P_fus at 1 m). | Rider bremsstrahlung (arXiv:2601.00241); research/invent/c1-held-resonant-beam step 3 |
| 8 | **Hot-electron POPS** (heat the well electrons to cut drag on the breathing ions). | c1-pops-breathing Te-forced scan, nominal 1 T cell. | Q_sci falls from 1.38e-9 (Te 1 eV) to 4.16e-13 at 10 keV. Electron heating costs more than the drag it removes, because the drag on slow ions is in the x << 1 regime, and the hot electrons must be held against cyclotron and end loss. | research/invent/c1-pops-breathing |
| 9 | **Laser-driven p-B11 "avalanche"** (secondary protons knocked on by alphas add to the beam-target yield, an orbiting-ion analogue without a trap). | r2: the multiplier over thick-target yield needed for Q_eng = 1, against the published estimate. | It needs 1.75e4 to 3.5e5 times thick-target yield, k ≥ 0.99994. The published avalanche factor is about 1.01. The best verified shot is 7.5e8 α/J, 3.2e4 times short. | research/novel/r2/hot-ion-dhe3/README.md (laser p-B11 row); Belloni et al., arXiv:2012.14533 |
| 10 | **Velocity-matched alpha channeling into a held beam as a stand-alone driver** (no wall-plug holding). | Self-sustained holding needs f_ch(1 − eps_par) ≥ 1/Q_sci. The best held p-B11 beam in c1-held-resonant-beam has Q_sci 0.445. | It needs 2.25 > 1, above the Gardner free-energy ceiling (f_ch ≤ 1). | research/invent/c1-velocity-matched-channeling; Gardner, Phys. Fluids 6 (1963) 839 |
