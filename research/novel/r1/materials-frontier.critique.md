# Critique of materials-frontier r1 (C1 LiHF, C2 SteadyMag IFE, C3 RESMES-liner)

Critic: physics-critic, materials-frontier lens. Date: 2026-12-14.

Tags: **M** = measured in an opened source. **E** = extrapolated (a model or source projection). **N** = new, computed here.

All calculations were done in Python. The scripts are in `$TMPDIR/a8917-nov-matcrit/` (`common.py`, `c1.py`, `c1scan.py`, `c2.py`, `c3.py`). D-T reactivity is Bosch-Hale. Unless stated otherwise, every Q_eng below uses the proposer's own plant formula and efficiencies, so that the critique changes the physics and leaves the bookkeeping alone.

Limits of this review:
- The web-search budget ran out early. The prior-art search covered only the cited sources plus the Helion technology page, so "no prior art found" in this file means "none found in that limited search".
- The only URLs cited here are ones I opened. The BEAM mirror paper (cambridge.org) was **not** opened and is not checked.

Garage-track note: all three concepts are D-T plant concepts, so none is a candidate for the D-D garage track. Only C3's bench test (a cold ring bounce with no fuel) could be built in a garage, and it carries little information (see C3).

| Concept | Verdict | Q_eng ceiling, my estimate | Proposer's claim |
|---|---|---|---|
| C1 LiHF (R = 2.0 m, LiWF, H98 = 2) | **killed** as specified | 1.0-1.2 with current drive at R = 2.0 even if H98 = 2 is granted; about 0.6 if H98 = 1.3 | 2.6 |
| C2 SteadyMag IFE | **survives** | about 0.7-1.9 for G = 30; above 2 only if G ≥ 50 | 1.85 |
| C3 RESMES-liner | **killed** | about 0.3-0.6 (G ≈ 0.2-0.6 in a thick-liner model) | 2.4-3.0 |

---

## C1. LiHF: hot-edge lithium-wall high-field tokamak

### 1. Power balance, redone

**Design-point reproduction (N).**
- Inputs: $R=2.0$ m, $a=0.67$ m, $\kappa=1.8$, $B_0=9.53$ T, $I_p=7.1$ MA, $\beta_N=2.6$, profile $\alpha_n=1$, $\alpha_T=0.1$, $\langle T\rangle=13.3$ keV.
- Outputs: $V=31.6$ m³, $\beta_t=2.91\%$, $\langle n_e\rangle=2.47\times10^{20}$ m⁻³ ($f_{GW}=0.49$), $P_{fus}=321$ MW (the proposer has 345), $P_\alpha=64$ MW, $P_{brem}=8.3$ MW, $W=49.6$ MJ.
- Required $\tau_E=0.71$ s against $\tau_{98}=0.38$ s, so H98 = 1.88 is needed. The proposer's 0-D point is arithmetically correct **given H98 ≈ 2**.
- Synchrotron loss with a Li wall (reflectivity about 0.6-0.9 at 13 keV and 9.5 T) is a few MW. It is not decisive.

**Missing item 1: current drive and the central solenoid (N).** The proposal has no current-drive (CD) or central-solenoid (CS) budget. I built the TF inner leg:
- Coil front at $r=0.733$ m. 95 MA-turns give 25.9 T on the coil.
- The vertical separating force is about 1.8 GN. At 800 MPa the inner legs need about 1.1 m² of steel.
- The winding pack is 0.47-0.95 m² at 200-100 A/mm².
- Winding pack plus structure is 1.6-2.1 m², against a 1.69 m² disc inside $r=0.733$ m. **There is no room for a CS.**
- A CS that did fit at $r\approx0.3$ m would give about 11 Wb, against about 40 Wb needed for ramp-up and flat-top.
- So the plant must be fully non-inductive: $P_{CD}=\bar n R I_p(1-f_{bs})/\gamma_{CD}$.
  - $\gamma_{CD}=0.3\times10^{20}$ A W⁻¹ m⁻² (E, an LHCD/ECCD-class value).
  - $f_{bs}=0.5$-0.7 gives $P_{CD}=35$-58 MW. At $f_{bs}=0.6$ it is 47 MW.
- ARC itself carried 25 MW of LHCD plus 13.6 MW of ICRF (**M**, ARC abstract), so a CD budget of this size is standard and not pessimism.

