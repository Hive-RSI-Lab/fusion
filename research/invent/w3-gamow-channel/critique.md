# Critique: w3-gamow-channel (alpha channeling into a Gamow-peak D tail plus hot ions)

Refuter, wall W3, round r1. Recompute: `.envs/sys/bin/python research/invent/w3-gamow-channel/refute.py` (about 75 s, under 200 MB). It imports the proposer's `model.py` unchanged. One correction (C3) patches `state()` in memory through `inspect.getsource`. The proposer's files are not edited.

**Verdict: killed.** The corrected nominal Q_eng is 1.80, range 1.56-1.99. That is below ARC V0's 1.84 nominal, and the bar is about 2. The proposer claimed 2.07 (range 1.75-2.43). No physical law is broken, but the corrected value is not material.

## What reproduces

`model.py` reproduces the README:

| Point | Q_eng | Detail |
|---|---|---|
| Nominal | 2.07 | ratio 1.248, Ti 14.5 / Te 12.3 keV, P_bt 33 MW, seed 2.8 MW, H98 needed 0.95 against base 1.03 |
| Pessimistic | 1.75 | H98 needed 1.29 against base 1.07 |
| Optimistic | 2.43 | |

Energy bookkeeping is closed: P_i + P_e = P_alpha + P_seed + P_aux. The second-law argument (alphas are a population inversion, born hot at the centre and removed cold at the edge) is the standard Fisch & Rax one and is correctly stated.

## Citation checks

| Citation | Status |
|---|---|
| Fisch & Rax, PRL 69 (1992) 612 | Correct as the channeling concept. |
| Fisch & Herrmann, NF 34 (1994) 1541 | Checked from the abstract; the scanned PDF could not be read. Quoted correctly: about twice the power density "so long as a substantial amount of the alpha particle power is channelled effectively". The abstract also says the gain combines Clarke's hot-ion mode (NF 20, 1980) with the non-Maxwellian component. The README credits the tail. Section 1 below shows that in this model the tail contributes nothing and the hot-ion mode is everything. That is not a misquote, but the README's framing ("Gamow channel") is misleading. |
| Herrmann & Fisch, PRL 79 (1997) 1495 | Not cited by the proposer but needed. Its two-wave simulations find regimes where "more than half" of the alpha power goes to the waves, with some alphas heated and others cooled. f_ch 0.5 is therefore a best simulated case, not a design value. f_ch 0.75 has no published support that I found. |
| Stix, Plasma Phys. 14 (1972) 367; E_c,alpha about 407 keV | Consistent: 14.8 T_e A (sum n_j Z_j^2 / n_e A_j)^(2/3) gives about 380-410 keV at T_e 12.3 keV with the model's dilution. |
| Bosch & Hale, NF 32 (1992) 611 | Standard, used through common/physics.py. |
| Darrow et al., NF 36 (1996) 509 | Flagged "not checked" by the proposer. I did not check it either. Per Fisch, NF 40 (2000) 1095 (from memory, UNVERIFIED), the TFTR mode-converted IBW results show fast-ion expulsion along diffusion paths, not net alpha-power extraction. No experiment has shown alpha channeling. |

## Flaws and their effect on Q_eng

Each row changes one correction on the proposer's nominal point (2.07). Section 2 of `refute.py` gives the details.

