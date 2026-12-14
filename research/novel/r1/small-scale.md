# Small-scale lens (key `small-scale`): round 1, partial write-up

Status: **partial**. The agent that launched me asked for an early hand-back, so I stopped here. The literature pass and the first 0-D numbers are done. Still to do: the full MCTrans++-style centrifugal mirror run, a proper Z-pinch circuit model, and two primary sources I could not open (both flagged below). Script: `$TMPDIR/a8917-nov-small-scale/pb.py`.

Labels: **[M]** measured (literature, URL opened), **[X]** extrapolated, **[N]** new (my own estimate).

## 0. The small-scale argument, from first principles

What limits how small a plant can be is usually not the plasma physics. It is how much scientific gain $Q_{sci}$ the plant needs before $Q_{eng}>1$, and that depends mainly on how efficiently the driver puts energy into the plasma ($\eta_h$) and how much of that energy can be recovered. A simple 0-D model has thermal conversion $\eta_{th}=0.4$, blanket multiplication 1.08 and a 5% house load:

$$Q_{eng}=\frac{\eta_{th}(1.08\,Q_{sci}+1)}{1/\eta_h+0.05\,\eta_{th}(1.08Q_{sci}+1)}$$

Under that model, the $Q_{sci}$ needed for $Q_{eng}=1$ is **[N]**:

| driver | $\eta_h$ | $Q_{sci}$ needed |
|---|---|---|
| RF/NBI-heated tokamak | 0.4 | 5.2 |
| pulsed power, no recovery | 0.3 | 7.2 |
| pulsed power, 80% of the uncoupled energy recovered | 0.3 | 2.2 |
| DC-driven rotation (centrifugal mirror) | 0.9 | 1.8 |

So the configurations that scale down well are those whose heating is **DC or inductive and recoverable**. Being high-field or high-density alone is not enough. In a tokamak with a superconducting coil there is an extra floor: the roughly 1 m inboard neutron shield sets a minimum major radius whatever $B$ is. A copper centerpost removes the shield, but my quick estimate says it then dissipates 0.1 to 1 GW of Joule and cryogenic power at $R\sim1$ m, $B\sim10$ T **[N]**. That kills it, so I left it out.

## 1. PolarPinch: sheared-flow Z-pinch + spin-polarized D-T + inductive recovery

**Mechanism.** This is a sheared-flow-stabilized (SFS) Z-pinch, a column about 0.3 cm in radius and 0.5 to 1 m long with no external coils. The column is fuelled with *spin-polarized* D-T, which raises the D-T cross-section by up to 50% [M, arXiv 2502.15941]. The bank energy that is not coupled into the plasma, and the plasma's magnetic energy at the end of the pulse, are returned to the capacitors by the circuit, as Helion does with its FRC.

**What is new.** So far polarized fuel has been studied for tokamaks: DIII-D pellet plans [M, Frontiers 2024] and power-plant studies [M, arXiv 2502.15941]. Nobody has paired it with a microsecond-scale pulsed pinch. A pulsed pinch suits polarized fuel better than a tokamak for three reasons:
1. The fuel is ionized once and never recycles from a wall.
2. The pulse lasts about 10 µs, far shorter than every known depolarization time; the Frontiers paper gives seconds to minutes.
3. A photodissociation source gives polarized D at $\ge10^{19}\,\mathrm{cm^{-3}}$ with a lifetime of about 10 ns. It produces about 60% nuclear polarization within about 1.6 ns [M, arXiv 1807.08796, 1610.05089]. That density and timescale match a pinch gas puff, whereas a tokamak needs a steady supply.

**Data.** FuZE gave $1.25\times10^5$ n per pulse at about 200 kA with 20% D, at 1 to 2 keV, $10^{17}\,\mathrm{cm^{-3}}$ and 0.3 cm radius [M, arXiv 1806.05894]. It gave $4\times10^7$ n per pulse at 370 kA [M, arXiv 2408.05171]. FuZE-Q has exceeded $10^{10}$ n per pulse at tens of GW input [M, as reported in the APS DPP 2025 abstract listing; the page I opened was truncated]. Zap has held stable columns for more than 15 µs and reached a peak pressure of 2.4 GPa (Dec 2026) [M, ANS news 2026-12-04].

