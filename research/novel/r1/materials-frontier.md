# Novel concepts, round 1: materials-frontier lens

Lens: technology frontiers from 2023 to 2026 that change the design space. These are REBCO at 20-26 T with falling cost, flowing liquid-lithium walls, long-storage diode-pumped lasers, and high-field HTS energy storage. The lab baseline (compact HTS tokamak, ARC lineage, D-T, FLiBe) is out of scope here. Each concept below rests on at least one advance from 2023-2026, and that advance is named.

Number tags: **[M]** measured, **[E]** extrapolated or a design value from the literature, **[N]** new, meaning my own estimate from the Python in `$TMPDIR/a8917-nov-materials-frontier/` (`c1_tok.py`, `c1_scan.py`, `c1_point.py`, `c1_build.py`, `c2_ife.py`, `c3_smes.py`, `bench.py`).

Summary of the three concepts:

| # | Name | Class | Fuel | Headline number [N] | Garage piece |
|---|------|-------|------|---------------------|--------------|
| C1 | LiHF: hot-edge lithium-wall high-field tokamak | reactor | D-T | R about 2.0 m (ARC 3.3 m) at $H_{98}=2$, $Q_{eng}\approx 2.6$ | Galinstan film in a cross field, about 2,500 CAD |
| C2 | SteadyMag IFE: steady HTS bore field for target magnetisation plus magnetic intervention, Tm:YLF driver | reactor | D-T | Breakeven gain falls from $G\approx 20$ to $G\approx 13$ when $\eta_L$ goes 0.10 to 0.15. Diode peak power falls about 33x versus Nd-glass storage | Laser-ablation plume in a 0.5 T field, about 4,000 CAD |
| C3 | RESMES-liner: regenerative HTS SMES driving a liquid-Li liner with electrical recovery of the rebound | reactor (driver demo has no fuel) | D-T | Gain needed for $Q_{eng}=3$ falls from 11-19 (capacitor bank) to about 3-5 | Inductive-store ring-bounce round-trip test, about 3,000 CAD |

---

## C1. LiHF: hot-edge lithium-wall high-field tokamak

### One line
Combine three things in one machine: a fully flowing liquid-Li first wall, which gives low recycling, a hot edge and better confinement; a Li vapour-box divertor; and 23-26 T REBCO TF coils with a thin, non-breeding inboard shield. Together they cut the major radius of a 300 MW D-T tokamak from about 3.3 m to about 2 m.

