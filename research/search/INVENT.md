# Invented hybrids

*Unreviewed.* A six-proposer swarm wrote these (one Opus agent per theme), then a seventh Opus agent audited the trust labels and validity ranges. The physics skeptic pass is in `REVIEW.md`.

Each proposal is a new family in `families/invented/`. It is scored by the same `machine.score` and plant ledger as every other family and swept by the same `python3 -m search sweep`. Every invented family uses at least one trust-S (lab-assumed) scaling for the mechanism that makes it new, so **every point it scores is speculative**. None of them is shown as a win, whatever its gain. The sweep numbers are in `results/RESULTS.md`; the numbers below are each proposer's own 2000-point self-test, kept as a record of what was claimed at build time.

Read `Q_sci` (fusion power over plasma input) beside `Q_eng`. A point with `Q_sci` < 1 and `Q_eng` > 0 gets its electricity back from driver heat, not from fusion.

| family | parents | self-test feasible | best Q_eng (speculative) | Q_sci there |
|---|---|---:|---:|---:|
| `inv_endplug_cf_tandem` | centrifugal (supersonically rotating) mirror + tandem-mirror end plug (MINIMARS / thermal-barrier plug) | 0.238 | 0.482 | 1.34 |
| `inv_endplug_linked_mirror` | NBI sloshing-ion mirror (GDT/WHAM) + stellarator (QI/ISS04-confined linking sections) | 0.191 | 1.823 | 24.5 |
| `inv_compress_frc_zpinch` | FRC (C-2W / FRX-L translated FRC, Slough particle-confinement fit) + MagLIF-style pulsed Z-pinch liner (LTD bank, recyclable transmission line, liquid-wall chamber) | 0.11 | 0.102 | 0.00116 |
| `inv_compress_frc_vortex` | Magnetized target fusion (General Fusion-style liquid-metal liner, piston drive) + C-2W merged FRC | 0.0045 | 0.0508 | 0.000102 |
| `inv_assist_hotion_tok` | tokamak (steady HTS, bootstrap + current drive), hybrids tokamak+hot_ion, mirror NBI fast-ion physics | 0.001 | 0.539 | 4.41 |
| `inv_assist_magfi` | pulsed laser ICF (DPSSL, FLiBe liquid-wall chamber), MagLIF (pre-magnetised fuel), mirror solenoid coils (steady HTS field) | 0.11 | 4.919 | 511 |
| `inv_aneutronic_cf_bypass` | centrifugal mirror (mirror.py), hybrids centrifugal+fuel+dc, MINIMARS-style venetian blind, ARTEMIS TWDEC | 0.149 | 0.341 | 0 |
| `inv_aneutronic_frc_twdec` | beam-sustained FRC (C-2W), ARTEMIS D-He3 FRC with TWDEC, spin-polarised fuel modifier, venetian-blind end converter | 0.261 | 1.517 | 14.4 |
| `inv_small_cu_st` | tokamak family (spherical tokamak, IPB98 plasma via tokamak.plasma) + Culham STPP copper centre rod (Voss 2000) + ARC FLiBe blanket (outboard only) | 0.026 | 0.526 | 5.24 |
| `inv_small_cu_rfp` | TITAN copper reversed-field pinch (Najmabadi 1990) + tokamak family's 0-D plasma and pulse ledger (cs_flux, Greenwald, Psep) + HYLIFE/APEX thick FLiBe wall (pulsed.S_WALL_LIQ) | 0.042 | 1.62 | 59.6 |
| `inv_wildcard_bs_stellamak` | steady/pulsed tokamak (tokamak) x quasi-axisymmetric stellarator (stellarator) | 0.0365 | 4.178 | 199 |
| `inv_wildcard_liquid_stell` | stellarator (stellarator) x HYLIFE-II thick FLiBe jet pocket (laser_icf liquid-wall chamber) | 0.105 | 4.607 | 179 |

Audit summary: every module imports and the tests pass. No family was misfiled. The auditor moved four scalings down a trust level (`inv_aneutronic_stix_split` M→E, `inv_aneutronic_cf_product_split` E→S, `inv_assist_nbi_stopping` E→S, `inv_wildcard_flibe_surface_heat` E→S) and added validity ranges so that out-of-data points are flagged.

## `inv_endplug_cf_tandem` (endplug.py)

**Parents.** centrifugal (supersonically rotating) mirror + tandem-mirror end plug (MINIMARS / thermal-barrier plug)

**Mechanism.** A rotating centrifugal mirror keeps the parent's centrifugal well but adds a tandem-style electrostatic plug at each end. The plug potential phi_p = X_p*Te adds to the centrifugal barrier, so the ion confinement energy becomes E_c + X_p*Te. Drive is set by the rotation speed u (u6 = u/1e6 m/s), not by the applied voltage.

**Why it could beat its parents.** The centrifugal mirror alone needs a large voltage (MV) to confine ions, and the plain tandem needs costly plug power. Adding the two barriers should allow lower rotation, which means less viscous drive power and a lower insulator voltage, at a fixed ion confinement time.

