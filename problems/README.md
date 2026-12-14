# Problems every fusion approach shares (ladder P1)

Read 2026-12-14. Recent results are in [research/watch.md](../research/watch.md). "Blocks" lines are sourced; the DOE roadmap cited often here (October 2025) is just over 12 months old (**old**). "Can we move it", "first contribution" and the pick are this file's judgement.

"We" means an open AI lab: simulation, open codes, data analysis, and small bench work once someone buys the parts. No tritium, no large neutron source, no large magnet.

"Shared" has limits: every approach needs cost and availability to work; D-T concepts share breeding, materials and neutron damage; magnetic ones share magnets, exhaust and control.

## Map

| # | Problem | Main blocker | Can we move it? | First contribution |
|---|---|---|---|---|
| P-1 | HTS magnets: quench, radiation, joints | No fusion-neutron lifetime data; quench hard to detect | **Yes**: shielding neutronics now; bench quench work later | Coil fluence and heating map with uncertainty |
| P-2 | Plasma-facing and structural materials | No data under fusion-like neutron damage | Little: modelling only | Activation and damage-energy tables for our builds |
| P-3 | Tritium breeding and inventory | No blanket ever built; extraction immature | **Yes**: open lab data exist to test against | Independent reproduction of the BABY 1 L experiments |
| P-4 | Heat exhaust | No validated divertor for a pilot plant | Partly: open edge codes, slow to validate | Divertor margin band for the baseline, including a narrow-channel case |
| P-5 | Disruptions and control | Predictors do not transfer; future machines have no data | Partly: open data and codes | Cross-shot benchmark on open MAST data |
| P-6 | Diagnostics | Sensors degrade under neutrons | Partly: simulation and open data | Equilibrium reconstruction without magnetics |
| P-7 | Neutron-damage testing | No prototypic source before the 2030s | Little | Compare proposed source designs on one footing |
| P-8 | Cost | Unproven models, optimistic learning rates | **Yes**, as analysis | Cost per design point with honest ranges |

## P-1 HTS magnets

**Blocks.** US DOE's roadmap says HTS magnets must still show quench-robust performance and tolerance to fusion-like neutrons.[^doe] Design fluence limits of 2 to 5 × 10²² n/m² rest on fission-spectrum data.[^cold] In-situ 14 MeV irradiation behaves differently from that picture: critical current fell during irradiation and recovered at room temperature, and the authors warn that service lifetimes may be substantially shorter than projected.[^insitu] Fast, reliable quench detection for large coils is still a major challenge, though temperature-based methods have been demonstrated on large insulated coils.[^epfl] Demountable joints that survive the loads are still an engineering barrier.[^joint]

**Can we move it.** Radiation: yes, on the design side. How much neutron flux reaches the coil depends on shield material, thickness, size and coil distance, all computable with open codes.[^cold] We cannot supply the missing material data. Quench: yes at bench scale, with LN2, short REBCO tape and fibre or voltage sensing (demo design in `demos/hts-coil/`, being built); findings on a small coil do not carry straight to a fusion magnet. Joints: bench resistance tests at 77 K, later.

**First contribution.** A map of coil fast fluence and nuclear heating against shield material, shield thickness and major radius, with TBR at the same points and two nuclear data libraries for the spread. Done when each number has an uncertainty and one published case is reproduced.

## P-2 Plasma-facing and structural materials

**Blocks.** There are no validated data on fusion-prototypic neutron damage, including helium and hydrogen made in the metal.[^doe] Tungsten alloys form embrittling precipitates beyond about 1 dpa of irradiation.[^wirr] RAFM steel has a window of roughly 325 to 550 °C.[^rafm] Liquid-metal surfaces are unproven at plant scale.[^doe] The 2026 US materials roadmap calls the behaviour of tungsten under sustained pilot-plant loads a critical gap.[^fmcr]

**Can we move it.** Little. Open tools can give activation, transmutation and damage energy for a design; they cannot replace irradiation data.

**First contribution.** For each design point, where the structure leaves its temperature window and how fast armour accumulates dpa.

## P-3 Tritium breeding and inventory

