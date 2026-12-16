# Home experiments (garage track, D1)

Small experiments one person can build at home. Each one shows something you can see, and each tests one piece of a fusion reactor (`reactor/`) or the fusor (`fusor/`) at small scale.
This page lists the candidates, scores them and picks the first three. Each pick gets a full build package in its own folder with the same pieces as the fusor:
- `safety.md`
- CAD
- boards
- firmware and host software with tests
- `BOM.csv`
- `BUILD.md`
- a review

Ground rules, the same as the fusor:
- D-D only, no tritium, ever.
- Safety is written before any hardware.
- Nothing is bought here: every BOM is costed with links and the buying is left to the builder.

## Scores

- **Cost** is the build cost in Canadian dollars (CAD) for one person starting from nothing but hand tools and a bench supply.
  - A figure without "est." comes from a page that was opened. The footnote gives the page.
  - "est." marks an engineering estimate, where no price page was found. The folder's `BOM.csv` replaces it with costed parts once that demo is built.
  - US and euro prices are converted at 1.40 CAD/USD and 1.55 CAD/EUR (round rates, not a quote).
- **Hazard** runs 1 to 5:
  - 1: nothing worse than a kitchen.
  - 3: one serious hazard, controlled by a written procedure: cryogens, HV at current-limited mA, vacuum glass.
  - 5: stored energy or radiation that can kill in one mistake.
- **Show** runs 1 to 5: how well it plays in a short video or a live demo to people who are not physicists.
- **Reactor** runs 1 to 5: how directly the result bears on a risk in the reactor or the fusor. The column names the risk.

## Candidates