The two FuZE points give a yield exponent $Y\propto I^{9.4}$ if both shots used the same fuel. If the 370 kA shot was pure D, correcting the 200 kA shot to pure D gives $I^{4.1}$ **[N]**. That ambiguity is exactly what the garage rung (§3) measures.

**Power balance [N/X].** I take $Q_{sci}\propto I^5$. That follows from adiabatic Bennett compression, $T\propto I^2$ and $n\propto I^3$, with $\langle\sigma v\rangle\propto T^2$. It is normalised to $Q_{sci}=1$ at 600 kA, Zap's stated design target for FuZE-Q. **[X]**: I could not open the primary source for the 600 kA figure (the IAEA poster returned 403), so treat it as unverified.

- With no recovery, $Q_{eng}=1$ needs $Q_{sci}\approx5.0$, which means $I\approx830$ kA.
- With 80% recovery of the uncoupled energy, $Q_{eng}=1$ needs $Q_{sci}\approx2.2$. That gives **$I\approx710$ kA unpolarized, or $\approx655$ kA with polarized fuel**.
- Polarization cuts the current needed by $1.5^{-1/5}$, about 8%. Because yield scales so steeply with current, that 8% buys about 1.5× in gain. Its real value is in the tritium burn fraction [M, Parisi et al., Nucl. Fusion 64 126019, through arXiv 2502.15941].

This is the smallest device I found that closes in principle: a plasma of order 1 m length and cm radius. The chamber size is set by the neutron wall load, not by the plasma.

**Biggest risk.** Sheared-flow stability may not hold above about 600 kA. Polarization might not survive formation of the plasma by the coaxial gun. And the circuit has to recover energy at better than 70% efficiency at microsecond timescales.

**First simulation.** A 0-D circuit model coupled to an adiabatic Bennett pinch, with a recovery branch and a polarization factor (Python; a few days of work). After that, WarpX or Gkeyll two-fluid runs of shear stability at 0.6 to 1 MA.

**First bench test.** A polarization-survival bench. Metastability-exchange optical pumping (MEOP) of $^3$He uses a 1083 nm fiber laser in a 1 mbar cell, and polarization is read by low-field NMR or optically. A small capacitor fires a pulsed theta-pinch through the polarized cell, and the measurement is the polarization lost per ionization/recombination cycle in a dense, fully ionized pulse. As far as I can tell this has never been measured in a dense plasma; the Frontiers 2024 paper reports no in-plasma survival data. Cost about 15 to 25 k CAD **[N]**.

## 2. SpinBottle: short, DC-driven centrifugal mirror (modular length)

**Mechanism.** A centrifugal mirror rotates the plasma with a DC radial field between a central cathode and the wall. The centrifugal potential plugs parallel losses roughly as $e^{-c M^2}$ [M, MCTrans++, arXiv 2304.01496]. The heating power is DC, so $\eta_h\approx0.9$, and $Q_{eng}=1$ needs only $Q_{sci}\approx1.8$ **[N]**. That makes it the best $Q_{eng}/Q_{sci}$ lever of any concept I looked at.

**Data.**
- CMFX (3 T throat, 0.3 T midplane, 65 kV): $8.4\times10^6$ n/s, $T_i=720$ eV, triple product $1.9\times10^{17}$ keV s m$^{-3}$ [M, arXiv 2505.23047].
- With better fuelling: $1.5\times10^7$ n/s at 70 kV and $T_i=950$ eV [M, arXiv 2603.10134].
- The MCTrans++ D-T reactor point: 18 T throat, 3 T midplane, 2a = 25 cm, L = 20 m, 5 MV, M = 4.5, $T_i=45$ keV, $P_{in}=20$ MW, $Q_{sci}=7$ [M].