**Q_eng with CD (N, `c1scan.py`).** The scan uses the proposer's formula $Q_{eng}=0.4\,P_{th}/(P_{aux}/0.35+20\,\text{MW})$ with $P_{aux}=\max(P_{heat},P_{CD})$, $f_{bs}=0.6$, $f_{GW}\le0.9$, and $\langle T\rangle$ optimised over 6-20 keV.

| Profile | H98 | R = 2.0 | R = 2.3 | R = 2.6 | R = 3.0 |
|---|---|---|---|---|---|
| LiWF | 1.0 | 0.31 | 0.51 | 0.85 | 1.68 |
| LiWF | 1.3 | 0.60 | 1.24 | 1.81 | 2.55 |
| LiWF | 1.5 | 0.85 | 1.47 | 2.03 | 2.55 |
| LiWF | 2.0 | 1.16 | 1.62 | 2.03 | 2.55 |
| peaked (conventional) | 1.0 | 0.40 | 0.74 | 1.10 | 2.23 |

Notes on the scan:
- At the proposer's exact design point with 47 MW of CD, Q_eng drops from about 5 (no CD) to **1.03**.
- Above about R = 2.3 m at H ≥ 1.5 the plasma ignites, and CD power, not heating, sets the recirculating power. That is why the rows saturate.
- What the scan shows: the "compact R = 2 m at Q_eng 2.6" claim depends entirely on leaving out CD. Once CD is included, a Q_eng of about 2 needs R ≈ 2.6-3 m, which is the ARC-class size the concept set out to beat.

**Missing item 2: fuelling a flat-T plasma (N; this is the decisive physics).** LiWF confinement means a flat $T$ and low recycling, so the edge loses power by particle convection, not conduction.
- About 80% of the heating is alpha heating, and alphas bring no fuel particles.
- With $T$ flat at 13.3 keV, the convective loss $\Gamma\cdot5T$ must carry $P_\alpha+P_{aux}-P_{brem}\approx70$ MW. That needs a **core** particle source $S\approx6.6\times10^{21}$ s⁻¹, about 29 times the burn rate ($2.3\times10^{20}$ s⁻¹).
- Candidate core sources:
  - **NBI.** Supplying $S$ with 100 keV beams takes about 106 MW, more than the total loss power, which is self-inconsistent. In general, beam fuelling of a convective-loss plasma needs $\gamma T_{sep}>E_b$, i.e. $T_{sep}\gtrsim14$ keV for 100 keV beams. The 100 keV beam's e-fold stopping length is also only 0.09 m at this density (0.27 m at 300 keV, 0.89 m at 1 MeV), so 100 keV beams would not reach the core anyway.
  - **Pellets.** The NGS ablation scaling gives about 3 cm penetration into a hot (13 keV) edge for a 3 mm pellet at 1 km/s, and 14-16 cm into a cold edge, against $a=67$ cm.
- So the particle source sits at the edge. That makes the density profile flat ($\alpha_n\to0$, costing about 25% of $P_{fus}$ at fixed $\beta$). More importantly, a core particle sink is then needed, and the only power-consistent steady state is a **temperature gradient with conductive transport**.
- That is the regime IPB98 describes. Hence H98 ≈ 2 obtained "because T is flat" is not self-consistent at reactor alpha-heating fraction.
- The proposer's own fuelling model is $R_{rec}=0.7$ and $\tau_p=3\tau_E$, giving $9.3\times10^{20}$ s⁻¹ and 15 MW. That is a recycling, conductive edge, which contradicts the low-recycling flat-T premise. At $R_{rec}\to0$, pure convection would need $T_{sep}\approx20$ keV.
- LTX-β is a small, low-temperature device with negligible alpha heating and an NBI particle source that is a large fraction of its throughput. It does not test this constraint.

**Neutronics (E/N).**
- The neutron wall load is 3.35 MW/m² over $S\approx77$ m².
- A 0.6 m inboard gap in front of 26 T REBCO gives an estimated fast fluence of $6\times10^{17}$ to $8\times10^{18}$ n cm⁻² per FPY, because the result is very sensitive to the shield's e-fold length (4.5 cm WC versus 6 cm mixed). Against a limit of about $3\times10^{18}$ n cm⁻², the magnet life is **0.4-5 FPY**. This band is too wide to kill the concept, but it must be closed with a real transport calculation before anything else.

**Li film thermal check (N).** At 0.5 MW/m² the bulk ΔT is 70 K and the ΔT across the film is 22 K. This is fine.