| # | Demo | Cost (CAD) | Hazard | Show | Reactor | Reactor risk it bears on | Prior builds and published numbers |
|---|---|---|---|---|---|---|---|
| 1 | **hts-coil**: REBCO tape pancake coils in liquid nitrogen. One no-insulation (NI) coil and one insulated coil, with a coil-driver and quench-detector board. Measures critical current, field and quench, and shows the NI coil's field lagging its current | 5,400 with estimates (`hts-coil/BOM.csv`; 4,900 renting the dewar; the first guess was 1,200-1,800) | 3 (LN2, 60-90 A at < 4 V) | 4 | 5 | HTS magnets: the NI winding and quench detection that the tokamak's TF coils depend on | 4 mm REBCO carries ≥ 165 A at 77 K self-field[^fuji]; Chinese tape 300-550 A/cm width[^sstc]. NI pancakes survived 2.3× Ic in LN2[^hahn]. The CFS/MIT TF model coil (NI) reached 20.1 T at 40.5 kA and was damaged by an open-circuit quench at 31.5 kA[^tfmc]. No hobby REBCO coil build was found; the nearest is a home-made YBCO pellet[^nilered] |
| 2 | **glow-paschen**: a glass or steel vacuum chamber with two electrodes and a 2 kV, 10 mA supply. Plots the Paschen curve for air, argon and helium, and shows the glow structure | 4,330 with estimates (`glow-paschen/BOM.csv`: 3,340 priced from opened pages, 990 estimated; 460 of it the optional argon and helium cylinders and regulator; the first guess was 700-1,200) | 3 (2 kV current-limited, vacuum) | 4 | 4 | Plasma start-up: tokamak breakdown and burn-through, where ITER may apply only 0.35 V/m[^iter]. It also shakes down the fusor's vacuum, gauges and HV practice at low voltage | Paschen minima: air 327 V at 0.567 Torr·cm, argon 137 V, H2 273 V, He 156 V, N2 251 V[^chen]. An undergraduate He rig broke down at 0.8-2.0 kV between 50 and 700 mtorr[^ntu]. The AAPT lab uses a 2000 V, 20 mA supply at 3-300 Pa[^aapt] |
| 3 | **mirror-probe**: a permanent-magnet magnetic mirror inside chamber #2, with a Langmuir probe and a small spectrometer. Shows the glow pinned to the field lines and measures electron temperature and density | +2,311 with estimates on top of #2 (`mirror-probe/BOM.csv`: 1,495 priced, 816 estimated, 220 of the estimate the probe board; the first guess was 600-900) | 3 (as #2, plus strong magnets) | 5 | 4 | Plasma diagnostics (Te, ne, impurity lines) and magnetic confinement along field lines: the mirror line that WHAM and Realta follow[^wham] | A two-stack NdFeB mirror (1.25 T internal) with hot-filament plasma gave Langmuir Te > 1 eV[^ucc]. Home-made probes in a He DC glow gave Te = 17.8 ± 0.2 eV[^ntu]. Hamamatsu C12880MA micro-spectrometer: USD 312.40[^hama] |
| 4 | **ybco-float**: a YBCO puck levitating and pinned over a magnet track in LN2 | 250 (kit USD 179[^arbor]) + LN2 | 2 (LN2 in small cups) | 5 | 1 | HTS flux pinning only: shows the material, not a magnet | Arbor Scientific kit, USD 179[^arbor]. U of Toronto lecture demo pucks, USD 75 each[^uoft] |
| 5 | **terrella**: a dipole magnet inside a vacuum bell, glowing as an aurora (Planeterrella) | 8,000-12,000 (about 5,000 EUR with a borrowed pump, 8,000 EUR new[^plan]) | 3 (HV at mA, vacuum) | 5 | 3 | Dipole confinement: LDX[^ldx] and OpenStar's Junior, which made first plasma in late 2024[^openstar] | Planeterrella: about 10 Pa, over 300 V, 0.1-1 mA, about 0.5 T at the magnet face[^plan] |
| 6 | **star-fusor**: the fusor's grid in air at 3-4 kV with no deuterium, showing "star mode" | +400-700 est. on top of #2 | 4 (X-rays possible from about 5 kV, so a survey meter is needed) | 5 | 3 | IEC grid behaviour, the fusor's first light | Star mode at 3-4 kV in air in a bell-jar demo, 1-10 µm, 5-20 mA[^hull]. X-rays are reported from as low as 5 kV (forum comment, not measured)[^hadiy] |
| 7 | **bubble-neutron**: bubble dosimeters that grow a visible bubble per neutron | 300-600 est. (no price published) | 1 | 4 | 3 | Neutron measurement for fusor F1 (cross-check of the He-3 counter) | BTI BD-PND: 0.1-3.7 bubbles/µSv, zero gamma response, reusable[^bti] |
| 8 | **he3-counter**: a He-3 proportional tube in a moderator, with a counting board | 1,500-4,000 est. (surplus tube) | 2 (HV at µA) | 2 | 4 | Fusor neutron yield: the F1 detector itself | Mirion PNH 25: 1.3 cps/nv[^pnh]. Fusor neutrons are fast and must be moderated first[^msg234] |
| 9 | **gamma-spec**: a NaI(Tl) or CsI scintillator on a SiPM with a microcontroller pulse-height spectrometer | 300-450 (parts under USD 200 + crystal[^ogd]) | 1 | 3 | 3 | X-ray and activation monitoring around the fusor | Open Gamma Detector: parts under about USD 200, open hardware[^ogd] |
| 10 | **cloud-chamber**: an alcohol diffusion cloud chamber on dry ice | 80-150 est. | 2 (dry ice: burns, CO2 in a closed room) | 5 | 1 | Radiation literacy and background, not a reactor risk | CERN S'Cool LAB manual: box about 20×30×15 cm, > 90 % isopropanol, black plate on dry ice[^scool] |
| 11 | **can-crusher**: a capacitor bank dumped through a one-turn coil | 1,000-2,500 est. | 5 (lethal stored energy at > 3 kV) | 5 | 3 | Pulsed power, and magnet energy dump during a quench | CU Boulder teaching crusher: > 3000 V, ignitron, 10 ft keep-out, 80-90 dB[^cu]. A hobby bank of 11,344 J[^bank] |
| 12 | **mini-pinch**: a small Z-pinch or plasma focus at under 1 kJ | 2,000-4,000 est. | 5 (stored energy, X-rays) | 4 | 3 | Pinch confinement (the Zap line: Te of 1-3 keV with fusion neutrons[^zap]) | No hobby dense plasma focus with neutrons was found; lab numbers only[^zap] |
| 13 | **paul-trap**: spores held in an AC quadrupole field | 250-500 est. | 4 (kV from a mains transformer) | 5 | 1 | Charged-particle trapping in oscillating fields: an idea, not a reactor risk | A school trap ran from mains via a 60× transformer to 6000 V; spores of 26 µm trapped at up to 2.5 ± 0.8 kV, 50 Hz[^jptrap]. A simulated version at 115 V rms[^rug] |
| 14 | **rogowski**: a Rogowski coil and integrator measuring a pulsed current | 50-150 est. | 1 alone (it inherits the hazard of the current it measures) | 2 | 3 | Plasma-current and quench-current diagnostics | Textbook: output ∝ dI/dt, needs an integrator[^rog] |
| 15 | **ecr-oven**: an oven magnetron at 2.45 GHz on a magnetised chamber (ECR at 875 G) | 500-900 est. | 5 (kW microwave leakage, kV magnetron supply) | 4 | 3 | RF plasma heating (ECRH, as WHAM and OpenStar use[^wham][^openstar]) | No hobby build or leakage figure was found on an opened page |

