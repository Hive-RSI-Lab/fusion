# Direct conversion and recirculation: three concepts (lens `direct-conversion`, round 1)

Status: first pass, cut short when the orchestrator called a stop. The power balances are 0-D estimates (script: `$TMPDIR/a8917-nov-direct-conversion/pb.py`, output `pb.out`). Still to do is listed at the end.

Tags: **[M]** measured, **[X]** extrapolated or projected by the cited authors, **[N]** my own new estimate.

## 0. Framework: Q_eng = f(Q_p, eta_d, eta_c)

Driver electricity $P_d$ puts $P_{in}=\eta_d P_d$ into the plasma, and the plasma makes $P_f = Q_p P_{in}$. In steady state everything that is not neutrons leaves the plasma as charged-particle or kinetic power, $P_{ch} = P_{in} + f_c P_f$ ($f_c=0.2$ for D-T). A fraction $g$ of that goes to a direct converter (efficiency $\eta_{dc}$). The rest, plus the neutrons times blanket gain $M\approx1.1$, goes to a thermal cycle ($\eta_{th}=0.40$). Auxiliaries are 5 %.

$$Q_{eng}=\frac{\eta_{dc}\,g\,P_{ch}+\eta_{th}\left[(1-g)P_{ch}+0.8(1-\eta_{dc})gP_{ch}+M(1-f_c)P_f\right]}{(1+f_{aux})P_{in}/\eta_d}$$

The key point: for open-field-line or pulsed systems, the **input energy itself comes back** through the converter. In the limit $g\to1$ the condition becomes $\eta_d\eta_{dc}(1+f_cQ_p)\gtrsim1$ minus the thermal credit. When the driver round trip $\eta_d\eta_{dc}$ is high, the required $Q_p$ falls steeply. Prior art for the argument: Helion's claim that ">95 %" inductive recovery means "fusion has to do only that [last] little bit" ([SciAm](https://www.scientificamerican.com/article/helion-energy-is-building-a-fusion-power-plant-can-its-technology-deliver/); company claim, measured without plasma **[X]**).

## Concept 1: DC-coupled Recirculating Mirror (DCRM)

**One line.** An HTS beam-driven simple mirror whose end-loss electrostatic converter feeds its own neutral-beam accelerator over a DC bus. Combined with photoneutralized beams that have residual-ion energy recovery, this brings the Q_p needed for Q_eng = 1 from about 6 down to about 1.8.

**Mechanism.** End-loss ions leave through the loss cone at roughly $E_i + e\phi_{amb}$ (tens to about 100 keV). They are slowed by a Venetian-blind or multi-grid converter and collected at +V. The neutral beams need about 100 keV of DC acceleration. The converter's collector stages are wired straight onto the beam accelerator's HV bus, so neither leg has an AC rectifier or inverter stage. The beams use photodetachment neutralisers plus residual-ion recovery. Neutron power goes to a FLiBe blanket and the thermal cycle.

**Fuel.** D-T in the reactor. D-D only on the garage track (beam bench without fusion).

