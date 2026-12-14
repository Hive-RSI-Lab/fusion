# Critique: direct conversion and recirculation (lens `direct-conversion`, round 1)

Critic: physics critic for the `direct-conversion` lens. Subject: `direct-conversion.md` (DCRM, AFC, RZP).

Tags: **[M]** measured, **[X]** extrapolated or projected by the cited authors, **[N]** my own new estimate. Script: `$TMPDIR/a8917-nov-dccrit/calc/crit.py`, output `crit.out` (same folder). I reused the proposer's $Q_{eng}$ formula unchanged, so differences below come from the inputs and the physics, not the bookkeeping.

## Summary

| concept | verdict | decisive number | Q_eng ceiling |
|---|---|---|---|
| DCRM (simple mirror + DC-bus converter) | **killed** | Simple-mirror $Q_p\approx0.75$-$1.3$, but $Q_{eng}=1$ needs $Q_p\ge1.76$ even with the proposer's best loops, and $Q_p\approx3.4$-$4.6$ with measured or credible $\eta_{dc}$ and $\eta_d$ | 0.35-0.5 realistic, 0.86 at the proposer's best case |
| AFC (alpha-to-field generator) | **killed** as a generator | Energy conservation gives $P_{elec}=L-P_{\alpha,dep}$. Even with $\eta_{ch}=1$ and $T_e$ cut to 22 keV, $L_{min}\approx30$ MW > $P_\alpha\approx25$-28 MW, so the electrodes never become a source | about 4.5 for the (known) drive-reduction use, on an unverified $Q_{sci}=7$ point; about 1 if that point is really $P_f\approx68$ MW |
| RZP (inductive recovery on an SFS Z-pinch) | **survives** | The field fraction is 0.86-0.90 (b/a = 100-1000), not 0.68. Recovery with $r=0.8$ cuts the required $Q_d=E_f/E_{del}$ from 1.65 to about 0.8, but only in short, field-dominated pulses | about 1.7 without recovery and about 3.4 with $r=0.8$, at Shumlak's extrapolated 2 MA point and a 3 µs burn **[N on X]** |

---

## Concept 1: DC-coupled Recirculating Mirror (DCRM)

### 1.1 The plasma gain the loops act on

- **Size and field do not help.** Forest's 2026 workshop slides give the classical simple-mirror scaling $Q\propto\langle\sigma v\rangle E_b^{1/2}\log_{10}R_M\approx1.3\,E_{b,100\,keV}^{1/2}\log_{10}R_M$. They call it "independent of size or B" and say it reaches "Q ∼ 1 conditions at R_M ∼ 10" **[X]** ([Forest, Oxford WPI 2026](https://www-thphys.physics.ox.ac.uk/research/plasma/wpi/workshop2026_pdfs/forest.pdf)). The proposal says $Q_p\approx2$-3 could come from a "longer central cell, higher B". That contradicts the scaling from the same group the proposal cites. Only $E_b$ and $R_M$ move $Q$.
- **The detailed model lands below the scaling.** The BEAM point (100 keV, R about 10) gives CQL3D-m $Q\approx0.75$ **[X]** ([Forest et al., JPP 2024](https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/prospects-for-a-highfield-compact-breakeven-axisymmetric-mirror-beam-and-applications/65480116EDB94296B25A52C7E5240EA8)). That is a knock-down factor of 0.58 on the classical formula.
- **What $Q_p$ = 1.8 would take [N].** With the classical prefactor: $E_b=190$ keV at $R=10$, or $R=24$ at 100 keV. With the CQL3D-like prefactor: $E_b=580$ keV at $R=10$, or $R\approx250$ at 100 keV.
- **Raising $E_b$ also hurts the reactivity [N].** The D-T reactivity saturates. Bosch-Hale $\langle\sigma v\rangle$ at $T=2E_b/3$ is 0.86 times the 100 keV value at 200 keV, and 0.60 times at 400 keV. The $E^{1/2}$ gain is partly cancelled.
- **Plausible simple-mirror range: $Q_p\approx0.75$-$1.4$ [N].**

### 1.2 Q_eng with defensible component efficiencies [N]

Same formula as the proposal, $f_c=0.2$:

