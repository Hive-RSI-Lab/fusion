# Fusion concepts: what has been measured, what is claimed, what could be built

Survey date: 2026-12-14. Ladder rung C1. Every number carries a source key (list at the end) or is marked *derived* (arithmetic on cited numbers) or *estimate* (this file's judgement).

## Bottom line

- Among magnetic machines, only the large tokamak has measured plasmas within a factor of 4 of what a power plant needs (*derived* from [WH] and [IPP]). Laser inertial fusion is the only approach with measured target gain well above 1 (4.13) [WH], and it still takes far more electricity than it returns.
- The smallest plant design this survey would take seriously is a high-field superconducting tokamak with R0 around 4 to 5 m and several billion dollars of hardware (*estimate*, anchored on [ARC1], [ARC3]).
- Several concepts claim much smaller plants. Their best measured triple products are thousands of times short or not published.
- An individual can make and measure D-D fusion with a fusor. It returns about 2 parts in 100 million of its input (*derived*, below) and has no known path to net power [RIDER].

## How to read the numbers

- **Triple product** n·T·τ in m⁻³ keV s. The power-plant threshold quoted for magnetic D-T is about **3×10²¹** [IPP]. Inertial values use a different confinement time and are not directly comparable beyond ignition [WH].
- **Q** (scientific gain) = fusion energy ÷ energy delivered to the plasma or target. **Q_eng** (engineering gain) = electricity out ÷ electricity the plant draws. No experiment has demonstrated Q_eng > 1.
- Measured values are mostly from the Wurzel–Hsu compilation [WH]. It infers some T_i and n_i from electron measurements, and its authors disclose financial interests in some fusion companies.
- Evidence tags: **P** peer-reviewed, **pre** preprint or compilation, **C** company statement, **press**.
- "Declared funding" is what each company reported to the Fusion Industry Association [FIA]. It is money raised, not the cost of any machine.

## Summary table

Size/cost class (*estimate*, for the next machine that would have to show net electricity): **S** under CAD 100 thousand, **M** to CAD 100 million, **L** to CAD 2 billion, **XL** to CAD 20 billion, **XXL** above that.

| Concept | Best measured nTτ (m⁻³ keV s) | T_i (keV) | τ_E (s) | Best Q | Claimed route to Q_eng > 1 | Extrapolation from validated scaling | Class | Sources |
|---|---|---|---|---|---|---|---|---|
| Tokamak, conventional (JET, TFTR, JT-60U; ITER) | 7.9×10²⁰ | 43 | 0.28 | 0.63 (JET) | ITER is a Q = 10 physics machine, not a power plant | Small: ITER sits close to the database it was scaled from | XXL | [WH] [ITER-FAQ] |
| Tokamak, high-field HTS (C-Mod; SPARC, ARC) | 7.4×10¹⁹ (C-Mod) | 2.5 (from T_e) | 0.054 | not a D-T machine | ARC: 400 MWe net, early 2030s | Moderate: same scaling, new magnets; SPARC not yet run | XL | [WH] [SPARC] [ARC3] |
| Spherical tokamak (ST40, MAST, NSTX; STEP) | 6.3×10¹⁸ (ST40) | 9.6 | 0.012 | none | STEP net > 100 MW; Tokamak Energy pilot 85 MW net | Large: designs assume better-than-scaling confinement | XL | [WH] [STEP1] [TE] |
| Stellarator (W7-X, LHD; Proxima, Type One) | 6.2×10¹⁹ (W7-X, 2017) | 3.5 | 0.22 | none | Proxima net-energy demo 2031; Type One plant mid-2030s | Moderate: optimised shapes beyond what W7-X tested | XL to XXL | [WH] [PROX] [SPEC] |
| Laser ICF, indirect drive (NIF) | 1.7×10²² | 4.5 | stagnation 1.5×10⁻¹⁰ | **4.13** | None for NIF itself | Physics shown; plant driver and target rate not shown | XL | [WH] |
| Laser ICF, direct drive (OMEGA; Xcimer, Focused Energy) | 1.7×10²¹ | 4.6 | not listed here | 0.03 | Xcimer Vulcan about 2030s; Focused pilot 2035 | Large: new lasers, fast ignition or bigger drive | XL | [WH] [XC-ANS] [FIA] |
| Pulsed-power inertial (Z MagLIF; Pacific Fusion) | 1.1×10²¹ | 2.6 | stagnation 2×10⁻⁹ | not listed here | Pacific: facility gain > 1 by 2030 | Large: > 60 MA against about 20 MA today | L to XL | [WH] [PF] |
| Sheared-flow Z-pinch (Zap) | 1.2×10¹⁸ (τ assumed) | 2.4 (from T_e) | 1×10⁻⁶ (assumed) | none | Now fission first, fusion later | Very large | M if it scaled | [WH] [ZAP] |
| FRC, steady beam-driven (TAE) | 2.3×10¹⁷ | 3.5 | 0.005 | none | p-¹¹B plant, early 2030s | Very large | L to XL | [WH] [TAE] |
| FRC, pulsed merging (Helion) | not published | ~13 (company) | not published | not published | D-³He, Orion plant under construction | Cannot be assessed from public data | L | [HEL] |
| Magnetized target (General Fusion) | 3.8×10¹⁶ (PCS-16) | 0.63 | 1.2×10⁻⁴ | none | Net fusion 2028, plant 2035 | Very large | L | [WH] [GF] |
| Magnetic mirror (GOL-3, GDT; WHAM/Realta) | 1.3×10¹⁸ (GOL-3) | 2 (GOL-3); > 2 mean (WHAM) | 9×10⁻⁴ (GOL-3) | none | Realta plant mid-2030s | Very large | L | [WH] [WHAM] |
| IEC fusor / polywell (Avalanche Orbitron) | none published | beam, not thermal | none published | ~2×10⁻⁸ (*derived*) | None credible for a fusor | Theory argues against it | S | [FST] [RIDER] |
| Dense plasma focus (LPPFusion) | none published | 240 mean ion (claimed record) | not given | not given | p-¹¹B (company aim) | Very large | M | [DPF] |
| RFP and spheromak (MST, SSPX) | 1.9×10¹⁷ (MST) | see [WH] | see [WH] | none | None active in this survey | Very large | L | [WH] |
| Levitated dipole (LDX; OpenStar) | none published | T_e ~0.2 (LDX) | not given | none | OpenStar net gain 2030 | Very large | L | [OS] [FIA] |
| Muon-catalysed | not applicable | not a hot plasma | not applicable | below break-even | None at present | Blocked by muon sticking | M | [MUON] |

## Per concept

### 1. Tokamak, conventional
- **Measured (P/pre).** TFTR 1995: T_i 43 keV, n_i 6.6×10¹⁹, τ_E* 0.28 s, nTτ 7.9×10²⁰. JET 1991: 6.1×10²⁰. JT-60U 1998: 5.6×10²⁰ (deuterium). JET Q = 0.63 in 1997 (16 MW fusion from 26 MW) and 69 MJ in one 2023 pulse at Q = 0.37 [WH].
- **Path.** ITER: 500 MW fusion from 50 MW of injected heating, Q = 10 [ITER-FAQ]; research operation 2034, full current 2036, D-T 2039, with €5 billion extra cost and a total in the tens of billions of euros [PW]. ITER makes no electricity.
- **Open problems (assessment).** Disruptions, divertor heat load, tritium breeding, neutron damage to materials, steady-state current drive.
- **Cost/size.** Largest and most expensive machine in this file. "Tens of billions of euros" [PW] is at least CAD 30 billion (*derived* at 1.55 CAD per EUR [BOC]).

### 2. Tokamak, high-field (SPARC, ARC)
- **Measured.** Alcator C-Mod 2016: n_i 5.5×10²⁰ (inferred), T_i 2.5 keV (taken from T_e), τ_E 0.054 s, nTτ 7.4×10¹⁹ [WH]. SPARC has no plasma yet.
- **Projected.** SPARC: R0 1.85 m, about 140 MW fusion, Q ≈ 11 [SPARC]. Compilation projection nTτ 6.2×10²¹ [WH]. CFS installed the first of 18 toroidal-field magnets and hoped, in January 2026, to turn it on in 2027 [CFS-TC].
- **Path.** ARC (current design): R0 4.62 m, 1133 MW fusion, Q 51, 400 MWe net, Chesterfield County, Virginia, early 2030s [ARC3]. Design parameters are in `projects/fusion/reactor/benchmarks.md`.
- **Open problems (assessment).** Holding H-mode confinement at reactor density, exhaust in a small machine, magnet life under neutrons, blanket and tritium, replacing the vessel.
- **Cost/size.** The 2015 ARC study costed fabricated components at US$5.5–5.6 billion (2014 dollars, without balance of plant) [ARC1], about CAD 8 billion at today's rate (*derived* [BOC], not inflation-adjusted). CFS declares US$3 billion raised [FIA].

### 3. Spherical tokamak (STEP, Tokamak Energy)
- **Measured (pre/P).** ST40 2022: T_i 9.6 keV, n_i 5.5×10¹⁹, τ_E* 0.012 s, nTτ 6.3×10¹⁸. NSTX 4.8×10¹⁸, MAST 4.5×10¹⁸ [WH].
- **Path.** UK STEP: a first design point at R 3.6 m with more than 100 MW net, and a later one at R 4.3 m [STEP1] [STEP3]. Tokamak Energy: pilot with 800 MW fusion and 85 MW net, net energy in the 2030s (C) [TE].
- **Open problems (assessment).** Thin centre column must survive neutrons and carry the field; plasma current with little or no solenoid; confinement above the standard scaling.
- **Cost/size.** Compact radius, but not cheap. Declared US$335 million raised by Tokamak Energy [FIA].

### 4. Stellarator (W7-X, Proxima, Type One)
- **Measured.** W7-X: nTτ 6.2×10¹⁹ (2017) [WH]. In May 2025 W7-X set a long-pulse triple-product record sustained for 43 s; the announcement gives no value. It reached 1.8 GJ energy turnover over 360 s, 3 % volume-average beta (4 to 5 % needed) and peak T_i about 40 million °C [IPP].
- **Path.** Proxima: model coil 2027, Alpha demonstrator with net energy 2031, grid in the 2030s [PROX]; its Stellaris concept is about 1 GW [SPEC]. Type One Infinity Two: R = 12.5 m, a = 1.25 m, 9 T, 800 MW fusion, Q = 40 (P) [T1]; 350 MWe by the mid-2030s [SPEC].
- **Open problems (assessment).** Three-dimensional coil manufacture and tolerance, divertor design, turbulent transport at reactor size, remote maintenance.
- **Cost/size.** W7-X cost more than €1.3 billion [PROX], about CAD 2 billion (*derived* [BOC]), and is not a D-T machine. Declared: Proxima US$752 million, Type One US$200 million [FIA].

### 5. Laser inertial fusion
- **Measured (P/pre).** NIF: first Q above 1 in December 2022 (2.0 MJ in, 3.1 MJ out, Q 1.51); record April 2025, 2.1 MJ in, 8.6 MJ out, Q 4.13. Highest listed nTτ 1.7×10²² (shot N170827, T_i 4.5 keV, Q 0.03); the first ignition shot, N210808, has 1.6×10²² at 10.9 keV [WH]. The first gain shot needed 300 MJ to power the laser [LLNL], so even the record returns about 3 % of the laser's electricity as fusion heat (*derived*, assuming the same draw).
- **Direct drive.** OMEGA: nTτ 1.7×10²¹, best Q 0.03 [WH].
- **Path, Xcimer (C).** KrF excimer laser above 1 kJ operating [XC-TC]; Anvil 2028 (200 kJ on target), Vulcan early 2030s (4 MJ, aiming at wall-plug breakeven), Athena 400 MW plant mid-2030s; target laser cost under US$100 per joule; liquid molten-salt chamber [XC-ANS]. Declared US$178 million [FIA].
- **Path, Focused Energy.** Direct drive with proton fast ignition, pilot plant mid-to-late 2030s (C, published roadmap) [FE]. Declared US$500 million, pilot 2035 [FIA]. The journal paper is a company roadmap, not a demonstration.
- **Open problems (assessment).** Driver wall-plug efficiency, several shots per second against a few per day, target cost, chamber survival, tritium.

### 6. Pulsed-power inertial fusion (MagLIF, Pacific Fusion)
- **Measured.** Sandia Z MagLIF shot z3289: T_i 2.6 keV, stagnation 2 ns, nTτ 1.1×10²¹ [WH]. Sandia and Pacific Fusion tested targets on Z that need no external magnet coils (C) [PF-ANS].
- **Path (C, preprint).** Demonstration system delivering more than 60 MA in about 100 ns from about 80 MJ stored, facility gain above 1 at a tenth of NIF's capital cost [PF], by 2030 [PF-ANS]; simulations are benchmarked at about 20 MA on Z and extrapolated [PF]. Commercial system mid-2030s [PF-ANS]. Declared US$1 billion [FIA].
- **Open problems (assessment).** The simulated gain has not been tested at current; pulser repetition rate, electrode and transmission-line replacement each shot, chamber.

### 7. Sheared-flow Z-pinch (Zap)
- **Measured (pre).** FuZE: T_i ≈ T_e 2.4 keV (inferred from T_e), n 4.9×10²³, τ 1 µs (assumed), nTτ 1.2×10¹⁸ [WH].
- **Latest (C).** FuZE-3 reached 2.4 GPa peak pressure with T_e above 1 keV; FuZE-Q held a stabilised pinch for more than 15 µs [ZAP]. These releases give no nTτ.
- **Path.** In December 2026 Zap said it will pursue fission first, then fission-fusion hybrids, then pure fusion [ZAP]. That removes its near-term pure-fusion plant claim (assessment).
- **Open problems (assessment).** Whether flow stabilisation holds as current rises, electrode erosion, repetition rate.
- **Cost/size.** No large magnets or lasers [ZAP]. Declared US$338 million [FIA].

### 8. Field-reversed configuration (TAE, Helion)
- **TAE measured.** C-2W 2021: T_i 3.5 keV, n_i 1.3×10¹⁹, τ_E 5 ms, nTτ 2.3×10¹⁷ [WH]. Its current machine forms FRCs with neutral beams alone, average beta about 90 % (P) [TAE-NC].
- **TAE path (C).** Skips the planned Copernicus device and goes to Da Vinci, a p-¹¹B power plant, early 2030s; Norm is being upgraded toward 100 million °C [TAE]. Declared US$1.5 billion [FIA].
- **Helion (C).** Polaris ran D-T in January 2026 and reports 150 million °C (about 13 keV); the previous machine reached 100 million °C. No density, confinement time or Q is given. Commercial fuel is D-³He; the Orion plant began building in July 2025 to supply Microsoft [HEL]. Declared US$1.5 billion [FIA].
- **Open problems (assessment).** FRC confinement scaling is established only at small size; p-¹¹B needs far higher triple product [PB11] and loses heavily to bremsstrahlung [RIDER]; Helion must first breed or make its ³He.
- **p-¹¹B status (P).** Alpha particles from p-¹¹B have been detected in a magnetically confined plasma (LHD) [PB11-LHD]; a small spherical tokamak reached H-mode with about 10 % boron [PB11]. Neither shows useful fusion power.

### 9. Magnetized target fusion (General Fusion)
- **Measured.** PCS-16 compression: nTτ from 6.3×10¹⁵ to 3.8×10¹⁶, T_i only 600 to 629 eV, stability lost [WH]. LM26: T_e about 1.1 to 1.2 keV, T_i inferred about 0.46 keV; papers submitted, not yet reviewed (C) [GF].
- **Path (C).** 10 keV, then net fusion energy 2028 and a plant in 2035; solid lithium liner driven by theta pinch over milliseconds [GF]. Declared about US$500 million [FIA].
- **Open problems (assessment).** Liner symmetry and impurities, plasma stability under compression, repetition with a liquid liner.

### 10. Magnetic mirror (WHAM, Realta)
- **Measured.** GOL-3 2007: T_i 2 keV, n 7×10²⁰, τ 0.9 ms, nTτ 1.3×10¹⁸. GDT 2018: 3×10¹⁵ [WH]. WHAM: mean ion energy above 2 keV (July 2026 data, DOE-certified, no paper yet) [WHAM].
- **Path (C).** Commercialise in the early 2030s, Wisconsin plant mid-2030s [WHAM]. Declared US$58.8 million [FIA].
- **Open problems (assessment).** End losses (the classic mirror problem), MHD stability, sloshing-ion microinstability, electron heat loss out the ends.
- **Cost/size.** Simple linear magnets; a modest device by fusion standards.

### 11. Inertial electrostatic confinement: fusor, polywell, orbitron
- **Measured.** University of Wisconsin steady-state D-D record 2.5×10⁸ neutrons/s at 150 kV and 100 mA (P) [FST]. Earlier the same lab reported 5×10⁹ n/s pulsed [UW].
- **Gain (*derived*).** D-D splits about evenly between a neutron branch and a proton branch with about 3.65 MeV average. 2.5×10⁸ n/s therefore means about 5×10⁸ reactions/s, 0.3 mW of fusion power from 15 kW of input: Q ≈ 2×10⁻⁸.
- **Theory.** Rider found bremsstrahlung losses prohibitive for the advanced fuels and large for D-D, no way to keep a useful non-Maxwellian ion distribution, fast ions lost much faster than they fuse, and electron losses intolerable for all fuels except perhaps D-T (P) [RIDER].
- **Polywell.** Electron confinement in a magnetic cusp improves at beta near 1 (measured in a small device) [PARK]. That does not show net power.
- **Orbitron.** Avalanche Energy, magnetic-electrostatic, 100 kWe to 5 MWe aim, US$104.2 million declared [FIA]. This survey found no published performance figure; it did not search deeply.

### 12. Dense plasma focus
- **Measured (P).** LPPFusion FF-1 at 60 kJ: single-shot mean ion energy 240 ± 20 keV and a yield double that of other devices at that energy [DPF]. Ion energy is not a thermal temperature of a confined plasma, and the abstract gives no n·τ or Q.
- **Open problems (assessment).** Yield scaling with current has historically stalled; electrode erosion; pulse rate.

### 13. Others
- **RFP and spheromak.** MST 1.9×10¹⁷, SSPX 1.1×10¹⁷ [WH]. Used as physics experiments.
- **Levitated dipole.** OpenStar's Junior: about 5.6 T REBCO magnet in a 5.2 m chamber, under 50 kW of microwave heating, first plasmas; the earlier LDX saw T_e about 200 eV at n_e about 10¹⁸ (pre) [OS]. Claimed net gain 2030, pilot 2034; US$29.4 million declared [FIA].
- **Muon-catalysed.** About 150 fusions per muon, roughly 5 GeV to make each muon, 0.5 to 1 % of muons stuck to the helium: no energy break-even at present (secondary source) [MUON].

## Ranking A: smallest compact plant that could reach net electricity

Ranked on how much measured evidence stands behind the claim first, size second (*estimate*). "Gap" is 3×10²¹ divided by the best measured nTτ in the family (*derived*; magnetic concepts only).

| Rank | Concept | Plant size claimed | Gap | Why here |
|---|---|---|---|---|
| 1 | High-field HTS tokamak (ARC class) | R0 4.6 m, 400 MWe [ARC3] | 4 (tokamak family); 40 on high-field machines alone | Best-validated scaling at the smallest radius; SPARC tests it soon |
| 2 | Spherical tokamak (STEP class) | R 3.6 to 4.3 m [STEP1] [STEP3] | ~480 | Smaller radius, but leans on confinement above scaling |
| 3 | Stellarator | R 12.5 m [T1] | ~50 | Steady and disruption-free, but not compact |
| 4 | Pulsed-power inertial | ~80 MJ pulser [PF] | ICF, see text | Possibly cheaper per joule; key gain step untested |
| 5 | Laser inertial | 400 MW [XC-ANS] | ICF, see text | Gain is real; the plant engineering is the farthest off |
| 6 | Sheared-flow Z-pinch | small [ZAP] | ~2500 | Smallest hardware if it scaled; developer now leads with fission |
| 7 | Mirror | not stated here | ~2300 | Simple geometry; new HTS results still early |
| 8 | FRC (pulsed or steady) | Helion, TAE plants (C) | ~13 000 (TAE); Helion unknown | Public data cannot support the schedule |
| 9 | Magnetized target | not stated here | ~80 000 | Compression has not yet raised temperature much |
| 10 | Dipole, plasma focus, IEC, RFP, muon | — | very large or not published | No demonstrated route |

**The honest answer for this lab:** no one, at any budget, has shown a net-electric fusion device, and none smaller than a several-metre tokamak has measured physics close to what it needs.

## Ranking B: what an individual or small lab could meaningfully test

No tritium in any of these. High voltage, stored capacitor energy, X-rays and neutrons are real hazards; safety is written before hardware.

| Rank | Experiment | What it can settle | What it cannot | Rough cost (*estimate*) |
|---|---|---|---|---|
| 1 | Gridded IEC fusor, D-D | Real fusion, measured neutron rate against voltage, current and pressure; vacuum, HV and detector skills | Anything about net power | CAD 3,000 project budget |
| 2 | Reactor design in software (systems codes, stellarator coil optimisation) | Reproduce SPARC/ARC/ITER points; find which assumptions carry a design | Whether those assumptions are true | computer time |
| 3 | Low-temperature magnetised plasma (small mirror or dipole, microwave heated, permanent magnets) | Confinement against field and pressure, probe measurements | Fusion: no neutrons at these temperatures | few thousand CAD |
| 4 | Low-power magnetic cusp electron trap | Electron confinement in a polywell-like geometry | Ion confinement, gain | few to tens of thousands CAD |
| 5 | Small dense plasma focus (kJ class) | Pulsed D-D neutrons, yield against current | Scaling to megajoules | tens of thousands CAD; lethal capacitor bank |
| 6 | Small tokamak or stellarator | Field geometry, coil manufacture, breakdown | Fusion-relevant confinement | tens of thousands CAD and up |
| 7 | Z-pinch, theta-pinch or FRC formation | Pinch stability at small scale | Reactor scaling | high, and hazardous |
| — | Laser ICF, magnetized target, muon | — | — | out of reach |

## Decisions

- Decided: **design the reactor track around a high-field HTS tokamak**, with a stellarator kept as the comparison case. It has the shortest measured gap at a compact radius. (The lab already benchmarks SPARC, ARC and ITER.)
- Decided: **the garage track stays with the D-D fusor** and is described as a neutron-producing experiment, never as a step toward net power.
- Decided: **second garage candidate is rank 3 (microwave-heated magnetised plasma)**, not a plasma focus: less stored energy, and it tests confinement, which the fusor does not. It needs its own safety file first.
- Decided: **reactor-scale costs are quoted in the source's currency** with CAD conversion only where it helps, at 1.4428 CAD per USD and 1.5506 CAD per EUR [BOC].
- Decided: **class letters and both rankings are this file's estimates**, not sourced facts.

## Not covered

- No cost study was found or opened for most concepts; their class letters rest on size and funding only.
- ICF gain requirements for a plant (driver efficiency × target gain) are not worked out here.
- Company schedules are claims; none has been checked against progress beyond the pages cited.

## Sources

- [WH] Wurzel & Hsu, "Progress toward fusion energy breakeven and gain as measured against the Lawson criterion", arXiv:2505.03834v6 (pre; original in Phys. Plasmas 29, 062103, 2022). https://arxiv.org/abs/2505.03834
- [IPP] Max Planck IPP, W7-X record announcement, June 2025. https://www.ipp.mpg.de/5532945/w7x
- [ITER-FAQ] ITER Organization FAQ. https://www.iter.org/faqs
- [PW] Physics World on the ITER delay. https://physicsworld.com/a/iter-fusion-reactor-hit-by-massive-decade-long-delay-and-e5bn-price-hike/
- [SPARC] Creely et al., J. Plasma Phys. 86, 865860502 (2020). https://doi.org/10.1017/S0022377820001257
- [ARC1] Sorbom et al., Fusion Eng. Des. (2015). https://arxiv.org/abs/1409.3540
- [ARC3] Hillesheim et al., J. Plasma Phys. 92, E69 (2026). https://doi.org/10.1017/S0022377826101706
- [CFS-TC] TechCrunch, January 2026. https://techcrunch.com/2026/01/06/commonwealth-fusion-systems-installs-reactor-magnet-lands-deal-with-nvidia
- [STEP1] Tholerus et al. https://arxiv.org/abs/2403.09460
- [STEP3] Meyer et al., IAEA FEC 2025. https://conferences.iaea.org/event/392/papers/35746/files/13475-Meyer_IAEA_FEC25_paper_v2.pdf
- [TE] Tokamak Energy, pilot plant design. https://tokamakenergy.com/usa/
- [PROX] Proxima Fusion, Stellaris announcement, February 2025. https://www.proximafusion.com/press-news/proxima-fusion-and-partners-publish-stellaris-fusion-power-plant-concept-to-bring-limitless-safe-clean-energy-to-the-grid
- [SPEC] IEEE Spectrum on stellarators. https://spectrum.ieee.org/stellarator
- [T1] Type One Energy team, Infinity Two plasma physics design, J. Plasma Phys. https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/infinity-two-fusion-pilot-plant-baseline-plasma-physics-design/EFAA8FF6D37C95272E9F53AEFFE087A7
- [LLNL] LLNL Lab Report, 23 May 2025. https://www.llnl.gov/news/lab-report/lab-report-may-23-2025
- [XC-TC] TechCrunch, June 2026. https://techcrunch.com/2026/06/03/the-worlds-largest-privately-owned-laser-just-turned-on/
- [XC-ANS] ANS Nuclear Newswire, Athena design. https://www.ans.org/news/article-8111/doe-approves-xcimer-laser-fusion-power-plant-design/
- [FE] Focused Energy roadmap, J. Fusion Energy. https://link.springer.com/article/10.1007/s10894-023-00363-x
- [PF] Pacific Fusion, pulser-driven IFE roadmap, arXiv:2504.10680 (pre). https://arxiv.org/html/2504.10680v1
- [PF-ANS] ANS Nuclear Newswire. https://www.ans.org/news/article-7739/fusion-simplification-demonstrated-by-pacific-fusion-and-sandia/
- [ZAP] Zap Energy, December 2026. https://www.zapenergy.com/updates/2026/12/zap-energy-clears-two-milestones-for-fusion-plasma-performance
- [HEL] Helion, February 2026. https://www.helionenergy.com/newsroom/helion-achieves-new-fusion-energy-milestones
- [TAE] TAE Technologies, November 2025. https://tae.com/tae-shortens-device-roadmap-prepares-for-commercial-era/
- [TAE-NC] Roche et al., Nature Communications 16, 3487 (2025). https://pmc.ncbi.nlm.nih.gov/articles/PMC11993635/
- [GF] ANS Nuclear Newswire on General Fusion. https://www.ans.org/news/article-8478/general-fusion-reports-electron-temperatures-exceeding-1-kev/
- [WHAM] ANS Nuclear Newswire, December 2026. https://www.ans.org/news/2026-12-11/article-8656/wham-reaches-ion-energies-greater-than-2-kev/
- [FST] Michalak et al., Fusion Sci. Technol. 72, 449 (2017), abstract. https://www.ans.org/pubs/journals/fst/article-41074/
- [UW] University of Wisconsin IEC results page (as of 2007). https://iec.neep.wisc.edu/results.php
- [RIDER] Rider, Phys. Plasmas 2, 1853 (1995), abstract at OSTI. https://www.osti.gov/biblio/165283
- [PARK] Park et al. (2014). https://arxiv.org/abs/1406.0133
- [DPF] Lerner et al., Phys. Plasmas 24, 102708 (2017). https://lppfusion.com/wp-content/uploads/2022/04/1.4989859.pdf
- [OS] OpenStar, Junior first results (pre). https://arxiv.org/html/2508.17691
- [PB11] EXL-50U p-¹¹B H-mode release. https://www.eurekalert.org/news-releases/1153145
- [PB11-LHD] Magee et al., Nature Communications (2023). https://pmc.ncbi.nlm.nih.gov/articles/PMC9941502/
- [MUON] Fusion Energy News, muon-catalysed fusion (secondary). https://www.fusionenergynews.com/kb/muon-catalyzed-fusion
- [FIA] Fusion Industry Association, The Global Fusion Industry Report 2026 (company-declared). https://www.fusionindustryassociation.org/wp-content/uploads/2026/07/2026-Global-Fusion-Industry-Report-FIA.pdf
- [BOC] Bank of Canada daily exchange rates, 2026-12-14. https://www.bankofcanada.ca/valet/observations/FXUSDCAD,FXEURCAD/json?recent=2
