# Novel magnetic geometries: round 1 (lens `magnetic-geometry`)

Status: PARTIAL. I cut this round short when the lab posted a message. The numbers below come from a first-pass 0-D script (`$TMPDIR/a8917-nov-magnetic-geometry/pb.py`). Section "Left to do" lists the gaps. Each number is tagged [measured], [extrapolated] or [new] (my own estimate).

## Context from 2024-2026 results (sources opened)
- WHAM (17 T HTS axisymmetric mirror, UW/Realta) had first plasma in July 2024 with up to 400 kW ECH and >5% midplane beta [measured, conference abstract]. Charge exchange on neutrals limited the fast-ion build-up [measured]. https://meetings-archive.aps.org/dpp/2024/zi03/1/ , https://ans.org/news/article-6242/wham-realta-gets-first-plasma-with-17-tesla-magnets-in-mirror-fusion-test
- BEAM: a simple mirror can reach break-even with 100-200 keV NBI if the mirror ratio is ≳10 [extrapolated]. https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/prospects-for-a-highfield-compact-breakeven-axisymmetric-mirror-beam-and-applications/65480116EDB94296B25A52C7E5240EA8
- CMFX (centrifugal mirror, UMD) has measured steady D-D neutrons. It held up to 85 kV for hundreds of ms, reached rotation above 1700 km/s, and ran at T ~1 keV with n ~2-4e18 m^-3 [measured]. https://meetings-archive.aps.org/dpp/2025/jo05/5/ , https://arxiv.org/html/2505.23047v1
- MCTrans++ reactor point (D-T) [extrapolated]: B_max 18 T, B_min 3 T, R_m = 6, 5 MV, 2a = 25 cm, L = 20 m, M = 4.5, T_i/T_e = 45/56 keV, P_in = 20 MW, Q_sci = 7, P_visc = 9 MW. https://arxiv.org/html/2304.01496v3
- Kolmes, Ochs, Rax and Fisch say that neutral beams or RF could drive the interior voltage and remove the need for electrodes. They give no design. https://arxiv.org/html/2310.18489v2 . Wave-driven rotation: https://www.osti.gov/biblio/1010972
- A strong azimuthal field does not reduce the voltage much, because only B_z confines (Stoltzfus-Dueck and Parra 2025). https://archive.aps.org/dpp/2025/gp13/127 , https://www.osti.gov/biblio/2588121
- Insulators for centrifugal mirrors: hBN beats SiC [measured, PISCES-A + CMFX coupons]. https://arxiv.org/abs/2506.14847
- Piecewise omnigenity (Velasco et al., PRL 133, 185101, 2024). In its limit, |B| is B_max inside patches and B_min outside them. CIEMAT-pw1 has ε_eff about 10x below W7-X and a reactor point at R = 18.5 m, B = 5.5 T, β = 3% [extrapolated]. https://arxiv.org/html/2601.14886v1
- Near-axis QI: the axis curvature must vanish at the extrema of B on axis (stated in a 2022 paper that builds on Plunk, Landreman and Helander 2019). https://arxiv.org/pdf/2206.08417 , https://ui.adsabs.harvard.edu/abs/10.1017/S002237781900062X
- Helios (Thea, planar HTS coils): R = 8 m, B = 6 T, 958 MW fusion, 390 MWe, H_ISS04 = 1.4 [extrapolated]. https://arxiv.org/html/2512.08027v3
- Polywell/cusp: the most recent hard result is Park et al. (PRX 2015), which found better electron confinement at β ~ 1. I found no 2024-25 follow-up. https://arxiv.org/pdf/1406.0133
- Levitated dipole: OpenStar Junior had supported (not levitated) first plasma in late 2024 with a 5.6 T HTS NI coil. https://arxiv.org/html/2508.17691v1
- Negative triangularity: the DIII-D 2023 campaign ran ELM-free at δ < -0.15 with confinement at or above IPB98 [measured]. The MANTA study projects ~90 MWe net [extrapolated]. https://science.osti.gov/fes/Highlights/2024/1a , https://arxiv.org/abs/2509.04279v1 , https://arxiv.org/abs/2405.20243v1

---

## Concept 1: "Spin-Mirror", an electrodeless, beam-torqued centrifugal HTS mirror with floating ring-electrode direct conversion

