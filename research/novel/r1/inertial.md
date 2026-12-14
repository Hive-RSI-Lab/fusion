# Inertial lens (key `inertial`), round 1: PARTIAL DRAFT

Status: **partial**. I stopped early when told to hand back. Done so far: the literature scan (sources below, all opened or seen in search results), a shared economics frame, and first-pass 0-D numbers for three concepts (script: `$TMPDIR/a8917-nov-inertial/pb.py`). **Still to do:** a deeper prior-art check for concepts 1 and 3, opening the Marques 2019 PRX efficiency figure, a better cylindrical burn-fraction model for concept 2, and checking cost numbers for the bench tests.

Tags: [M] measured, [X] extrapolated or company projection, [N] my own new estimate.

## 0. Common frame: the gain the economics need, and what a target may cost

$Q_{eng} = \eta_d\, G\, \eta_{th}\, M$, with $\eta_{th}=0.45$ and $M=1.1$ [N].

| $\eta_d$ | G for $Q_{eng}=1$ | G for $Q_{eng}=4$ (about 25% recirculating) |
|---|---|---|
| 0.07 (KrF) | 29 | 115 |
| 0.10 (DPSSL/ArF, pulser to target) | 20 | 81 |
| 0.25 | 8 | 32 |

Target cost cap: a target may cost at most 10% of the electricity its yield sells for, at $0.06/kWh [N]. The cap is $C_t \le 0.1\,Y\eta_{th}M p_e$.

| Y per shot | rep rate for 1 GW fusion | target cost cap |
|---|---|---|
| 10 MJ | 100 Hz | $0.008 |
| 100 MJ | 10 Hz | $0.08 |
| 400 MJ | 2.5 Hz | $0.33 |
| 1 GJ | 1 Hz | $0.83 |
| 3 GJ | 0.33 Hz | $2.5 |

Mass-production target cost estimates are about $0.17 for direct drive, $0.41 for heavy-ion indirect drive and $2.90 for Z-pinch dynamic hohlraum (Goodin 2004, [X]). At those costs, laser IFE below about 100 MJ per shot does not close. Two ways out: GJ-class yields at about 1 Hz or slower, or targets that cost cents.

Where things stand:
- NIF, 7 Apr 2025: 8.6 MJ from 2.08 MJ of laser energy, target gain 4.13 [M].
- Pacific Fusion AMPS, 1-D: Al liner gives 380 MJ, Q_target about 45 and Q_f 4.75 on 80 MJ stored; at 65 MA, 816 MJ and Q_f of 7 or more [X]. The demonstration system costs about $6/J and fires about 1 shot per day [X]. The paper says a plant needs 0.1 to 10 Hz and 1e9-shot component life.
- First Light dropped its own power plant in March 2025. FLARE (Sept 2025) uses pulsed-power compression of a cold cylinder plus laser fast ignition, and claims gain about 1000 [X].
- Slutz and Vesey (2012): MagLIF with a cryogenic layer gives G > 100 at 60 MA [X].

## Concept 1: LiquidLine. Flowing liquid-metal transmission lines for rep-rated pulser IFE

**Mechanism.** Z-IFE's recyclable transmission line (RTL) was about 1 kg of steel replaced every shot, at about 0.1 Hz and 3 GJ per shot. LiquidLine replaces the outer part of the RTL with coaxial sheets or jets of the blanket metal itself (PbLi or Li). The jets re-form by flow between shots. Only a small solid inner cone plus the target cartridge is consumed.

**Fuel.** D-T (any pulser target, for example an AMPS-style MagLIF target).

**What exists and what is new.** RTL and LTD work (Sandia, 1999 to 2007) and LTDs at 0.1 Hz (China Z-FFR) exist. A liquid-metal electrode jetting study is Virginia Tech, arXiv 2505.09956 (2025). In my search I found no proposal that uses liquid-metal jets as the transmission line itself. Not yet fully checked.

