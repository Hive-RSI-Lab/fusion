# Astra concept review, 2026-12-14

An independent review by Astra 6.3 (gpt-6-astra, xhigh reasoning, web search on), run read-only over this repo on 2026-12-14. Unreviewed by the lab beyond a first read. Its cost ranges and gain ranges are its own screening estimates, as it says.

**My recommendation: keep a conventional, high-field HTS D–T tokamak as the main track, but make it explicitly pulsed and optimize for whole-plant net electricity. Make a high-field negative-triangularity tokamak the second track.**

I would reject the present ARC calculation as evidence that the project already has a viable reactor. I would also reject “smallest plasma” as the optimization objective. The objective should be **lowest credible cost per net electrical kilowatt, with enough margin to survive unfavorable physics and engineering assumptions**.

This review uses public information available through **14 December 2026**. Published measurements, company announcements, reactor projections, and my own estimates are distinguished below. I found no publicly auditable demonstration of whole-plant \(Q_{\rm eng}>1\) among these candidates.

**1. Establish the accounting before comparing concepts**

Use:

\[
Q_{\rm eng}=\frac{P_{\rm electrical,gross}}{P_{\rm electrical,recirculating}},
\qquad
P_{\rm net}=P_{\rm gross}-P_{\rm recirculating}.
\]