### Mechanism
1. **Low-recycling wall.** Liquid lithium absorbs hydrogen isotopes as LiH/LiD/LiT, so the wall pumps the edge. In LTX-β the global energy confinement time *frequently exceeds ohmic and H-mode scalings by 2-4x*. In the low-recycling regime the edge $T_e$ approaches the core $T_e$, and the flat profile lasted for several $\tau_E$. NBI peaked $T_e$ without degrading confinement **[M]** (Boyle et al., Nucl. Fusion 63 (2023), https://www.osti.gov/biblio/1968526). LTX earlier showed edge temperatures above 200 eV on a lithium wall **[M]** (DOE FES highlight of Schmitt et al., PoP 22 056112 (2015), https://www.energy.gov/science/fes/articles/hotter-all-way-lithium-wall-contains-plasma-without-cooling-it). With flat $T$, no $\nabla T$-driven turbulence drive is left in the core. That is the mechanism behind $H>1$.
2. **Exhaust.** A compact machine has a high $P_{sep}/R$. A Li vapour-box divertor is a stack of differentially pumped boxes in which condensable Li vapour radiates and detaches. It was sized for DEMO-class upstream $q_\parallel\sim 20$ GW/m$^2$ **[E]** (Goldston, Myers, Schwartz, Phys. Scr. T167 (2016), https://www.osti.gov/pages/biblio/1332555-lithium-vapor-box-divertor). EAST ran a flowing-liquid-Li limiter (FLiLi) at up to about 4 MW/m$^2$ with about 4.5 MW of auxiliary heating and no Li bursts. Higher Li flow lowered recycling and Fe radiation **[M]** (https://www.osti.gov/pages/biblio/1512785).
3. **Field.** The SPARC TFMC reached 20.1 T peak on conductor at 40.5 kA and 20 K **[M]** (https://arxiv.org/abs/2308.12301). ARC assumed about 23 T peak on coil with $B_0=9.2$ T at $R_0=3.3$ m **[E]** (https://arxiv.org/abs/1409.3540). REBCO sells at about 15-30 USD/m. Price targets are 50 USD/kA·m in the short term and 10-20 USD/kA·m in the long term, and the leading PLD makers each exceed 3,000 km/yr of 12 mm tape **[M/E]** (https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html). The cost fall makes it affordable to spend more conductor for a 26 T coil and a thinner inboard build.
4. **Tritium handling.** T recovery from Li is the deal-breaker that was always cited. For a 1 GWe (about 3 GW fusion) plant about 0.5 g/s of T must be recovered in real time. T solubility in liquid Li drops from about 0.5 wt% at 400 °C to about 0.02 wt% at 200 °C, which enables a surface cold trap **[E]** (Ono et al., IAEA FEC 2016 FIP/2-5, https://nstx.pppl.gov/nstxhome/DragNDrop/Scientific_Conferences/IAEA/IAEA_2016/Proceedings%20Papers/FIP-2-5_Ono_IAEA2016.pdf). The same paper puts a Li-covered divertor wall at 250-400 °C **[E]**.

### Fuel
D-T. Breeding is in an outboard FLiBe or Li blanket. Inboard there is shield only. Core fuelling is by NBI plus pellets, because the wall does not recycle.

### What exists and what is new
- **Exists.** LTX/LTX-β (low recycling, flat $T_e$, at small scale, about 0.4 m), NSTX Li coatings, EAST FLiLi, the vapour-box concept, and ARC/SPARC HTS magnets. Zakharov's LiWall Fusion (LiWF) idea proposed core NBI fuelling with suppressed recycling (ISLA 2011 talk, seen only in a search listing and not opened, so it is not used as evidence).
- **New [N].** (a) Use the measured LTX-β confinement multiplier as the *sizing* lever in a HTS reactor 0-D, constrained by self-consistent radial build. (b) Use the cost fall in REBCO to pay for 26 T on coil plus a thin, 0.6 m non-breeding inboard. (c) Close the loop on fuelling power, which nobody has costed for a low-recycling reactor (see below). I found no published compact-HTS reactor design that assumes a flowing-Li low-recycling first wall.

### Power balance (Python: `c1_build.py`, `c1_point.py`)
Model: 0-D with Bosch-Hale D-T reactivity, parabolic profiles $n\propto(1-\rho^2)^{\alpha_n}$ and $T\propto(1-\rho^2)^{\alpha_T}$, and IPB98(y,2) times $H_{98}$, solved self-consistently for $P_{loss}$. Other settings: $\beta_N=2.6$, $q_{95}=4.5$, $A=3$, $\kappa=1.8$, fuel dilution 0.85, $Z_{eff}=1.6$ bremsstrahlung, and $f_{GW}$ chosen in 0.3-1.0. The on-axis field comes from the coil limit, $B_0 = B_{coil}(R-a-\Delta)/R$, where $\Delta$ is the inboard blanket, shield and gap. Profiles are either "peaked" ($\alpha_n=0.5$, $\alpha_T=1.5$) or "LiWF", meaning flat $T_e$ with peaked $n$ ($\alpha_n=1$, $\alpha_T=0.1$, as in LTX where $n$ stays peaked). Fuelling power: $S=N(1-R_{rec})/\tau_p$ with $R_{rec}=0.7$ and $\tau_p=3\tau_E$, supplied as 100 keV NBI. Then $P_{aux}=\max(P_{aux,heat},P_{fuel},3\text{ MW})$. $Q_{eng}=\eta_{th}P_{th}/(P_{aux}/0.35+20\text{ MW})$ with $\eta_{th}=0.4$, blanket multiplication 1.1, and 20 MWe for cryogenics, pumps and the Li loop. All outputs are **[N]**.

Calibration: at the ARC geometry ($R=3.3$ m, $a=1.13$, $B_0=9.2$ T, $q_{95}=7.2$) the model gives $I_p=7.83$ MA, which matches ARC's 7.8 MA **[E]**. At $\beta_N=2.6$ and $H_{98}=1.5$ it gives $P_{fus}=766$ MW and $Q_p=11$. ARC itself quotes $Q_p\approx13.6$ at about 525 MW **[E]**, so the model lies in the same region.

Minimum $R$ for $Q_p\ge 20$ (fuelling included) and $P_{fus}\ge 300$ MW **[N]**:

| $B_{coil}$ | $\Delta$ inboard | profile | $H_{98}$ | $R$ (m) | $B_0$ (T) | $V$ (m$^3$) | $P_{fus}$ (MW) | $Q_p$ | $P_n/S$ (MW/m$^2$) | $P_{sep}/R$ (MW/m) | $Q_{eng}$ | $P_{net}$ (MWe) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 23 T | 0.9 m | peaked | 1.0 | 3.95 | 10.1 | 243 | 3448 | 20 | 9.2 | 175 | 3.1 | 1049 |
| 23 T | 0.9 m | peaked | 1.5 | 2.90 | 8.2 | 96 | 708 | 21 | 3.5 | 28 | 2.8 | 204 |
| 26 T | 0.6 m | peaked | 1.5 | 2.15 | 10.1 | 39 | 659 | 20 | 6.0 | 37 | 2.7 | 185 |
| 26 T | 0.6 m | LiWF | 1.5 | 2.30 | 10.6 | 48 | 788 | 20 | 6.2 | 64 | 2.7 | 226 |
| 26 T | 0.6 m | LiWF | 2.0 | **2.00** | 9.5 | 32 | 345 | 24 | 3.6 | 28 | 2.6 | 94 |
| 26 T | 0.6 m | LiWF | 3.0 | 2.00 | 9.5 | 32 | 345 | 90 | 3.6 | 7 | 4.9 | 120 |
| 23 T | 0.6 m | LiWF | 2.0 | 2.15 | 8.9 | 39 | 328 | 24 | 3.0 | 23 | 2.5 | 88 |

What the numbers say (honest reading) **[N]**:
- At fixed $H$, flat $T_e$ is *not* by itself an advantage. At fixed $\beta$, the flat profile lowers $\langle n^2\langle\sigma v\rangle\rangle$, so R goes 2.15 to 2.30 m at $H=1.5$. The gain comes entirely from the confinement multiplier ($H_{98}\ge2$) and from the higher $T$ at lower density, which LiWF permits ($\langle T\rangle\approx13$ keV against about 7 keV for peaked profiles).
- Going from 23 T to 26 T on the coil buys only 2.15 to 2.00 m. The thin inboard ($\Delta$ 0.9 to 0.6 m) is worth more. The materials lever is "cheap conductor plus a thin shield", not raw field.
- Above $H=2$ the radius no longer drops. Below $R\approx2$ m the radial build ($B_0\to$ small) sets the floor, not the plasma.
- Fuelling is a real cost. At $R=1.45$ m, $B_0=12.5$ T (unbuildable: 43 T on the coil), $H=1.5$, $R_{rec}=0.5$ and $\tau_p=2\tau_E$, NBI fuelling alone needs 76 MW and $Q_{eng}$ falls to 0.74 (`c1_point.py`). Pellet fuelling of the core is therefore mandatory.
- Tritium. At 320 MW the burn is $1.1\times10^{20}$ T/s, which is 49 g/day **[N]**. All unburned T is absorbed by the wall, so the cold-trap loop must process $T_{burn}/f_{burn}$. At $f_{burn}\sim5\%$ that is about 1 kg/day through the Li.

Design point C1 **[N]**: $R=2.0$ m, $a=0.67$ m, $B_0=9.5$ T (26 T on coil), $I_p=7.1$ MA, $H_{98}=2$, $\langle T\rangle=13$ keV, $P_{fus}=345$ MW, $Q_p=24$, $Q_{eng}=2.6$, $P_{net}\approx 94$ MWe. Plasma volume is 32 m$^3$, against about 150 m$^3$ for ARC in the same model, a factor of 4.7 smaller.

### Biggest risk
Whether the LTX-β $H$ = 2-4 regime survives at reactor scale is unknown. Several things could break it: a reactor $\rho^*$, a wall at 9.5 T with $q_\parallel$ at reactor level, Li evaporation from a wall at 400-450 °C (which raises $Z_{eff}$ and radiation), and core fuelling that depends on pellets. Second risk: the Lorentz force on a free-surface Li film in a 9.5 T field. My numbers give a Hartmann number of about 1,900 and a Stuart number of about 220 for a 2 mm film moving at 5 m/s (`bench.py`; the Li properties are approximate handbook values **[N]**), so any cross-field flow component is strongly braked. Third: the thin 0.6 m inboard shield shortens REBCO life under neutron fluence.

### First simulation
1. **cfspopcon** POPCON scan with an $H$-factor and profile set matching the table above, plus a fuelling-power constraint added as a post-processing term. Days of work.
2. **TORAX**, time-dependent, with a low-recycling boundary condition (edge $T_e$ = core $T_e$ in the limit), NBI and pellet sources, and QLKNN transport. The test is whether flat-$T$ transport reproduces $H\ge2$ when only the boundary is changed. Benchmark first on LTX-β discharges.
3. **SOLPS-ITER** or **UEDGE** with Li vapour for the vapour-box divertor at $P_{sep}/R\approx 28$ MW/m.

### First bench test (garage, no plasma, no lithium)
A Galinstan free-surface film flows down a 30 cm inclined channel through the 25 mm gap of a NdFeB-plus-iron yoke (0.3-1.0 T). The yoke is set first parallel and then oblique to the flow, and a 5-10 degree tilt adds a cross-field component. Film thickness is measured by laser triangulation or contact needle and velocity by timing, as functions of $Ha$ (23-76) and Stuart number $N$ (0.1-1.1) **[N]**. Output: a drag and film-thinning law to extrapolate toward $N\sim200$. That sets how closely the reactor wall flow must align with field lines. Cost about **2,500 CAD [N]**: 500 g Galinstan about 800, magnets and yoke about 500, peristaltic pump about 300, acrylic channel and fittings about 300, triangulation sensor about 400, consumables about 200. Galinstan is non-toxic. Lithium itself is not handled in a garage.

### Sources
- https://www.osti.gov/biblio/1968526 (LTX-β, Boyle et al. 2023)
- https://www.energy.gov/science/fes/articles/hotter-all-way-lithium-wall-contains-plasma-without-cooling-it
- https://www.osti.gov/pages/biblio/1332555-lithium-vapor-box-divertor
- https://www.osti.gov/pages/biblio/1512785 (EAST FLiLi)
- https://nstx.pppl.gov/nstxhome/DragNDrop/Scientific_Conferences/IAEA/IAEA_2016/Proceedings%20Papers/FIP-2-5_Ono_IAEA2016.pdf
- https://arxiv.org/abs/1409.3540 (ARC)
- https://arxiv.org/abs/2308.12301 (SPARC TFMC)
- https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html

---

## C2. SteadyMag IFE: a steady REBCO bore field that magnetises every target and also protects the chamber

### One line
A rep-rated, direct-drive laser fusion chamber placed *inside* a steady 20 T REBCO solenoid. The field seeds every target, the implosion compresses it to kilotesla, and the same field stops the expanding debris plasma about 0.3-0.4 m from the target and guides it along field lines to liquid-metal end dumps. The driver is a diode-pumped Tm:YLF big-aperture laser (BAT), whose 15 ms storage lifetime cuts the diode peak power by about 30x.

### Mechanism
1. **Magnetised target gain.** On NIF, a 26 T seed raised ion temperature by 40% and yield by 3.2x, with the field compressed to about 4.9 kT **[M]** (Moody et al., PRL 129, 195002 (2022), https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.129.195002). A 2025 hot-spot model collects later shots: 28 T gave +28% T and 2.19x yield; 8 T on OMEGA gave +15% T and +30% yield. A fully magnetised hot spot needs about 1/3 of the heating. Electron Hall parameter $\chi_e\approx6.05\times10^{16}\,T_e^{1.5}B/(n_e\ln\Lambda)$ ($T_e$ in eV, $B$ in T, $n_e$ in cm$^{-3}$) **[M/E]** (https://arxiv.org/html/2503.00186v1). A magnetised capsule redesign gives 34x the yield of the unmagnetised design at 100 T, with 50 T already giving most of the benefit **[E, simulated]** (Walsh et al. 2025, https://arxiv.org/html/2504.03919v1). Today all of this uses *pulsed* coils around a single target.
2. **Steady field instead of pulsed coils.** A rep-rated plant at 5-20 Hz cannot rebuild a pulsed coil every shot. A steady REBCO solenoid gives the seed field at zero marginal energy per shot. 20 T steady at metre bore is now in reach because SPARC TFMC showed 20 T in a large coil [M] and conductor cost is falling [M/E] (sources in C1).
3. **Magnetic intervention for free.** The debris plasma (energy $E_d$) expands until $\beta=1$, at $R_b=(3E_d/(4\pi\,B^2/2\mu_0))^{1/3}$. The HAPL programme proposed a dedicated field to keep target ions off the first wall (Sethian et al., APS DPP 2008, https://meetings-archive.aps.org/dpp/2008/yp6/25/) **[E]**. Here the magnetising field *is* that field.
4. **Driver.** Tm:YLF BAT: PW-class peak and multi-100 kW average power, efficiency that rises with rep rate, more than 21 J in 20 ns from a 4-pass amplifier, 108 J long-pulse in 6 passes, 15 ms radiative lifetime, CW diode pumping **[M/E]** (https://indico.classe.cornell.edu/event/2108/contributions/2227). LLNL claims qualitatively higher wall-plug efficiency (https://ldrd-annual.llnl.gov/ldrd-annual-2023/project-highlights/lasers-and-optical-science-and-technology/arbitrarily-shaped-energetic-pulses-high-energy-thulium-lasers). Diode economics: at the current 0.1 USD/W and about 500 W per bar, diodes are more than 90% of IFE plant capital. At 0.01 USD/W they fall below 50%, so about a 20x cost reduction is needed **[E]** (FBH, Crump 2026, https://www.fbh-berlin.de/fileadmin/downloads/Publications/2026/PW26_crump_diodes_for_fusion_authors_copy.pdf).
5. **Status of gain.** NIF reached gain 4.13 (8.6 MJ from 2.08 MJ) on 7 April 2025 **[M]** (https://lmf.llnl.gov/science/pursuit-of-ignition).

### Fuel
D-T in cryogenic capsules for direct drive. Breeding is in a FLiBe or Li blanket outside a conducting flux-conserver liner and inside the solenoid bore.

### What exists and what is new
- **Exists.** Magnetised ICF with pulsed coils (NIF, OMEGA). HAPL magnetic intervention with a separate dedicated field. Tm:YLF BAT development at LLNL. HTS solenoids at 20 T.
- **New [N].** One *steady* superconducting field does both jobs, target magnetisation and debris intervention. It is paired with a long-storage laser, which removes the diode cost wall. I found no published IFE chamber that uses a steady HTS solenoid as both seed and intervention field.

### Power balance (Python: `c2_ife.py`, all **[N]** unless noted)
$$Q_{eng}=\frac{\eta_{th}\,(0.8M+0.2)\,G\,E_L f}{E_L f/\eta_L+P_{aux}},\qquad \eta_{th}=0.45,\ M=1.15,\ P_{aux}=15\text{ MWe}.$$
Required target gain $G$, counting the driver only:

| $\eta_L$ | $G$ for $Q_{eng}=1$ | $G$ for $Q_{eng}=4$ |
|---|---|---|
| 0.07 | 28 | 113 |
| 0.10 | 20 | 79 |
| 0.15 | 13 | 53 |
| 0.20 | 10 | 40 |

Plant examples:

| $E_L$ | $f$ (Hz) | $G$ | $\eta_L$ | $P_{fus}$ (MW) | $P_{gross}$ (MWe) | $P_{recirc}$ (MWe) | $Q_{eng}$ | $P_{net}$ (MWe) |
|---|---|---|---|---|---|---|---|---|
| 1.0 MJ | 10 | 30 | 0.15 | 300 | 151 | 82 | 1.85 | 70 |
| 1.0 MJ | 10 | 60 | 0.15 | 600 | 302 | 82 | 3.70 | 221 |
| 0.5 MJ | 20 | 60 | 0.20 | 600 | 302 | 65 | 4.65 | 237 |
| 2.0 MJ | 5 | 100 | 0.10 | 1000 | 504 | 115 | 4.38 | 389 |

Magnetisation check. Seed $B_0$ compressed by flux conservation, $B_{hs}=B_0\,CR^2$, with a hot spot at 5 keV and $\ln\Lambda=7$:

| $B_0$ | CR | $B_{hs}$ (kT) | $\chi_e$ at 30 g/cc | $\chi_e$ at 100 g/cc |
|---|---|---|---|---|
| 10 T | 25 | 6.2 | 2.6 | 0.8 |
| 20 T | 25 | 12.5 | 5.3 | 1.6 |
| 30 T | 25 | 18.8 | 7.9 | 2.4 |

The order of magnitude matches NIF's measured 4.9 kT from 26 T [M]. A 20 T steady field gives $\chi_e>1$, so electron conduction is suppressed.

Magnet. A 20 T solenoid with 1.5 m bore radius and 5 m length stores 5.6 GJ, needs 80 MA-turns and $7.5\times10^5$ kA·m of conductor, which costs 38 M USD at 50 USD/kA·m or 11 M USD at 15 USD/kA·m. It needs about 0.4 m of 600 MPa hoop structure.

Intervention radius. At 20 T, debris of 20 MJ stops at $R_b=0.31$ m and 50 MJ at 0.42 m. The excluded volume of 0.13-0.31 m$^3$ is about 1% of the 35 m$^3$ bore, so the flux perturbation at the coil per shot is about 1%, and it is screened by the conducting liner on µs-ms timescales.

Diodes, $E_L=1$ MJ at 10 Hz, with an assumed pump-to-laser efficiency of 0.3:
- Nd-glass-like 0.3 ms storage: peak pump power 11 GW, costing 1.1 B USD at 0.1 USD/W.
- Tm:YLF pumped over 10 ms: 0.33 GW, costing 33 M USD at 0.1 USD/W and 3 M USD at 0.01 USD/W.

The 33x cut in peak diode power is the key enabler. Caveat: long-pulse or CW bars carry a higher USD/W than QCW bars, so the real saving is less than 33x.

### Biggest risk
Target gain. $G\ge30$-$60$ at 0.5-1 MJ is required, and the best measured value is 4.13 at 2.08 MJ with indirect drive. A second, design-specific risk: a solenoid allows only axial access plus an equatorial gap in a split pair. That forces polar direct drive, whose symmetry and laser-plasma interaction in a 20 T field are untested. Further risks: Tm:YLF wall-plug efficiency at 2 µm, and the harder coupling of 2 µm light to the target.

### First simulation
1. A 2-D radiation-MHD capsule calculation with extended MHD (Nernst, Righi-Leduc), at 20 T seed and polar drive: Gorgon-class or FLASH, which is open with an MHD/laser package. Scan $E_L$ from 0.5 to 1.5 MJ and $B_0$ from 0 to 30 T for $G(E_L,B_0)$.
2. A particle and hybrid tracer (WarpX) for debris expansion in a 20 T solenoid with open ends, to check the predicted 0.3-0.4 m stopping radius and the end-dump heat load.
3. **OpenMC**: neutron heating and fluence on the REBCO behind a 1 m FLiBe and WC shield at 300-600 MW.

### First bench test (garage, no fuel)
A Q-switched Nd:YAG (100-200 mJ, used) ablates an Al or CH target inside a small vacuum cross that sits in a 0.3-1.0 T NdFeB field. Measure the plume stopping radius with B-dot probes and a fast photodiode or gated camera. Prediction **[N]**: $R_b$ = 1.8 mm (10 mJ, 1 T), 4.9 mm (50 mJ, 0.5 T) and 11 mm (200 mJ, 0.3 T) (`bench.py`). This tests the $\beta=1$ intervention scaling and diamagnetic cavity lifetime, and so the end-dump guiding. Cost about **4,000 CAD [N]**: used laser about 1,500, vacuum cross and rotary pump about 1,200, magnets about 400, probes and digitiser about 600, laser-safety eyewear and enclosure about 300. Class 4 laser safety applies.

### Sources
- https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.129.195002
- https://arxiv.org/html/2503.00186v1
- https://arxiv.org/html/2504.03919v1
- https://lmf.llnl.gov/science/pursuit-of-ignition
- https://meetings-archive.aps.org/dpp/2008/yp6/25/
- https://indico.classe.cornell.edu/event/2108/contributions/2227
- https://ldrd-annual.llnl.gov/ldrd-annual-2023/project-highlights/lasers-and-optical-science-and-technology/arbitrarily-shaped-energetic-pulses-high-energy-thulium-lasers
- https://www.fbh-berlin.de/fileadmin/downloads/Publications/2026/PW26_crump_diodes_for_fusion_authors_copy.pdf
- https://arxiv.org/abs/2308.12301
- https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html

---

## C3. RESMES-liner: regenerative HTS SMES driving a liquid-lithium liner, with rebound energy recovered electrically

### One line
Replace capacitor banks and pistons with a 25 T REBCO SMES coil. Through a reversible SiC/IGBT converter it drives a ms-timescale electromagnetic implosion of a liquid-Li liner onto a compact torus. On rebound, the outward-moving liner compresses the drive flux and pushes energy *back into the magnet*, which roughly halves the target gain needed.

### Mechanism
1. **Store.** $u=B^2/2\mu_0=249$ MJ/m$^3$ at 25 T, so 100 MJ fits in 0.40 m$^3$ of field. Capacitors at an assumed 1-3 MJ/m$^3$ would need 33-100 m$^3$ **[N]**. The virial minimum structural mass is $\rho/\sigma$, which is 11.4 kg/MJ for steel at 700 MPa **[N]**. The stored energy is DC and lossless in a superconductor, so between shots it costs only cryogenic power.
2. **Switching.** $P=E/\tau$: 100 MJ in 1 ms is 100 GW. At 10 kV that is 10 MA, which takes about 7,400 press-pack devices rated 4.5 kV/3 kA at nominal ratings, or about 3,700 at 2 ms and 20 kV **[N]**. HTS-SMES feeding pulsed loads through IGBT/IGCT converters, with wide-bandgap devices, is an active 2025 topic **[E]** (Bhardwaj et al., MT29 2025, https://indico.cern.ch/event/1431972/contributions/6420608).
3. **Liner and target.** General Fusion LM26 imploded a solid Li liner electromagnetically onto a CT. The best shots gave 3x radial compression, more than 3x in $T_e$, and about 10x in $n_e$ and $B_{pol}$ **[M]** (Howard et al. 2026, https://arxiv.org/abs/2606.23974). LINUS at NRL from 1971 used a rotating liquid Pb-Li liner driven by pistons with a reversible cycle and about 10:1 compression. It was abandoned because of open-end losses, which needed 75-100 MJ drivers, plus vapour clearing within 1 s, Rayleigh-Taylor instability and timing **[E]** (https://en.wikipedia.org/wiki/Linus_(fusion_experiment)).
4. **Recovery.** After stagnation, plasma and field pressure (raised further by alpha heating) and the elastic energy of the liquid push the liner outward. The liner is a conductor, so it re-compresses the drive-gap flux. Coil current rises and the four-quadrant converter returns energy to the SMES. LINUS meant to recover the liner energy mechanically. Here it is recovered electrically, at the speed of power electronics.

### Fuel
D-T in a compact torus (spheromak or FRC). The bench driver demo uses no fusion fuel.

### What exists and what is new
- **Exists.** LINUS (mechanical, reversible), General Fusion (pneumatic pistons, then the electromagnetic LM26 with a capacitor bank), MagLIF (capacitor bank, solid liner), and HTS SMES for grid and pulsed loads.
- **New [N].** An HTS SMES as the MTF driver, with a reversible converter, so that (a) driver efficiency $\eta_d$ is high, because field energy not coupled into the liner stays in the circuit, and (b) a fraction $\eta_b$ of the liner rebound energy is recovered electrically at the rep rate. I found no source that pairs SMES with liner rebound recovery for MTF.

### Power balance (Python: `c3_smes.py`, all **[N]**)
Per unit liner kinetic energy $E_{KE}$: electrical draw $1/\eta_d$, electrical return $\eta_b\eta_d$, heat $G(0.8M+0.2)+(1-\eta_b)$ (liner dissipation becomes heat in the Li blanket).
$$Q_{eng}=\frac{\eta_{th}\,[G(0.8M+0.2)+(1-\eta_b)]}{1/\eta_d-\eta_b\eta_d},\qquad \eta_{th}=0.45,\ M=1.15.$$

| driver | $\eta_d$ | $\eta_b$ | $E_{in}/E_{KE}$ | $G$ for $Q_{eng}=1$ | $G$ for $Q_{eng}=3$ |
|---|---|---|---|---|---|
| capacitor bank, no recovery | 0.30 | 0 | 3.33 | 5.7 | 19.0 |
| capacitor bank, no recovery | 0.50 | 0 | 2.00 | 3.1 | 11.0 |
| pistons (assumed) | 0.60 | 0 | 1.67 | 2.4 | 9.0 |
| HTS SMES, no recovery | 0.80 | 0 | 1.25 | 1.6 | 6.6 |
| HTS SMES + recovery | 0.80 | 0.4 | 0.93 | 1.3 | 5.0 |
| HTS SMES + recovery | 0.90 | 0.6 | 0.57 | 0.8 | 3.0 |

Target gain available. A 3-D adiabatic compression from $r_0=0.5$ m by convergence $C$ ($T\propto C^2$, $n\propto C^3$) to 10 keV, with dwell $\tau\approx r_f/v$, and $n$ chosen for $Q_{sci}=E_{fus}/E_{plasma}=10$:

| $C$ | $v$ (m/s) | $r_f$ (cm) | dwell (µs) | $n$ (m$^{-3}$) | $p$ (kbar) | $T_0$ (eV) | $E_{plasma}$ (MJ) | $E_{KE}$ (MJ) at 50% coupling | $E_{fus}$ (MJ) | $G_{liner}$ |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 500 | 5.0 | 100 | $6.0\times10^{24}$ | 192 | 100 | 15 | 30 | 151 | 5 |
| 10 | 1000 | 5.0 | 50 | $1.2\times10^{25}$ | 385 | 100 | 30 | 60 | 302 | 5 |
| 12 | 500 | 4.2 | 83 | $7.2\times10^{24}$ | 231 | 69 | 10.5 | 21 | 105 | 5 |

So $G_{liner}\approx5$ is the natural scale at $Q_{sci}=10$. That is enough for $Q_{eng}\approx3$ *only* with the SMES plus recovery driver, and it gives $Q_{eng}\approx1.5$ with a 50%-efficient capacitor bank.

Plant at $E_{KE}=60$ MJ, $G=5$, 1 Hz ($P_{fus}=300$ MW):

| $\eta_d$ | $\eta_b$ | driver draw (MWe) | gross (MWe) | $Q_{eng}$ (driver only) | net minus 15 MWe BOP |
|---|---|---|---|---|---|
| 0.5 | 0 | 120 | 178 | 1.48 | 43 MWe |
| 0.8 | 0.4 | 56 | 167 | 3.00 | 97 MWe |
| 0.9 | 0.6 | 34 | 162 | 4.73 | 113 MWe |

### Biggest risk
The recovery fraction $\eta_b$. A liquid liner converging 10:1 dissipates much of its kinetic energy in shocks, turbulence and Rayleigh-Taylor mixing. An $\eta_b$ of 0.4-0.6 is a hope until it is measured. Without recovery ($\eta_b=0$, $\eta_d=0.8$) the SMES still beats capacitors, needing $G=6.6$ rather than 11 for $Q_{eng}=3$. Second risk: CT confinement time. It must exceed the 0.5-1 ms compression time at an initial $T_0\approx100$ eV, which LM26 has not yet shown at full compression. Third: 100 GW of semiconductor switching per shot, at rep rate, close to a neutron source.

### First simulation
A 0-D coupled model: SMES plus converter circuit, a thin-shell liner (with a Li equation of state for bulk compression), and CT plasma energy balance (adiabatic plus Bohm/classical losses plus alpha heating). Solve $\eta_d$, $\eta_b$, $G$ self-consistently and include the flux-compression return stroke. Then 2-D MHD of the liner and CT, using an open resistive-MHD code (for example an Athena++ or PLUTO MHD setup, or a BOUT++ fluid model for the CT). No packaged open liner code was found, so this is a build item.

### First bench test (garage, no fuel)
A "ring-bounce" round-trip test of inductive storage:
- An LN2-cooled copper store coil (2 mH at 100 A, 10 J; $L/R\approx0.4$ s at 5 mΩ) feeds a SiC MOSFET H-bridge into a pancake drive coil.
- An aluminium ring, 20 g, sits on the drive coil and is pushed into a rubber or spring stop, reaching 10-17 m/s at 10-30% coupling **[N]**.
- The H-bridge is held in recovery mode while the ring returns, and the store current before and after is measured with a Hall sensor and a Rogowski coil.
- Output: $\eta_d$ and the electrical round-trip fraction $\eta_b\eta_d$ against stop stiffness. This is the first measured number for the key unknown.
- A Galinstan-filled thin-wall tube can later replace the ring as a liquid-liner surrogate.

Cost about **3,000 CAD [N]**: SiC half-bridge modules about 1,200, copper and former about 300, LN2 dewar and fills about 400, Hall and Rogowski sensors about 400, enclosure and ring guides about 300, gate drivers about 400. The test assumes an existing oscilloscope. It has no fuel and no radiation, and fits a garage. A small REBCO pancake (about 50 m of tape, about 1,500 CAD at 15-30 USD/m) is an optional second step that shows true persistent storage.

### Sources
- https://arxiv.org/abs/2606.23974 (General Fusion LM26, 2026)
- https://en.wikipedia.org/wiki/Linus_(fusion_experiment)
- https://indico.cern.ch/event/1431972/contributions/6420608 (HTS SMES pulsed power, MT29 2025)
- https://arxiv.org/abs/2308.12301 (SPARC TFMC 20 T)
- https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html

---

## Considered and set aside
- **Li-pumped HTS mirror.** BEAM (high-field compact axisymmetric mirror) projects $Q\approx0.75$ at $B_m\approx25$ T with $T_e\approx6$ keV [E] (https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/prospects-for-a-highfield-compact-breakeven-axisymmetric-mirror-beam-and-applications/65480116EDB94296B25A52C7E5240EA8). Its losses are end losses set by the plasma, not the wall, so a Li wall does not change its power balance.

## Notes on what was not verified
- The about-20% wall-plug efficiency of Tm:YLF appeared only in a search snippet and is not used. C2 is scanned over $\eta_L$ = 0.07-0.20.
- The HAPL cusp geometry and Ga dump details came only from search excerpts. Only the existence of the HAPL magnetic-intervention work (APS DPP 2008 abstract) is cited.
- The Li and Galinstan property values in `bench.py` are approximate handbook numbers, marked [N].