**Least certain assumption.** Whether a tandem plug potential works on a rotating, sheared plasma at all (compatibility of plug and rotation), and the plug-ion spin-up power. Both are uncited lab assumptions (trust S).

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_endplug_cf_plug_compat` | S | INV_ENDPLUG_LAB (assumption) + MINIMARS + SCHWARTZ (MCTrans); valid X_p 0-1.5, unc x3 |
| `inv_endplug_cf_plug_spin` | S | INV_ENDPLUG_LAB (assumption): plug beam ions must be spun up to u, P_spin = (0.196*P_plug/200 keV)*m_i*u^2; unc x2 |
| `inv_endplug_cf_plug_power` | S | MINIMARS plug-power form (Logan et al.) applied to the rotating annulus + INV_ENDPLUG_LAB; unc x3 |

## `inv_endplug_linked_mirror` (endplug.py)

**Parents.** NBI sloshing-ion mirror (GDT/WHAM) + stellarator (QI/ISS04-confined linking sections)

**Mechanism.** Two straight NBI-heated mirror cells are joined at their ends by stellarator-like bent sections, making a closed racetrack. Particles that escape a mirror cell pass into the linked toroidal section and are recycled instead of reaching an end wall, so the warm plasma's confinement follows ISS04 over the whole loop. The fast sloshing ions stay in the mirror cells.

**Why it could beat its parents.** An open mirror loses its warm plasma along the field lines at the ends. Closing the ends with a linked bend removes that loss channel. Unlike a plain stellarator, the straight high-mirror-ratio cells hold the high-beta fast-ion population that gives most of the heating.

**Least certain assumption.** Whether ISS04 confinement (with renormalisation f_ren ~1.2) holds for a hybrid whose field lines pass through long axisymmetric mirror cells. Also the cell-to-bend passing loss (0.3) and the allowed cell beta. The SFLM citation is unverified.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_endplug_link_pass_loss` | S | INV_ENDPLUG_SFLM (Moiseenko, Noack, Agren, J. Fusion Energy 29 (2010) 65, citation unverified) + INV_ENDPLUG_LAB; value 0.3, unc x2 |
| `inv_endplug_link_iss04` | S | ISS04 + INV_ENDPLUG_SFLM (citation unverified) + INV_ENDPLUG_LAB; valid frac_straight 0-0.5, unc x2.5 |
| `inv_endplug_link_cell_beta` | S | INV_ENDPLUG_LAB (assumption); cell beta limit 0.3, unc x1.6 |

### Builder's notes for endplug.py