### Not picked, and why
- **#11, #12 and #15** score hazard 5. One mistake with a charged bank or a magnetron is fatal or blinding, and none can be made safe by a procedure alone at home. They stay on the list, unbuilt.
- **#13 (Paul trap)** shows well but runs kV from a mains transformer and says little about fusion.
- **#6 (star-fusor)** waits for the fusor safety case and a survey meter: it is the fusor's first light, not a separate demo.
- **#7, #8 and #9** are fusor instruments, built as part of F1 rather than as demos.
- **#4 and #10** are cheap and safe and show well, but prove nothing new for the reactor. Either one is a good first afternoon or a classroom piece.
- **#5 (terrella)** is the best-looking item here, but costs ten times #3. #3 covers the same physics, plasma held by a magnetic field, on #2's chamber.

## The first three

### Pick 1: hts-coil, folder `demos/hts-coil/`
- **The biggest reactor risk.** It tests the reactor's highest-risk part at a size that fits on a bench. A compact tokamak lives or dies on its HTS magnets. The CFS/MIT TF coil showed both what NI windings can do and how an open-circuit quench damages them[^tfmc].
- **A real comparison.** A pair of 50-turn pancakes, one NI and one insulated, measures three things at home:
  - the voltage-current curve and its n-value;
  - the field-lag time constant that makes NI coils self-protecting;
  - a heater-triggered quench that the board must catch.
  
  The NI coil's field lagging its current by a visible fraction of a second is the shot that explains NI magnets to anyone.
- **Hazards that procedure can control.**
  - Liquid nitrogen in an open foam box, never sealed[^cornell], in a ventilated room[^guelph].
  - Up to 90 A at under 4 V from one LiFePO4 cell. Low voltage, but high current needs fusing.
  - No HV, no vacuum and no radiation.
- **Pieces the reactor work will reuse.** The board and firmware (quench detection with the inductive voltage subtracted) are the same problem `problems/` will face at full scale.

### Pick 2: glow-paschen, folder `demos/glow-paschen/`
- **A fusor rehearsal at low risk.** It builds the vacuum system, gauges, feedthroughs and HV interlock practice that fusor F1 needs, at 2 kV and 20 mA instead of 40 kV. Every mistake made here is cheap and survivable.
- **A curve to check against.** The Paschen curve is a measurable result with published minima to compare against[^chen][^ntu], and the glow is a strong visual.
- **A tie to the reactor.** Tokamak start-up is breakdown in a weak electric field. The ITER window is narrow[^iter], so plotting breakdown voltage against pressure and gap is the desktop version of that question.