For pulsed machines, integrate both quantities over the **complete operating cycle**, including charging, startup, dwell, recovery losses, and auxiliaries. Report annual exported energy separately, including maintenance outages. This follows the distinction between plasma performance and plant power balance in the [fusion costing framework](https://arxiv.org/html/2601.21724v1).

A transparent illustrative D–T thermal-plant model is:

\[
P_g=\eta_{\rm th}\left[(0.2+0.8M_n)P_f+P_{\rm abs}\right],
\quad
P_r=P_{\rm abs}/\eta_h+P_{\rm other}.
\]

Here \(M_n\) multiplies **neutron energy only**. For my screening assumptions—\(M_n=1.2\), thermal efficiency 40%, heating efficiency 50%, and other loads equal to 5% of fusion power—

\[
Q_{\rm eng}=\frac{0.4(1.16+1/Q_p)}{2/Q_p+0.05}.
\]

These are assumptions for comparison, not measured plant performance; the structure is similar to your [plant model](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/plant.py).

| Plasma gain \(Q_p\) | Calculated \(Q_{\rm eng}\) | Net electricity/fusion power |
|---:|---:|---:|
| 5 | 1.21 | 9.4% |
| 10 | 2.02 | 25.4% |
| 20 | 3.23 | 33.4% |
| 30 | 4.09 | 36.1% |
| 50 | 5.24 | 38.2% |

Under those assumptions, electrical breakeven needs \(Q_p>3.9\), while \(Q_{\rm eng}\ge3\) needs approximately \(Q_p\ge18\). A 200 MWe plant at \(Q_p=20\) needs approximately **600 MW of fusion power**, before pulse and availability penalties. These are my calculations.

**What the repository currently establishes**

- The saved ARC result reports \(Q=162.65\), but only **163.34 MW fusion**, approximately **0.80 MW launched auxiliary heating**, and **21% bootstrap current**. That is not a reproduction of the published 525 MW ARC operating point. The optimization selects high gain without demonstrating complete steady-state current-drive closure or a corresponding finite inductive operating cycle. [Saved result](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/results/ARC.json), [case inputs](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/cases/ARC/input.yaml), [selection code](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/run_popcon.py).
- Running your plant model gives the results below. The adverse and target cases are **my sensitivity cases**, not validated reactor predictions. [Executable model](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/plant.py).

| Case | Fusion / absorbed heating | Heating efficiency; cryogenic load | Net electricity | \(Q_{\rm eng}\) |
|---|---:|---:|---:|---:|
| Existing default assumptions | 525 / 38.6 MW | 50%; 10 MW | **149.9 MWe** | **2.30** |
| Adverse case | 525 / 105 MW | 40%; 20 MW | **−21.0 MWe** | **0.93** |
| Proposed performance target | 700 / 35 MW | 50%; 10 MW | **230.4 MWe** | **2.99** |

- The neutronics geometry uses idealized toroidal layers. Actual ports, divertor openings, maintenance access, and streaming paths must enter before accepting breeding or magnet-lifetime claims. Its prescribed HTS fluence limit is an input assumption, not a universally demonstrated REBCO lifetime. [Neutronics model](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/neutronics/tokamak.py).
- Matching ARC, SPARC, or ITER **design projections** tests implementation consistency. It does not validate predictions against an operating power plant. Your [benchmark documentation](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/benchmarks.md) already distinguishes different ARC generations; preserve that distinction.

**2. Demonstrated plasma performance**

All triple products below have units **keV·s·m⁻³**. Published definitions differ: central versus averaged quantities, thermal versus energetic particles, and energy confinement versus stagnation time. **Pulse duration is not energy confinement time.** These distinctions prevent a simple numerical ranking across concepts. [Lawson-metric review](https://pubs.aip.org/aip/pop/article/29/6/062103/2847827/Progress-toward-fusion-energy-breakeven-and-gain).

“Unavailable” means I could not establish a defensible public number—not that performance is zero.

| Concept | Best public triple-product evidence located | Relevant 2025–2026 evidence and qualification |
|---|---|---|
| **Conventional HTS tokamak** | Conventional-family benchmark: **\(1.5\times10^{21}\)**, JT-60U, reported **19 August 1996**, using its original central-density convention. This was D–D operation, not an HTS reactor demonstration. [QST report](https://www.qst.go.jp/site/jt60-english/5583.html). | The 2026 ARC physics basis projects **\(Q_p=51\)** and **400 MWe net**. These remain design predictions. [ARC 2026](https://doi.org/10.1017/S0022377826101706). |
| **Spherical HTS tokamak** | **\(6.3\times10^{18}\)**, ST40, **2022**; a spherical-tokamak result, not proof of an integrated HTS power plant. [Updated compilation](https://arxiv.org/html/2505.03834v6). | The 2026 ST-E1 systems study exposes strong shielding, current-drive, and scale constraints; discussed below. [ST-E1](https://doi.org/10.1088/1741-4326/ae5d55). |
| **Negative-triangularity tokamak** | **No defensible NT-specific maximum located.** Crediting it with the conventional tokamak record would be misleading. | DIII-D results support attractive confinement, but a **2025 regression explicitly reports large uncertainties from a small, single-machine dataset**, including stronger power degradation than the H-mode scaling. [NT scaling study](https://arxiv.org/abs/2509.04279). |
| **HTS stellarator, QI/QA** | W7-X: approximately **\(1.1\times10^{20}\)** in discharge **20241204.072**, reported in 2025. This is optimized-stellarator evidence, not an HTS or QA reactor measurement. [IAEA presentation](https://conferences.iaea.org/event/392/contributions/35682/attachments/19741/36468/1%20slides_bannmann.pdf). | On **22 May 2025**, W7-X sustained strong triple-product performance for **43 seconds**. That duration must not replace \(\tau_E\) in the product. [IPP announcement](https://www.ipp.mpg.de/5532945/w7x?c=5481737). |
| **HTS magnetic mirror** | Broad mirror-family benchmark: **\(1.3\times10^{18}\)**, GOL-3, **2007**. It is a multiple-mirror device, not WHAM. [Compilation](https://arxiv.org/html/2505.03834v6). | Realta’s **9 December 2026** announcement reports average ion energies exceeding **2 keV**, measured in July. It does not disclose the simultaneous quantities needed for an auditable WHAM triple product. [Realta announcement](https://www.prnewswire.com/news-releases/realta-fusion-achieves-plasma-temperatures-hotter-than-the-center-of-the-sun-in-magnetic-mirror-fusion-machine-302960872.html). |
| **FRC / Helion pulsed compression** | A **\(6.4\times10^{18}\)** Venti result is reported for **2018**, but I could verify it only through a secondary account citing the JASON report; treat it as reported, not independently audited. [Account and references](https://en.wikipedia.org/wiki/Helion_Energy#5th_prototype,_'Venti'). | Helion announced D–T operation and approximately **13 keV** temperatures in **February 2026**. No complete public triple product or wall-plug energy balance accompanies that announcement. [Helion](https://www.helionenergy.com/newsroom/helion-achieves-new-fusion-energy-milestones). |
| **Sheared-flow Z-pinch / Zap** | Approximately **\(1.2\times10^{18}\)**, FuZE, **2022 shots**, published subsequently; inferred using \(T_i=T_e\) and an assumed approximately 1 μs flow-through confinement time. [Compilation](https://arxiv.org/html/2505.03834v6). | **December 2026:** improved stability on FuZE-Q and **2.4 GPa** pressure on FuZE-3. These are different experiments; their best parameters cannot be multiplied together. [Zap announcement](https://www.zapenergy.com/updates/2026/12/zap-energy-clears-two-milestones-for-fusion-plasma-performance). |
| **Dense plasma focus** | LPPFusion reports **\((3.4\pm0.8)\times10^{20}\)**, achieved by **2017**, summarized in 2023. Density is inferred; interpreting this as a thermal Lawson product requires substantial caution. [LPPFusion paper](https://link.springer.com/article/10.1007/s10894-023-00345-z). | Its cited 2016 shot produced **0.2 J fusion from 60 kJ capacitor energy**: fusion/capacitor gain **\(3.3\times10^{-6}\)**. That energy measurement is more decision-useful than the impressive triple-product claim. [Same paper](https://link.springer.com/article/10.1007/s10894-023-00345-z). |
| **Laser IFE** | Largest tabulated value under the updated stagnation-time convention: approximately **\(1.7\times10^{22}\)**, NIF, **27 August 2017**. This is not the highest-yield shot; triple product becomes a poor progress metric after ignition. [Compilation](https://arxiv.org/html/2505.03834v6). | **7 April 2025:** **8.6±0.45 MJ** yield from **2.08 MJ** laser energy, target gain **4.13**. Further ignition shots in June and October 2026 did not exceed that yield record. [LLNL shot history](https://lmf.llnl.gov/science/achieving-fusion-ignition). |
| **Liquid-liner MIF** | **No auditable integrated liquid-liner record located.** Related GF compression result: **\(3.8\times10^{16}\)**, PCS16, **1 June 2018**, using an explosive solid liner. [Compilation](https://arxiv.org/html/2505.03834v6). | **October 2026:** LM26 measured approximately **1.1 keV electron temperature** by Thomson scattering; reported ion heating was approximately **0.46 keV**, inferred. This is meaningful compression evidence, not demonstrated reactor gain. [General Fusion/UKAEA results](https://investors.generalfusion.com/news-releases/news-release-details/general-fusion-achieves-world-first-1-kev-electron-temperature). |

**3. Physics gaps, engineering gaps, and conditional electrical gain**

The gain ranges below are **screening calculations, not forecasts or demonstrated results**. Thermal cases use the earlier equation; \(P_{\rm other}\) aggregates the listed non-heating loads. Pulsed cases replace plasma gain with fusion energy divided by delivered driver energy.

| Concept | Main physics gap | Main engineering gap and recirculating loads | Conditional \(Q_{\rm eng}\) |
|---|---|---|---|
| **Conventional HTS tokamak** | Simultaneously sustaining burning-plasma confinement, impurity control, detached exhaust, and disruption avoidance. | Neutron-resistant blanket/divertor and magnets; remote replacement. Loads: RF/NBI heating and current drive, cryogenics, coolant pumps, vacuum, fuel processing, magnet cycling. [ARC basis](https://doi.org/10.1017/S0022377826101706). | **2.0–5.2** for \(Q_p=10–50\), using the common assumptions. Pulse penalties must be added. |
| **Spherical HTS tokamak** | Reactor-scale confinement, high bootstrap fraction, stability and fast-particle retention together. | Inboard shielding competes directly with compactness; current drive and coolant compression can be expensive electrically. [ST-E1](https://doi.org/10.1088/1741-4326/ae5d55). | **1.6–3.0** for \(Q_p=10–25\), heating efficiency 40%, other loads 6% of fusion power. |
| **Negative triangularity** | Whether favorable confinement survives reactor size, heating, impurities and exhaust requirements. | Still needs tokamak magnets, breeding, disruption handling and pulse equipment. Loads resemble the conventional case. [NT scaling](https://arxiv.org/abs/2509.04279), [MANTA](https://arxiv.org/abs/2405.20243). | **2.4 projected by MANTA**, at 90 MWe net and \(Q_p=11.5\); not measured. |
| **HTS stellarator** | Alpha confinement, turbulent transport, impurity accumulation and exhaust in the same manufacturable configuration. | Complex coils, tolerances, shielding/access and maintainability. Heating, cryogenics, pumps and fuel processing remain; large sustained current-drive loads can disappear. [Stellaris](https://doi.org/10.1016/j.fusengdes.2025.114868). | **4.1–6.7** if \(Q_p=30–100\), with common efficiencies and other-load assumption. Achieving those conditions is the unresolved premise. |
| **HTS mirror** | End-loss suppression, electron confinement and stable tandem plugging at reactor conditions. | Efficient high-energy neutral beams, end-plug hardware, shielding and direct converters. [Corrected tandem-mirror study](https://doi.org/10.1017/S0022377826102037). | **0.74–2.05** for \(Q_p=5–20\), beam efficiency 30%, other loads 7%. No unproven end-loss electricity recovery credited. |
| **FRC / Helion** | Confinement through compression and expansion; sufficient burn before losses; viable D–³He fuel cycle. A 2026 analysis finds demanding confinement and magnetic-energy-recovery requirements. | Repetitive switches, coils and capacitors; plasma formation; energy-recovery losses; cooling, vacuum and fuel processing. [2026 analysis](https://link.springer.com/article/10.1007/s10894-026-00565-z). | **Not credibly estimable from disclosed data.** Recovery arithmetic below shows why. |
| **Zap Z-pinch** | Stable high-temperature confinement and favorable yield scaling in the same discharge. | Electrode survival, repetitive pulsed power, liquid-wall operation and tritium systems. [Zap technical progress](https://www.zapenergy.com/updates/2026/12/zap-energy-clears-two-milestones-for-fusion-plasma-performance). | **1.3–4.1** if delivered-driver gain reaches 10–30 and electrical-to-driver efficiency 30–50%; other loads 5%. These gains are assumed. |
| **Dense plasma focus** | Reproducible thermonuclear burn and overcoming the observed yield plateau; p–B radiation-loss assumptions remain central. | Electrode erosion, switches, repetition and actual direct conversion. [DPF paper](https://link.springer.com/article/10.1007/s10894-023-00345-z). | Present cited fusion/capacitor gain is \(3.3\times10^{-6}\); hypothetical 40% electrical conversion gives only **\(1.3\times10^{-6}\)** before other losses. No defensible reactor estimate. |
| **Laser IFE** | Repeatable high target gain with an economical driver/target combination. | Efficient lasers, target manufacture/injection, optics and chamber survival at power-plant repetition rates; cooling and fuel processing. [IFE prospectus](https://doi.org/10.1063/5.0231978). | **1.9–4.0** for target gain 50–100 and laser efficiency 10–15%, with other loads 5%. |
| **Liquid-liner MIF** | Compression without excessive heat loss, flux loss, asymmetry or liner contamination. | Repeated liner formation/compression, actuator fatigue, energy recovery, liquid handling and fuel extraction. [GF results and development scope](https://investors.generalfusion.com/news-releases/news-release-details/general-fusion-achieves-world-first-1-kev-electron-temperature). | **0.9–3.6** for delivered-driver gain 10–30, driver efficiency 20–40%, and other loads 5%. |

Two particularly important accounting traps:

- **NIF target gain is not electrical gain.** LLNL’s power-conditioning system delivers approximately **330 MJ electrical energy per shot** to the flashlamps. Even hypothetically converting the 8.6 MJ yield at 40% efficiency gives only \(3.44/330\approx0.010\), before charging and facility losses. NIF itself has no electricity-generating plant. [Power system](https://lmf.llnl.gov/about/how-nif-works/power-conditioning-system), [yield record](https://lmf.llnl.gov/science/achieving-fusion-ignition).
- **Recovering previously supplied magnetic energy is not generating fusion energy.** For an illustrative FRC cycle, let \(E_d\) be electrical drive energy, \(r\) its recovery fraction, and \(\eta_f E_f\) converted fusion energy. Then \(E_{\rm net}=\eta_fE_f-(1-r)E_d-E_{\rm other}\). With my assumptions \(r=95\%\), \(\eta_f=70\%\), and \(E_{\rm other}=1\%E_d\), breakeven needs \(E_f/E_d>0.086\). At ratios 0.1–0.3, the gross-return/input ratio is only **1.01–1.15**. The actual recovery fraction under fusion conditions is therefore decisive; subscale recovery alone does not settle it. [Helion’s recovery claim](https://www.helionenergy.com/about), [independent cycle analysis](https://link.springer.com/article/10.1007/s10894-026-00565-z).

**4. Capital costs: guesses, with the evidence kept visible**

Nobody has a demonstrated commercial fusion-plant cost. A 2026 review found published/expert first-plant estimates spanning approximately **US$1,400–43,000/kW**, with substantial disagreement and weak support for optimistic learning assumptions. [Nature Energy analysis](https://www.nature.com/articles/s41560-026-02023-8).

My ranges below are **conditional planning allowances**, assuming the physics succeeds. They are not statistically estimated confidence intervals. They cover an approximately **200 MWe first plant**, in rough 2025–2026 US dollars, excluding preceding R&D and financing. I use the account structure of [FECONs/pyFECONs](https://arxiv.org/html/2601.21724v1); I have not performed a component-level estimate for each concept.

| Concept | My conditional allowance, US$/net kWe | Evidence anchoring—or limiting—the estimate |
|---|---:|---|
| Conventional HTS tokamak | **15,000–40,000** | Implies US$3–8 billion at 200 MWe. Nearby engineering anchor: MANTA’s detailed tokamak estimate below. The 2026 ARC physics paper does not establish commercial CAPEX. [ARC](https://doi.org/10.1017/S0022377826101706), [MANTA](https://arxiv.org/abs/2405.20243). |
| Spherical HTS tokamak | **40,000–100,000** | ST-E1’s initial pilot study gives approximately **US$8 billion** with a ≥50 MWe requirement and 100 MWe modeling target. Normalizing at those outputs gives **US$80,000–160,000/kWe**, not a single verified operating point. Its later 800–1000 MWe commercial target is US$12,000–15,000/kWe. [2026 study](https://doi.org/10.1088/1741-4326/ae5d55). |
| Negative triangularity | **20,000–50,000** | **Published anchor:** MANTA US$3.4 billion / 90 MWe = **US$37,800/kWe**, my arithmetic. [MANTA](https://arxiv.org/abs/2405.20243). |
| HTS stellarator | **20,000–60,000** | Small-plant extrapolation is particularly uncertain. Stellaris has **12.7 m major radius and 2.7 GW fusion power**, far outside the requested small-plant scale. [Stellaris design](https://publikationen.bibliothek.kit.edu/1000179851/172386752). |
| HTS mirror | **10,000–40,000** | My US$2–8 billion allowance; no independently auditable small commercial-plant CAPEX established here. Simple coil geometry does not establish an economical tandem system. [Reactor study](https://doi.org/10.1017/S0022377826102037). |
| FRC / Helion | **5,000–30,000** | My US$1–6 billion allowance, conditional on successful direct conversion and component life. Public milestone data do not close either the energy or cost model. [Helion disclosure](https://www.helionenergy.com/newsroom/helion-achieves-new-fusion-energy-milestones). |
| Zap Z-pinch | **8,000–40,000** | My US$1.6–8 billion allowance. Removing external confinement magnets can reduce one cost category; repetitive power, electrodes and nuclear systems remain. [Zap](https://www.zapenergy.com/updates/2026/12/zap-energy-clears-two-milestones-for-fusion-plasma-performance). |
| Dense plasma focus | **No credible finite estimate** | LPPFusion discusses a roughly US$500,000, 5 MW generator—**US$100/kWe**—but the demonstrated energy balance does not support treating that as a reactor cost estimate. [Proposal](https://link.springer.com/article/10.1007/s10894-023-00345-z). |
| Laser IFE | **20,000–70,000** | My US$4–14 billion allowance; efficient repetitive drivers and target factories are unresolved cost items. [IFE prospectus](https://doi.org/10.1063/5.0231978), [costing framework](https://arxiv.org/html/2601.21724v1). |
| Liquid-liner MIF | **10,000–40,000** | My US$2–8 billion allowance. The mechanical simplification is attractive, but commercial repetitive systems remain a development program. [GF disclosure](https://investors.generalfusion.com/news-releases/news-release-details/general-fusion-achieves-world-first-1-kev-electron-temperature). |

**These ranges cannot establish a cost winner.** They show what must become credible. A hypothetical cheaper machine with unresolved gain is not yet a cheaper path to electricity.

For scale, my assumed 10% annual capital recovery and 80% capacity factor turn **US$15,000/kWe into approximately US$214/MWh of capital cost alone**. That excludes operations, replacements and fuel-cycle costs. Positive net electricity and competitive electricity are separate milestones.

**5. Why these two tracks**

**Main: pulsed conventional high-field HTS tokamak, D–T, FLiBe provisionally retained, targeting 150–300 MWe.**

This is my risk-weighted choice because its plasma basis is comparatively well measured and the repository already supports the relevant systems, transport and neutronics workflow. It is not an endorsement of the existing operating point. [Experimental benchmark](https://www.qst.go.jp/site/jt60-english/5583.html), [repository](https://github.com/Hive-RSI-Lab/fusion).

The 2026 ARC revision matters: it projects approximately **1.13 GW fusion**, **900-second pulses with 60-second dwell**, and **400 MWe net**. Its roughly 500 MWe gross and 100 MWe internal demand imply \(Q_{\rm eng}\approx5\). This supports investigating pulsed operation to reduce sustained current-drive demand, while also showing that current high-field development has not converged on a tiny plant. [ARC physics basis](https://doi.org/10.1017/S0022377826101706).

My proposed design gates are:

- Nominal, cycle-averaged **\(Q_{\rm eng}\ge3\)**; a documented adverse case must remain above 1.
- Explicit current balance or explicit volt-second exhaustion and dwell.
- Breeding, shielding, exhaust and maintainability solved in the **same geometry**.
- Cost optimization based on net output and component replacement, not maximum plasma gain.

I would not freeze FLiBe before the neutronics, thermal, extraction and maintenance comparisons. The present [blanket model](https://github.com/Hive-RSI-Lab/fusion/blob/main/reactor/neutronics/tokamak.py) is not enough to settle that choice.

**Second: high-field negative-triangularity tokamak.**

It directly challenges a major weakness of the main track—power exhaust—while sharing much of its engineering and modeling investment. MANTA supplies a concrete integrated projection, rather than just a favorable plasma shape. However, its projected electrical gain is only 2.4, and the newer confinement regression increases my concern about extrapolation. [MANTA](https://arxiv.org/abs/2405.20243), [2025 scaling](https://arxiv.org/abs/2509.04279).

I would promote NT to the main track if it delivers a clearly better **net-power/cost/exhaust operating window under the same uncertainty assumptions**. I would not promote it merely because a favorable confinement multiplier reproduces MANTA.

**Why not the other apparent winners?**

- **Stellarators are the strongest third option.** Their optimization is exceptionally suitable for open computational work, including [DESC](https://github.com/PlasmaControl/DESC) and [SIMSOPT](https://github.com/hiddenSymmetries/simsopt). But QI and QA must be assessed separately; W7-X results do not validate every optimized geometry. The detailed HTS QI reactor example remains large, and compact coil/blanket/access integration is unresolved. [Stellaris](https://doi.org/10.1016/j.fusengdes.2025.114868).
- **Mirrors deserve monitoring, not leadership yet.** A modeled \(Q_p>5\) can still lose electrically with inefficient beams. The **2026 corrigendum** also corrected root-finding results that had not satisfied power balance, while retaining the broad \(Q_p>5\) conclusion. That is a direct warning against equating solver convergence with reactor feasibility. [Corrigendum](https://doi.org/10.1017/S0022377826102037).
- **FRC, Zap and liquid-liner MIF have potentially cheaper hardware, but public integrated performance is insufficient to rank their path as cheaper and credible.** Their 2026 milestones warrant attention, not assumed reactor gains. [Helion](https://www.helionenergy.com/newsroom/helion-achieves-new-fusion-energy-milestones), [Zap](https://www.zapenergy.com/updates/2026/12/zap-energy-clears-two-milestones-for-fusion-plasma-performance), [GF](https://investors.generalfusion.com/news-releases/news-release-details/general-fusion-achieves-world-first-1-kev-electron-temperature).
- **IFE has the strongest ignition evidence but an enormous remaining driver/repetition gap. DPF should not be a reactor track on the available energy-balance evidence.** [LLNL electrical input](https://lmf.llnl.gov/about/how-nif-works/power-conditioning-system), [DPF measurements](https://link.springer.com/article/10.1007/s10894-023-00345-z).

**6. Ten simulations/calculations, ordered by expected decision value**

These are proposed tasks and acceptance criteria, not claims that the listed codes automatically provide validated answers.

| Priority | Specific calculation and open tools | Required result |
|---:|---|---|
| **1** | **Close and independently audit the full plant energy balance.** Couple [cfspopcon](https://github.com/cfs-energy/cfspopcon), [PROCESS](https://github.com/ukaea/PROCESS), and a separately implemented cycle-energy ledger. | Net-power versus size/cost frontier with heating efficiency, confinement, cryogenic load, dwell and current-drive uncertainty. Reject points with significant energy residuals or missing current sustainment. |
| **2** | **Determine whether a usable exhaust window exists.** Compare positive and negative triangularity using [Hermes-3](https://github.com/boutproject/hermes-3), beginning with calibrated reduced models. | Heat-flux, detachment and impurity-contamination margins over density/heating excursions. Couple acceptable edge conditions back into core performance; do not prescribe incompatible core and divertor solutions. |
| **3** | **Three-dimensional breeding and shielding optimization.** Use [OpenMC](https://docs.openmc.org/en/stable/) with actual ports, divertor gaps, supports and maintenance openings. | Joint distributions for TBR, coil heating, damage and leakage. Reject geometries that obtain breeding only by omitting necessary openings or that require unsupported magnet lifetimes. |
| **4** | **Predict core profiles and burn stability.** Use [TORAX](https://github.com/google-deepmind/torax), calibrated against experimental profiles and checked with higher-fidelity transport calculations where available. | Sensitivity of fusion output to transport, pedestal boundaries, impurities, helium ash and alpha heating. Identify where the transport model is being extrapolated, especially for NT. |
| **5** | **Close the pulse and equilibrium design.** Use [FreeGS](https://github.com/freegs-plasma/freegs), [FreeGSNKE](https://github.com/FusionComputingLab/freegsnke), and TORAX current diffusion. | Startup, flat-top, ramp-down, volt-second consumption, PF/CS requirements and control margins. Include the electrical cost and fatigue consequences of the resulting cycle. |
| **6** | **HTS coil structural/thermal/protection analysis.** Couple [CalculiX](https://github.com/Dhondtguido/CalculiX) with an electrical and thermal network. | Strain/current margin, joint heating, cooling requirements and fault hot spots using angular field dependence and irradiation uncertainty. Convert deposited cryogenic heat into electrical refrigeration demand. |
| **7** | **Blanket and heat-exchanger thermal hydraulics.** Use [OpenFOAM](https://openfoam.org/) with spatial heating from OpenMC. | Pressure drop, pump power, temperature distribution, freeze margins and achievable cycle efficiency. Replace the fixed pumping percentage with a geometry-derived estimate. |
| **8** | **Dynamic tritium inventory and extraction.** Use [FESTIM](https://github.com/festim-dev/FESTIM) plus an open inventory model. | Startup inventory, retention, permeation, extraction delay, burnup and reserve requirements. Determine the necessary breeding margin from the fuel cycle rather than declaring a universal sufficient TBR. |
| **9** | **Disruption and fault-load envelope.** Use [DREAM](https://github.com/chalmersplasmatheory/DREAM), equilibrium outputs and structural models. | Bounds on runaway, thermal and electromagnetic loads and the replacement consequences. These calculations do not establish an acceptably low disruption frequency. |
| **10** | **Availability-adjusted economics and replacement scheduling.** Use [PyFECONs](https://github.com/woodruff-scientific-ltd/pyfecons), PROCESS and a discrete-event maintenance model. | Cost per net kWe and per exported MWh, including magnet/divertor/blanket replacement and access time. Publish which uncertain parameters could reverse the main-versus-NT decision. |

The lab’s useful AI advantage is automating reproducible calculations, sensitivity analysis, comparisons and error detection. **Simulation can eliminate bad designs; agreement among models sharing the same assumptions does not prove a reactor works.** The mirror correction above is a concrete example.

**7. Five inexpensive bench experiments that address real, narrow risks**

These are my proposed **CAD budgets**, including a contingency, assuming an existing laptop and ordinary hand tools. They are planning estimates, not supplier quotations. Each is manageable by one technically competent person and uses no tritium.

None can retire burning-plasma physics, irradiation lifetime, or full-scale blanket chemistry. Their value is producing measurements that replace specific assumptions in the calculations above.

| Experiment | Estimated CAD | Measurement and design decision |
|---|---:|---|
| **1. Protection/controller fault-injection bench** | **300–800** | Use a microcontroller, DAC/ADC and low-voltage electrical dummy plant to inject sensor drift, dropout, saturation and delayed signals. Measure end-to-end detection/shutdown latency and false trips. Retires identifiable implementation faults in the proposed protection chain; links to the coil/fault models. [Relevant HTS protection work](https://cds.cern.ch/record/2932703/files/document.pdf). |
| **2. Copper-coil field and mutual-inductance mapping** | **500–1,200** | Wind a small low-field coil set; map fields and responses with known assembly offsets. Compare measured geometry with the coil model. Proposed acceptance: predict fields and mutual inductances within 5% over a predefined grid. A suitable low-field sensor is commercially available. [Sensor specifications](https://www.adafruit.com/product/4366), [FreeGS coil modeling](https://github.com/freegs-plasma/freegs). |
| **3. Clamped thermal-contact coupon** | **600–1,500** | Use copper/stainless coupons, a controlled heater, temperature sensors and repeatable clamping. Measure thermal resistance versus pressure and cycling, including heat-loss calibration. Use the result in the magnet-support thermal network; reject joint designs whose measured resistance defeats the cooling budget. [Structural/thermal modeling tool](https://github.com/Dhondtguido/CalculiX). |
| **4. Transparent blanket-channel hydraulic mock-up** | **800–2,000** | Test water/glycerol flow through a representative channel/manifold using pressure and flow measurements. Quantify pressure loss and flow maldistribution; validate the CFD correlation over a stated Reynolds-number range. This addresses hydraulic modeling uncertainty, not FLiBe corrosion or complete thermal/MHD similarity. [OpenFOAM](https://openfoam.org/), [FLiBe property measurements](https://pmc.ncbi.nlm.nih.gov/articles/PMC9743087/). |
| **5. HTS termination and thermal-cycle coupon** | **2,500–4,800** | Test short REBCO samples and terminations in liquid nitrogen using four-wire measurements and controlled heater disturbances. Measure contact-resistance repeatability, degradation after cycling and sensor response. Keep it a low-inductance sample experiment; reactor-field qualification remains external. Short superconducting tape probes are sold commercially, and short-sample testing has published precedents. [Commercial sample](https://www.telatomic.com/superconductivity-page/), [measurement precedent](https://pmc.ncbi.nlm.nih.gov/articles/PMC5951457/). |

For experiment 5, the budget depends on short-sample availability and local liquid-nitrogen access; obtain quotes before committing. A full high-current magnet test does not fit this budget.

**I would spend the first effort on calculation 1 and the first hardware money on experiment 1.** The repository’s immediate risk is accepting an attractive numerical operating point without a complete electrical and operating-cycle balance. Resolving that is more valuable than building another small fusion demonstration.