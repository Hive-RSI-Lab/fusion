# Critique: alpha-channelling torque for E×B shear (W2, r1)

Script: `research/invent/w2-alpha-torque-shear/refute.py`. It imports the proposer's `model.py` unchanged, and it takes the corrected plant solver `solve_cd` from `research/invent/w2-tuned-tail-icrf/refute.py`.
Run: `.envs/sys/bin/python research/invent/w2-alpha-torque-shear/refute.py`

**Verdict: killed.**
- The corrected nominal Q_eng is **1.69**, with a range of 1.56 to 1.86. The bar is 2.0. ARC run through the same solver gives 1.83.
- The nominal is therefore below the plant it modifies.
- With the single IBW-class wave the proposer specifies, no input set reaches the bar.

Only one route clears 2.0, and it needs three unvalidated changes at once:
- a different two-wave scheme that does not exist for ARC [invented];
- every optimistic transport input;
- a β_N above ARC's Troyon limit.

That route reaches 2.31 at β_N ≤ 2.8. It is a different proposal, and it is speculative at best.

The proposer's run reproduces: 1.91 nominal, 1.74 pessimistic, 2.40 optimistic.

## Flaws and their effect on Q_eng

1. **The wave carries energy out along with the momentum** (fatal; this is a double count).
   - A resonant wave (ω, n_φ) exchanges energy and canonical toroidal momentum with any particle in the fixed ratio ΔE/ΔP_φ = ω/n_φ. This follows from the resonance condition and is the same diffusion-path constraint that alpha channelling uses (Fisch & Rax 1992, PRL 69, 612) [measured physics].
   - The proposer's own comment, which is correct, says that net core torque survives only for the share of the wave momentum (1 − f_core_damp) damped outside the confinement zone. That same share of the channelled alpha energy P_ch = f_ch P_α then also damps outside.
   - The model instead calls all of P_ch "re-deposited in the plasma by the wave" and charges only f_hot P_α.
   - Corrected alpha heating loss: f_hot P_α + (1 − f_core_damp) P_ch.
     - Nominal: 3.2 + 14.7 = 17.9 MW, not 3.2 MW.
     - Optimistic: 2.1 + 37.8 = 39.9 MW.
   - Effect: −0.11 at nominal (1.79 → 1.69). At the optimistic inputs it wipes out the gain entirely. In the f_core_damp sweep, the best Q_eng is 1.86 at f_core_damp = 0, because more torque means proportionally more lost alpha heating.
   - The same arithmetic fixes the wave: ω/n_φ = P_ch / torque_gross ≈ 1.0 × 10⁶ rad/s, which means **n_φ ≈ 310-620** for an ICRF wave at 50-100 MHz. Launched IBW/ICRF spectra have n_φ of order 10-100 [extrapolated]. So the required diffusion path is far from what an ICRF antenna launches.
2. **The shared-solver flaw** (see `research/invent/w2-tuned-tail-icrf/critique.md`).
   - ARC's 13.6 MW of ICRF is on-axis fast-wave current drive driving 1.1 MA (Sorbom et al. 2015, Fus. Eng. Des. 100, 378, arXiv:1409.3540, Sec. 3.3). It is not removable heating. `arc_h.solve`'s γ = 0.115 MA/MW books all of the CD current on LHCD.
   - With the FWCD kept and the seed power added on top, the nominal falls 1.91 → 1.79.
   - The proposer's P_ctrl = 5 MW floor is dropped, because the FW already provides it.
3. **β_N ≤ 4 l_i = 2.68** (Sorbom 2015, Table 1 l_i = 0.67; the paper says ARC is "at the Troyon limit") [measured design].
   - The nominal is not cap-limited at h = 1.02, so the effect there is none.
   - The cap does remove the optimistic Ip reduction to 7.22 MA at β_N 2.80. Under the cap, no confinement gain of any size gives more than 2.00-2.05.
4. **The shear is far too weak to suppress ITG.**
   - The proposer's own output gives ω_E×B/γ_ITG = 0.025 nominal, 0.12 optimistic.
   - The usual quench rule needs ω_E×B ≳ γ_max for strong suppression (Waltz et al. 1997, PoP 4, 2482; Burrell 1997, PoP 4, 1499) [measured physics, citation detail not re-checked this round].
   - The model's h = 1 + c_M M uses c_M from DIII-D co-NBI torque scans. There the rotation also comes with beam fueling, a fast-ion pressure and a momentum pinch. So the h-versus-Mach slope is a correlation in which shear is only one factor [extrapolated]. The rotation sign set by channelling is not established either.
   - The c_M sweep at the corrected nominal gives 1.63 at c_M = 0 and 1.82 at c_M = 1.0. Even a c_M three times the nominal value does not reach ARC.
5. **Laws.** Angular momentum is conserved in the model, and energy is conserved once flaw 1 is fixed. The proposer's version breaks energy-momentum consistency for a single wave: it keeps the momentum deposited at the edge while keeping the energy in the core.

## Corrected numbers

| Case | Assumptions | Q_eng | ARC at same cap |
|---|---|---|---|
| Proposer nominal | arc_h.solve, β_N ≤ 3.0 | 1.91 | 1.84 |
| Corrected nominal | FWCD kept, seed extra, β_N ≤ 2.68, single-wave loss | **1.69** | 1.83 |
| Corrected pessimistic | β_N ≤ 2.59, proposer's pessimistic physics | **1.56** | 1.83 |
| Corrected optimistic | β_N ≤ 2.8, 1.1 MA fixed on axis, f_ch 0.4, c_M 0.5 | **1.86** | 1.83 |
| Two-wave variant, optimistic, β_N ≤ 2.68 [invented] | momentum-only second wave | 1.95 | 1.83 |
| Two-wave variant, optimistic, β_N ≤ 2.8 [invented] | same | 2.31 | 1.83 |

## Decisive uncertainty

The decisive question is whether any wave spectrum can expel alphas along the required diffusion path (n_φ of a few hundred at ICRF frequency) while damping its momentum at the edge and its energy in the core.
- A single wave cannot do this.
- A two-wave scheme, with a low-frequency mode carrying the momentum, is the only way out. It has never been designed for ARC [invented].

The second question is whether E×B shear at ω_E/γ_ITG ≈ 0.03-0.12 gives any confinement gain at all.

## Cheapest experiment

Run a **ray-tracing plus guiding-centre check (ORBIT, ASCOT or a simple full-orbit Monte Carlo)** for ARC equilibrium alphas in a single prescribed IBW-class mode at an achievable launched n_φ (20-100).
- Measure the radial displacement per unit of energy lost.
- Measure what fraction of the expelled alphas' energy ends in the wave rather than in prompt loss.

Reading the result:
- If a launchable n_φ moves alphas less than about 0.1 a per MeV, the torque collapses by n_φ/400 and the mechanism is dead on its own terms.
- On the experimental side, the existing TFTR and NSTX IBW and HHFW rotation data, with measured edge rotation per MW, bound the achievable torque per MW at no cost.

## Deeper simulation (not needed for this verdict)

No deeper simulation is needed. The nominal and optimistic single-wave cases stay at or below ARC under any input. Only an invented two-wave variant with a β limit above ARC's own design value crosses the bar, and that would be a new proposal.