### Pick 3: mirror-probe, folder `demos/mirror-probe/`
- **Confinement you can see, for little extra.** It adds a magnetic field to #2's chamber, the step from glow discharge to magnetic confinement.
  - The glow visibly follows the field lines of two magnet stacks.
  - A published build of the same size exists to compare against[^ucc].
- **The diagnostics the reactor needs.** A Langmuir probe gives Te and ne[^ntu], and the spectrometer shows which lines are present. These are the plasma measurements every larger machine needs. Separating the H and D Balmer-alpha lines takes 0.18 nm resolution[^hd], finer than the micro-spectrometer, so the spectrometer is used for species and impurities, not isotope ratio.
- **Cheap, because it shares.** It reuses #2's chamber, pump and supply, so it adds only magnets, a probe, a spectrometer and a small board.

## Decided
- Decided: picks are hts-coil, glow-paschen, mirror-probe, in that order, for the reasons above.
- Decided: hazard-5 candidates (#11, #12, #15) are not built in the garage track.
- Decided: #2 and #3 share one chamber and pump, so the second costs only its additions.
- Decided: conversion at 1.40 CAD/USD and 1.55 CAD/EUR for this table only. Each `BOM.csv` prices in CAD from the pages it links.

## Regulation in Canada, in general terms
- **Nuclear substances.** Federally, the Canadian Nuclear Safety Commission (CNSC) regulates nuclear substances and devices that produce them. Picks 1-3 use no radioactive source and produce no neutrons. Bubble dosimeters and He-3 tubes are not radioactive sources.
- **X-rays.** Devices that emit X-rays are a federal radiation-emitting-device matter, and the provinces add their own workplace and electrical rules. Pick 1 has no high voltage. Picks 2 and 3 are limited to 2 kV by their supply, so any X-ray photon carries at most 2 keV and stops in the chamber wall. Anything above that voltage falls under the fusor's safety case in `fusor/`.
- **Electrical.** Mains-powered gear stays in certified enclosures and supplies. The boards here run from USB or one battery cell (#1) or from a bought, current-limited HV supply (#2, #3).
- **Cryogens and gases.** Liquid nitrogen and compressed gas are bought and handled under the supplier's rules.

[^fuji]: [Fujikura, MT27 talk on REBCO tape (Daibo)](https://indico.cern.ch/event/975584/contributions/4426818/attachments/2368560/4044933/TUE-OR1-602-01_Daibo_Fujikura_MT27_.pdf)
[^sstc]: [Shanghai Superconductor Technology, CIPC 2022 slides](https://indico.ihep.ac.cn/event/17020/contributions/118361/attachments/64267/75040/SSTC_CIPC2022.pdf)
[^hahn]: [Hahn et al., HTS pancake coils without turn-to-turn insulation, IEEE TAS 21(3) 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC7500450)
[^tfmc]: [The SPARC Toroidal Field Model Coil program, arXiv 2308.12301](https://arxiv.org/pdf/2308.12301)
[^nilered]: [Hackaday, NileRed makes superconductors](https://hackaday.com/2020/08/04/nilered-makes-superconductors)
[^iter]: [Plasma burn-through simulations using DYON and predictions for ITER, arXiv 1403.0380](https://arxiv.org/pdf/1403.0380)
[^chen]: [Chen, MS thesis, Auburn University, Table 2.1](https://etd.auburn.edu/bitstream/handle/10415/5207/Chen_Thesis%205.13.2016.pdf?sequence=2)
[^ntu]: [A DC discharge plasma experiment for undergraduate laboratories, arXiv 2512.10259](https://arxiv.org/html/2512.10259v1)
[^aapt]: [AAPT LabWiki, Plasma physics: electrical breakdown](https://advlabs.aapt.org/wiki/Plasma_Physics:Electrical_Breakdown)
[^wham]: [WHAM, University of Wisconsin-Madison](https://wham.physics.wisc.edu/)
[^ucc]: [McCarthy and Knott, Signatures of ring currents in a magnetic mirror plasma experiment, UCC](https://cora.ucc.ie/bitstreams/0c966751-55e0-45fc-a2ff-466d9f72fcc5/download)
[^hama]: [Hamamatsu shop, micro-spectrometers](https://shop.hamamatsu.com/collections/micro-spectrometer)
[^arbor]: [Arbor Scientific, Economy Superconductivity Kit](https://www.arborsci.com/products/economy-superconductivity-kit)
[^uoft]: [University of Toronto physics demos, superconductivity](https://ugdemos.physics.utoronto.ca/db/demos/superconductivity)
[^plan]: [Lilensten, The Planeterrella experiment, arXiv 1207.1866](https://ar5iv.arxiv.org/html/1207.1866)
[^ldx]: [Final report: Levitated Dipole Experiment, OSTI 1095287](https://www.osti.gov/biblio/1095287-final-report-levitated-dipole-experiment)
[^openstar]: [Design and initial results from the Junior Levitated Dipole Experiment, arXiv 2508.17691](https://arxiv.org/pdf/2508.17691)
[^hull]: [Fusion message board archive, msg-364 (star mode in air)](https://www.fusor.net/old-boards/songs.com/msgs/msg-364.html)
[^hadiy]: [Hackaday, Do it yourself nuclear fusion (comments)](https://hackaday.com/2013/11/05/do-it-yourself-nuclear-fusion)
[^bti]: [Bubble Technology Industries, bubble detector datasheet 2025](https://bubbletech.ca/wp-content/uploads/2022/04/BTI_BUBBLE_General_2025-Apr-11.pdf)
[^pnh]: [Mirion PNH 25 He-3 tube spec sheet](https://assets-mirion.mirion.com/prod-20220822/cms4_mirion/files/pdf/spec-sheets/PNH-25_Spec-Sheet_SPC-227-EN-2.pdf)
[^msg234]: [Fusion message board archive, msg-234 (fusor neutrons are fast)](https://fusor.net/old-boards/songs.com/msgs/msg-234.html)
[^ogd]: [Open Gamma Detector, GitHub](https://github.com/sebyon/Open-Gamma-Detector)
[^scool]: [CERN S'Cool LAB cloud chamber DIY manual](https://indico.cern.ch/event/507180/sessions/193370/attachments/1304444/1948843/CloudChamber_Manual_160406.pdf)
[^cu]: [CU Boulder physics demos, electromagnetic can crusher](https://physicslabs.colorado.edu/demos/electricity-and-magnetism/electromagnetic-induction/eddy-currents/electromagnetic-can-crusher/)
[^bank]: [Hackaday, My what a large capacitor bank you have](https://hackaday.com/2010/07/18/my-what-a-large-capacitor-bank-you-have)
[^zap]: [Elevated electron temperature coincident with observed fusion reactions in a sheared-flow-stabilized Z pinch, PRL 132 155101 (OSTI)](https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch)
[^jptrap]: [Measurement of the charge-to-mass ratio of particles trapped by the Paul trap for education, arXiv 2309.07493](https://arxiv.org/html/2309.07493v2)
[^rug]: [Timmer, bachelor thesis, University of Groningen 2023](https://fse.studenttheses.ub.rug.nl/29684/1/bPHYS_2023_TimmerMA.pdf)
[^rog]: [Rogowski coil, Wikipedia](https://en.wikipedia.org/wiki/Rogowski_coil)
[^cornell]: [Cornell EHS, liquid nitrogen](https://ehs.cornell.edu/book/export/html/1459)
[^guelph]: [University of Guelph, liquid nitrogen SOP](https://www.uoguelph.ca/aac/sites/default/files/public/AAC%20Liquid%20Nitrogen%20SOP%20AODA_1.pdf)
[^hd]: [Detection of deuterium Balmer lines in the Orion Nebula, arXiv astro-ph/0002141](https://arxiv.org/pdf/astro-ph/0002141)