**Blocks.** No blanket has been built and validated, and continuous extraction is low maturity for solid and liquid breeders.[^doe] Self-sufficiency depends on burn fraction, fuelling efficiency, processing time and availability; one study (2020, **old**) finds it needs burn fraction × fuelling efficiency above 2% and processing in 1 to 4 hours.[^fuel] Salt transport properties are only partly settled.[^flibe]

**Can we move it.** Yes. MIT's LIBRA project publishes its run data and analysis code under the MIT licence.[^libra] Its 1 L ClLiF campaigns agree well with OpenMC and release is diffusion-limited.[^baby] An outside, open re-analysis can be checked against measurements, which almost nothing else on this list offers.

**First contribution.** Reproduce the BABY 1 L breeding ratio and release curve with our own OpenMC model and a transport model (TMAP8[^tmap] or a simpler one first), with uncertainty on the salt properties. Then write down a prediction for a FLiBe run before opening its data. The LIBRA team already compares with OpenMC, so the new part is the independent check, the uncertainty and the prediction.

## P-4 Heat exhaust

**Blocks.** No divertor solution is validated for pilot-plant exhaust; unmitigated heat flux in compact designs is projected above 10 GW/m².[^doe] One spherical-tokamak regime has a heat channel up to 10 times narrower than usual scalings.[^st40]

**Can we move it.** Partly. Hermes-3[^hermes] and UEDGE[^uedge] are open edge codes. Getting either to agree with an experiment is months of work, and public divertor data to compare with are limited.

**First contribution.** A margin band for the baseline from published scalings, narrow case included, before any edge simulation.

## P-5 Disruptions and control

**Blocks.** Predictors lack common multi-device benchmarks (2025, **old**),[^bench] and a new machine cannot collect the labelled disruptions supervised methods need.[^dis] A model that fits logged data can still fail in closed loop.[^closed]

**Can we move it.** Partly. MAST data is public[^fairmast] with a modelling benchmark on top,[^tokamark] and FreeGSNKE[^gsnke] and TORAX[^torax] allow closed-loop tests in simulation. MAST is a copper-coil spherical tokamak, so transfer to our baseline is not given.

**First contribution.** A test that scores a predictor on shots and campaigns it never saw, against a simple logistic baseline.

## P-6 Diagnostics

**Blocks.** Neutron fluences at DEMO sensors are expected to exceed ITER's by up to ten times,[^diag] and magnetic sensing for control may degrade.[^nonmag]

**Can we move it.** Partly. Reconstruction from non-magnetic signals has an open 133 GB challenge dataset.[^neurips]

**First contribution.** A baseline reconstruction on that data with its error against the magnetic answer.

## P-7 Neutron-damage testing

**Blocks.** The dedicated source, IFMIF-DONES, has only started site works, with full performance reported for 2034.[^dones] Other proposals are designs.[^lisrc]

**Can we move it.** Little. A D-D or small D-T source cannot reach damage doses.

**First contribution.** A table of proposed sources on flux, volume, spectrum and date. Lowest priority.

## P-8 Cost

**Blocks.** Projections assume 8 to 20% learning rates where comparable technologies show 2 to 8%.[^learn] There is no validated end-to-end plant model and availability is not yet a main design input.[^doe] Coil cost (2021, **old**)[^pilot] and inboard radial build (2025, **old**)[^step] drive the estimates.

**Can we move it.** Yes as analysis, with PROCESS[^process] and our own ranges. The number stays uncertain until machines exist.

**First contribution.** Cost per design point in the scan, at both learning-rate bands, with availability as a variable.

## Pick: P-1 (radiation side) first, P-3 second

- Decided: **first, HTS coil lifetime as a shielding and size problem.** The space between plasma and inboard coil sets machine size and so cost.[^step] It is the largest open design number we can act on from a computer, it uses the OpenMC model being built in `reactor/neutronics/`, and it feeds the neutronics rung (R3) and the design scan (R2). Its weakness: there is no fusion-spectrum lifetime data, so we report trades and ranges, not a lifetime.
- Decided: **second, tritium breeding and release against the LIBRA data.** It is the one problem here where open measurements can show us wrong soon and for free. It also checks the neutronics the first pick depends on.
- Not now: quench bench work needs parts bought (not our call to spend); it is the first bench item once they are. Exhaust is the biggest physics risk but slow to validate. Disruption work has open data but weaker transfer to our design.

## Sources

