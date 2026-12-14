# Critique of the inertial lens, round 1 (`inertial.md`)

Critic's independent script: `$TMPDIR/a8917-nov-inertialcrit/code/crit.py`; its output is in `$TMPDIR/a8917-nov-inertialcrit/crit.out`.

Tags: **[M]** measured, **[X]** extrapolated (a simulation or projection from a source), **[N]** new estimate made here.

The common frame I used is $Q_{eng}=\eta_d\,G\,\eta_{th}\,M$ with $\eta_{th}=0.45$ and $M=1.1$ (the proposal's values). For pulsers, $Q_{eng}=Q_f\,M\,\eta_{th}\,\eta_{ch}$ with $\eta_{ch}=0.9$. The target cost cap is $C_t\le0.1\,Y\eta_{th}Mp_e$ with $p_e=\$0.06$/kWh. I recomputed the cap and agree with the proposal: \$0.31 at 380 MJ, \$0.67 at 816 MJ and \$0.037 at 45 MJ [N].

## Summary

| Concept | Verdict | Q_eng ceiling | Novelty |
|---|---|---|---|
| LiquidLine | survives, low value | 2.1 (1-D, AMPS Q_f 4.75); about 1.3 to 2.0 after 2-D and auxiliary loads; 3.1 at 65 MA | new-combination |
| MagFuse | survives, but its headline claim ("gain rises with length") fails unless the stagnation is zippered | 1.7 at L = 1 cm; 0.2 to 0.6 at 2 to 8 cm if dwell-limited; 2.6 only with perfect zippering | known-variant |
| UV-FI | survives; with a corrected chain Q_eng spans 0.6 to 3 | about 3 (KrF, η_d = 0.07); central value about 1.4 | new-combination |

---

## Concept 1: LiquidLine (flowing liquid-metal transmission lines)

### 1.1 Power balance, redone

**Field, pressure and skin heating at 60 MA.** I use $B=\mu_0I/2\pi r$, $p=B^2/2\mu_0$, and ohmic heating of the skin layer $\Delta T\approx B^2/(2\mu_0\rho c_p)$ for PbLi ($\rho=9500$ kg/m³, $c_p=190$ J/kg K) [N]:

| r (m) | B (T) | p (MPa) | ΔT skin (K) |
|---|---|---|---|
| 1.0 | 12 | 57 | 32 |
| 0.5 | 24 | 229 | 127 |
| 0.4 | 30 | 358 | 198 |
| 0.3 | 40 | 637 | 353 |
| 0.1 | 120 | 5730 | 3174 |

This matches the proposal's table. The magnetic diffusion depth over 100 ns is $\sqrt{\eta t/\mu_0}\approx0.32$ mm for $\eta=1.3\,\mu\Omega$ m [N].

**Fast-timescale stability of the liquid during the pulse.**
- I modelled a 1 cm PbLi sheet at r = 0.5 m pushed by 229 MPa. Its acceleration is $g=p/\rho h\approx2.4\times10^6$ m/s².
- Magnetic Rayleigh-Taylor at a 1 mm wavelength grows at $\gamma=\sqrt{kg}\approx1.2\times10^5$ s⁻¹. That is about 0.012 e-folds in 100 ns. The bulk displacement is about 10 nm [N].
- The electrohydrodynamic Taylor-cone growth time at about 1e8 V/m is of order µs, which is longer than the pulse [N].

**Nothing kills the liquid line inside the 100 ns pulse.**

**The consumable-mass lever.** I use the RTL mass scaling from SAND2003-4551, $M=2\pi\Gamma R^2$ with 100 µm carbon steel ($\Gamma\approx0.79$ kg/m²) [X, https://www.osti.gov/servlets/purl/918210/]:
- About 45 kg at R = 3 m (the mainline design) [X].
- About 0.8 kg if the solid part stops at R = 0.4 m [N].

That is a 56-fold mass cut. **This is the concept's real lever, not rep rate.**

**Q_eng.** The 1-D numbers come from Pacific Fusion's AMPS paper [X, https://arxiv.org/html/2504.10680v1]: Al liner 380 MJ with Q_f = 4.75 on 80 MJ stored; Be liner Q_f = 1.36; 65 MA gives Q_f ≥ 7. From these [N]:

$$Q_{eng}=Q_f M\eta_{th}\eta_{ch}=4.75\times1.1\times0.45\times0.9=2.12\quad(47\%\ \text{recirculating})$$

- With the Be liner, Q_eng = 0.61. At 65 MA it is 3.1.
- If I apply a generic 2-D/3-D yield factor of 0.6 to the 1-D number [N, assumption], Q_eng is 1.27.
- Auxiliary loads I estimated: a 20 kJ preheat laser at 5% wall-plug, 1 MJ for the field coils, and 3% of gross output for pumps and cryo. Together about 7 MJ per shot, which brings Q_eng to 1.96 [N].

**Target cost versus cap at 380 MJ.**
- The cap is \$0.31 [N].
- Slutz et al. (2000) estimated \$0.70 for a cast RTL plus \$0.30 for the capsule, \$1.00 per shot [X, https://www.osti.gov/servlets/purl/756403]. Olson et al. (2004) estimated about \$6 for RTL plus target [X, https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1266.pdf].
- A 0.8 kg inner cone plus a MagLIF cartridge (liner, end caps, coils interface, laser window) is very unlikely to cost under \$0.31.
- **So the economics close only at Y ≳ 1 GJ, which pushes the plant back toward the Z-IFE yield class the proposal wanted to leave.**

### 1.2 Most likely limit: chamber vacuum and recondensation, not the liquid surface

Olson et al. ran the Z-IFE chamber at 10 to 20 Torr of inert gas. The RTL buckles at about 80 Torr, and "hard vacuum is required only in the gap between the two RTL electrodes", which is pre-pumped [X, fdm1266.pdf above].

An open liquid curtain cannot seal its own gap, so the whole chamber must be at MITL vacuum at the moment of each shot. I estimated the vapour load by assuming 25% of a 380 MJ yield (x-rays and debris) lands on the liquid surfaces, at about 1 MJ/kg to heat and vaporise PbLi. That gives about 95 kg of metal vapour per shot. It must recondense to MITL-grade vacuum in 0.2 to 1 s [N]. This is the HYLIFE-II chamber-clearing problem at its hardest setting.

Smaller issues:
- Pb vapour pressure at 773 K is fine. Pure Li at 773 K is marginal [N].
- Dissolved hydrogen and tritium outgassing feeds anode plasma.
- The liquid-solid joint at 0.4 m carries 2.4e7 A/m, and its contact resistance is untested.
- Switch and capacitor life needs about 1e9 shots, while about 1e4 has been shown for a 0.1 Hz LTD stage [M, https://www.cambridge.org/core/journals/laser-and-particle-beams/article/repetitive-800-ka-linear-transformer-drivers-stage-for-zpinch-driven-fusionfission-hybrid-reactor/5AADED9BFAF0D8FE0037EA02338BFE46]. AMPS itself states that capacitors last about 1e5 shots at 100 kV [X, arXiv 2504.10680].

### 1.3 Prior art and citation problems

- **"About 1 kg of steel" is wrong for the mainline Z-IFE RTL.**
  - Slutz et al. (2000) gave under 1 kg as an acceptable goal [X, OSTI 756403].
  - The later mainline designs were about 45 kg (SAND2003-4551, OSTI 918210) and about 50 kg of carbon steel (Olson 2004, fdm1266.pdf) [X].
  - This error understates the baseline. Correcting it makes the mass cut look larger, which helps the concept.
- **A coolant-material transmission line is already in Slutz et al. (2000).** That paper proposes "casting FLiBe ... with lead or tin on the surface", and Li, LiPb or LiAl RTLs [X, OSTI 756403]. LiquidLine's new piece is the flowing form (jets or sheets re-formed by flow) rather than a cast solid.
- **The rep-rate lever (0.1 Hz to 1 to 5 Hz) is already in the AMPS baseline.** AMPS plans "∼1 Hz repetitive injection of inner MITL sections" with "permanent MITLs that are shielded by the tritium breeding material", and rapid pump-down of the volume between MITLs [X, arXiv 2504.10680]. So LiquidLine's real delta over AMPS is narrow: it replaces the permanent, shielded outer MITL with a liquid one. That only pays off if the AMPS permanent MITL turns out not to survive.
- The Virginia Tech LEX paper is about liquid-metal jetting at 50 to 200 kA, not about transmission lines [M, https://arxiv.org/html/2505.09956v1]. Cited fairly as a risk reference.
- I found no prior proposal for a flowing liquid-metal MITL. Novelty: **new-combination.**

**Verdict: survives, but with low value.** The physics during the pulse holds. The economic case rests on the consumable-mass cut, and at AMPS-class yields the target cost cap is not met. The real test is chamber clearing to MITL vacuum at 1 Hz.

---

## Concept 2: MagFuse (axial burn from a MagLIF spark into a cold column)

### 2.1 Power balance, redone

**Drive per cm.** $E_\ell=10^{-7}I^2\ln CR$, which is 10.8 MJ/cm at 60 MA with CR = 20 [N]. Correct.

**Column yield** at ρ = 100 g/cc, with the proposal's burn fraction $\phi=\rho r/(\rho r+4)$ [N]:

| ρr (g/cm²) | r (µm) | mg/cm | φ | Y (MJ/cm) | G_local | fuel/drive at α = 1 |
|---|---|---|---|---|---|---|
| 0.5 | 50 | 7.9 | 0.11 | 294 | 27 | 0.5% |
| 0.67 | 67 | 14.1 | 0.14 | 682 | 63 | 0.9% |
| 1.0 | 100 | 31.4 | 0.20 | 2118 | 196 | 2.0% |
| 1.5 | 150 | 70.7 | 0.27 | 6499 | 602 | 4.5% |

The proposal's 700 MJ/cm corresponds to ρr ≈ 0.67. With an 8 MJ spark, I reproduce its gains of G = 37, 47, 55 and 59 for 1, 2, 4 and 8 cm. The asymptote is $G_\infty=700/10.8=65$ [N].

**Pressure consistency.**
- Degenerate DT at 100 g/cc: $P_F=2.17\,\rho^{5/3}$ Mbar, which is 4.7 Gbar [N].
- The spark at 1 g/cc and 8 keV is at 6.1 Gbar [N].

The two sections can share one stagnation. (My earlier scratch value of about 1 Gbar for the cold fuel was wrong; 4.7 Gbar is correct.)

**Alpha physics.**
- The alpha range at 30 keV is $\rho\lambda_\alpha\approx0.67$ g/cm², about equal to the ρr chosen, so the column is marginal without a field [N].
- Containing alphas needs $Br\ge0.27$ MG cm. The proposal's 0.5 MG cm needs a seed field of $B_0\approx18.7$ T at r₀ = 1.34 mm and fuel CR = 20 [N]. This is about twice the optimum of about 10 T in Slutz's high-gain designs [X, https://www.osti.gov/servlets/purl/1106530].
- The magnetic diffusion length in cold dense DT is about 9 µm/ns (Spitzer, 100 eV, lnΛ = 2), against r = 67 µm. Marginal but OK [N].

### 2.2 Most likely limit: stagnation dwell against burn-wave transit (decisive)

The cold column stays compressed only while the liner is at stagnation. I estimated the dwell as $t_{dw}\sim2r_s/v_{imp}\approx1$ to 2 ns [N].

The burn front travels at about $2c_s$ of the burning fuel: 2.3e8, 3.2e8 and 4.5e8 cm/s at 10, 20 and 40 keV [N]. In one dwell the front covers [N]:

$$L_{burn}=u_b t_{dw}\approx0.1\text{ to }1\ \text{cm (central }0.6\text{ cm)}.$$

If stagnation happens at the same time along the whole liner, only about 0.6 cm burns no matter how long the liner is [N]:

| L (cm) | G if the whole column burns | G if dwell-limited to 0.6 cm | Q_eng (liner/stored = 0.1), full / dwell-limited |
|---|---|---|---|
| 1 | 37 | 22 | 1.66 / 1.00 |
| 2 | 47 | 14 | 2.11 / 0.63 |
| 4 | 55 | 8.2 | 2.44 / 0.37 |
| 8 | 59 | 4.4 | 2.64 / 0.20 |

**So "gain rises with length" is false as stated.** It could hold only if stagnation is zippered along the axis at the burn speed: $t_s(z)=t_0+z/u_b$, about 27 ns over 8 cm, held to about 1 to 2 ns per segment on a roughly 100 ns implosion, so about 1 to 2% timing control per segment. That might be possible with a tapered liner, but it is a new, unproven requirement.

Other points:
- An 8 cm column at 60 MA needs about 94 MJ of liner energy. At liner/stored = 0.1 that is about 940 MJ stored, roughly 12 times AMPS [N]. Yield would be about 5.6 GJ per shot.
- **The radially stratified design MagFuse modifies already reports G > 100 at 60 MA on the same definition (yield over liner-absorbed energy) [X].** Sources: https://www.sandia.gov/research/publications/details/high-gain-magnetized-inertial-fusion-2011-07-01/ and OSTI 1106530. The DZP slides add: "more confinement time allows slower burn propagation", and that too large a B inhibits propagation [X].
- At the proposal's own ρr, MagFuse's asymptote of 65 is below that. MagFuse beats it only if ρr ≥ 1 is reached and the stagnation is zippered.

### 2.3 Prior art and citation problems

- **Axial burn from one end of a MagLIF cylinder is published.** Wang, Fetsch and Fisch, "Long-Pulse Fast Ignition in MagLIF" (2026), says "any burn started from injecting fast electrons at one end of the MagLIF cylinder will propagate axially". It uses cold fuel at 50 to 300 g/cc [X, https://arxiv.org/html/2602.12673v1].
- FLARE is a cold cylinder with laser fast ignition and a claimed gain of about 1000 [X, https://firstlightfusion.com/flare/].
- MagFuse's only new piece is a pulsed-power self-ignited spark as the igniter. Novelty: **known-variant.**
- **"No short-pulse laser" is true, but MagLIF still needs a preheat laser.** The DZP slides give about 22 kJ of preheat for the high-gain designs [X, OSTI 1106530]. The garage-relevant claim "no laser" is therefore wrong.
- The proposal says "Not yet checked: prior work on axial burn". The check finds it exists (above).
- The cited https://mediatum.ub.tum.de/download/602878/602878.pdf is behind Anubis bot protection and I could not open it. Its content is **unverified**.

**Verdict: survives as a weaker variant of high-gain MagLIF.** The headline advantage holds only with zippered stagnation. The best honest case without zippering is L ≈ 1 cm, G ≈ 37 and Q_eng ≈ 1.7.

---

## Concept 3: UV-FI (excimer compression plus a Brillouin-compressed ignitor on liquid-DT droplets)

### 3.1 Power balance, redone

**Fuel.** 0.5 mg at 300 g/cc gives R = 73.6 µm and ρR = 2.21 g/cm². With φ = ρR/(ρR+6) = 0.269, Y = 45.3 MJ [N]. That needs 22 Hz for 1 GW of fusion, and the target cost cap is **\$0.037** [N].

**Compression.** The fuel internal energy is 7.3 kJ at α = 1 and 14.6 kJ at α = 2. Against 217 kJ of laser that is 3.4 to 6.7% hydro efficiency [N]. Consistent with the proposal.

**Atzeni ignition requirements at 300 g/cc** [N, from Atzeni's scaling]:
- $E_{ig}=140(\rho/100)^{-1.85}$ = 18.3 kJ deposited
- pulse length t = 21 ps
- spot radius r = 20.7 µm
- deposited intensity $I_{dep}=6.5\times10^{19}$ W/cm²

**Hot-electron temperature.** $T_h=0.511[(1+I\lambda^2/1.37\times10^{18})^{1/2}-1]$ MeV:
- At 248 nm and 1e20 W/cm², T_h = 0.69 MeV. The range in DT is about 0.20 g/cm², too short [N].
- At 20% coupling the laser intensity is 3.2e20 W/cm². Then T_h = 1.49 MeV at 248 nm (range about 0.54 g/cm²), 1.08 MeV at 193 nm, and 7.7 MeV at 1.05 µm [N].
- So the proposal's physics argument that UV is close to ideal is **right**, but at about 3e20 W/cm², not at the 1e20 it quotes.

**Missing factor: the Brillouin amplifier efficiency.** Marques et al. (PRX 9, 021008, 2019) measured "energy transfer of up to 2 J with a high efficiency of up to 20%" for sub-picosecond pulses [M, https://journals.aps.org/prx/abstract/10.1103/PhysRevX.9.021008]. The proposal treats the ignitor as if the pump energy were the ignitor energy.

**Corrected chain** (pump = $E_{ig}/(\eta_{Br}\eta_{c})$) [N]:

| Case | Ignitor pump | Total laser | G | Q_eng at η_d = 0.07 | Q_eng at η_d = 0.10 |
|---|---|---|---|---|---|
| Proposal, 30% coupling, no Brillouin loss | 61 kJ | 0.28 MJ | 163 | 5.65 | 8.07 |
| Brillouin 20%, coupling 30% | 306 kJ | 0.52 MJ | 87 | 3.00 | 4.29 |
| Brillouin 20%, coupling 20% | 459 kJ | 0.68 MJ | 67 | 2.32 | 3.32 |
| Brillouin 20%, coupling 10% | 917 kJ | 1.13 MJ | 40 | 1.38 | 1.98 |
| Brillouin 20%, cone-free 0.4 × 0.168 (22° half-angle) | 1.37 MJ | 1.58 MJ | 29 | 0.99 | 1.42 |
| Brillouin 20%, cone-free 0.4 × 0.093 (30° half-angle) | 2.47 MJ | 2.68 MJ | 17 | 0.59 | 0.84 |

The cone-free rows assume a 10 µm-radius beam at 100 µm standoff from the dense core, filling a 20.7 µm hot spot, with 40% laser-to-electron conversion [N, assumption]. The measured fast-electron divergence is about 30 to 50° full angle in the 1e19 to 5e20 W/cm² range, and it grows with intensity [M, Green et al., PRL 100, 015003 (2008), https://ir.library.osaka-u.ac.jp/repo/ouka/all/3437/PRL100-1-015003.pdf]. That data is at 1 µm. Divergence for UV light at 3e20 W/cm² is unmeasured.

KrF at η_d = 0.07 is the proposal's frame value. The Xcimer article gives no efficiency number. **Central case: Q_eng ≈ 1.4. Range: 0.6 to 3.0.**

### 3.2 Most likely limits

1. **Cone-free coupling.** This is the dominant unknown and spans a factor of about 5 in Q_eng (table above).
2. **Scale-up of the Brillouin amplifier.**
   - It must go from 2 J to about 90 kJ of output (4.5 PW for 21 ps), at UV rather than about 1 µm. The Marques result is from a 1 µm-class system.
   - At about 1 J/cm² on the final optics [N, assumption], the ignitor needs about 9 m² of optics, roughly a 3.4 m aperture [N].
   - The Xcimer architecture uses SBS in a 38 m gas cell to compress µs pulses to ns, not to ps [X, ANS article below].
3. **Target cost and target survival.**
   - At \$0.037 per target, even Goodin's batch CVD foam capsule at about 5 cents, and \$0.17 for a direct-drive target at about 400 MJ, are over the cap [X, Goodin GA slides citing Nucl. Fusion 44 (2004), opened via https://web.archive.org/web/2020/https://fire.pppl.gov/IFE_NAS2_GA_goodin_target.pdf].
   - A bare liquid DT droplet of 0.83 mm radius absorbs about 4.8 W from a black 1773 K wall. It needs about 0.125 J to boil off, which takes about 26 ms. Chamber transit over 6.5 m takes 16 ms at 400 m/s and 65 ms at 100 m/s [N, using a latent heat of about 0.25 J/mg (assumption)].
   - DT is IR-transparent, which helps. But liquid DT in vacuum evaporatively cools and freezes at its surface, so "liquid" is not a stable injected state without a shell.

### 3.3 Prior art and citation problems

- **Goncharov et al. (PRL 125, 065001, 2020) is not a zero-fabrication droplet.** The target is "a liquid DT sphere inside a wetted-foam shell" [X, https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.125.065001]. The proposal's "zero-fabrication" claim contradicts its own source.
- **The OMEGA proof of principle** is Igumenshchev et al., PRL 131, 015102 (published 2023; the 2022 date is the APS DPP talk). It used a "surrogate plastic-foam ball", not liquid DT [M, https://dspace.mit.edu/handle/1721.1/158590?show=full].
- **The Marques HAL link** (https://hal.sorbonne-universite.fr/hal-02110794v1/document) was blocked by Anubis for me. I verified the 20% and 2 J figures through the APS abstract page instead. The proposal cited the paper but omitted the 20%.
- **Xcimer.** The ANS article (June 2026) says KrF, not ArF. It gives "laser costs under \$100 per joule" as a target and no efficiency figure. Its SBS optic compresses µs pulses to ns [X, https://www.ans.org/news/article-8111/doe-approves-xcimer-laser-fusion-power-plant-design/].
- **Földes and Szatmári (LPB 26, 575, 2008)** propose KrF fast ignition with a 20 ps ignitor, or many 1 ps beams [X, https://www.cambridge.org/core/journals/laser-and-particle-beams/article/on-the-use-of-krf-lasers-for-fast-ignition/FD92DB7B8FA46FEF429B167BEBD1FF6A]. So "one KrF system for both driver and ignitor" is prior art. The abstract says nothing about cone-free coupling.
- **The Springer link** (s10894-023-00363-x) is Ditmire et al., "Focused Energy, A New Approach Towards Inertial Fusion Energy", J. Fusion Energy (2023). It covers direct-drive proton fast ignition [X, https://api.crossref.org/works/10.1007/s10894-023-00363-x]. It is relevant as competing prior art, but the proposal does not say what it is cited for.
- **The NIF record** of 8.6 MJ from 2.08 MJ on 7 Apr 2025, gain 4.13, is confirmed [M, https://annual.llnl.gov/sites/annual/files/2026-02/llnlannual25-3-national-ignition-facility.pdf].
- **The Goodin link** (fire.pppl.gov) does not resolve in DNS. The archived copy confirms \$0.17 for direct drive, \$0.41 for heavy-ion indirect drive, \$2.90 for ZFE and about \$0.30 for LIFE, and that "\$0.25 targets are needed".
- Novelty: **new-combination.** It combines dynamic-shell targets, KrF fast ignition and plasma Brillouin compression; each is known.

**Verdict: survives.** The physics argument for UV hot electrons holds at the right intensity. The proposal's Q_eng of 5.7 to 8.1 is overstated by about 2 to 4 times because it omits the Brillouin efficiency. A cone-free design can drop Q_eng below 1. At 45 MJ per shot the target cost cap (\$0.04) is a near-kill by itself unless yield rises to about 200 MJ or more.

---

## Sources opened by the critic

- OSTI 756403 (Slutz et al., Z-pinch fusion energy): https://www.osti.gov/servlets/purl/756403
- SAND2003-4551: https://www.osti.gov/servlets/purl/918210/
- Olson et al. 2004: https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1266.pdf
- AMPS: https://arxiv.org/html/2504.10680v1
- LTD 800 kA stage: https://www.cambridge.org/core/journals/laser-and-particle-beams/article/repetitive-800-ka-linear-transformer-drivers-stage-for-zpinch-driven-fusionfission-hybrid-reactor/5AADED9BFAF0D8FE0037EA02338BFE46
- Virginia Tech LEX: https://arxiv.org/html/2505.09956v1
- Sandia, high-gain MagLIF: https://www.sandia.gov/research/publications/details/high-gain-magnetized-inertial-fusion-2011-07-01/
- Slutz DZP 2011 slides: https://www.osti.gov/servlets/purl/1106530
- FLARE: https://firstlightfusion.com/flare/
- Wang, Fetsch and Fisch 2026: https://arxiv.org/html/2602.12673v1
- Goncharov et al. 2020: https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.125.065001
- Igumenshchev et al. (OMEGA dynamic shell): https://dspace.mit.edu/handle/1721.1/158590?show=full
- Marques et al. 2019: https://journals.aps.org/prx/abstract/10.1103/PhysRevX.9.021008
- Földes and Szatmári 2008: https://www.cambridge.org/core/journals/laser-and-particle-beams/article/on-the-use-of-krf-lasers-for-fast-ignition/FD92DB7B8FA46FEF429B167BEBD1FF6A
- Xcimer (ANS): https://www.ans.org/news/article-8111/doe-approves-xcimer-laser-fusion-power-plant-design/
- Focused Energy (Crossref record): https://api.crossref.org/works/10.1007/s10894-023-00363-x
- Goodin (archived copy): https://web.archive.org/web/2020/https://fire.pppl.gov/IFE_NAS2_GA_goodin_target.pdf
- LLNL annual report: https://annual.llnl.gov/sites/annual/files/2026-02/llnlannual25-3-national-ignition-facility.pdf
- Green et al. 2008: https://ir.library.osaka-u.ac.jp/repo/ouka/all/3437/PRL100-1-015003.pdf

Could not open: mediatum 602878 (Anubis bot protection), HAL 02110794 (Anubis bot protection), and the fire.pppl.gov original (DNS failure). The World Nuclear News First Light article was not re-checked here.