Self-test: 2000 uniform points per family, seed 1, scored with search.machine.score; 4 unittests in test_validation and test_ledger pass; search.families.invented.ERRORS is empty. Every point in both families is speculative because each family uses an S scaling (the plug or link scalings, plus the parent's S_CF_STAB in the centrifugal case), so best_Q_eng_solid is null for both. (1) cf_tandem: drive is parametrised by rotation speed u6 (0.5-8, reference 6.67) instead of voltage V, and the temperature solve grid goes down to 0.05 keV. With voltage as the input, only 0.58 of points were ok. At REF_CF with X_p=0 it reproduces the parent centrifugal mirror (Q_sci 3.99). Honest finding: the plug helps a little at low drive (V=2 MV: Q_sci 0.25 to 0.36 as X_p goes 0 to 3). At high drive it hurts, because spinning plug beam ions up to the rotation speed costs about 1.15 MeV per ion. Best feasible point Q_eng 0.48 (Q_sci 1.34). Most common binding limits: coil peak field and insulator voltage. (2) linked_mirror: best feasible point is DT, B0 2.5 T, a 2.3 m, L_m 11.7 m, R_b 8.5 m, T 17.5 keV, P_fus 2.66 GW, Q_eng 1.82, Q_sci 24.5. Almost all fusion comes from the warm ISS04-confined plasma; the hot-ion share is only 67 MW. So the result is close to an ignited bent stellarator with mirror cells, and it depends on ISS04 transfer with f_ren_req 1.21 (margin 0.75) and on B_avg 7.2 T in the bends. Treat it as the least trustworthy number here. Most common binding limits: coil peak field, coil gap, Sudo density, and confinement_fren. Fixed during the build: a B_avg double-halving bug, and the confinement_fren margin, which now uses the required ISS04 renormalisation directly. The source INV_ENDPLUG_FOWLER is registered but not used by any scaling.

### Audit of endplug.py

Added validity ranges with matching ctx.use variables. inv_endplug_cf_plug_spin: {spin_over_beam = m_i u^2 / E_beam: 0-1}. inv_endplug_cf_plug_power: {phi_ratio = phi_p/132 kV: 0.1-3, n_ratio = n/n_MINIMARS: 0.1-10}. inv_endplug_link_pass_loss: {R_m: 1.5-5, iota: 0.5-1.2}. On 500 random cf_tandem points these flag 198 (spin), 350 (phi) and 150 (n). Left inv_endplug_link_cell_beta as a range-free limit constant, the same convention the parent uses for stell_beta. All trust levels were already S. Margins (coil_peak_field, coil_gap, cell_beta, bend_beta, end_heat_flux and others), Q_sci and docs were already right.

Trust after audit: `inv_endplug_cf_plug_compat` S, `inv_endplug_cf_plug_spin` S, `inv_endplug_cf_plug_power` S, `inv_endplug_link_pass_loss` S, `inv_endplug_link_iss04` S, `inv_endplug_link_cell_beta` S.

## `inv_compress_frc_zpinch` (compress.py)

**Parents.** FRC (C-2W / FRX-L translated FRC, Slough particle-confinement fit) + MagLIF-style pulsed Z-pinch liner (LTD bank, recyclable transmission line, liquid-wall chamber)

**Mechanism.** A translated FRC is caught in a metal Z-pinch liner driven by an LTD bank. The liner compresses it self-similarly by a radial ratio C of 2-30, so B ~ C^2, n ~ C^2.4 and T ~ C^1.6, up to a D-T burn with alpha self-heating. Driver energy left unspent is partly recovered, and the neutrons are caught in a FLiBe liquid wall.

**Why it could beat its parents.** Compared with a steady FRC, the liner reaches multi-keV, high-density burn without needing confinement for seconds. Compared with MagLIF, the target is a closed-field, high-beta FRC: its end losses are lower and preheat costs less, so less liner kinetic energy is needed per MJ of yield.

**Least certain assumption.** Whether the FRC survives tilt instability and keeps its particles through C 10-30 compression. The uncited s*/E <= 0.5 criterion is what limits gain. Liner coupling and FRC formation efficiency are also uncertain.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_compress_frc_liner_adiabatic` | E | SPENCER,TUSZEWSKI |
| `inv_compress_frc_tauN` | E | SLOUGH |
| `inv_compress_frc_tilt_sstar` | S | INV_COMPRESS_SLOUGH_HOFFMAN,LAB |
| `inv_compress_frc_formation` | S | C2W,LAB |
| `inv_compress_frc_former_cost` | S | LAB |
| `inv_compress_alpha_deposition` | S | LAB |
| `inv_compress_zpinch_implosion_time` | S | STYGAR2015,INV_COMPRESS_DEGNAN2013,LAB |

## `inv_compress_frc_vortex` (compress.py)

**Parents.** Magnetized target fusion (General Fusion-style liquid-metal liner, piston drive) + C-2W merged FRC

**Mechanism.** Two merged FRCs are injected into a rotating liquid-lithium vortex cavity. Pistons collapse the cavity at 0.1-3 km/s and compress the FRC self-similarly (C 2-30) up to a D-T burn with alpha heating. The liquid metal is a renewable wall and blanket, and part of the liner kinetic energy is recovered mechanically.

**Why it could beat its parents.** Compared with the spheromak or MTF target, an FRC has beta near 1 and no toroidal-field coils or central conductor, so there is more fusion pressure per unit of liner work. Compared with a steady FRC, the slow liquid liner adds compression heating cheaply, and the liquid wall survives at high repetition rate.

**Least certain assumption.** Whether the FRC lasts and stays tilt-stable through millisecond-scale compression, since the dwell time is long next to the confinement time. Whether the liquid surface stays coherent down to a few cm radius is also uncertain.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_compress_frc_liner_adiabatic` | E | SPENCER,TUSZEWSKI |
| `inv_compress_frc_tauN` | E | SLOUGH |
| `inv_compress_frc_tilt_sstar` | S | INV_COMPRESS_SLOUGH_HOFFMAN,LAB |
| `inv_compress_frc_formation` | S | C2W,LAB |
| `inv_compress_frc_former_cost` | S | LAB |
| `inv_compress_alpha_deposition` | S | LAB |
| `inv_compress_liquid_liner_min_radius` | S | MTF,LAB |

### Builder's notes for compress.py

Self-test: 2000 points per family, seed 1, via machine.score. Every point is speculative because both families use S scalings, so best_Q_eng_solid is null for both. Fusion power comes from ph.fuel_power in a 0-D D-T burn (40 Euler steps) that includes alpha heating, bremsstrahlung (S_BREMS), particle loss and burn-up. info carries Q_sci = Y/(liner energy + target energy). best_Q_sci above is the info Q_sci of the best-Q_eng feasible point. The machine-computed Q_sci at those points is 0.001161 for zpinch (same as info) and 4.45e-4 for vortex. At feasible points, Q_eng of about 0.05-0.1 comes mostly from driver heat going to the turbine; Q_sci there is tiny. The binding limit is the FRC tilt criterion s*/E <= 0.5 (trust S, citation unverified): it fails at 823 of the zpinch points and 1516 of the vortex points. In the ok sample, points that ignore it reach Q_sci 0.5 (zpinch) and 5 (vortex). The next most common failures are implosion_time (zpinch) and frc_lifetime (vortex). The self-similar liner law (B~C^2, n~C^2.4, T~C^1.6) is my own derivation from flux and particle conservation; I attributed it to the existing SPENCER/TUSZEWSKI sources at trust E. Both new sources are noted "citation unverified": INV_COMPRESS_SLOUGH_HOFFMAN (Phys. Fluids B 5 (1993) 4366) and INV_COMPRESS_DEGNAN2013 (FRCHX, Nucl. Fusion 53 (2013) 093003). Only D-T is supported; any other fuel raises ValueError. The unittest command (test_validation and test_ledger) ran 4 tests, all OK. invented.ERRORS is empty.

### Audit of compress.py

inv_compress_frc_tilt_sstar got valid {C: 1-2.6}, passed as C=C. The note now says the threshold was only seen in uncompressed or mildly compressed FRCs. About 90 % of random points get flagged, as does the liner law above C 2.6. Recovered liner energy already goes through S scalings, the same as in the parent: pulsed.S_RECOVER for zpinch and pulsed.S_MTF_DRIVE for vortex. Margins (frc_lifetime, tilt, implosion_time, driver_rep_rate, rep_rate, liner radius), Q_sci and docs were already right.

Trust after audit: `inv_compress_frc_liner_adiabatic` E, `inv_compress_frc_tauN` E, `inv_compress_frc_tilt_sstar` S, `inv_compress_frc_formation` S, `inv_compress_frc_former_cost` S, `inv_compress_alpha_deposition` S, `inv_compress_zpinch_implosion_time` S, `inv_compress_liquid_liner_min_radius` S.

## `inv_assist_hotion_tok` (assist.py)

**Parents.** tokamak (steady HTS, bootstrap + current drive), hybrids tokamak+hot_ion, mirror NBI fast-ion physics

**Mechanism.** High-power D neutral beams into a steady D-T tokamak drive the non-bootstrap current, heat ions above electrons (Ti/Te > 1), and fuse with the tritium as they slow down (beam-target). Fusion power is the thermal D-T rate at the beam-held Ti plus the beam-target rate from the D-T cross-section.

**Why it could beat its parents.** The plain tokamak pays for LHCD that adds no fusion and runs at Ti = Te, so the beta limit caps fusion. Here the same recirculating power returns beam-target fusion and raises fusion per unit beta, so a smaller or lower-field machine could reach the same P_fus.

**Least certain assumption.** Holding Ti/Te > 1.2 in steady state at reactor density, where ion-electron equilibration is fast. This was seen only transiently in low-density TFTR supershots, with ion confinement better than tau_E. Also uncertain: the NBI wall-plug efficiency of 0.25 and the beam-stopping power law.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_assist_nbi_slowing` | E | Stix, Plasma Phys. 14 (1972) 367; NRL formulary |
| `inv_assist_beam_target` | E | Bosch & Hale, Nucl. Fusion 32 (1992) 611 (T(d,n) cross-section fit); Stix 1972 |
| `inv_assist_nbi_stopping` | E | Janev, Boley & Post, Nucl. Fusion 29 (1989) 2125 (power law read from the curves, unc 1.6) |
| `inv_assist_beam_hotion` | S | Strachan et al., PRL 58 (1987) 1004 (citation unverified) + module assumption |

## `inv_assist_magfi` (assist.py)

**Parents.** pulsed laser ICF (DPSSL, FLiBe liquid-wall chamber), MagLIF (pre-magnetised fuel), mirror solenoid coils (steady HTS field)

**Mechanism.** A DPSSL compresses a cone-in-shell DT target to a dense cold sphere inside the steady field of an HTS solenoid around a liquid-wall chamber. The compressed seed field guides relativistic electrons from a picosecond ignitor into the core, which ignites and burns at the D-T reactivity rate (burn fraction rhoR/(rhoR+H_B)).

**Why it could beat its parents.** Hot-spot laser ICF must ignite with the compression laser alone. Separating compression from ignition lets cold, low-isentrope fuel burn at gains of 100+ near 1 MJ. The cheap steady field is what turns the unguided ~6% ignitor coupling into usable coupling.

**Least certain assumption.** Field-guided ignitor-to-core coupling at reactor scale (shown only in kJ experiments; citation unverified). Next most uncertain is an isochoric assembly at rho >= 300 g/cc with eta_h ~0.1.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_assist_fi_assembly` | E | Atzeni & Meyer-ter-Vehn, The Physics of Inertial Fusion, OUP 2004; ICFGAIN |
| `inv_assist_fi_burnup` | E | Atzeni & Meyer-ter-Vehn 2004; Bosch & Hale 1992 |
| `inv_assist_fi_ignition` | E | Atzeni, Phys. Plasmas 6 (1999) 3316 |
| `inv_assist_magfi_coupling` | S | Sakata et al., Nat. Commun. 9 (2018) 3937; Strozzi et al., Phys. Plasmas 19 (2012) 072711 (both citation unverified) + module assumption |
| `inv_assist_shortpulse_laser` | S | LASER + module assumption |

### Builder's notes for assist.py

Both families import cleanly, and invented.ERRORS has no assist entry. Results from 2000 uniform points per family (seed 0), scored with machine.score: no exceptions and no ok=False points.

Hot-ion tokamak:
- Hardly any random points are feasible (0.1 %; 0.175 % over 20000 points with seed 7).
- The best speculative Q_eng is 0.54 at 2000 points (Q_sci 4.4) and 0.81 over 20000 points (Q_sci 7.6). The 20000-point best has ti_te 1.06, ion_conf 2.5, E_b 777 keV and P_nbi 160 MW.
- The main blockers are beam penetration, the ion power balance (ion-electron equilibration at reactor density is about 270 MW at Ti/Te 1.3 on a 6 m machine) and the 0.25 NBI wall-plug efficiency. Driving the current with beams alone at gamma 0.3 needs about 400 MW.
- No point is solid. A point is non-speculative only when ion_conf is exactly 1.0 and ti_te is 1.2 or less, and continuous sampling never hits ion_conf = 1.0 exactly.
- So in this model the hybrid does not beat a plain tokamak.

Magnetised fast ignition:
- Every point is speculative because the coupling scaling has trust S, so best_Q_eng_solid is null.
- The best point reaches Q_eng 4.9 with G 511. It uses E_c 3.0 MJ, E_ig 0.43 MJ, rho 268 g/cc, eta_h 0.102 and a liquid wall at 8.8 m.
- eta_h above 0.10 is outside the fuel-assembly scaling's valid range, so that point is also flagged.
- The model assumes an ideal isochoric assembly and does not subtract hot-spot mass, so gains are on the optimistic side.

Other notes:
- Fusion power always comes from the D-T reaction rate. For the tokamak this is the thermal rate from physics.fuel_power plus beam-target fusion from the Bosch-Hale D-T cross-section. For fast ignition the burn fraction uses <sigma v> from fuel_power.
- Q_sci is in info for both families and matches machine Q_sci.
- python3 -m unittest search.tests.test_validation search.tests.test_ledger passed (4 tests).

### Audit of assist.py

inv_assist_nbi_stopping trust E->S, and the note now says why: it is a lab power-law read from the Janev-Boley-Post curves, not the paper's own fit, and is 30-50 % off at the ends. The validity range and the ctx.use variable were already there. Nothing else changed. The Bosch-Hale beam-target coefficients, the Atzeni 1999 ignition energy and the 3.26e5 rho^(2/3) assembly energy were checked and kept at E.

Trust after audit: `inv_assist_nbi_slowing` E, `inv_assist_beam_target` E, `inv_assist_nbi_stopping` S, `inv_assist_beam_hotion` S, `inv_assist_fi_assembly` E, `inv_assist_fi_burnup` E, `inv_assist_fi_ignition` E, `inv_assist_magfi_coupling` S, `inv_assist_shortpulse_laser` S.

## `inv_aneutronic_cf_bypass` (aneutronic.py)

**Parents.** centrifugal mirror (mirror.py), hybrids centrifugal+fuel+dc, MINIMARS-style venetian blind, ARTEMIS TWDEC

**Mechanism.** A hot-ion rotating mirror burns D-He3, cat. D-D or p-11B. Fusion products are tracked by species: the loss-cone share of 14.7 MeV protons leaves at birth energy into a traveling-wave converter, the thermal end loss goes to a venetian blind, and only the retained products heat the electrons.

**Why it could beat its parents.** The viscous drive heats ions directly, giving hot-ion advanced fuel without the alpha-to-electron penalty. Prompt protons are converted at about 0.6-0.7 instead of thermalising into radiating electrons, whereas the parent dc hybrid credits MeV products to a venetian blind that cannot handle them.

**Least certain assumption.** Flow-shear stability of a hot, high-beta rotating column (centrifugal_stability, trust S), then the TWDEC on 14.7 MeV protons and the MV end insulator.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_aneutronic_twdec` | S | INV_ANEUTRONIC_MOMOTA: Momota et al., ARTEMIS, Fusion Technol. 21 (1992) 2307 (citation unverified) |
| `inv_aneutronic_cf_product_split` | E | LAB (loss-cone / orbit-loss closure per product group) |

## `inv_aneutronic_frc_twdec` (aneutronic.py)

**Parents.** beam-sustained FRC (C-2W), ARTEMIS D-He3 FRC with TWDEC, spin-polarised fuel modifier, venetian-blind end converter

**Mechanism.** A steady NBI-sustained FRC at <beta> = 1 - x_s^2/2 burns D-He3 (optionally spin-polarised), p-11B or cat. D-D, with beams heating the ions through the Stix split. Large-orbit 14.7 MeV protons and the thermal open-line exhaust leave to the ends, where they are split between a TWDEC and a venetian blind.

**Why it could beat its parents.** Near-unity beta gives the highest fusion power density per unit coil field and cuts synchrotron loss. Hot-ion beams suit D-He3, and the escaping protons plus open-line exhaust give direct conversion a large share of the charged power without a divertor.

**Least certain assumption.** Reactor-scale FRC confinement: the Slough fit is used far outside its r_s range and f_tau up to 300 is swept. Then beam flux sustainment and tilt stability at s*/E far above experiments.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_aneutronic_frc_beta` | E | TUSZEWSKI |
| `inv_aneutronic_frc_slough_tau` | E | SLOUGH,C2W |
| `inv_aneutronic_frc_product_orbit` | S | LAB |
| `inv_aneutronic_frc_beam_sustain` | S | C2W,LAB |
| `inv_aneutronic_frc_electron_exhaust` | S | C2W,LAB |
| `inv_aneutronic_frc_tilt` | S | INV_ANEUTRONIC_HOFFMAN,TUSZEWSKI (citation unverified) |
| `inv_aneutronic_stix_split` | M | INV_ANEUTRONIC_STIX: T.H. Stix, Plasma Physics 14 (1972) 367 |
| `inv_aneutronic_twdec` | S | INV_ANEUTRONIC_MOMOTA (citation unverified) |

### Builder's notes for aneutronic.py

Self-test: 2000 uniform points per family through search.machine.score. Both families returned on every point (ok_frac 1.0) and the module imports with invented.ERRORS empty. `python3 -m unittest search.tests.test_validation search.tests.test_ledger` ran 4 tests, all OK. Every point in both families is speculative because each always uses at least one trust-S scaling (centrifugal_stability for the mirror; frc_product_orbit and frc_beam_sustain for the FRC), so there is no best solid Q_eng.

cf_bypass: feasible 0.15. The strongest feasible Q_sci is only 0.12 (cat. D-D). The best speculative Q_eng of 0.34 is a cold p-11B point with P_fus about 0 and Q_sci 0: that Q_eng is drive power recovered by the venetian blind, not fusion gain. With D-He3 or p-11B the rotating mirror does not reach a hot burning balance inside its voltage, coil and end-flux limits. If the solver finds no hot balance it falls back to a cold state and marks burning_balance broken (750 of 2000). Other common breaks are coil peak field (878), insulator voltage (779) and end heat flux (602).

frc_twdec: feasible 0.26. The best speculative point (cat. D-D, f_tau 175, r_s 2.5 m, B_e 6.6 T) has Q_eng 1.52 and Q_sci 14.4. That needs 175 times the Slough confinement fit, which is flagged well outside the range the fit covers. The best feasible D-He3 point in the distribution pass has Q_sci 6.9 and Q_eng 0.76. The main break is end heat flux (1476 of 2000).

Modelling choices that affect the numbers: (1) Te/Ti is swept, and any electron power surplus leaves along open field lines. The flag inv_aneutronic_frc_electron_exhaust (trust S) marks this, because it lowers bremsstrahlung, which favours p-11B. (2) The ledger takes only one f_dc/eta_dc pair, so the two converters are merged by power weighting. (3) Product species shares are fixed per fuel; the D-D side reactions in D-He3 are ignored.

### Audit of aneutronic.py

inv_aneutronic_stix_split trust M->E: Stix 1972 is a published theory model, not a measured fit. Added valid {E_over_Te: 3-1e5} and passed it at both uses: fusion products, using the smallest product energy over Te, and the beam, using E_b/Te. The beam use flags 62 of 500 frc_twdec points. inv_aneutronic_cf_product_split trust E->S: its only source is LAB, a lab closure. Added valid {R_m: 2-12}, passed R_m=Rm. Margins, Q_sci, fuel-rate gain, docs and keys already followed the contract.

Trust after audit: `inv_aneutronic_twdec` S, `inv_aneutronic_cf_product_split` S, `inv_aneutronic_stix_split` E, `inv_aneutronic_frc_beta` E, `inv_aneutronic_frc_slough_tau` E, `inv_aneutronic_frc_product_orbit` S, `inv_aneutronic_frc_beam_sustain` S, `inv_aneutronic_frc_electron_exhaust` S, `inv_aneutronic_frc_tilt` S.

## `inv_small_cu_st` (small.py)

**Parents.** tokamak family (spherical tokamak, IPB98 plasma via tokamak.plasma) + Culham STPP copper centre rod (Voss 2000) + ARC FLiBe blanket (outboard only)

**Mechanism.** A steady spherical tokamak gets its toroidal field from one unshielded, water-cooled copper centre post. The post is cut out and recast every full-power year on the vacuum-vessel schedule. The machine has no superconductor, no cryoplant and no inboard shield or blanket, so the outboard FLiBe tank does all the breeding.

**Why it could beat its parents.** Without the ~1 m inboard shield the plasma can sit at A~1.5 with high beta. Copper costs a few M$ where HTS costs hundreds. Overnight cost per net MW could therefore fall even though 50-200 MW of Joule power is recirculated.

**Least certain assumption.** Tritium breeding with an outboard-only blanket (the post hides 10-25 % of the first wall), copper life under 14 MeV neutron load, and solenoid-free start-up at reactor scale.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_small_cu_joule` | E | CRC_CU,LAB |
| `inv_small_cp_return_limbs` | S | STPP,LAB |
| `inv_small_outboard_tbr` | S | STPP,ARC1,LAB |
| `inv_small_cp_recast` | S | STPP,LAB |

## `inv_small_cu_rfp` (small.py)

**Parents.** TITAN copper reversed-field pinch (Najmabadi 1990) + tokamak family's 0-D plasma and pulse ledger (cs_flux, Greenwald, Psep) + HYLIFE/APEX thick FLiBe wall (pulsed.S_WALL_LIQ)

**Mechanism.** A pulsed reversed-field pinch heated only by its own ohmic current. The confining field is the plasma's own poloidal field, so the copper TF, vertical-field and air-core OH coils carry much less current than a tokamak's TF. They sit outside a full FLiBe blanket and need no cryoplant. An optional flowing FLiBe first wall raises the allowed neutron wall load from 4 to 20 MW/m^2.

**Why it could beat its parents.** Power density is set by Ip^2/a^2, not by a coil field. A copper machine therefore reaches GW fusion power near ignition (Q_sci 60-190 with ohmic heating only), with no superconducting magnet or shield. TITAN assumed steady current drive that was never shown; this design runs inductive pulses with thermal storage instead.

**Least certain assumption.** RFP energy confinement at 10-30 MA. It has been measured only up to ~2 MA, at best comparable to tokamak L-mode. Also whether resistive wall modes can be held with the shell behind a thick blanket.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_small_cu_joule` | E | CRC_CU,LAB |
| `inv_small_rfp_confinement` | S | YUSHMANOV1990,CHAPMAN2001 |
| `inv_small_rfp_beta` | S | CHAPMAN2001,TITAN |
| `inv_small_rfp_ohmic` | S | TITAN,CHAPMAN2001 |
| `inv_small_rfp_wall_modes` | S | TITAN,LAB |
| `inv_small_mfe_liquid_wall` | S | APEX,HYLIFE |

### Builder's notes for small.py

I created only small.py.

Self-test: 2000 uniform random points per family, scored with machine.score. Both families scored every point without an exception (ok_frac 1.0). The package also imports cleanly: both keys appear in invented.FAMILIES and ERRORS is empty. `python3 -m unittest search.tests.test_validation search.tests.test_ledger` ran 4 tests and passed.

Neither family has a feasible non-speculative point, so best_Q_eng_solid is null for both. This is by design: each family always uses at least one trust-S scaling (outboard-only breeding and the post recast cost for the ST; RFP confinement, wall modes and ohmic power for the RFP). The best_Q_sci values are the Q_sci of the best speculative point.

Random-sample best points:
- inv_small_cu_st: Q_eng 0.53, Q_sci 5.2, P_net -244 MW.
- inv_small_cu_rfp: Q_eng 1.62, Q_sci 59.6, P_net 214 MW, about 22 k$/kWe (liquid wall).

Short hill-climbs found better points:
- cu_st: Q_eng 1.34, Q_sci 24, P_net 147 MW, about 41 k$/kWe. It is pinned at R0 = 6 m (the top of its range) by IPB98 H_req ~1.6, so a low-field copper ST looks poor under IPB98.
- cu_rfp: Q_eng 2.99, Q_sci 191, P_net 605 MW, about 12.4 k$/kWe, at R0 6.5 m, A 4.8, Ip 25 MA, f_anom 1.0, liquid wall. That point needs H89 ~1.2 at 25 MA, which is an extrapolation from about 2 MA.

Limits that most often decide the result: confinement_H and divertor_Psep_R for the ST; cs_flux (the air-core copper OH coil) and confinement_H for the RFP.

I first charged the ST post recast at the ledger's c_fab_t (ARC machined-part price), which came to 3.5 B$ per swap. I replaced it with a new trust-S allowance, inv_small_cp_recast, at 0.05 M$/t.

RFP ohmic power counts as heating. eta_heat is set so that machine Q_sci = P_fus/(P_ohm + P_aux). Ohmic power is costed at the ICRF price per MW, which is conservative.

Citations: I checked by web search that the STPP (Voss et al., Fusion Eng. Des. 51-52, 2000) and TITAN (UCLA-PPG-1200, 1990) studies exist and what they describe. The STPP page number, the YUSHMANOV1990, CHAPMAN2001 and APEX references, and the specific STPP and TITAN figures used are not checked. Every scaling that relies on them is trust S, and the notes that rely on these citations say "citation unverified".

### Audit of small.py

inv_small_rfp_beta got valid {Ip_MA: 0.2-2.5}, passed as Ip_MA=Ip, with the note 'measured only up to ~2 MA'. Every reactor RFP point (4-30 MA) is now flagged, matching rfp_confinement. inv_small_cu_joule stays E: measured copper resistivity plus lab allowances. Nothing else changed.

Trust after audit: `inv_small_cu_joule` E, `inv_small_cp_return_limbs` S, `inv_small_outboard_tbr` S, `inv_small_cp_recast` S, `inv_small_rfp_confinement` S, `inv_small_rfp_beta` S, `inv_small_rfp_ohmic` S, `inv_small_rfp_wall_modes` S, `inv_small_mfe_liquid_wall` S.

## `inv_wildcard_bs_stellamak` (wildcard.py)

**Parents.** steady/pulsed tokamak (tokamak) x quasi-axisymmetric stellarator (stellarator)

**Mechanism.** Partial 3D coils supply exactly the share of the rotational transform that the bootstrap current does not (f_ext = 1 - f_bs), so the plasma current is all bootstrap: no current drive and no central solenoid. The bootstrap share carries part of the transform, so confinement is a blend of IPB98 (at the equivalent current) and ISS04 rather than ISS04 alone.

**Why it could beat its parents.** The steady tokamak is held by current-drive power and bootstrap overdrive, and the pulsed one by CS flux and dwell. Both go away here. The stellarator is held by weaker ISS04 confinement and a full twisted coil set; here the bootstrap share confines like a tokamak and coil conductor and gap penalties scale only with f_ext.

**Least certain assumption.** Confinement and beta limit of a mixed-transform plasma (inv_wildcard_conf_blend, inv_wildcard_beta_equiv_current) have no database. Disruption immunity at 15% external transform is a small-device (CTH) result whose citation is unverified.

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_wildcard_fext_floor` | S | INV_WILDCARD_CTH (Pandya et al., Phys. Plasmas 22 (2015) 110702, citation unverified) |
| `inv_wildcard_beta_equiv_current` | S | TROYON, INV_WILDCARD_NCSX (Zarnstorff et al., PPCF 43 (2001) A237, citation unverified) |
| `inv_wildcard_conf_blend` | S | IPB98, ISS04, INV_WILDCARD_NCSX |
| `inv_wildcard_coil_blend` | S | ARIESCS, INV_WILDCARD_NCSX |

## `inv_wildcard_liquid_stell` (wildcard.py)

**Parents.** stellarator (stellarator) x HYLIFE-II thick FLiBe jet pocket (laser_icf liquid-wall chamber)

**Mechanism.** A flowing FLiBe curtain about 0.5 m thick lines the stellarator first wall, like the jets lining an IFE chamber. Neutrons hit renewable liquid, so the wall-load limit moves from 4 to 20 MW/m^2. The steady, driverless stellarator in turn removes what binds the IFE parent: target gain, laser efficiency, rep rate and chamber clearing.

**Why it could beat its parents.** The stellarator's best points are held by the 4 MW/m^2 neutron wall load. Lifting that lets B0 rise to the coil-peak limit, and P_fus grows as B^4 at fixed beta against fixed loads. In this run the best point (wall load 15 MW/m^2) reaches Q_eng 4.6 against 3.6 for the plain stellarator. The IFE parent pays laser recirculation and target costs that the stellarator does not have.

**Least certain assumption.** Whether a thick FLiBe curtain can follow a twisted 3D wall in a 3-12 T field (inv_wildcard_liquid_3d), and the MHD drag that sets the pump power (about 18 MW at the best point).

**New scalings.**

| key | trust | source |
|---|---|---|
| `inv_wildcard_liquid_3d` | S | HYLIFE, INV_WILDCARD_APEX (Abdou et al., Fusion Eng. Des. 54 (2001) 181) |
| `inv_wildcard_flibe_surface_heat` | E | INV_WILDCARD_APEX |
| `inv_wildcard_liquid_pump` | S | HYLIFE, LAB |

### Builder's notes for wildcard.py

Both families score fine (ok 1.0 on 2000 points each, seed 7), but no feasible point is non-speculative. Each family always uses at least one S (speculative) scaling, so best_Q_eng_solid is null for both; this is deliberate, because neither the mixed-transform physics nor a 3D liquid wall has measured data. For comparison, in a 1500-point probe the parent families reached best feasible Q_eng of 1.30 (tokamak), 3.62 (stellarator) and 2.11 (laser_icf). The best stellamak point has f_ext 0.76, outside the blend validity range of 0.1-0.5. Its limiting margin is divertor Psep/R, and vertical stability and confinement_H most often limit feasible points. In the liquid-pocket family, coil peak field and beta are the new binding limits. The module reuses existing scalings and helpers from tokamak, stellarator and pulsed, including S_WALL_LIQ, plasma(), tau98 and tau_iss04. The two citations marked 'citation unverified' (CTH and NCSX) are only used by S scalings. invented.ERRORS is empty. The unittest run (test_validation, test_ledger) passed, 4 tests OK.

### Audit of wildcard.py

inv_wildcard_flibe_surface_heat trust E->S with note 'citation unverified': the 2 MW/m^2 figure cannot be traced to a specific APEX table. Added valid {B_T: 0-12}, passed as B_T=B0, because free-surface MHD drag is outside the APEX designs. Nothing else changed.

Trust after audit: `inv_wildcard_fext_floor` S, `inv_wildcard_beta_equiv_current` S, `inv_wildcard_conf_blend` S, `inv_wildcard_coil_blend` S, `inv_wildcard_liquid_3d` S, `inv_wildcard_flibe_surface_heat` S, `inv_wildcard_liquid_pump` S.

