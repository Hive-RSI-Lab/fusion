# Critique: w4-alpha-channel-lhcd (W4, round r1)

**Verdict: killed.** Corrected Q_eng is **1.84 nominal, range 1.69-2.12**. The proposer claimed 2.19 (1.76-3.05).

The proposer's energy bookkeeping is honest. The channelled power is treated as re-routed alpha heating, the heating deficit is paid with ICRF, and the double count from the r1 converter critique is avoided.

The flaw is the size of the effect. Every channelling number in the proposal is [invented]. The one published calculation of lower-hybrid alpha channelling in an ARC-like plasma is Ochs, Bertelli & Fisch (2015). It gets wave amplification only for an alpha density gradient that is **60-80× steeper** than an ARC alpha profile can have, and it reports that a 3× weaker drive already extinguishes the effect.

At realistic gradients the wave gain is 1, or net damping on alphas. The plant is then ARC V0 (1.84), or worse once a second wave is built (1.69-1.76). The multiplier is not material.

Reproduce from the repo root (under a second):

```
.envs/sys/bin/python research/invent/w4-alpha-channel-lhcd/refute.py
```

refute.py imports model.py unchanged and reproduces 2.19 / 1.76 / 3.05 before applying corrections.

## What is sound

- **Energy bookkeeping.**
  - Plasma heating is P_α - P_hot + P_seed + P_IBW + P_IC, with P_ch counted once.
  - The heating deficit is paid by ICRF at 0.70.
  - Hot-alpha loss stays in the thermal cycle.
  - No law is broken.
  - The gain identity G = (seed + channelled)/seed is applied correctly.
- **Sensitivity.** The proposer's own scan already shows the bar at f_ch 0.111, and the ARC point at f_ch = 0.
- **The optimistic 3.05.** The README itself says it is 0.74 confinement assumption ([invented] H98 ×1.052). Without that it is 2.31.

## Flaws, each with its effect on Q_eng

### 1. The wave gain is not 5; at reactor alpha gradients it is about 1: **2.19 → 1.84** (fatal)

**What Ochs, Bertelli & Fisch (2015) did.** The paper is "Alpha channeling with high-field launch of lower hybrid waves", Phys. Plasmas 22, 112103 (2015), arXiv:1508.02450. Its abstract and summary were read this round; the full text was not. They ray-traced an HFS-launched 3.7 GHz LH wave (n∥ -1.65) in an **ARC-like equilibrium**, and they found:
- **2.53× more power damped on electrons than launched** — the wave "regains power ... on the order of its initial power" — **only for an alpha density radial decay length |λα| = 0.8 cm**;
- a factor-of-three lower alpha density "effectively extinguish[es]" the amplification;
- low-field-side launch gives net damping on alphas;
- linear theory is stated not to hold at reactor-relevant launched power.

**What an ARC alpha profile gives.** refute.py builds the slowing-down alpha density n_α ∝ n²⟨σv⟩τ_s, with τ_s ∝ T^1.5/n and Bosch-Hale ⟨σv⟩ (Nucl. Fusion 32, 611 (1992); physics.py). For ARC-like peaked profiles, three profile sets give:
- **|λα| = 25-60 cm at r/a 0.2-0.4**, where the alphas are;
- 6-11 cm only at r/a ≥ 0.7, where n_α has fallen to 1-10% of the central value.

The radial-gradient drive |dn_α/dr| peaks at **0.013-0.017 of n_α0/0.8 cm**, i.e. **60-80× weaker** than the Ochs case. One caveat: I assume Ochs's 0.8 cm is paired with a central-level alpha density. If it was a lower local density, the shortfall is still above 20×. [extrapolated]

Ignoring alpha radial transport only overstates the gradient, so the true drive is weaker still.

**What this means for the gain.** A drive 3× below the Ochs case already gives no amplification. So **G = 1 nominal**: no current is driven by alpha energy. The LH chain is ARC's.

**The model at G = 1.**
- With no IBW and no hot loss: **1.84**, the ARC V0 point, a multiplier of 1.00.
- The bar needs G ≥ 1.87, with every channelled watt driving useful current and nominal f_hot and IBW.

**The second wave does not rescue this.** The proposer's answer is the IBW that "breaks μ". Ochs et al. also note that a second wave (IBW or TAE) "might be used" to keep the gradient. But:
- no calculation shows that a few MW of IBW can sustain a cm-scale alpha gradient in steady state against the alpha source and transport;
- in the two-wave theory (Fisch & Herrmann, "Alpha power channelling with two waves", Nucl. Fusion 35, 1753 (1995); from memory, not opened), the energy the alphas give up goes mainly to the wave that moves them in perpendicular energy. That is the IBW, which damps on **ions**, so it heats but drives no current. Only the LH share replaces LHCD.