### 2. Most likely limit
The binding limit is the self-consistency of particle and power balance under a low-recycling, alpha-dominated edge. A close second is the build: no CS, full non-inductive CD at R = 2 m, and the inboard REBCO fluence. Li evaporation and redeposition at a 400-600 °C wall and tritium inventory in LiT are real issues, but they come later.

### 3. Prior art and citations
- LiWF confinement and the hot-edge, flat-T regime: LTX and LTX-β (Majeski, Boyle et al.) and Zakharov's LiWF reactor papers. **Known variant.**
- High field plus Li wall at ARC scale is a recombination of known ideas.

| Cited source | Opened | Finding |
|---|---|---|
| https://www.osti.gov/biblio/1968526 (LTX-β) | yes | "2-4x" frequently above scalings is confirmed (**M**). The device is small and low-T; that this extrapolates to an alpha-heated reactor is the proposer's assumption, not the source's. |
| https://www.osti.gov/pages/biblio/1332555-lithium-vapor-box-divertor | yes | The 20 GW/m² figure is a projection (**E**), not a measurement. It covers a divertor vapour box, not a low-recycling main chamber. |
| https://www.osti.gov/pages/biblio/1512785 (EAST FLiLi) | yes | Confirmed. |
| https://nstx.pppl.gov/nstxhome/DragNDrop/Scientific_Conferences/IAEA/IAEA_2016/Proceedings%20Papers/FIP-2-5_Ono_IAEA2016.pdf | yes | 0.5 → 0.02 wt% and 0.5 g/s are confirmed. **Mis-applied:** Ono's concept is a Li divertor loop with a 600-700 °C first wall, not a full flowing-Li first wall. |
| https://www.energy.gov/science/fes/articles/hotter-all-way-lithium-wall-contains-plasma-without-cooling-it | yes | Confirms a flat T with a hot edge in LTX. Confinement benefits are stated there as expectations, not measurements. Wall tolerance is quoted as ">200 eV". |
| https://arxiv.org/abs/2308.12301 (SPARC TFMC) | yes | 20.1 T, 40.5 kA, 20 K confirmed (**M**). |
| https://arxiv.org/abs/1409.3540 (ARC) | yes | R = 3.3 m, B0 = 9.2 T, about 23 T on coil confirmed. The same abstract lists 25 MW LHCD + 13.6 MW ICRF, which is exactly the CD term the proposal leaves out. |
| https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html | yes | Prices confirmed. "3,000 km/yr each" is ambiguous in the source (minor). |

### 4. Verdict: killed as specified
The proposal's claim is Q_eng = 2.6 at R = 2.0 m.
- It fails once the missing CD is added: 1.0-1.2 even at H98 = 2.
- It also rests on an H98 ≈ 2 regime whose particle balance does not close at reactor alpha-heating fraction.
- What survives is "ARC with a Li wall" at R ≈ 2.6-3 m, Q_eng about 1.7-2.5. That is the lab's baseline plus a known material option, not a new concept.

**What would change the verdict:**
- A demonstrated core fuelling route that costs less than about 10 MW at about $5\times10^{21}$ s⁻¹ (none is known).
- Or a measured flat-T, low-recycling regime in an alpha-like heated (electron-heated, no core particle source) plasma that holds H98 ≥ 1.7 with a central particle sink.

**Next step:** add a CD and particle-balance module to the lab's 0-D tokamak model. Then rerun the baseline with a Li-wall option at H98 = 1.0-1.3, and treat LiWF as an upside sensitivity, not a design point.

---

## C2. SteadyMag IFE (steady HTS solenoid, magnetised direct drive, 2 µm Tm diode-pumped driver)

### 1. Power balance, redone
- The proposer's formula $Q_{eng}=\eta_{th}(0.8M+0.2)GE_Lf/(E_Lf/\eta_L+15\,\text{MWe})$ is reproduced: 1 MJ, 10 Hz, G = 30, $\eta_L=0.15$ gives **1.85** (N).
- **Laser efficiency built up from parts (E/N):** diode wall-plug to pump to extraction to transport.

| Wavelength path | $\eta_L$ |
|---|---|
| 2 µm direct | 0.135-0.216 |
| 2 µm, doubled to 1 µm | 0.081-0.13 |
| 2 µm, quadrupled to 0.5 µm | 0.061-0.097 |

- Using 2 µm directly carries a physics penalty:
  - $n_c=2.75\times10^{26}$ m⁻³.
  - $I\lambda^2$ is 32.5 times higher than at 351 nm at the same intensity (LPI: SRS, TPD and hot electrons).
  - Ablation pressure, $\propto(I/\lambda)^{2/3}$, is 0.31 times as large.
  - No direct-drive implosion has run at 2 µm.

  Realistically, the drive is frequency-converted and $\eta_L\approx0.06$-0.13.