**Power balance [N], at 60 MA and 100 ns.**

| r (m) | B (T) | magnetic pressure | skin heating of PbLi |
|---|---|---|---|
| 1.0 | 12 | 57 MPa | about 32 K |
| 0.5 | 24 | 229 MPa | about 128 K |
| 0.3 | 40 | 637 MPa | about 356 K |
| 0.1 | 120 | 5.7 GPa | about 3200 K |

So the liquid line works outside about 0.3 to 0.5 m. Inside that radius a solid inner feed is still needed, at a few kg-scale mass to be set by simulation.

Jet re-formation over about 2 m at 10 m/s takes about 0.2 s. That allows 1 to 5 Hz instead of 0.1 Hz, so the plant can run on 100 to 400 MJ shots like the AMPS demonstration-system class rather than 3 GJ. This is the main economic lever: chamber blast load per shot drops about 10 times.

Pulser $Q_{eng} = Q_f M \eta_{th}\eta_{charge}$: Q_f of 4.75, 7 and 10 gives Q_eng of 2.1, 3.1 and 4.5.

**Biggest risk.** The liquid surface under MITL fields: vapour, plasma and current loss, plus metal jetting into the load (the Virginia Tech result).

**First simulation.** WarpX 2D-RZ PIC of a magnetically insulated line section with a vapour-emitting liquid cathode, with a 0-D circuit model alongside.

**First bench test.** About $6k CAD, garage-feasible, no fusion. A 10 to 50 kA capacitor discharge through a Galinstan curtain into a solid load, with B-dot probes and high-speed video.

## Concept 2: MagFuse. Axially stratified MagLIF: a magnetized spark section at one end, a cold dense full column after it, axial burn

**Mechanism.** One liner, one current. A short end section holds MagLIF-style preheated, magnetized gas that self-ignites; this needs no short-pulse laser, unlike FLARE. The rest of the liner holds cold, unpreheated DT ice, compressed on a low adiabat. Burn runs along the axis. The spark is a fixed overhead, so gain rises with column length.

**What exists and what is new.**
- Slutz and Vesey's design is radially stratified (hot gas inside, ice outside).
- FLARE compresses a cold cylinder but ignites it with a laser.
- New here: axial stratification with a self-ignited pulsed-power spark, and full-column ice.

Not yet checked: prior work on axial burn propagation in MagLIF (Chittenden and Appelbe group).

**Power balance [N].**
- Drive energy per cm is $\approx 10^{-7} I^2 \ln CR$, which is 10.8 MJ/cm at 60 MA with CR 20.
- Burn fraction: I assumed $\phi=\rho r/(\rho r+4)$ for a cylinder [N, crude].
- Local gain at ρr = 0.5, 1.0 and 1.5 g/cm² (ρ = 100 g/cc): 28, 198 and 608.
- The fuel then takes 1%, 4% and 9% of the drive energy (hydro efficiency).
- With an 8 MJ spark and 700 MJ/cm, the target gain is 37, 47, 55 and 59 for column lengths of 1, 2, 4 and 8 cm. At $\eta_D$ about 0.1 that is Q_f about 5.5 and Q_eng about 2.5.
- Yield per shot is GJ-class, so the target cost cap is about $1 to $5 at 0.2 to 1 Hz.

**Biggest risk.** Whether the burn propagates axially at ρr below 1 g/cm² with B·r of 0.5 MG·cm or more. Also liner instability over a long column.

**First simulation.** A 0-D/1-D axial burn model, then 2-D extended MHD (FLASH) of the spark-to-column transition.

**First bench test.** About $20k CAD: a 5 to 10 kJ capacitor bank imploding an Al liner with a seed axial field, measuring flux compression along the length (B-dot probes, Faraday rotation). No fusion. Garage use is marginal because of the energy hazard.

## Concept 3: UV-FI. One excimer laser, ns compression plus plasma-Brillouin-compressed ignitor, on zero-fabrication liquid-DT droplet targets