**Mechanism.** A centrifugal mirror (CMFX lineage) confines ions with a centrifugal potential of $e\varphi/T_e \approx (1/R_m - 1)M^2/4$. Under that potential, parallel losses scale as $\exp(-\Xi/T)$. The reactor point needs about 5 MV of radial voltage across the end insulators, and that voltage holdoff is the killer. Here, tangential (off-axis, azimuthal) neutral beams drive the rotation instead of electrodes. An injected fast ion at radius $r$ carries angular momentum $m v_b r$. Its $F_\theta \times B_z$ drift is a radial current that charges up $E_r$ inside the plasma (the "one-to-one mapping between torque and cross-field current" of Kolmes et al.). The end plates become concentric floating rings (hBN-insulated), each sitting at the local flux-surface potential. With no drive current through them, they carry no line-tying drag. The same rings act as a multi-stage direct converter for end-loss ions, which leave with their thermal and rotational energy.

**What is new.** CMFX and MCTrans++ use electrode drive. Fisch's group proposed wave or alpha drive and named NBI only as a possibility, with no design. I could not find a tangential-NBI torque budget for a centrifugal mirror, nor the floating ring-converter end. New here: (a) a torque-efficiency figure of merit, (b) one beam that fuels, heats and torques at once, (c) the end is a converter, not a drive electrode.

**Power balance (Python, [new] built on the [extrapolated] MCTrans++ point).**
Torque per beam watt is $r/v_b$. Torque per electrode watt is $r/v_{rot}$. So the beam power needed per unit of rotation-sustaining power is $P_b/P_{elec} = v_b/v_{rot}$. With $v_{rot} = M c_s = 6.6\times10^6$ m/s:

| E_beam (D) | v_b (m/s) | P_beam/P_electrode |
|---|---|---|
| 0.5 MeV | 6.9e6 | 1.05 |
| 1.0 MeV | 9.8e6 | 1.48 |
| 2.0 MeV | 1.4e7 | 2.10 |

At 0.5 MeV, beam drive costs about the same as electrodes. The beam energy not spent on torque goes into ion heating, which the plant needs anyway. The 9 MW viscous load therefore fits inside the 20 MW P_in already in the reactor point [new].

Plant balance with P_fus = 140 MW (Q_sci = 7). Assumptions: η_th = 0.4, 15% blanket multiplication, 10 MW cryo and auxiliaries. Results:
- η_NBI = 0.4, no DEC: Q_eng = 1.18.
- η_NBI = 0.6, DEC at 0.6: Q_eng = 1.85.

Without auxiliaries, Q_eng = 1 needs Q_sci ≈ 3, and Q_sci = 10 gives Q_eng ≈ 2.7 [new].

**Biggest risk.** Beam penetration and deposition at 2a = 25 cm and n = 6e19: a 0.5 MeV D beam has a long mean free path across 25 cm, so shine-through may waste the torque. The torque profile must also match the required $E_r(r)$ to keep velocity shear for flute stability. Second risk: charge exchange limited WHAM's fast ions, and a rotating edge makes CX drag worse.

**First simulation.** MCTrans++ (open 0-D code) with an added beam torque and fuelling term. Then a WarpX or Gkeyll 2-D (r, z) run of beam-ion orbits and E_r build-up with floating end rings. Then OpenMC on the hBN rings.

**First bench test (garage, D-D track).** A NdFeB permanent-magnet mirror (~0.3-0.5 T, R_m ~ 4). Rotation is first driven by a 5-10 kV center electrode as a baseline, then by a ~20 kV tangential D+ ion gun or neutral source. Measure the rotation with a Mach probe or Doppler spectroscopy. Floating ring end plates with voltage pickups. Budget ~CAD 15k: 6k vacuum, 3k magnets, 3k HV and ion source, 3k diagnostics. D-D neutrons are not expected at this scale. The goal is torque efficiency and E_r build-up without electrodes.

---

## Concept 2: Square-well QI chain, a polygonal stellarator built from identical axisymmetric HTS mirror cells

**Mechanism.** In the square-well limit of QI or piecewise omnigenity, |B| along a field line is B_min in long straight sections and B_max in short throats. Every trapped particle then bounces at the same throat edges, so $J = 2 m v_\parallel L(\psi,\alpha)$. Omnigenity reduces to a geometric condition: the field-line length between throats must be the same for every field line on a flux surface. In a straight section, curvature and ∇B are both zero, so trapped particles have zero radial drift. Bends happen only inside the B_max plateaus, where only passing particles go. This also satisfies the near-axis rule that axis curvature vanishes at the B extrema. Passing particles are confined by rotational transform from axis torsion: a non-planar polygon, in the lineage of Spitzer's figure-8. WHAM-class 17 T solenoids naturally make poloidally closed B_max contours, which is the hardest QI requirement. Small permanent-magnet or planar trim arrays (MUSE or Thea style) handle the bends.