**Q_eng grid (N), 1 MJ at 10 Hz, proposer's $\eta_{th}=0.45$, M = 1.15, 15 MWe BOP:**

| G | $\eta_L$ = 0.05 | 0.08 | 0.10 | 0.15 |
|---|---|---|---|---|
| 10 | ≤ 0.62 | | | |
| 30 | 0.70 | 1.08 | 1.31 | 1.85 |
| 60 | 1.41 | 2.16 | 2.63 | 3.70 |

The G needed for Q_eng = 1 is 12-36 across the realistic $\eta_L$ range.

**Magnetisation physics (M/N).**
- The proposer assumes $B_{hs}=B_0\,CR^2=12.5$ kT from a 20 T seed.
- The cited arXiv 2503.00186 itself **measured** 6.3 kT from a 12 T seed and 7.1 kT from a 26 T seed (**M**). Field compression is sub-linear, about 273 times at 26 T.
- At 20 T, expect about 5.5 kT (E). Then:
  - The electron Hall parameter $\chi_e$ in the hot spot drops to 2.3 at 30 g/cc and 0.70 at 100 g/cc. At 100 g/cc, conduction suppression is mostly gone.
  - The alpha Larmor radius is 54 µm at 5 kT, 38 µm at 7 kT and 22 µm at 12.5 kT, against a hot-spot radius of 30-50 µm. Alpha trapping is marginal, not strong.
- **Corona asymmetry (N):** at 20 T and 3 keV the corona $\chi_e$ is 90 at $n_c$ (2 µm), 25 at $10^{27}$ and 2.5 at $10^{28}$ m⁻³. Cross-field conduction toward the equator is suppressed, which adds a P2 drive asymmetry on top of polar-direct-drive geometry. This is the most likely physics killer for gain at the 30 level.

**Chamber and magnet (N).**
- The proposer's 1.5 m bore with a 1 m shield leaves a chamber radius of 0.5 m. At 300 MW fusion that is a **76 MW/m²** first-wall load, so the magnet as specified does not work.
- Sizing the magnet for the wall load instead:

| Wall load | Chamber radius | Bore radius | Length | Stored energy | Conductor | Conductor cost (50 / 15 USD per kA·m) | Steel (virial) |
|---|---|---|---|---|---|---|---|
| 4 MW/m² | 2.19 m | 3.19 m | 10.6 m | 54 GJ | 3.4e6 kA·m | 169 / 51 M USD | ≥ 709 t |
| 10 MW/m² | | | | 23 GJ | | 95 / 28 M USD | 297 t |

  This is expensive but not physically forbidden.
- **End dumps (N):** about 25% of the yield is ion debris, 7.5 MJ per shot at G = 30. If the field guides it into end dumps of about 0.3 m², the load is about 250 MW/m². Holding about 3 MW/m² needs about 25 m² of dump area, i.e. flared field lines and a large end tank.

### 2. Most likely limit
Target gain G at 1 MJ with a short-wavelength-converted driver: no direct-drive design has shown G ≥ 30 at 1 MJ. Added to that are the magnetised corona asymmetry and the sub-linear field compression. Engineering second: the end-dump power density and the magnet size forced by the wall load.

### 3. Prior art and citations
- Magnetised ICF: Omega MagLIF-like and magnetised direct-drive campaigns, and the NIF magnetised hohlraum.
- Magnetic intervention of debris with SC coils: Sethian et al., APS DPP 2008 (cusp field). This is partial prior art for the "steady HTS field as both seed and intervention" claim.
- Using one steady solenoid for both roles is a **new combination**. I found no direct precedent in the limited search.