| # | Flaw | Correction | Q_eng |
|---|---|---|---|
| C1 | **The seed wave is priced as 5% of channeled power** (`P_seed = seed * f_ch * eta_wave * P_alpha`). That means a wave gain of 20. The sibling w4-alpha-channel-lhcd proposer capped wave gain at 5 nominal, and Ochs, Bertelli & Fisch, PoP 22 112103 (2015), arXiv:1508.02450, find LH amplification only at alpha gradients 60-80x steeper than ARC's. The seed also scales to zero if channeling fails, so a failed channel looks free. A launched wave is a fixed MW cost, set before the alphas pay it back. | seed fixed at 10 MW [invented, gain about 5] | 1.95 |
| | | seed fixed at 20 MW | 1.82 |
| C2 | **Confinement is never enforced.** `tau_mult` scales tau_E by hand, and H98 needed is only printed. Hot-ion mode moves heating from electrons to ions. IPB98 degrades confinement with heating power (P^-0.69), and ion heat transport is stiff above the ITG threshold (Mantica et al., PRL 102 175002 (2009); cited from memory, UNVERIFIED). Ti/Te then stays near the stiffness ratio, not where the 0-D balance puts it. I apply per-channel degradation: tau multiplier = (P_i,cond/P_i,cond0)^-g_i (P_e,cond/P_e,cond0)^g_e. | g_i = g_e = 0.69 (tau ratio x0.77) | 2.03 |
| | | stiff ions g_i 1.0, g_e 0.5 (H98 needed 1.18) | 1.97 |
| C3 | **Channeled-alpha pressure is removed in full and at once.** `p_alpha` is scaled by (1 - f_ch), which frees beta for fuel. Herrmann & Fisch 1997 find that some alphas are heated, and diffusion-path extraction takes a slowing-down time. Only part of the alpha pressure is freed. I scale it by (1 - f_p f_ch). | f_p 0.5 [invented] | 2.02 |
| C4 | **f_ch 0.5 is the best simulated case**, not a design value (Herrmann & Fisch 1997, "more than half" at best, no experiment). | f_ch 0.3 | 1.97 |
| | | f_ch 0.1 | 1.88 |
| C5 | **The pessimistic point is infeasible, not 1.75.** It needs H98 1.29 against 1.07. If the missing confinement is bought with ICRF at 0.70 wall-plug (P_loss ((H/H0)^(1/0.31) - 1)), that takes 105 MW extra and Q_eng is 0.99. An operator would switch the channel off and run at 1.84, so the mechanism's own pessimistic case has no value. | section 3 | 0.99 (or 1.84 with the channel off) |
| C6 | **The "Gamow" tail is not the mechanism.** Same channeled power deposited as bulk ion heating (E0 30 keV, P_bt 0.4 MW): ratio 1.260. Proposer's D tail at 107 keV: ratio 1.248. The tail is 1.2 points worse than plain hot-ion mode. All the gain is Clarke's hot-ion mode fed by channeling (Fisch & Herrmann 1994 already say this). The tail is not where the novelty is. | section 1 | none (framing) |
| C7 | **Uncharged costs.** (a) Edge power is up 9% at the corrected nominal. ARC's divertor is already at its limit, and this is not charged. (b) Alphas heated by the wave are lost hot, causing wall hot spots (Herrmann & Fisch 1997). (c) The wave launcher competes for port space with the LHCD/ICRF that ARC already needs. Upside not counted: ash removal by the wave, which helps by a few percent at most. | not costed | - |

## Corrected points (all corrections together, section 4)

| Point | Settings | Result | Q_eng |
|---|---|---|---|
| Low | f_ch 0.1, eta_wave 0.7, eta_seed 0.5, C_ie 1.6, f_p 0.7, seed 10 MW, g_i 1.0, g_e 0.5, H98 enforced | ratio 1.031, extra ICRF 9 MW | **1.56** |
| Nominal | f_ch 0.3, f_p 0.5, seed 10 MW, g_i = g_e = 0.69, other parameters the proposer's | ratio 1.121, Ti/Te 1.09, P_fus 588 MW, HCD 105.5 MW, recirc 164 MW | **1.80** |
| High | f_ch 0.5, eta_wave 0.9, C_ie 1.1, f_p 0.3, alpha_beta_weight 1.0, seed 5 MW, g_i = g_e = 0.5 | ratio 1.216 | **1.99** |

Section 5 scans f_ch under the corrected nominal physics:

| f_ch | 0.3 | 0.4 | 0.5 | 0.6 | 0.75 |
|---|---|---|---|---|---|
| Q_eng | 1.80 | 1.83 | 1.87 | 1.90 | 1.96 |

Even f_ch 0.75, which has no published support, does not reach 2.0 once the seed is a fixed cost and confinement degrades with power.

The corrected nominal of 1.80 is below ARC V0 (1.84). At its best case of 1.99 the mechanism only ties the bar, and that needs an f_ch nobody has shown plus mild confinement degradation. Verdict: **killed** (not material). It is consistent with the sibling w4-alpha-channel-lhcd kill (1.84, range 1.69-2.12).

## Decisive uncertainty

Whether waves can take a large share of alpha power (f_ch at least 0.5) for a fixed seed of a few MW, and still leave the ions hotter than the electrons against stiff ITG transport. Neither part has been measured in any plasma with fusion alphas.

## Cheapest experiment

Look for a diffusion-path cooling signature: fast ions leave cold at the edge while the wave gains energy. Use NBI or ICRF tail ions on an existing tokamak with mode-converted IBW (an ASDEX-U or DIII-D class campaign day, existing hardware). Measure fast-ion loss energy spectra (FILD) against launched wave power. The test is that the wave comes out stronger than it went in. TFTR saw only expulsion. A null result here closes the channel for every W3 and W4 variant.

## Deep simulation (if the swarm reopens it)

Not needed for the kill. If reopened, use a 1.5-D two-temperature transport model with a critical-gradient (stiff) chi_i, TORAX-like or plain numpy, coupled to a 2-D (E, r) quasilinear Fokker-Planck for alphas. Use Herrmann-Fisch two-wave diffusion paths with a fixed seed power.

- Grid: 64 radii x 128 energies.
- Run time: minutes per case on CPU; under 2 GB.
- Output: f_ch, Ti/Te and P_fus self-consistently, against seed MW.