### 2. The channelled LH power lands where ARC does not want current: **high case 2.12 → 2.02**

Ochs et al. find the amplified power damps near the plasma centre. ARC's LHCD is placed off-axis (r/a ≈ 0.6-0.8) to hold q0 > 1 and the broad current profile. Central driven current lowers q0 and does not replace that profile control.

I credit only a fraction of the channelled current as useful: 1.0 at most, 0.5 as a cut [invented]. This takes the best case from 2.12 to 2.02.

### 3. The two-wave hardware is charged only when it helps: **low 1.76 → 1.69**

- If a second wave is needed, it is installed and powered whether or not channelling works. At G = 1 with IBW 5 MW and f_hot 0.03 the plant scores 1.76; with IBW 10 MW and f_hot 0.05 it scores 1.69.
- Expelling alphas hot onto the first wall is a localised heat-flux and erosion problem, not just the small Q_eng term modelled. TFTR's mode-converted-IBW experiments saw fast-ion expulsion consistent with diffusion paths (reviewed in Fisch, Nucl. Fusion 40, 1095 (2000); from memory). That is [measured] for path physics only, not for current drive.

### 4. Citation details (no Q effect)

- The README's "LH alone channels poorly" is attributed to Valeo & Fisch, PRL 73, 3536 (1994). As far as I recall, that paper is about excitation of large-k_θ ion-Bernstein waves, not LH channelling [unverified]. The relevant LH-alone result is Ochs et al. 2015 above.
- The two-wave theory is Fisch & Herrmann, Nucl. Fusion 35, 1753 (1995). Herrmann & Fisch, PRL 79, 1495 (1997) is the "Cooling energetic α particles in a tokamak with waves" letter [unverified].

## Corrected numbers (refute.py)

| Point | G (useful share), IBW, f_hot | Q_eng |
|---|---|---|
| proposer nominal / pess / opt | G 5, IBW 5, f_hot .03 / ... | 2.19 / 1.76 / 3.05 |
| **corrected nominal** | G 1, no IBW, no hot loss | **1.84** (ARC V0, multiplier 1.00) |
| corrected low | G 1, IBW 5, f_hot .03 | **1.76** |
| corrected low, b | G 1, IBW 10, f_hot .05 | 1.69 |
| corrected high | G 2.53 (Ochs best, assumed kept up by the IBW), useful 1.0, IBW 5, f_hot .01 | **2.12** |
| high, half of central CD useful | G_eff 1.76 | 2.02 |
| ceiling | G 2.53, no IBW cost, no hot loss | 2.14 |

The best published linear-theory gain, held in steady state by an uncalculated second wave with all its current useful, gives +0.28 over ARC.

The bar needs G ≥ 1.87. That is three-quarters of the best published linear gain, and that gain was obtained at a gradient 60-80× steeper than ARC can make.

## Verdict

**Killed.** The corrected nominal is the ARC V0 point: no material multiplier. A gain above the bar needs an alpha gradient the plasma cannot form, held up by a second wave that no calculation shows can do it.

The concept rests on [invented] f_ch and gain values, which the one relevant published calculation contradicts. No physical law is broken; it is killed on materiality.

## Decisive uncertainty

Can any wave (a single LH wave, or an LH plus IBW/TAE pair) give net amplification at the **real** ARC alpha gradient, |λα| of 25-60 cm in the core, under quasilinear saturation at MW launched power?
- At G below about 1.9 the concept cannot reach the bar.
- At realistic gradients the linear answer is already G ≈ 1.

## Cheapest experiment

A desk calculation, before any hardware, at negligible cost: repeat the Ochs et al. 2015 ray-tracing calculation with three changes.
- **Alpha profiles:** use self-consistent slowing-down alpha profiles (|λα| 25-60 cm), not 0.8 cm.
- **Saturation:** couple a quasilinear alpha Fokker-Planck step, so that the wave flattens the gradient it feeds on.
- **Second wave:** add the IBW diffusion-path term to see whether 5 MW can hold a cm-scale gradient.

If G at real gradients stays below 1.5, the concept is closed.

The proposer's LAPD fast-ion test only checks the sign of channelling in a basic plasma. It cannot settle the reactor gain.