| Cited source | Opened | Finding |
|---|---|---|
| https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.129.195002 (Moody) | yes | Confirmed. |
| https://arxiv.org/html/2503.00186v1 | yes | Confirms magnetisation benefit, but **contradicts** $B_0CR^2$: measured 6.3 kT at 12 T and 7.1 kT at 26 T seed. |
| https://arxiv.org/html/2504.03919v1 | yes | **Mis-cited.** The 34x is a relative yield increase at a sub-ignition indirect-drive baseline (gain 0.027, absolute 2.51 MJ). It does not support G = 30-60 for direct drive. |
| https://lmf.llnl.gov/science/pursuit-of-ignition | yes | 8.6 MJ from 2.08 MJ, gain 4.13, 7 April 2025 confirmed (**M**). This is target gain, indirect drive. |
| https://indico.classe.cornell.edu/event/2108/contributions/2227 (Tm:YLF) | yes | Pulse energy confirmed. **No wall-plug efficiency** is given, so $\eta_L=0.15$ is unsupported by this source. |
| https://ldrd-annual.llnl.gov/ldrd-annual-2023/project-highlights/lasers-and-optical-science-and-technology/arbitrarily-shaped-energetic-pulses-high-energy-thulium-lasers | yes | Qualitative only. No efficiency numbers. |
| https://www.fbh-berlin.de/fileadmin/downloads/Publications/2026/PW26_crump_diodes_for_fusion_authors_copy.pdf | yes | Diode efficiency confirmed. Pulses are QCW 0.25-0.5 ms, consistent with long-storage Tm pumping. |
| https://meetings-archive.aps.org/dpp/2008/yp6/25/ | yes | Exists. Magnetic intervention with an SC cusp field (prior art, see above). |
| https://arxiv.org/abs/2308.12301 | yes | 20 T class HTS confirmed. |

### 4. Verdict: survives
The power balance closes only if G ≳ 30 at $\eta_L\approx0.1$. That is the generic IFE bottleneck, not a flaw unique to this concept, and no step is physically forbidden.
- The proposer's magnet is undersized by about 10 times in stored energy.
- The proposer's hot-spot field is overstated by about 2.3 times.
- The proposer's gain citation is mis-applied.

**Q_eng ceiling:** about 1-2 at G = 30-40, with $\eta_L=0.08$-0.13.

**What would change the verdict:**
- Down: a 2-D magnetised polar-direct-drive simulation showing the corona $\chi_e$ asymmetry caps G well below 30 at 1 MJ, or a measured Tm system wall-plug efficiency below 8%.
- Up: a magnetised direct-drive point design with G ≥ 50 at 1 MJ that survives LPI at the chosen wavelength.

**Next step:** run a 1-D magnetised capsule calculation (e.g. a magnetised Lindl/Betti-type gain model) at a 5.5 kT hot spot with frequency-converted drive to bound G. Separately, scope the 4 MW/m² chamber magnet and end dumps.

---

## C3. RESMES-liner (electromagnetically driven liquid-metal liner, SMES energy store, electrical recovery)

### 1. Power balance, redone
- The proposer's table is reproduced exactly (N) with ideal 3-D adiabatic compression:
  - $r_0=0.5$ m, C = 10, $n_f=1.2\times10^{25}$ m⁻³, $T_0=100$ eV → $T_f=10$ keV.
  - $E_p=30.2$ MJ, dwell $r_f/v=50$ µs, $E_{fus}=302$ MJ, G = 5 at 50% coupling, $n\tau=6\times10^{20}$ s m⁻³.

**Error 1: geometry (N).**
- Electromagnetic drive of a liner is naturally **cylindrical** (theta pinch or Z pinch), as in LINUS and Suzy. In 2-D compression $T\propto C^{4/3}$, not $C^2$.
- At C = 10 cylindrical: $T_f=2.15$ keV, $E_{fus}=0.17$ MJ, G = 0.009.
- Reaching 10 keV cylindrically needs C = 31.6, or $T_0=464$ eV at $n_0=1.2\times10^{23}$ m⁻³ with $B(\beta=1)=6.7$ T at $r=0.5$ m.

**Error 2: dwell time (N; this is decisive).**
- The proposer uses dwell = $r_f/v_0$ = 50 µs. A thick incompressible liner does not coast at $v_0$ into a hot plasma. It decelerates against $p\propto r^{-5}$ (spherical adiabatic) and turns around.
- I integrated energy conservation with $m_{eff}=4\pi\rho r^3(1-r/R)$ and adiabatic plasma energy $\propto r^{-2}$ for liner masses from 120 kg to 10 t. The burn-weighted dwell is **5.5-5.9 µs, almost independent of liner mass**.
- Result: $Y_{fus}=34$-36 MJ and **G = 0.57-0.60** at 50% coupling (about 1.2 even at 100% coupling). The inner-surface speed near peak is about 3.6-3.9 km/s, not 1 km/s.
- The cylindrical thick liner with 30 MJ in the plasma reaches $r_{min}=2.1$ cm and T = 6.7 keV, with a dwell of 7.7-10.6 µs, so **G = 0.21-0.29**.
- Getting G = 5 at C = 10 spherical needs $n_0=10^{24}$ m⁻³ and 2.5 GJ of driver energy. $n_0=10^{23}$ m⁻³ gives G = 1.69 at 249 MJ.
- The proposer's start state already needs $n_0=1.2\times10^{22}$ m⁻³ at $T_0=100$ eV, with $p_0=3.85\times10^5$ Pa and $B(\beta=1)=0.98$ T in a 0.5 m sphere. That is about 100 times the density of today's compact toroids (E).