**What is new [N].** In simple mirror theory, $Q_{sci}$ does not depend on length, because both the losses and the fusion rate are per particle. So the minimum plant is a **short module, L of about 2 to 4 m at about 15 to 30 MW fusion**, sized by the fixed overheads, not the 20 m reference design. Two further additions:
- Polarized D-T emits neutrons as $\sin^2\theta$ relative to $B$, so in a linear device they go radially into the blanket and away from the high-voltage end insulators. I have not yet verified this angular claim from a primary source; it is still to do.
- HTS throats at 25 to 30 T.

The governing size constraint is that the ion orbit must fit in the gap: $v\lesssim qBa/m$, which gives $T_i\propto(Ba)^2$. CMFX sits near that limit at about 14 keV of D-T rotation energy capacity **[N]**. The reactor point has a wide margin.

**Biggest risk.** Holding 1 to 5 MV across the end insulators, and controlling charge-exchange losses. Whether short modules keep $Q_{sci}$ independent of L is untested, because end effects grow as L shrinks.

**First simulation.** MCTrans++ (open 0-D code, JPP 2024) swept over L, B and V at fixed $Q_{sci}=2$, to find the minimum module length and voltage. Not run yet; still to do.

**First bench test (garage, D-D, about 10 k CAD).** An NdFeB ring-magnet mirror (0.3 T, a = 4 cm) with a 2 to 3 kV biased center rod. The orbit limit caps D rotation energy at about 0.65 to 2.8 keV **[N]**, so it will make no useful neutrons. Instead, spectroscopy (Doppler rotation) plus a probe measure τ against M at two values of $Ba$. That would be the first small-device test of the $e^{-cM^2}$ law and of the $(Ba)^2$ size scaling.

## 3. Garage micro-pinch ladder (D-D only)

**Mechanism.** A 10 to 20 kJ bank (used capacitors) drives a 5 cm coaxial gun and a 20 to 30 cm SFS pinch in pure D$_2$ at 60 to 150 kA.

**What it measures.** This is new, not another fusor:
1. The yield exponent $Y\propto I^n$ at the low-current end, settling the 4.1 versus 9.4 ambiguity above.
2. Whether sheared-flow stability lifetime holds at mm radius, which is the scale-invariance test.
3. Time-resolved neutron isotropy, separating thermonuclear from beam-target yield, as Zap did in arXiv 2408.05171.

**Numbers [X].** At 100 kA the expected yield is about $5\times10^3$ to $2\times10^5$ n per shot, depending on the exponent. That is enough for He-3 or plastic-scintillator counting over tens of shots, and radiologically trivial.

**Power balance.** $Q\sim10^{-8}$. This is a scaling and physics instrument, not a power source.

**Biggest risk.** Capacitor-bank safety, and electrode erosion at small scale, which pushes impurity radiation up.

**First simulation.** The 0-D adiabatic pinch circuit model from §1, scaled down, then Gkeyll two-fluid shear stability.

**Bench.** About 25 to 40 k CAD.

## Sources (opened)
- https://arxiv.org/abs/1806.05894v4
- https://arxiv.org/pdf/2408.05171
- https://www.ans.org/news/article-8636/zap-reaches-doe-milestones-for-plasma-pressure-and-stability/
- https://www.ans.org/pubs/journals/fst/article-54919/
- https://meetings-archive.aps.org/dpp/2025/gp13/139/ (truncated)
- https://arxiv.org/html/2502.15941v1
- https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2024.1355212/full
- https://arxiv.org/html/2505.23047v1
- https://arxiv.org/abs/2603.10134
- https://arxiv.org/html/2304.01496v3
- Polarized D photodissociation: https://arxiv.org/pdf/1807.08796 and https://arxiv.org/pdf/1610.05089 (search abstracts only, full text not opened yet)