**Mechanism.**
- An ArF or KrF excimer laser (Xcimer's target is under $100/J, [X]) compresses a liquid-DT sphere into a dynamic shell (Goncharov PRL 2020, with OMEGA proof of principle in 2022).
- Part of the same beam is compressed in a plasma by strong-coupling Brillouin amplification into a pulse of about 10 ps.
- That pulse ignites the core without a cone.

UV wavelength helps in two ways [N, computed]:
- Critical density for DT: 0.004 g/cc at 1.05 µm, 0.074 g/cc at 248 nm, 0.12 g/cc at 193 nm.
- Ponderomotive hot-electron temperature at 1e20 W/cm²: 4.1, 0.69 and 0.47 MeV respectively. Ideal fast ignition wants about 1 to 2 MeV, so UV is close to ideal.

**What exists and what is new.**
- KrF fast ignition was proposed in Laser and Particle Beams papers.
- Brillouin amplification: Marques PRX 2019, joule-level.
- Dynamic shell targets: LLE.
- New: all three in one, with a single driver at excimer $/J and zero-fabrication targets.

**Power balance [N].**
- Fuel: 0.5 mg at 300 g/cc, ρR 2.2, burn fraction 0.27, Y = 46 MJ.
- Compression: 217 kJ of laser at 5% hydro efficiency.
- Ignition energy: about 18 kJ deposited (Atzeni scaling).
- Ignitor laser: 183 kJ, 92 kJ or 61 kJ at 10%, 20% or 30% coupling.
- Target gain 114 to 164; Q_eng 5.7 to 8.1 at $\eta_d=0.1$.
- Running at 20 Hz to reach 1 GW fusion, the target cost cap is about $0.04. So the droplet must cost cents. That is plausible only with no shell fabrication.

**Biggest risk.** Coupling from ignitor to core without a cone, and Brillouin amplifier beam quality at kJ scale and UV. Hot-electron scaling in UV is contested.

**First simulation.** WarpX 1D/2D PIC of strong-coupling Brillouin amplification of a 248 nm seed, then hole-boring PIC.

**First bench test.** About $40-60k CAD: a cryogenic H2/D2 droplet generator (GM cryocooler) measuring droplet size, rate and placement jitter. D2 only. As a lower-cost alternative, a used Nd:YAG with SBS pulse compression in liquid, about $15k CAD.

## Sources
- https://annual.llnl.gov/sites/annual/files/2026-02/llnlannual25-3-national-ignition-facility.pdf
- https://arxiv.org/html/2504.10680v1
- https://world-nuclear-news.org/articles/first-light-fusion-switches-strategy-drops-plans-to-develop-power-plant
- https://firstlightfusion.com/flare/
- https://www.osti.gov/servlets/purl/756403
- https://arxiv.org/html/2505.09956v1
- https://www.cambridge.org/core/journals/laser-and-particle-beams/article/repetitive-800-ka-linear-transformer-drivers-stage-for-zpinch-driven-fusionfission-hybrid-reactor/5AADED9BFAF0D8FE0037EA02338BFE46
- https://fire.pppl.gov/IFE_NAS2_GA_goodin_target.pdf
- https://www.sandia.gov/research/publications/details/high-gain-magnetized-inertial-fusion-2011-07-01/
- https://link.aps.org/doi/10.1103/PhysRevLett.125.065001
- https://hal.sorbonne-universite.fr/hal-02110794v1/document
- https://www.cambridge.org/core/journals/laser-and-particle-beams/article/on-the-use-of-krf-lasers-for-fast-ignition/FD92DB7B8FA46FEF429B167BEBD1FF6A
- https://www.ans.org/news/article-8111/doe-approves-xcimer-laser-fusion-power-plant-design/
- https://link.springer.com/article/10.1007/s10894-023-00363-x
- https://mediatum.ub.tum.de/download/602878/602878.pdf