[^doe]: [DOE Fusion Science and Technology Roadmap, October 2025](https://www.energy.gov/sites/default/files/2025-10/fusion-s%26t-roadmap-101625.pdf)
[^cold]: [Parisi and Suh, Cold stellarator coils, arXiv 2611.20601 (preprint)](https://arxiv.org/html/2611.20601v1)
[^insitu]: [In-situ 14 MeV irradiation of REBCO, Supercond. Sci. Technol.](https://iopscience.iop.org/article/10.1088/1361-6668/ae4548)
[^epfl]: [Bykovskiy et al. (EPFL), temperature-based quench detection, Supercond. Sci. Technol.](https://iopscience.iop.org/article/10.1088/1361-6668/aea2da)
[^joint]: [Startorus demountable joint study, IAEA conference paper](https://conferences.iaea.org/event/392/papers/36436/files/13401-Manuscript%20of%20detachable%20joint.pdf)
[^fmcr]: [Ferry et al., U.S. Fusion Materials Community Roadmap (open copy at OSTI)](https://www.osti.gov/servlets/purl/3682468)
[^wirr]: [Irradiated tungsten alloys, npj Materials Degradation](https://www.nature.com/articles/s41529-026-00842-4)
[^rafm]: [RAFM steel review, Fusion Sci. Technol.](https://www.tandfonline.com/doi/full/10.1080/15361055.2026.2735744)
[^fuel]: [Fuel cycle self-sufficiency analysis, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/abbf35)
[^flibe]: [Tritium speciation and transport in molten FLiBe: parameters, uncertainties and validation priorities, arXiv 2611.28577 (preprint)](https://arxiv.org/abs/2611.28577)
[^libra]: [LIBRA project repositories](https://github.com/LIBRA-project/)
[^baby]: [BABY 1 L breeding experiments, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae6f31)
[^tmap]: [TMAP8](https://github.com/idaholab/TMAP8)
[^st40]: [ST40 overview, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae4a3c)
[^hermes]: [Hermes-3](https://github.com/boutproject/hermes-3)
[^uedge]: [UEDGE](https://github.com/LLNL/UEDGE)
[^bench]: [Disruption benchmark study, J. Fusion Energy](https://link.springer.com/article/10.1007/s10894-025-00495-2)
[^dis]: [Disruption prediction without big datasets, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae7e03)
[^closed]: [Learned models and closed-loop control, arXiv 2611.03690 (preprint)](https://arxiv.org/abs/2611.03690)
[^fairmast]: [fair-mast](https://github.com/ukaea/fair-mast)
[^tokamark]: [TokaMark, arXiv 2602.10132 (preprint)](https://arxiv.org/abs/2602.10132)
[^gsnke]: [FreeGSNKE](https://github.com/FusionComputingLab/freegsnke)
[^torax]: [TORAX v2.0.0](https://github.com/google-deepmind/torax/releases/tag/v2.0.0)
[^diag]: [Diagnostics under reactor neutron fluence, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/aeba9a)
[^nonmag]: [Reconstruction without magnetic sensors, arXiv 2609.01750 (preprint)](https://arxiv.org/abs/2609.01750)
[^neurips]: [Fusion Equilibrium Challenge](https://sophelio.io/fusion-equilibrium-challenge-neurips-2026-competition-1/)
[^dones]: [IFMIF-DONES, site works](https://ifmif-dones.es/dones-updates/ifmif-dones-construction-enters-a-new-phase-with-the-start-of-site-works/), [El País](https://elpais.com/extra/andalucia/2026-11-22/granada-en-la-carrera-por-la-energia-de-fusion.html)
[^lisrc]: [Lithium-target neutron source design, Nucl. Fusion](https://iopscience.iop.org/article/10.1088/1741-4326/ae9321)
[^learn]: [Experience rates for fusion, Nature Energy](https://www.nature.com/articles/s41560-026-02023-8)
[^pilot]: [Compact tokamak pilot plant cost study, Fusion Sci. Technol.](https://www.ans.org/pubs/journals/fst/article-49397/)
[^step]: [STEP integrated costing, J. Fusion Energy](https://link.springer.com/article/10.1007/s10894-025-00515-1)
[^process]: [PROCESS](https://github.com/ukaea/PROCESS/releases/tag/v3.3.0)