**What exists.** EBT and the ELMO bumpy square (ORNL patent H268; I could not open it, so this is unverified), the Moiseenko/Ågren SFLM stellarator-mirror hybrid (https://wx1.ans.org/pubs/journals/fst/a_9494), QI designs with straight sections (Spong; https://www.nifs.ac.jp/itc/itc19/abstracts/itc19_P2-14.pdf), and pwO (2024-26). **What is new:** the square-well QI omnigenity condition stated as equal field-line length; bends confined to B_max plateaus; and a magnet set built mostly from mass-produced identical HTS solenoids.

**Power balance (0-D, ISS04 at the length-weighted B, [new]).** D-T at T = 12 keV, ι = 0.9, β limit 5% on B_min:

| R (m) | a (m) | B_min | R_m | f_ren | n (1e20) | P_fus (MW) | P_aux (MW) | Q | τ_E (s) |
|---|---|---|---|---|---|---|---|---|---|
| 8 | 1.6 | 5 | 2.0 | 1.0 | 1.2 | 717 | 300 | 2.4 | 0.59 |
| 8 | 1.6 | 5 | 2.0 | 1.5 | 1.2 | 717 | 40 | 18 | 1.5 |
| 8 | 1.6 | 6 | 2.5 | 1.0 | 1.8 | 1613 | 153 | 10.5 | 0.88 |
| 8 | 1.6 | 6 | 2.5 | 1.5 | 0.9 | 403 | 0 | ignited | 2.7 |

At H_ISS04 ≈ 1.4-1.5 (the factor Helios assumes), an R = 8 m chain is ignited or at Q > 10. That gives Q_eng ≈ 3-4 at η_th = 0.4 [new]. Caveat: ISS04 was fitted on conventional stellarators. Using the average B with a mirror ratio of 2.5 is not validated and may be optimistic.

**Biggest risk.** No MHD-stable equilibrium may exist with useful β. The field-line flaring at each throat gives bad curvature where the trapped pressure sits, the old EBT and simple-mirror flute problem. Magnetic well and shear from torsion must beat it at β of a few %.

**First simulation.** A near-axis square-well QI construction (pyQIC, or the Plunk-Rodríguez geometric method) for a non-planar polygonal axis with N = 4-6 straight cells. Then DESC or SIMSOPT fixed-boundary optimization with targets on ε_eff, Mercier and ballooning, and a coil fit to N identical circular solenoids plus a trim array. Then the 0-D power balance again with ISS04 vs a gyrokinetic (GX) proxy.

**First bench test.** A table-top 4-cell copper or NdFeB square chain at 0.1 T. Electron-beam flux-surface mapping (W7-X style, fluorescent mesh) to check closed surfaces and the equal-length condition. ~CAD 12k.

---

## Concept 3: HTS wiffle-ball cusp / Polywell revisited with numbers (verdict: killed for steady state)

**Mechanism.** A β = 1 spindle cusp has a field-free core. Plasma leaks through a ring cusp and point cusps of width w, between $2\rho_i$ and the hybrid $2\sqrt{\rho_i \rho_e}$, giving $\tau \approx 4V/(A\bar v_i)$. Because β = 1 sets the edge field, $B = \sqrt{4\mu_0 n T}$. So $\rho_i \propto n^{-1/2}$, and $n\tau \propto R^2 n^{3/2}$.

**Numbers (D-T, T = 15 keV, [new]):**
- Wall-load-limited case (n = 1e20, R = 2-5 m, 1-3 MW/m²): $n\tau = 1.5\times10^{17}$ to $9\times10^{17}$ with hybrid holes. Lawson needs ~2e20, so the gap is 200-1000x.
- Reaching $n\tau \sim 10^{20}$ needs n ~ 1e22 and B ~ 11 T at R = 2 m. That gives > 20 GW/m² on the wall.

The Polywell electrostatic well adds electron losses on top, so it does not close the gap. **Killed for steady state.** It could only come back as a pulsed magneto-inertial target, which is a different concept.

**First simulation.** A WarpX 3-D PIC run of hole width vs β in a 6-coil Polywell, to settle the $\rho_i$ vs hybrid hole width, which is the only free factor (7.8x for D).

**Bench test.** None recommended.

---

## Left to do (cut short)
- Concept 1: compute beam shine-through and deposition (stopping cross-sections at n = 6e19, 25 cm chord). Write a torque-profile vs E_r(r) shear model. Run MCTrans++ itself.
- Concept 2: check the ELMO bumpy square patent and the SFLM papers for overlap. Attempt a pyQIC square-well axis. The ISS04 scan used a coarse P_aux grid (capped at 300 MW).
- Not covered: a negative-triangularity hybrid, a garage levitated NdFeB dipole, and a spheromak hybrid. Candidates for round 2.