| case | $Q_{eng}$ at $Q_p$ = 0.75 / 1 / 1.3 / 2 | $Q_p$ for $Q_{eng}=1$ |
|---|---|---|
| proposer's best case ($\eta_d$ 0.65, $\eta_{dc}$ 0.70, g 0.85) | 0.69 / 0.77 / 0.86 / 1.07 | 1.76 |
| negative ions + photoneutraliser 0.60 (see 1.3), $\eta_{dc}$ 0.60, g 0.80 | 0.59 / 0.66 / 0.74 / 0.93 | 2.24 |
| gas NBI with residual recovery 0.45, Barr-Moir reactor 22-stage 0.63, g 0.80 | 0.45 / 0.50 / 0.56 / 0.71 | 3.39 |
| gas NBI 0.40, TMX-measured 0.48, g 0.75 | 0.36 / 0.40 / 0.46 / 0.58 | 4.35 |
| gas NBI 0.40, WHAM preliminary 0.34, g 0.75 | 0.33 / 0.37 / 0.42 / 0.54 | 4.64 |

Where the converter efficiencies come from:

- The reactor-condition estimates are **[X]**: 48 %, 58 % and 63 % for 1, 2 and 22 stages ([Moir, Barr, Carlson 1975, OSTI 4093305](https://www.osti.gov/biblio/4093305)).
- The laboratory results from the same source are **[M]**: 86.5 % with a 22-stage collector on a 1 kW beam, and 96 % on a 2 keV beam.
- The newest plasma anchor is the WHAM single-stage converter. Its "preliminary max net efficiency" is **34 % [M]** ([Forest 2026 slides](https://www-thphys.physics.ox.ac.uk/research/plasma/wpi/workshop2026_pdfs/forest.pdf)). The proposal does not use it.

Even the proposer's own best case does not reach $Q_{eng}=1$ at any $Q_p$ a simple mirror is projected to reach. **The Q_eng ceiling is about 0.86 at the proposer's best case and 0.35-0.5 with demonstrated or credible components.**

### 1.3 Component-level errors

1. **Photoneutralisers do not fit a 100 keV positive-ion beam.** Photodetachment strips the extra electron from a negative ion. Simonin et al.'s above-60 % wall-plug projection is for a **1-2 MeV negative-ion** beam on a DEMO tokamak ([arXiv:1911.12210](https://arxiv.org/abs/1911.12210)). At about 100 keV a mirror injector would normally use positive ions and gas neutralisation. Switching to negative ions just to use a photoneutraliser adds a low-efficiency negative-ion source. That is the opposite of the intended gain. $\eta_d=0.60$-0.65 is therefore not supported at this energy.
2. **The DC bus barely moves the result [N].**
   - The converter's output, $\eta_{dc}gP_{ch}$, covers only **17-49 %** of the injector's electrical demand $P_{in}/\eta_d$ across the cases computed.
   - Suppose that share skips two 95 % conversion legs. $\eta_d$ then rises by only 0.007-0.03, and $Q_{eng}$ by 0.006-0.04. The claimed "5-10 % each leg" applies only to the recirculated share, not to the whole injector power.
   - The voltages do not match. A multi-stage collector delivers current at several voltages. A positive-ion injector draws all of its beam current from its top terminal at $V_b$. Collector stages below $V_b$ still need DC-DC conversion, which brings back the PSU leg that the concept claims to remove. Only stages near $V_b$ can be wired straight onto the bus.
   - The two loads are also not synchronous. Converter output follows the plasma, while the beams must stay on when the plasma is cold, for example at start-up. A storage or regulation stage is needed either way.
3. **g = 0.8-0.85 is optimistic.** End-loss electrons, charge exchange, radiation and secondaries all bypass the ion collector. The WHAM 34 % net figure already includes some of these effects.

### 1.4 Prior art and novelty

- **Converters that relieve the injectors are 1975 art.** Moir, Barr and Carlson write that they are designing "practical direct converters that reduce power requirements of neutral-beam injectors in the 100 to 200-keV range" ([OSTI 4093305](https://www.osti.gov/biblio/4093305)).
- **Counting all the loops at plant level is also old.** The LLL mirror and tandem reactor studies did this (Q 4.8, 43 % plant efficiency for the tandem reactor; see the OSTI listings around [OSTI 4161930](https://www.osti.gov/biblio/4161930)).
- What is left of "new" is the hard-wired DC bus. It is worth a few percent, and its voltage mismatch is unsolved.
- **Novelty: known-variant.**

### 1.5 Verdict: **killed** (as a simple mirror)

The loops cannot close the gap between the simple-mirror gain ($\lesssim1.3$) and what is needed ($\ge1.8$ even at the proposer's best case, about 3.4 or more with credible parts). Adding plugs turns this into a tandem mirror, which is the known MARS/LLL path, not this concept.

**What would change the verdict:**
- a converter measured at 65 % or more on a real plasma end-loss spectrum, together with a CQL3D-m simple mirror at $Q\ge2$; or
- a 100 keV positive-ion injector with wall-plug efficiency of 0.6 or more.

---

## Concept 2: Alpha-to-Field Centrifugal Converter (AFC)

### 2.1 Energy conservation sinks the generator mode [N]

The MCTrans++ reactor point **[X]** ([Schwartz et al., arXiv:2304.01496](https://arxiv.org/html/2304.01496v3)) lists these losses:

| loss | MW |
|---|---|
| $P_{\parallel i}$ | 8.6 |
| $P_{CX}$ | 2.1 |
| $Q_{\parallel e}$ | 19 |
| $Q_{\parallel i}$ | 7.5 |
| $Q_{\perp i}$ | 2.3 |
| bremsstrahlung | 2.2 |
| cyclotron | 2.6 |
| CX heat | 0.08 |
| **total $L$** | **44.4** |

The 9 MW of viscous heating is an internal transfer from rotation to ion heat, so it is not counted in $L$. The paper's alpha heating is 25 MW. In steady state $P_{elec}+P_{\alpha,dep}=L$, which gives $P_{elec}=19.4$ MW and matches the paper's 20 MW.

**Channelling changes where the alpha power goes, not how much there is.** At a fixed plasma state, $P_{elec}=L-P_\alpha$ whatever $\eta_{ch}$ is.

- **The proposer's table breaks this balance.** It sets the drive to $20-\eta_{ch}\cdot28$ MW but keeps the same losses. The plasma then takes in $(20-28\eta_{ch})+28$ MW and loses 44.4 MW, a deficit of $28\eta_{ch}$ MW. The rows for $\eta_{ch}$ = 0.25-0.75, and the "1 MW net out", come from double-counting the alpha power that MCTrans++ already uses to hold up $T_e$.
- **Channelling helps only by lowering $L$.** It does this by no longer overheating electrons ($T_e=56$ keV > $T_i=45$ keV), which cuts $Q_{\parallel e}$ and the radiation.
- **Optimistic bound [N].** Set $\eta_{ch}=1$. Scale $Q_{\parallel e}\propto T_e$, bremsstrahlung $\propto T_e^{1/2}$ and cyclotron $\propto T_e^{2}$, and hold all ion-channel losses fixed:

| $T_e$ (keV) | $L_{min}$ (MW) | $P_{elec}$, 25 MW deposited | $P_{elec}$, all 28 MW |
|---|---|---|---|
| 56 | 44.4 | 19.4 | 16.4 |
| 40 | 37.3 | 12.3 | 9.3 |
| 30 | 33.1 | 8.1 | 5.1 |
| 22 | 29.8 | 4.8 | 1.8 |

The ion-channel losses alone are 20.5 MW (momentum 10.7 plus ion heat 9.8). Even in this most favourable case the electrode power **never changes sign**. Reversing it would take $L<P_\alpha$, which is an ignition condition for a driven-flow device. A centrifugal mirror can never have that, because its end losses carry rotational energy out by construction.

What is left is the known use: alpha channelling to cut the drive power. My bound puts $Q_{eng}$ at about 2.2 at baseline and about 4.5 at $\eta_{ch}=1$, $T_e$ = 22 keV **[N]**. The proposer reaches 4.3 already at $\eta_{ch}=0.5$, so it overstates the effect at a given $\eta_{ch}$ by about a factor of 2.

### 2.2 The baseline itself is shaky

- **The cited point disagrees with itself.** The MCTrans++ reactor table gives a neutron rate of $2.4\times10^{19}$ s⁻¹. That implies $P_f=67.6$ MW and $P_\alpha=13.5$ MW. The same table gives $Q_{sci}=7$, which with $P_{in}$ = 20 MW means 140 MW, and 25 MW of alpha heating **[N, arithmetic on X]**.
- **If the neutron rate is right, the baseline collapses.** The same accounting then gives $Q_{eng}\approx1.0$, not 2.2.
- The proposal inherits this discrepancy without noticing it. It needs resolving from the paper or the code before anything is built on this point.

### 2.3 Physical limits on the channelling path [N]

- **Prompt orbit loss.** A 3.5 MeV alpha has $B\rho=0.270$ T·m, so $\rho=9.0$ cm at 3 T. Monte Carlo over a 25 cm wide slab (isotropic pitch, random gyrophase) gives a prompt orbit-loss fraction of **0.50-0.57**. At 1.5 T, nearer the outer edge, it is about 0.9. About half the alpha power cannot be channelled or deposited at all. That makes the 25 MW "alpha heating" in MCTrans++ look optimistic too; the code's 0-D treatment hides it.
- **Drift comparable to the alpha speed.** $E/B$ = 5 MV / 0.25 m / 3 T = $6.7\times10^6$ m/s, which is 0.51 of the alpha speed. In the rotating frame this adds about 0.9 MeV of centrifugal energy. The alpha is not a small-orbit guiding-centre particle in this field, so the Fetterman-Fisch small-perturbation picture is at the edge of its validity.
- **Loss cone.** It is 8.7 % at $R$ = 6 for isotropic birth, before any channelling-induced pitch scattering.

### 2.4 The engineering limit is the output port itself

A generator must take its power out through conductors at the full $\Delta\Phi$, which here means the end electrodes.

- **CMFX:** steady operation only to about 62.5 kV, limited by arcing at the insulator standoffs **[M]** ([arXiv:2505.23047](https://arxiv.org/html/2505.23047v1)). The reactor's 5 MV is 80 times that.
- **Kolmes et al.** argue that MV-class potentials "cannot be produced by end-electrodes alone" and must be driven from inside the plasma ([Nature Comms 2024, PMC11109151](https://pmc.ncbi.nlm.nih.gov/articles/PMC11109151)).

So the very paper the proposal cites for MV potentials rules out the component the generator needs.

### 2.5 Prior art and novelty

- **The alpha-to-rotation transfer is in the cited paper.** Fetterman and Fisch already state that alpha energy can "directly enhance the rotation energy" ([arXiv:0808.3999](https://arxiv.org/abs/0808.3999)).
- **So is the momentum-conservation caveat.** Ochs and Fisch show it ([arXiv:2201.07853](https://arxiv.org/abs/2201.07853)).
- The only new element, net electrical output through the electrodes, is the part ruled out in 2.1.
- Recovering the 290 MJ of rotational energy at shutdown is a one-off energy credit. It contributes nothing to steady-state $Q_{eng}$.
- **Novelty: known-variant.**

### 2.6 Verdict: **killed** (generator mode)

**What would change the verdict:** a self-consistent transport solution (MCTrans++ with alpha orbits) in which the total loss $L$ falls below the confined alpha power while the flow is still driven. That is equivalent to ignition with end losses, and no mirror model has it.

---

## Concept 3: Regenerative Sheared-Flow Z-pinch (RZP)

### 3.1 Bennett energetics at realistic geometry [N]

- **Shumlak's 2 MA example checks out.** The point is $I$ = 2 MA, $T$ = 32 keV, $L$ = 75 cm, $a$ = 120 µm, $Q$ = 29, $P_f$ = 3.1 TW **[X]** ([Shumlak, LLNL 2021](https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf)). My reconstruction:

| quantity | value |
|---|---|
| line density $N$ | $1.95\times10^{19}$ m⁻¹ |
| density $n$ | $4.3\times10^{26}$ m⁻³ |
| $P_f$ (Bosch-Hale) | 3.12 TW |
| $W_{th}$ | 225 kJ |
| $B(a)$ | 3300 T |
| $\rho_\alpha/a$ | 0.68 (alphas only marginally confined) |

- **b/a = 5 is far too small.** With an electrode radius of about 5 cm, $b/a\approx400$. That gives $W_{th}/W_B=0.12$ and a field fraction of 0.89, not the proposal's 0.68. The pinch inductance is 905 nH, holding 1.8 MJ at 2 MA, eight times the thermal energy.
- **The alpha credit is not available at the breakeven current.** Alpha confinement needs $I>2\pi B\rho_\alpha/\mu_0=1.35$ MA. The quoted adiabatic "breakeven at 650 kA" ([same slides](https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf)) is therefore an unconfined-alpha regime, so the proposal's 30 % alpha expansion-work credit does not apply there.

### 3.2 Power balance with pulse length [N]

The proposal measures $Q_{sci}$ against plasma thermal energy. That hides the real energy sinks. Shumlak, Meier and Levitt define $Q$ with "the input power associated with driving the plasma flow and the additional advective loss of thermal energy", and note that "ignition does not occur because the axial flow must be externally driven" ([FST 80(1) 2024](https://wx1.ans.org/pubs/journals/fst/a_54919)).

I use $Q_d=E_f/E_{delivered}$ instead, with transfer 0.9, $\eta_{th}$ 0.4, D-T, all charged power to the thermal cycle. The breakeven condition is

$$Q_d^{req}=\frac{1/\eta_{tr}-\eta_r r f_B-\eta_{th}(1-rf_B)}{\eta_{th}(0.8M+0.2)}$$

| $f_B$ | r = 0 | r = 0.3, $\eta_r$ 0.9 | r = 0.8, $\eta_r$ 0.9 | r = 0.95, $\eta_r$ 0.95 |
|---|---|---|---|---|
| 0.9 | 1.65 | 1.33 | 0.81 | 0.56 |
| 0.68 | 1.65 | 1.41 | 1.02 | 0.82 |
| 0.5 | 1.65 | 1.47 | 1.18 | 1.04 |
| 0.2 | 1.65 | 1.58 | 1.46 | 1.40 |

Converted to the same basis, the proposer's numbers (5.9, 3.2, 2.6 times $f_{th}$ = 0.32) are 1.9, 1.0 and 0.83. That agrees with my table at $f_B=0.68$, so the arithmetic is fine. What is wrong is the geometry, and the claim that this is a requirement on "Q_sci".

**Pulse-length trade-off.** I take Shumlak's 2 MA point with 1.8 MJ of pinch field plus 30 % for the gun, and $P_{loss}=P_f/29=107$ GW **[N on X]**:

| burn τ (µs) | $Q_d$ | $f_B$ | $Q_d^{req}$, r = 0 | $Q_d^{req}$, r = 0.8 |
|---|---|---|---|---|
| 0.3 | 0.39 | 0.99 | 1.65 | 0.73 |
| 1 | 1.27 | 0.96 | 1.65 | 0.76 |
| 3 | 3.50 | 0.88 | 1.65 | 0.83 |
| 10 | 9.1 | 0.69 | 1.65 | 1.01 |

- **Where recovery matters.** It roughly halves the requirement in the marginal, field-dominated regime ($\tau\lesssim$ 1-2 µs). That is the regime where a pinch first approaches breakeven. If the extrapolated $Q=29$ were reached over 3 µs or more, recovery would be a bonus rather than an enabler.
- **Q_eng at τ = 3 µs:** about 1.7 without recovery and about 3.4 with $r=0.8$ **[N on X]**.

### 3.3 The limit most likely to stop it

The proposal names the right risk: end-of-pulse commutation through a plasma load.

- **The ramp-down is huge [N].** Returning 2.4 MJ at 2 MA over 2-10 µs takes $V\approx LI/t$ = 0.24-1.2 MV at 0.24-1.2 TW. A SiC or IGBT stack at those ratings, bidirectional and switching in microseconds, needs on the order of $10^4$-$10^5$ devices.
- **The plasma has to cooperate.** As the current falls, the column must stay conducting and stable while the flow shear decays. If it disrupts (m = 0) or detaches from the electrode, the field energy goes into the arc, which gives the proposal's own $r\approx0.3$.
- **Ring-back is not new.** Letting an undamped LC circuit ring back into the capacitor is standard pulsed-power practice. The open question is only whether $r$ survives a real pinch load.
- **That is measurable at garage scale.** The bench test (5-10 kJ bank, compare bank voltage after the pulse with and without a crowbar) is well posed and D-D or H only.

### 3.4 Prior art and novelty

- **No Zap recovery circuit found.** I found no published energy-recovery circuit from Zap. The Thompson et al. 2023 abstract covers repetitive pulsed power, electrodes and liquid-metal walls only ([ANS FST 2023](https://www.ans.org/pubs/journals/fst/article-54561/)).
- **Helion's recovery claim is unmeasured in public.** Helion's ">95 %" figure is a company statement ([SciAm](https://www.scientificamerican.com/article/helion-energy-is-building-a-fusion-power-plant-can-its-technology-deliver/)).
- **Novelty: new-combination.** Applying ring-back recovery to a Z-pinch is a modest step, but I found no Z-pinch instance.

### 3.5 Verdict: **survives**

The lever is real and larger than claimed at realistic b/a. It depends entirely on the measured $r$ with a pinch load, and on the SFS scaling to more than 1 MA, which is still **[X]**.

**What would change the verdict:**
- **Promising:** a bench $r\ge0.6$ with a real pinch.
- **Killed:** $r\lesssim0.3$ (arc-dominated termination), or FuZE-Q data showing that the pinch energy at end of pulse has already gone into flow and electrodes, so that $f_B<0.3$.

---

## Citation problems

1. **Helion "measured without plasma".** The SciAm article does not say the >95 % recovery was measured without plasma. It is an unqualified company claim.
2. **Simonin et al., arXiv:1911.12210.** The above-60 % efficiency is for a 1-2 MeV negative-ion DEMO injector. Applying it to a 100 keV mirror beam is a misuse.
3. **"Longer central cell, higher B" (C1).** This contradicts Forest's own slides ("independent of size or B" for the classical simple mirror).
4. **Barr and Moir efficiencies.** These come from the Wikipedia summary (65 % peak, 50 % min). The opened OSTI abstract adds 86.5 % lab (22-stage) and 48/58/63 % reactor estimates. The proposal also misses the newest measured anchor, WHAM's preliminary 34 % net ([Forest 2026](https://www-thphys.physics.ox.ac.uk/research/plasma/wpi/workshop2026_pdfs/forest.pdf)). The claim that "the 48 % plasma result is the only measured anchor" is outdated.
5. **Moir, Barr and Carlson 1975 not cited.** The source already proposes converters to "reduce power requirements of neutral-beam injectors", which undercuts "I found no source that does this".
6. **CMFX attribution.** The 62.5 kV arcing limit is from arXiv:2505.23047. arXiv:2603.10134 reports up to 70 kV and does not mention 62.5 kV. The proposal's merged sentence is acceptable, but the limit should be attributed to the 2025 paper only.
7. **MCTrans++ reactor table.** It is internally inconsistent: a neutron rate of $2.4\times10^{19}$ s⁻¹ gives 68 MW, against $Q_{sci}$ = 7, i.e. 140 MW. It is cited without that caveat.
8. **Rax, Kolmes and Fisch, PRX Energy 2025.** The content is correct; the paper does discuss rotating-mirror p-11B reactors in Sec. VII. But it is cited by a local `$TMPDIR` path, not a URL, so it is not checkable by readers.
9. **"MCTrans++ includes no alpha heating" is implied.** The proposal treats alpha power as available on top of the 20 MW drive. The paper's balance already spends 25 MW of alpha heating, which is the root of the C2 double count.
10. **Checked and accurate:**
    - BEAM, JPP 2024 (Q 0.75)
    - Realta ANS 2026 (hundreds of W, no efficiency)
    - WHAM 17 T, ANS 2024
    - Levitt PRL 2024 (Te 1-3 keV)
    - WARPXM, arXiv:2401.10366 (peak current and voltage within 10 %; yield within about 30 %)
    - Kolmes, Nature Comms 2024
    - Fetterman and Fisch 2008
    - Ochs and Fisch 2022

### Sources opened by the critic

- https://www-thphys.physics.ox.ac.uk/research/plasma/wpi/workshop2026_pdfs/forest.pdf
- https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/prospects-for-a-highfield-compact-breakeven-axisymmetric-mirror-beam-and-applications/65480116EDB94296B25A52C7E5240EA8
- https://www.osti.gov/biblio/4093305 ; https://www.osti.gov/biblio/4161930
- https://www.ans.org/news/article-8179/realta-fusion-makes-electricity-but-not-through-heat-conversion/
- https://ans.org/news/article-6242/wham-realta-gets-first-plasma-with-17-tesla-magnets-in-mirror-fusion-test/
- https://en.wikipedia.org/wiki/Direct_energy_conversion
- https://arxiv.org/abs/1911.12210
- https://arxiv.org/html/2304.01496v3
- https://pmc.ncbi.nlm.nih.gov/articles/PMC11109151
- https://arxiv.org/abs/0808.3999 ; https://arxiv.org/abs/2201.07853
- https://arxiv.org/html/2505.23047v1 ; https://arxiv.org/abs/2603.10134
- Rax, Kolmes, Fisch, PRX Energy 4, 013007 (2025), PPPL-hosted PDF (text in the scratch `dl/rax.txt`)
- https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch
- https://arxiv.org/abs/2401.10366
- https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf
- https://wx1.ans.org/pubs/journals/fst/a_54919
- https://www.ans.org/pubs/journals/fst/article-54561/
- https://www.scientificamerican.com/article/helion-energy-is-building-a-fusion-power-plant-can-its-technology-deliver/