**Prior art.**
- Barr and Moir ion-beam converters reached 65 % peak and 50 % minimum. A plasma converter on TMX captured 48 % **[M]**. About 60-70 % is projected for 100-150 keV D-T ([Wikipedia summary of Barr & Moir 1977/82/83](https://en.wikipedia.org/wiki/Direct_energy_conversion)).
- WHAM ran 17 T HTS mirror coils in 2024 **[M]** ([ANS](https://ans.org/news/article-6242/wham-realta-gets-first-plasma-with-17-tesla-magnets-in-mirror-fusion-test)).
- Realta extracted hundreds of watts through a 3-grid converter on WHAM in June 2026. Most of that energy came from the input heating power. No efficiency was released **[M]** ([ANS 2026](https://www.ans.org/news/article-8179/realta-fusion-makes-electricity-but-not-through-heat-conversion/)). Realta also holds a converter patent ([US12166398B2](https://patents.google.com/patent/US12166398)).
- The BEAM point design is B0 about 3 T, R about 10, 100 keV, 10 MW beams, CQL3D-m Q about 0.75 **[X]** ([Forest et al., JPP 2024](https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/prospects-for-a-highfield-compact-breakeven-axisymmetric-mirror-beam-and-applications/65480116EDB94296B25A52C7E5240EA8)).
- A photoneutraliser NBI is projected at above 60 % wall-plug efficiency **[X]** ([Simonin et al., arXiv:1911.12210](https://arxiv.org/abs/1911.12210)).

**What is new.**
1. Closing the loop: the converter output is itself the beam supply over a DC bus. I found no source that does this. It saves both PSU legs, about 5-10 % each **[N]**.
2. A plant-level power balance that counts all three recovery loops together. The literature quotes them one at a time.
3. Choosing the beam energy to match the end-loss ion spectrum, so converter grid voltages and beam voltages share one set of HV levels.

**Power balance [N]** (D-T, $f_c=0.2$, $g=0.8$ to $0.85$):

| case | eta_d | eta_dc | Q_p for Q_eng=1 | Q_eng at Q_p=1 | Q_eng at Q_p=3 |
|---|---|---|---|---|---|
| thermal only, gas-neutraliser NBI | 0.35 | 0 | 6.0 | 0.28 | 0.57 |
| Realta-like converter 0.6, gas NBI | 0.35 | 0.60 | 4.8 | 0.38 | 0.71 |
| photoneutraliser NBI + converter 0.65 | 0.60 | 0.65 | 2.2 | 0.67 | 1.23 |
| DC-coupled NBI 0.65 + converter 0.70 | 0.65 | 0.70 | 1.8 | 0.77 | 1.38 |

A simple mirror at Q about 0.75 (BEAM) is still short. A mirror at Q_p about 2-3 (longer central cell, higher B, or tandem plugs) would cross Q_eng = 1 only with the recovery loops in place.

**Biggest risk.** Photoneutralisers are undemonstrated at scale ([CNR abstract](https://explore.cnr.it/resource/item/280167) says so). Also, converter efficiency is set by the end-loss energy spread, and electrons and secondaries degrade it. The 48 % plasma result is the only measured anchor.

**First simulation.** A 0-D mirror power balance (Egedal/Forest-style FBIS scaling) with an end-loss ion energy spectrum. Then a WarpX electrostatic PIC run of a 3-5 stage grid converter fed that spectrum, to get $\eta_{dc}(E\text{-spread})$.

**First bench test (about CAD 6-9k).** A 10-30 kV H+/D+ ion source (duoplasmatron or RF), a 3-grid decelerator, and a collector biased from a small HV supply run in reverse through a bleeder and capacitor. Measure captured power over beam power against energy spread, varying spread with an RF modulator. D-D or H only, no fusion needed.

## Concept 2: Alpha-to-Field Centrifugal Converter (AFC)

**One line.** A supersonically rotating mirror in which waves channel fusion-product energy radially into the plasma's own MV radial electric field. The end electrodes that normally drive the rotation then run as a DC generator.

**Mechanism.**
- In a centrifugal mirror, a radial current $I_r$ across $B$ exerts the torque that sustains rotation against viscous, charge-exchange and end losses. The power is $I_r\Delta\Phi$.
- Fetterman and Fisch showed that RF or stationary waves in a rotating mirror can move alphas out radially while they give up energy. That energy can go into the rotation and radial potential, not only into the wave ([arXiv:0808.3999](https://arxiv.org/abs/0808.3999), PRL 2008). Ochs and Fisch later showed rotation drive needs steady-state, spatially nonuniform waves to conserve momentum ([arXiv:2201.07853](https://arxiv.org/abs/2201.07853)).
- An alpha with charge 2e that crosses $\Delta\Phi$ deposits $2e\Delta\Phi$. Absorbing a full 3.52 MeV alpha takes 1.76 MV **[N]**. Reactor centrifugal mirrors already run at about 5 MV **[X]** (MCTrans++ reactor case: 5000 kV, B 3/18 T, M = 4.5, Q_sci = 7, P_in = 20 MW, rotational KE 290 MJ, P_visc = 9 MW; [Schwartz et al., arXiv:2304.01496](https://arxiv.org/html/2304.01496v3)).
- So the plasma is both the confinement device and the converter. Once the channelled current exceeds the drag current, the electrode current reverses and the external supply becomes a load. The stored rotational energy (about 290 MJ) is also recoverable at shutdown, like a capacitor.

**Fuel.** D-T in the reactor (alphas). D-He3 would need 7.4 MV per 14.7 MeV proton, about 1.5 times the MCTrans++ voltage. Garage: D-D at low voltage, where only the drive side is testable.

**Prior art.**
- The alpha-channelling-into-rotation theory, cited above.
- Kolmes, Ochs, Rax and Fisch (Nature Comms 2024) argue that wave- or beam-driven cross-field charge transport can hold interior potentials far above what end electrodes tolerate ([PMC11109151](https://pmc.ncbi.nlm.nih.gov/articles/PMC11109151)).
- Rax, Kolmes and Fisch (PRX Energy 4, 013007, 2025) propose adiabatic E x B drift converters for divertors, rotating p-11B mirrors and radiation [`$TMPDIR/.../dl/rax.txt`, from pppl.gov].
- CMFX has run at 3 T / 0.3 T (R = 10), 65-70 kV, about 8e6 to 1.5e7 D-D n/s, and inferred Ti 720-950 eV **[M]** ([arXiv:2505.23047](https://arxiv.org/html/2505.23047v1), [arXiv:2603.10134](https://arxiv.org/abs/2603.10134)).

**What is new.** The pieces exist separately. I found no paper that treats channelled fusion power as a **net electrical output through the end electrodes**, with a plant-level Q_eng, the electrode current sign reversal as the observable, and recovery of stored rotational energy. The papers above use alpha channelling only to cut the rotation-drive requirement.

**Power balance [N]** on the MCTrans++ reactor point (P_f = 140 MW, P_alpha = 28 MW, P_in = 20 MW). $\eta_{ch}$ is the fraction of alpha power delivered to the field.

| eta_ch | channelled MW | drive left MW | effective Q | Q_eng |
|---|---|---|---|---|
| 0 | 0 | 20 | 7 | 2.2 |
| 0.25 | 7 | 13 | 10.8 | 2.9 |
| 0.5 | 14 | 6 | 23 | 4.3 |
| 0.75 | 21 | 0 (1 MW net out) | ignition-like | 7.6 |

Fraction of alpha energy that can reach the field vs potential crossed: 0.1 MV gives 0.06, 0.5 MV gives 0.28, 1 MV gives 0.57, 1.76 MV gives 1.0.

**Biggest risk.**
- The momentum-conserving wave spectrum may not exist at useful $\eta_{ch}$ in a real profile (the Ochs-Fisch 2022 caveat).
- MV radial potentials are unproven. CMFX reaches 70 kV and arcs above 62.5 kV.
- Alphas exit the loss cone with too little energy deposited.

**First simulation.** MCTrans++ 0-D with an added channelled-current term ($I_\alpha = \eta_{ch}P_\alpha/\Delta\Phi$). I have not confirmed that its code is public, so a fallback is a 60-line 0-D replica. Then orbit-following of alphas in the rotating frame with a prescribed stationary wave, using Gkeyll or a simple guiding-centre pusher.

**First bench test (about CAD 4-7k).** A small permanent-magnet or coil mirror with a central biased rod at 1-3 kV in argon or H, sized like a planar-magnetron rotating plasma. Inject a fast-ion surrogate: a 5-10 keV He+ or H+ beam fired tangentially at the right phase for outward drift. Measure the change in electrode current with the beam on versus off. A sign-consistent reduction in drive current, equal to beam power over $\Delta\Phi$, is the first evidence.

## Concept 3: Regenerative Sheared-Flow Z-pinch (RZP)

**One line.** Put bidirectional SiC/IGBT inductive recovery on a sheared-flow Z-pinch, so the pinch's magnetic energy (about 2/3 of delivered energy) and the expansion work of the burning column return to the bank.

**Mechanism.** The Bennett relation sets the thermal energy per unit length at $\tfrac{3}{16\pi}\mu_0 I^2$. The magnetic energy is $\tfrac{\mu_0 I^2}{4\pi}\ln(b/a)$, so

$$W_{th}/W_B = \frac{3}{4\ln(b/a)}$$

This gives 0.68, 0.47 and 0.33 for b/a = 3, 5 and 10 **[N]**. Most of the bank energy therefore sits in the field and is lost as heat if the pulse is just crowbarred. Commutating the current back into the bank through a resonant bidirectional switch recovers it. A pinch that heats and expands against $B_\theta$ also does $p\,dV$ work into the circuit, which is inductive direct conversion of alpha heating.

**Fuel.** D-T or D-D in the reactor. Garage: D-D (Z-pinches of 10-50 kA are garage-feasible).

**Prior art.**
- FuZE measured Te 1-3 keV coincident with neutrons **[M]** ([Levitt et al., PRL 132, 155101, OSTI](https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch)).
- WARPXM whole-device modelling reproduces FuZE currents and voltages within 10 % ([arXiv:2401.10366](https://arxiv.org/abs/2401.10366)).
- Zap's plant designs use liquid-metal walls and pulsed power. I found no published energy-recovery circuit ([Thompson et al. 2023 abstract](https://www.ans.org/pubs/journals/fst/article-54561/); the [2025 pilot-plant abstract](https://meetings-archive.aps.org/dpp/2025/jm12/9/) is truncated).
- Helion's recovery is in an FRC/theta geometry and is a company claim **[X]**.

**What is new.** Inductive recovery applied to a Z-pinch, where the field energy dominates by $\sim\!4\ln(b/a)/3$, and the electrode-side commutation problem posed as the key engineering question.

**Power balance [N]** (b/a = 5, transfer 0.9, eta_th 0.4; Q_sci defined on plasma thermal energy):

| case | Q_sci for Q_eng = 1 |
|---|---|
| no recovery | 5.9 |
| 80 % of field recovered at eta_r 0.9 | 3.2 |
| 95 % at eta_r 0.95 | 2.6 |

**Biggest risk.** At pinch end the plasma leaves the electrode gap and the current path breaks or arcs. Field energy then goes into the arc and electrodes, not back to the bank, so r could be about 0.3 rather than 0.8.

**First simulation.** A circuit-coupled 0-D snowplow/Bennett model (open: a Python Lee-model) with a bidirectional switch. Then WARPXM or Gkeyll resistive-MHD of the end-of-pulse commutation to find the recoverable fraction r.

**First bench test (about CAD 8-14k).** A 5-10 kJ, 10-20 kV bank with an IGBT/SiC bidirectional stack driving a small gas-puff Z-pinch (H2 or D2). Measure the bank voltage before and after the pulse for three cases: no plasma, plasma with crowbar, and plasma with recovery. The garage observable is r and eta_r with a real pinch load. No published number exists for that.

## Killed or parked (numbers)

- **Beam-target or electrostatic ion-beam trap with energy recovery.** Unfused beam ions lose energy by Coulomb drag into the target, which cannot be recovered directly. For D into cold T at 100 keV, Q is about 1e-3 **[N]**.
- **Fission-fragment direct conversion blanket.** Q_eng works trivially, but it is fission. Parked.
- **THz rectenna for synchrotron power.** Rectifier efficiencies are too low at THz. The Rax 2025 photoionisation plus drift converter is the better route for radiation. Parked for round 2.

## Left to do

1. Open the primary Barr/Moir papers. The OSTI PDF is an image scan, so the efficiencies above come from the Wikipedia summary.
2. Check whether MCTrans++ is public.
3. Replace the generic $g$ and end-loss spectrum in Concept 1 with a CQL3D-m-like spectrum.
4. Get photoneutraliser component numbers from the full arXiv:1911.12210 text.
5. Itemise the bench BOMs.