**Plant Q_eng (N)** at 1 Hz, $E_{KE}=60$ MJ, recovery $\eta_b=0.4$, including the 15 MWe BOP that the proposal's table leaves out:

| Case | Driver only | With BOP |
|---|---|---|
| G = 5, $\eta_d=0.8$ | 3.00 | 2.36 |
| G = 5, $\eta_d=0.8$, SMES AC loss 0.3% at 40 W/W cryo | 2.58 | 2.10 |
| G = 5, $\eta_d=0.8$, SMES AC loss 1% | 1.95 | 1.66 |
| G = 5, capacitor bank $\eta_d=0.5$ | 1.48 | 1.32 (0.97 with 1% AC loss) |
| G = 1.0, $\eta_d=0.8$ | 0.83 | 0.66 |
| G = 0.5, $\eta_d=0.8$ | 0.56 | 0.44 |

Engineering side numbers (N):
- Liner skin depth 1.1 cm.
- Drive field 13.9 T.
- Joule loss about 2.1 MJ per stroke (3% of KE).
- Peak converter power about 120 GW for a 0.5 ms stroke, consistent with the "about 100 GW" switching the proposer acknowledges.

### 2. Most likely limit
Liner turnaround physics: the inertial dwell of a thick liner against an adiabatic plasma is set by the plasma pressure, not by $r_f/v_0$. This caps G below 1 for this energy class. Next come Rayleigh-Taylor instability at the liner's inner surface during deceleration, and plasma-liner contact losses (radiation and Li impurity influx) on a 10 µs timescale. The 100 GW class switching is the main engineering limit, but the physics kills the concept first.

The one caveat that could matter: Li compressibility. The bulk modulus is about 11 GPa against about 38 GPa of peak pressure, so the liner is **not** incompressible. Liner compression stores energy and could lengthen the dwell. My model does not include this.

### 3. Prior art and citations
- **EM-driven liners:** NRL LINUS and Suzy I/II (theta-pinch-driven liners, up to 28:1 radial compression).
- **Liquid-metal MTF:** General Fusion (mechanically driven).
- **Electrical recovery of expansion energy:** Helion (opened, https://www.helionenergy.com/technology/).

The concept is a **new combination** (SMES storage + EM liquid liner + electrical recovery). No single element is new.

| Cited source | Opened | Finding |
|---|---|---|
| https://en.wikipedia.org/wiki/Linus_(fusion_experiment) | yes | Confirmed. It also shows that EM liner drive is prior art (Suzy, 28:1). |
| https://arxiv.org/abs/2606.23974 (LM26) | yes | 3x radial compression confirmed. Drive geometry is not stated. 3x is far below C = 10. |
| https://indico.cern.ch/event/1431972/contributions/6420608 (MT29) | yes | Partly overstated. The source uses IGBT/IGCT and calls wide-bandgap devices only "promising". It reports no AC-loss figures to support "negligible AC loss". |
| https://www.helionenergy.com/technology/ | yes | Electrical recovery by induction (prior art). |

### 4. Verdict: killed
Even in the idealised spherical, incompressible, 50%-coupling case, a self-consistent liner trajectory gives G ≈ 0.6, not 5. The cylindrical geometry that EM drive actually produces gives G ≈ 0.2-0.3.
- **Q_eng ceiling:** about 0.3-0.6. It reaches 1.3-2.4 only if G = 5 were real.
- The bench test (cold Al ring bounce, LN2 copper coil, SiC H-bridge, about 3,000 CAD) measures coil-to-ring coupling and recovery efficiency only. It cannot test the dwell or gain problem, so it is low-information about the concept's viability.

**What would change the verdict:** a compressible-liner (Li EOS) 1-D hydro calculation showing a burn-weighted dwell of 30 µs or more at C = 10. Or a start state with $n_0\ge10^{23}$ m⁻³ at 100 eV inside a liner driven with 250 MJ or less.

**Next step:** if the lab wants to keep this, run a 1-D Lagrangian liner and plasma calculation with a Li EOS before any hardware. Otherwise drop it.
