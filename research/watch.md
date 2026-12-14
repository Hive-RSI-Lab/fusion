# Research watch: what changed in the last 12 months (ladder L1)

Window: 2025-12-14 to 2026-12-14, read 2026-12-14. Older items appear only where marked **old**.

Evidence tags, as in [concepts.md](concepts.md): **P** peer-reviewed or an official lab result page; **pre** preprint, conference paper or code release; **C** company statement; **press** secondary report.

"For us" is read against the current plan: a high-field HTS tokamak with D-T and a FLiBe blanket as the reactor baseline, a stellarator as the comparison case, and D-D-only home experiments ([concepts.md, Decisions](concepts.md#decisions)). The "For us" lines are this file's judgement, not sourced facts.

## The six that matter most

1. **Confinement may need more plasma current than we assume.** A preprint fit to the updated ITPA database says gigawatt-class tokamaks likely need about 20 MA or more, with a penalty for metal walls.[^ipfit] ARC V3A plans 1,133 MW at 12 MA.[^arc3] The peer-reviewed counter-case is DIII-D, which held high confinement above the density limit in a high poloidal beta regime with strong shaping and a close wall.[^d3d1] Such a regime could need less current (our reading). Run the baseline with that scaling as a downside case before trusting any Q.
2. **The divertor heat channel may be up to 10 times narrower** than the usual scalings in one spherical-tokamak regime.[^st40hf] Exhaust margin, not only confinement, can set the size.
3. **REBCO lifetime under fusion neutrons is essentially unmeasured.** Design limits of 2 to 5 × 10²² n/m² come from fission spectra, and fusion-neutron tests of REBCO tape have reached under 1/10,000 of that.[^cold] The first in-situ 14 MeV test saw critical current fall during irradiation and recover on warming to room temperature.[^insitu]
4. **Stellarator coils can perhaps be moved out of the neutron flux.** A preprint reports about 100 times less peak neutron flux and heating on coils moved more than 25 cm out, with a slightly changed plasma shape and more vessel shielding.[^cold]
5. **Litre-scale salt breeding experiments now have open data and match OpenMC.**[^baby]
6. **The open design stack got much stronger**: TORAX 2.0 with autodiff, FreeGSNKE 4.0, PROCESS 3.4, cfspopcon 9, OpenMC 0.16 (table below).

## Records and long pulses

| Date | Result | Tag | For us |
|---|---|---|---|
| 2026-12-10 | WEST (all tungsten) ran a deuterium plasma for 2,322 s with 2 MW heating, a record 4.6 GJ injected, about 40 million °C central, about 75% longer than February 2025.[^west] | P | Long pulses on tungsten walls are an engineering problem being solved; it says nothing about burning-plasma confinement. |
| 2026-09-29 | WEST reports machine and subsystem availability above 70% and over five hours of plasma a year; downtime includes vacuum-vessel water and air leaks, poloidal-field, control and cryogenic systems.[^westrel] | P | Design leak finding and repair access into actively cooled parts from the start. |
| 2026-08-25 | WEST long pulses see intermittent tungsten dust from deposits in the inner divertor.[^dust] | P | Add deposit and dust control to the divertor requirements. |
| 2026-12-11 | The all-HTS tokamak HH70 (Energy Singularity) says it ran 19,835 s at 18.7 kA, 1.422 GJ, past TRIAM-1M's 18,974 s of 2003; an earlier 11,339 s shot held 0.9 keV.[^hh70][^hh70b] | C | A small HTS tokamak can run for hours at very low current. No fusion relevance to the plasma; the magnet operation is the useful part. |
| 2026-06-20 and 2026-10-18 | NIF: 11th ignition shot 7.9 ± 0.4 MJ (target gain about 3.8), 12th 2.2 MJ. The record is still 8.6 MJ from April 2025 (**old**).[^nif] | P | Nothing for a magnetic design; shot-to-shot spread is large. |
| 2026-06-02 | KSTAR reported holding 100 million °C ion temperature for 102 s with a tungsten divertor. No primary KFE source was found.[^kstar] | press, unconfirmed | None until confirmed. |
| 2026-09 and 2026-10 | JT-60SA picked 23 experiments for a second campaign from early 2027; no new plasma data in the window.[^jt60] | P | Watch in 2027. |
| 2026-10-15 | W7-X campaign OP2.4 (mid-September to mid-December 2026) aims at 6 GJ throughput and pulses over 500 s; no results found yet.[^op24] The standing W7-X triple-product record (43 s) is from May 2025 (**old**).[^w7x] | P | The main update for the stellarator comparison case should come in 2027. |

## Confinement, density, stability

| Date | Result | Tag | For us |
|---|---|---|---|
| 2026-04-24 | Updated ITPA H-mode fit: current, size, heating power and elongation dominate; metal walls carry a penalty; triple product goes about as Ip²; GW-class likely needs Ip ≳ 20 MA.[^ipfit] | pre | Largest possible change to the baseline. Add this scaling beside IPB98(y,2) in the scan and report both. |
| 2026-11-16 | One density-limit threshold in edge collisionality across several machines, with fewer false alarms than Greenwald; suggests ITER and ARC may reach higher density than expected.[^dl] | pre | Check the operating density against it as well as Greenwald. |
| 2026-01 | EAST reached 1.3 to 1.65 times the Greenwald density using ECRH-assisted ohmic start-up.[^eastn] | P | Start-up and wall conditioning matter. It was not a burning H-mode flat-top, so do not size the baseline above Greenwald on it. |
| 2026-08-12 | DIII-D held H98 ≥ 1.5, Greenwald fraction ≥ 1.4 and toroidal beta ≥ 3% together (high poloidal beta, triangularity about 0.9, close wall); shots ended in an MHD mode.[^d3d1] | P | An upside case that needs strong shaping and a close wall; not the baseline. |
| 2026-06-08 | DIII-D high-poloidal-beta plasmas: pedestal density at or above Greenwald, betaN > 3, H98 about 1.2 to 1.7, with giant ELMs at the limit.[^d3d2] | P | Same: giant ELMs are not acceptable on a compact device. |
| 2026-03-23 | EAST: minute-long ELM-free H-mode with partial divertor detachment in a metal wall with a closed divertor.[^eastelm] | P | A closed, well-pumped divertor is a candidate route to no ELMs and detachment together. |
| 2026-09-23 | EAST H-mode scans: B·τE ∝ ν*^(-0.71 ± 0.32), weak beta dependence (exponent 0.24 ± 0.20).[^eastsc] | P | Extrapolation to low collisionality stays favourable, with wide error. |
| 2026-08-25 | Negative-triangularity scaling on DIII-D and TCV: confinement weakly improves with collisionality; size scaling between Bohm and gyro-Bohm.[^nt] | P | Keep negative triangularity as an exhaust-friendly option, not proven at reactor size. |
| 2026-05-14 | ST40 found a branch with scrape-off-layer heat-flux width up to 10 times narrower than established scalings.[^st40hf] | P | Carry a narrow-width case in divertor sizing. |

## HTS magnets

| Date | Result | Tag | For us |
|---|---|---|---|
| 2026-08-28 | CFS had tested 15 SPARC toroidal-field magnets and found them essentially alike despite manufacturing inconsistencies.[^cfsmag] | C | Series production of large REBCO magnets looks workable. |
| 2026-09-09 | Tokamak Energy Demo4: 13.7 T peak, 5,600 A, 77 to 17 K, 150 MPa transverse stress, about 10,000 h energised, more than 90 joints as expected, early transition detection, and a forced discharge at 12.5 T with no damage seen.[^demo4] | C | Strongest integrated evidence yet for jointed HTS coil sets with active quench avoidance. Data are not open. |
| 2026-09-15 | EPFL showed temperature-based quench detection on large insulated REBCO coils (twisted pairs, thermocouples, fibres), and calls fast, reliable detection still a major challenge for magnets storing megajoules and above.[^epfl] | P | Conductor copper fraction and dump design are sizing constraints; a small-lab target. |
| 2026-05-26 | Distributed optical-fibre sensing is being studied because voltage taps struggle with slow quench propagation and electromagnetic noise.[^ofdr] | P | Plan non-voltage sensing into coils from the start. |
| 2026-02-19 | First in-situ 14 MeV irradiation: REBCO Ic fell linearly (0.03 A per 10¹² n/cm²) at 40 K and recovered fully on room-temperature annealing, at fluences far below ex-situ critical values.[^insitu] | P | Ex-situ fluence limits may be optimistic. Keep shield margin; plan in-service Ic monitoring and warm-up anneals. |
| 2026-11-16 | Fusion-neutron tests of REBCO tape have reached under 1/10,000 of design fluence limits. In ARC, 15 cm more major radius with an all-TiH₂ shield cuts coil fluence eight times (the preprint's account of earlier work).[^cold] | pre | Shield material and radius are a strong lever; a trade our OpenMC model can reproduce. |
| 2026-11-16 | Stellarator coil optimisation with coils moved over 25 cm out: about 100 times less peak neutron flux and heating (with a slightly changed plasma shape and more vessel shielding), one third to half the tape at 4.2 K, no coil replacement in plant life.[^cold] | pre | Strengthens the stellarator comparison case on lifetime; worth reproducing with open tools. |
| 2026-07 | A neural quench surrogate reaches R² about 0.999 one step ahead and 0.92 ± 0.06 over 100 steps; long horizons on experimental data still need work.[^surq] | P | Do not put a surrogate in protection logic without tests on our own coil data. |

## Breeding blankets, tritium, materials, neutron sources

| Date | Result | Tag | For us |
|---|---|---|---|
| 2026-08-12 | US Fusion Materials Community Roadmap: names the most urgent plasma-facing and structural materials research for the next two to three years; how tungsten behaves under sustained pilot-plant loads is still a critical gap.[^fmcr] | P | Treat armour and structure limits as assumptions with wide bands. |
| 2026-07-01 | MIT's BABY, 1 L of ClLiF, four D-T generator campaigns: tritium breeding ratio six times the 100 ml runs, in good agreement with OpenMC; release at 630 to 750 °C was limited by diffusion in the salt, and H₂ in the carrier gas sped it up markedly.[^baby] | P | A benchmark for our neutronics, and a hydrogen sparge belongs in the FLiBe extraction design. |
| read 2026-12-14 | LIBRA lists ClLiF runs 1 to 12 done and FLiBe 1 L runs 1 to 4 active, growing to a 700 L stage.[^libra] | pre | FLiBe data to compare against should appear soon. |
| 2026-03-30 | A bubble-laden Ni-FLiBe interface changed measured permeability by up to 77%; the authors question earlier transport values.[^bubble] | pre | Carry wide bands on FLiBe transport properties. |
| 2026-11-21 | A review of hydrogen-isotope transport in FLiBe: retention and extraction predictions rest on chemistry and interface assumptions only partly resolved.[^flibe] | pre | Redox state and interface kinetics are the priority measurements. |
| 2026-12-14 | Kyoto Fusioneering and CNL's UNITY-2 tritium fuel-cycle facility in Ontario is still being built; latest step is the control system choice.[^unity] | C | A Canadian tritium facility to follow. Our track handles no tritium. |
| 2026-03-16 | UKAEA-Eni's H3AT tritium loop: full commissioning due 2030.[^h3at] | P | No integrated fuel-cycle data before then. |
| 2026-10-13 | Review: irradiation-limited RAFM steel window about 325 to 550 °C; helium synergy, creep and welds under a fusion spectrum unqualified.[^rafm] | P | A FLiBe blanket at 500 to 700 °C runs past much of that window. Check the structural material early. |
| 2026-07-09 | W, K-doped W and W-3Re irradiated to about 0.5 dpa formed Re/Os-rich precipitates; beyond about 1 dpa these harden and embrittle.[^wirr] | P | Tungsten armour life is short against reactor doses; make it replaceable. |
| 2026-09-22 | Modelling for a Tokamak Energy liquid-lithium film experiment aimed at fast flow under magnetic field.[^lifilm] | P | Keep solid tungsten as baseline. |
| 2026-09-17 | IFMIF-DONES site works started; full performance reported as 2034.[^dones][^dones2] | P, press | No prototypic-neutron materials data in our planning horizon. |
| 2026-08-19 | A lithium-target source design claims more than 50 cm³ above 10 dpa a year with under 40 mA of deuterons.[^lisrc] | P | A cheaper path on paper only. |
| 2026-08-27 | Astral ran D-T for 60 hours and passed 10¹¹ n/cm², opening commercial access.[^astral] | press (trade body) | Small D-T sources serve breeding, activation and detector tests, not damage studies. |

## Cost

| Date | Result | Tag | For us |
|---|---|---|---|
| 2026-03-23 | Fusion cost projections assume 8 to 20% learning rates; technologies of fusion-like size and complexity show 2 to 8%.[^learn] | P | Do not assume first-of-a-kind cost falls fast. Report cost at 2 to 8%. |

## Private companies

All are **C** (company statement) or press unless marked, and none has shown net electricity.

| Company | What, when | For us |
|---|---|---|
| CFS | SPARC almost 80% complete and ARC preconceptual design approved by DOE (August 2026); ARC aims at 400 MW net.[^cfs80] Cryogenic system reached the 8 K magnet temperature (September).[^cfs8k] Turn-on expected 2027; planned Q > 1 routes are L-mode at 12.2 T or H-mode at 8 to 9 T (November).[^cfsq] | SPARC is the benchmark that will test our baseline; its 2027 data matter most. |
| Helion | Polaris reports measurable D-T fusion at 150 million °C (February); no Q, yield or electricity figure.[^helion] Washington licences received for the Orion plant site (June).[^orion] | No design change until peer-reviewed energy data. |
| TAE | Upgrades to take its Norm machine from 70 to 100 million °C in 2027.[^tae] Trump Media shareholders approved the merger (14 December).[^tmtg] | None. |
| Tokamak Energy | ST40 reached 1 MA, triple product about 8 ± 2 × 10¹⁸ m⁻³ keV s (December 2025).[^st40] Demo4 above. | ST confinement data point; magnets are the news. |
| Zap Energy | 2.4 GPa peak pressure above 1 keV in FuZE-3, longer stable columns in FuZE-Q (December).[^zap] Liquid bismuth loop past 1,000 hours (August).[^zapbi] | Liquid-metal loop experience is transferable; the pinch is not our route. |
| Realta Fusion | Over 2 keV average ion energy in the WHAM HTS mirror (data July, announced December).[^realta] Hundreds of watts extracted directly from plasma, not net (July).[^realtadec] | Shows an HTS mirror working; relevant if we revisit linear machines. |
| Thea Energy | $100M raise after DOE certified the Helios planar-coil stellarator preconceptual design (May).[^thea] Full-field planar coil test planned with MIT (November).[^theamit] Eos (12 coils, about 300 shaping magnets, about 16 T, 2030) planned.[^eos] | Planar coils would make a stellarator far easier to build; wait for the coil test. |
| Type One Energy | $200M raise and initial fusion operating licence at TVA's Bull Run site (October); Infinity One ground-breaking now first half of 2027.[^typeone][^typeone2] | No hardware results yet. |
| Proxima Fusion | First radial plate of the model coil made, coil untested; net-energy demonstrator planned for the early 2030s.[^proxima] | Watch the model coil. |
| General Fusion | LM26 reached 1.1 keV electrons before peak compression, Thomson-measured, submitted for peer review (October).[^gf] Says capital in place should fund it to the 10 keV and Lawson milestones by end 2028.[^gfq3] | None. A Canadian company to know for regulation and suppliers. |
| Pacific Fusion / LLNL | Marx generator prototype: 3,000 shots at 60 GW, 100 ns (July).[^marx] | Pulsed power, not our route. |
| OpenStar | Levitated a half-tonne superconducting dipole with plasma above a million °C (February).[^openstar] | None. |

## Open codes, datasets and control

Licence and latest release were read from each repository on 2026-12-14.

| Date | Tool or data | For us |
|---|---|---|
| 2026-11-04 | TORAX 2.0 (Apache-2.0): compiled time loop, forward and reverse autodiff.[^torax] | Gradient-based scenario optimisation for the baseline. |
| 2026-11-25 | cfspopcon 9.0.2 (MIT), with a plugin system since 9.0.0.[^popcon] | Add the new confinement scaling as a plugin. |
| 2026-12-01 | PROCESS 3.4.3 (MIT); 3.3.0 removed f-values, breaking old inputs.[^process] | Cost and radial-build cross-check; write inputs for the new format. |
| 2026-12-03 | FreeGSNKE 4.0.0 (LGPL-3.0).[^gsnke] A pulse design tool built on it was checked against MAST-U flat tops.[^fpdt] | Free-boundary shape and position control in simulation. |
| 2026-08-05 | OpenMC 0.16.0 (MIT): surface-flux tallies, source biasing, coupled neutron-photon pulse height.[^openmc] | Better coil-fluence and detector estimates. |
| 2026-12-14 | TMAP8 (LGPL-2.1), tritium transport and fuel cycle on MOOSE; active, no tagged release.[^tmap] | The tool for breeding-to-extraction modelling. |
| 2026-11-17 | Bluemira 2.16.0 (LGPL-2.1) switched to CadQuery by default; a paper shows radial build to CAD to neutronics in minutes.[^bm][^bmp] | Candidate for geometry generation instead of writing our own. |
| 2026-12-01 | FUSE 1.2.2 (Apache-2.0), integrated plant simulation.[^fuse] | A second integrated model to cross-check against. |
| 2026-11-21 | FiQuS 2026.11.0 (GPL-3.0), CERN's quench simulation package; points to an open 3-D tool for no-insulation HTS pancakes.[^fiqus] | For the HTS coil demo. |
| 2026-11-20 | fusion_surrogates 0.4.9 (Apache-2.0); holds only the QLKNN transport model.[^surr] | Fast turbulent transport inside TORAX. |
| 2026-03-20 | DisruptionPy 0.14 (MIT) builds disruption datasets; data server access is separate.[^dpy] | Tooling only without data access. |
| 2026-02 to 2026-11 | MAST data is public (fair-mast),[^fairmast] with TokaMark, a benchmark of 14 modelling tasks.[^tokamark] | Real tokamak data we can use today. |
| 2026-08-11 | NeurIPS 2026 challenge: 133 GB, reconstruct plasma shape from non-magnetic diagnostics only.[^neurips] | Direct test bed for radiation-tolerant control. |
| 2026-10-27 | A learned plasma model that fits logged data well need not work in closed loop.[^closed] | Accept learned control only on closed-loop tests. |
| 2026-08-21 | A simulation-trained RL vertical controller ran on EXL-50U with 1 to 5 mm error, comparable to PID.[^rl] | Keep PID or LQR as baseline. |
| 2026-06-07 | Synthetic diagnostics from NIMROD raised zero-shot disruption warning accuracy on J-TEXT from 50% to 57%.[^nimrod] | Simulation helps, modestly. |
| 2026-07-14 | Future devices cannot gather the labelled disruption data that supervised predictors need.[^dis] | Plan for physics-based or transfer predictors. |
| 2026-12-08 | Neutron fluences at DEMO magnetic sensors are expected to exceed ITER's by up to ten times; the sensors are still at proof-of-concept readiness.[^diag] | Run neutronics at every diagnostic location. |
| 2026-06-05 | Antimony Hall sensors shifted at most 2.3% in sensitivity after 1.4 × 10²⁰ cm⁻² fast neutrons, in an ongoing test in a fission research reactor, as reported by the team running it.[^hall][^halltest] | A candidate for magnetic sensing beside inductive coils. |

## What this changes in the plan

- Decided: the design scan (R2) reports every point under IPB98(y,2) **and** the 2026 current-dominated scaling, until peer review settles it.
- Decided: divertor sizing carries a narrow heat-flux-width case; coil lifetime is listed as a top design risk, not a solved number.
- Decided: the stellarator stays as comparison case only, but coil-distance optimisation is worth a trial (see [problems](../problems/README.md)).
- Home experiments: nothing found in the window changes the D-D fusor plan. The useful small-scale items are HTS coil quench sensing and open-data analysis.

## Not found or not checked

Not finding something is not proof it does not exist. Searched and not found: a primary source for the KSTAR 102 s claim; W7-X OP2.4 results; new JT-60SA plasma data; a Helion electricity result; measured hardware results from Type One or Proxima; an update to the ISS04 stellarator scaling.

## Sources

[^ipfit]: [Revisiting confinement scalings and fusion performance, arXiv 2604.22728](https://arxiv.org/abs/2604.22728)
[^arc3]: [Hillesheim et al., ARC physics basis, J. Plasma Phys. 92, E69 (2026)](https://doi.org/10.1017/S0022377826101706), values as read in [reactor/benchmarks.md](../reactor/benchmarks.md)
[^st40hf]: [ST40 overview, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae4a3c)
[^cold]: [Parisi and Suh, Cold stellarator coils that outlast power plant lifetime, arXiv 2611.20601](https://arxiv.org/html/2611.20601v1)
[^insitu]: [In-situ 14 MeV irradiation of REBCO, Supercond. Sci. Technol.](https://iopscience.iop.org/article/10.1088/1361-6668/ae4548)
[^fmcr]: [Ferry et al., U.S. Fusion Materials Community Roadmap, Curr. Opin. Solid State Mater. Sci. 43 (open copy at OSTI)](https://www.osti.gov/servlets/purl/3682468)
[^baby]: [BABY 1 L breeding experiments, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae6f31)
[^west]: [CEA, WEST record](https://www.cea.fr/presse/Pages/actualites-communiques/energies/fusion-nucleaire-tokamak-west-etablit-nouveau-record-mondial.aspx)
[^westrel]: [WEST reliability, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/aea832)
[^dust]: [Tungsten dust in WEST long pulses, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae9490)
[^hh70]: [Energy Singularity, 19,835 s](https://energysingularity.cn/en/news/index.php/2026/12/11/hh70-sets-new-world-record-for-longest-tokamak-discharge/)
[^hh70b]: [Energy Singularity, 11,339 s](https://energysingularity.cn/en/news/index.php/2026/12/08/hh70-achieves-steady-state-plasma-operation-at-10-million-degrees-celsius-for-more-than-10000-seconds/)
[^nif]: [LLNL, Achieving fusion ignition](https://lmf.llnl.gov/science/achieving-fusion-ignition)
[^kstar]: [Fusion Energy News on KSTAR](https://www.fusionenergynews.com/story/kstar-sustains-100-million-degree-plasma-for-102-seconds-in-tungsten-divertor-ca)
[^jt60]: [EUROfusion, JT-60SA experiments](https://euro-fusion.org/eurofusion-news/jt-60sa-selects-23-experiments-for-its-upcoming-op2-campaign/)
[^op24]: [EUROfusion, W7-X OP2.4](https://euro-fusion.org/eurofusion-news/wendelstein-7-x-op2-4-experimental-campaign/)
[^w7x]: [IPP, W7-X record](https://www.ipp.mpg.de/5532945/w7x)
[^dl]: [Collisionality scaling of the tokamak density limit, arXiv 2611.21899](https://arxiv.org/abs/2611.21899v1)
[^eastn]: [EAST beyond the Greenwald density](https://pmc.ncbi.nlm.nih.gov/articles/PMC12757026/)
[^d3d1]: [DIII-D high poloidal beta, Nucl. Fusion ae93dc](https://iopscience.iop.org/article/10.1088/1741-4326/ae93dc)
[^d3d2]: [DIII-D high poloidal beta, Nucl. Fusion ae712d](https://iopscience.iop.org/article/10.1088/1741-4326/ae712d)
[^eastelm]: [EAST ELM-free detached H-mode, Phys. Rev. Lett.](https://journals.aps.org/prl/abstract/10.1103/7r3f-dqft)
[^eastsc]: [EAST dimensionless scans, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/aea172)
[^nt]: [Negative triangularity scaling, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae96c6)
[^cfsmag]: [CFS, Why CFS is confident](https://blog.cfs.energy/why-cfs-is-confident-well-demonstrate-net-fusion-energy-q1/)
[^demo4]: [Tokamak Energy, Demo4 campaign](https://tokamakenergy.com/2026/09/09/tokamak-energy-completes-world-leading-fusion-magnet-campaign-validating-technology-for-commercial-hts-systems/)
[^epfl]: [Bykovskiy et al. (EPFL), temperature-based quench detection on REBCO coils, Supercond. Sci. Technol.](https://iopscience.iop.org/article/10.1088/1361-6668/aea2da)
[^ofdr]: [Optical-fibre quench detection, Supercond. Sci. Technol.](https://iopscience.iop.org/article/10.1088/1361-6668/ae6984)
[^surq]: [HTS quench surrogate, Supercond. Sci. Technol.](https://iopscience.iop.org/article/10.1088/1361-6668/ae7881)
[^libra]: [LIBRA project](https://libra-project.github.io/libra-project-website/)
[^bubble]: [Hydrogen permeation with bubbles at a Ni-FLiBe interface, arXiv 2603.28991](https://arxiv.org/abs/2603.28991)
[^flibe]: [Tritium speciation and transport in molten FLiBe: parameters, uncertainties and validation priorities, arXiv 2611.28577](https://arxiv.org/abs/2611.28577)
[^unity]: [Kyoto Fusioneering, UNITY-2](https://kyotofusioneering.com/en/news/2026/12/14/5332)
[^h3at]: [UK government, H3AT partnership](https://www.gov.uk/government/news/ukaea-eni-tritium-loop-facility-expands-international-partnership)
[^rafm]: [RAFM steel review, Fusion Sci. Technol.](https://www.tandfonline.com/doi/full/10.1080/15361055.2026.2735744)
[^wirr]: [Irradiated tungsten alloys, npj Materials Degradation](https://www.nature.com/articles/s41529-026-00842-4)
[^lifilm]: [Liquid lithium film modelling, Fusion Sci. Technol.](https://www.tandfonline.com/doi/full/10.1080/15361055.2026.2723377)
[^dones]: [IFMIF-DONES, site works](https://ifmif-dones.es/dones-updates/ifmif-dones-construction-enters-a-new-phase-with-the-start-of-site-works/)
[^dones2]: [El País on IFMIF-DONES](https://elpais.com/extra/andalucia/2026-11-22/granada-en-la-carrera-por-la-energia-de-fusion.html)
[^lisrc]: [Lithium-target neutron source design, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae9321)
[^astral]: [NIA, Astral Systems](https://www.niauk.org/astral-systems-opens-commercial-access-to-fusion-testing-following-successful-dt-validation/)
[^learn]: [Experience rates for fusion, Nature Energy](https://www.nature.com/articles/s41560-026-02023-8)
[^cfs80]: [CFS, SPARC progress](https://blog.cfs.energy/sparc-progress-doe-milestone-approvals-reflect-cfs-power-plant-maturity/)
[^cfs8k]: [Fusion Future on SPARC cryogenics](https://fusion-future.com/news/cfss-sparc-cryogenic-system-hits-8-kelvin-target)
[^cfsq]: [CFS, How we will rev up SPARC](https://blog.cfs.energy/how-cfs-will-rev-up-our-sparc-tokamak-for-its-q1-fusion-moment/)
[^helion]: [Helion, new milestones](https://www.helionenergy.com/newsroom/helion-achieves-new-fusion-energy-milestones)
[^orion]: [Helion, regulatory milestone](https://www.helionenergy.com/newsroom/helion-clears-key-regulatory-milestone-on-the-path-to-building-and-operating-the-worlds-first-fusion-power-plant)
[^tae]: [TAE, Norm upgrade release](https://www.prnewswire.com/news-releases/tae-technologies-upgrades-norm-fusion-reactor-to-underpin-commercial-development-302941442.html)
[^tmtg]: [Merger vote report](https://finviz.com/news/433420/trump-media-technology-group-shareholders-approve-the-proposed-merger-with-tae-technologies)
[^st40]: [Tokamak Energy, ST40 results](https://tokamakenergy.com/2025/12/19/knockout-results-from-tokamak-energys-record-breaking-st40-ends-2025-on-a-high/)
[^zap]: [Zap Energy, two milestones](https://www.zapenergy.com/updates/2026/12/zap-energy-clears-two-milestones-for-fusion-plasma-performance)
[^zapbi]: [Zap Energy updates](https://www.zapenergy.com/updates)
[^realta]: [Realta Fusion release](https://www.prnewswire.com/news-releases/realta-fusion-achieves-plasma-temperatures-hotter-than-the-center-of-the-sun-in-magnetic-mirror-fusion-machine-302960872.html)
[^realtadec]: [Energies Media on Realta direct extraction](https://energiesmedia.com/direct-energy-extraction-plasma-fusion/)
[^thea]: [Thea Energy Series B](https://thea.energy/press-release/thea-energy-raises-100-million-series-b-funding-to-build-scalable-fusion-power-plants/)
[^theamit]: [Thea and MIT PSFC coil programme](https://markets.businessinsider.com/news/stocks/thea-energy-collaborates-with-mit-s-plasma-science-and-fusion-center-on-planar-coil-magnet-program-1036714473)
[^eos]: [heise on Thea Eos, archived](https://web.archive.org/web/20261116115240/https://www.heise.de/en/news/Thea-Energy-and-MIT-test-planar-HTS-magnets-for-potential-fusion-plant-11513058.html)
[^typeone]: [Type One Series B](https://finance.yahoo.com/energy/articles/type-one-energy-completes-200m-120100909.html)
[^typeone2]: [ENR on Type One](https://www.enr.com/articles/63801-type-one-raises-200m-in-series-b-round-as-tennessee-fusion-project-nears-construction)
[^proxima]: [NEI Magazine on Proxima](https://www.neimagazine.com/news/german-stellarator-secures-first-radial-plate/)
[^gf]: [UK government, General Fusion milestone](https://www.gov.uk/government/news/ukaea-general-fusion-announce-magnetised-target-fusion-milestone)
[^gfq3]: [General Fusion Q3 2026 results](https://generalfusion.com/post/general-fusion-reports-third-quarter-2026-results/)
[^marx]: [LLNL and Pacific Fusion Marx generator](https://finance.yahoo.com/energy/articles/lawrence-livermore-pacific-fusion-collaboration-140000736.html)
[^openstar]: [The Hindu BusinessLine on OpenStar](https://www.thehindubusinessline.com/news/science/nuclear-fusion-start-up-claims-major-advancein-new-zealand-trial/article70645877.ece)
[^torax]: [TORAX v2.0.0](https://github.com/google-deepmind/torax/releases/tag/v2.0.0)
[^popcon]: [cfspopcon releases](https://github.com/cfs-energy/cfspopcon/releases/tag/v9.0.0)
[^process]: [PROCESS v3.3.0 notes](https://github.com/ukaea/PROCESS/releases/tag/v3.3.0)
[^gsnke]: [FreeGSNKE](https://github.com/FusionComputingLab/freegsnke)
[^fpdt]: [FreeGSNKE pulse design tool, arXiv 2603.28513](https://arxiv.org/abs/2603.28513)
[^openmc]: [OpenMC v0.16.0](https://github.com/openmc-dev/openmc/releases/tag/v0.16.0)
[^tmap]: [TMAP8](https://github.com/idaholab/TMAP8)
[^bm]: [Bluemira v2.16.0](https://github.com/Fusion-Power-Plant-Framework/bluemira/releases/tag/v2.16.0)
[^bmp]: [Bluemira workflows, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/aea584)
[^fuse]: [FUSE.jl](https://github.com/ProjectTorreyPines/FUSE.jl)
[^fiqus]: [FiQuS on PyPI](https://pypi.org/project/fiqus/)
[^surr]: [fusion_surrogates](https://github.com/google-deepmind/fusion_surrogates)
[^dpy]: [DisruptionPy](https://github.com/MIT-PSFC/disruption-py)
[^fairmast]: [fair-mast](https://github.com/ukaea/fair-mast)
[^tokamark]: [TokaMark, arXiv 2602.10132](https://arxiv.org/abs/2602.10132)
[^neurips]: [Fusion Equilibrium Challenge](https://sophelio.io/fusion-equilibrium-challenge-neurips-2026-competition-1/)
[^closed]: [Learned models and closed-loop control, arXiv 2611.03690](https://arxiv.org/abs/2611.03690)
[^rl]: [RL vertical control on EXL-50U, arXiv 2608.20901](https://arxiv.org/abs/2608.20901)
[^nimrod]: [Disruption prediction with NIMROD synthetic data, arXiv 2606.08462](https://arxiv.org/abs/2606.08462)
[^dis]: [Disruption prediction without big datasets, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae7e03)
[^diag]: [Diagnostics under reactor neutron fluence, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/aeba9a)
[^hall]: [Ďuran et al., antimony Hall sensors with W–Ti barriers, Plasma Phys. Control. Fusion](https://iopscience.iop.org/article/10.1088/1361-6587/ae6c59)
[^halltest]: [Ivanek et al., high-fluence irradiation test of antimony Hall sensors, Plasma Phys. Control. Fusion](https://doi.org/10.1088/1361-6587/ae5cd1)
