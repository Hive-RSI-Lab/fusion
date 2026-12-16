# Critique: w3-polarized-opaque-edge (spin-polarized D-T pellets behind an absorbing flowing-Li edge)

Refuter, wall W3, round r1. Recompute: `.envs/sys/bin/python research/invent/w3-polarized-opaque-edge/refute.py` (under a second). It imports the proposer's `model.py` unchanged.

**Verdict: killed.** The corrected Q_eng for the mechanism (Li edge) is 1.71 nominal, range 1.52-1.94. The same plant without the Li edge gives 1.82, and ARC V0 gives 1.84. The proposer already labelled the mechanism "fails" at 1.77 (range 1.27-2.06). The refutation adds three points:
- the high end falls below 2;
- the Li edge loses to its own no-Li variant at every corrected point;
- a perfect-polarization source still cannot reach the bar once the divertor has to exhaust ARC's power.

No physical law is broken.

## What reproduces

`model.py` reproduces the README:

| Case | Pessimistic | Nominal | Optimistic | Nominal detail |
|---|---|---|---|---|
| Li edge | 1.27 | 1.77 | 2.06 | G 1.080, f_r 0.048, pellet throughput x5.67, 257 g T in the polarizer, 10.1 MW extra processing, 3 MW Li loop |
| Ordinary wall | 1.82 | 1.83 | 1.90 | |

The gain needed for 2.0 at zero cost is 1.137, i.e. core P_D P_T of at least 0.274.

## Citation checks

| Citation | Status |
|---|---|
| Kulsrud et al., PRL 49 (1982) 1248; sigma -> sigma0(1 + ½ P_D P_T) | Correct for the J = 3/2 channel, with spins along B. |
| Sandorfi et al., arXiv:1703.06165; P_D about 0.4 in HD | Correct. It is frozen-spin HD at about 12 mK and 15 T. No polarized DT has been measured, as the README says. |
| Cook et al., arXiv:2509.25506 ("surprisingly weak" depolarization) | Checked. The quote and the fuel (D-T, SPARC/ITER scale) are correct. Its scope is wave-driven depolarization in the core only. It says nothing about ablation, the SOL, or wall recycling, which is how the README uses it for d_pl only. No misquote. |
| Tritium decay heat 0.324 W/g | Standard value, correct. |
| "eta_core small in a dense opaque reactor SOL" | Tagged [invented] by the proposer, which is honest. See K1. |

## Flaws and their effect on Q_eng

**K0, a hard ceiling from the source (not a modelling choice).** Edge physics can only remove the dilution factor (1 - f_r)^2. Even with f_r = 0 and every polarizer, Li and processing cost set to zero, Q_eng is bounded by the source polarization:

| Source | Core P_D P_T | G | Q_eng | Status |
|---|---|---|---|---|
| Proposer nominal (P_D0 0.4, P_T0 0.6) | 0.175 | 1.088 | 1.94 | ceiling below the bar |
| Optimistic (0.6, 0.8) | 0.461 | 1.230 | 2.11 | needs P_D0 0.6, which is 1.5x the best HD value ever measured, in irradiated DT where it has never been measured [invented] |

The nominal mechanism cannot reach the bar however good the Li edge is. Only an unmeasured source can.

**K1, power exhaust forbids the single-chamber low-recycling edge (main flaw).** The proposer applies R_li 0.5 to the whole wall, divertor included. ARC must exhaust P_sep of about 120 MW at R0 = 3.3 m, which is P_sep/R about 37 MW/m [estimate: 20% of P_fus as alpha heating, plus 38.6 MW auxiliary, minus about 30 MW core radiation, invented]. That needs a detached, high-recycling, radiating divertor. A low-recycling liquid-Li surface keeps its hydrogen only below about 400-450 C [extrapolated, from Li-wall experiments, not checked here]. It cannot also be the detached target. So the Li can line only the main chamber.

I use a two-chamber balance:
- 85% of ion loss goes to a divertor that stays at R 0.99 with eta_core 0.02 (screened);
- 15% goes to the main chamber, with eta_core 0.2 [invented].

The recycled share then rises from the proposer's 0.048 to 0.276:

| Case | f_r | G | Q_eng |
|---|---|---|---|
| Li main chamber only | 0.276 | 1.046 | 1.77 |
| Ordinary wall | 0.823 | | 1.83 |

The Li edge buys +4.3% reactivity and costs about 10 MW of extra processing and Li-loop power. It is worse than not having it.

**K2, Li in the core.** Every Li ion displaces three fuel ions at fixed n_e and fixed pressure. The factor on P_fus is ((F_DT - 3 f_Li)/F_DT)^2 x ((1 + F_ION)/(1 + F_ION - 2 f_Li))^2, using the fuel and ion fractions of w3-gamow-channel/model.py [invented there]:

| n_Li/n_e | P_fus factor |
|---|---|
| 0.1% | 0.995 |
| 0.3% (nominal) [invented] | 0.985 |
| 1% | 0.951 |

The proposer omitted this. The nominal 1.5% loss removes a third of the corrected polarization gain.

**K3, pellet fuelling efficiency.** The proposer fuels with perfect pellets. High-field-side pellets deposit 50-90% [invented range, typical of reactor-scale pellet modelling, not checked here]. Throughput, polarizer tritium hold-up and processing scale with 1/eta_pel. Q_eng against eta_pel (nominal, Li on the main chamber, no K2):

| eta_pel | Q_eng | T in polarizer | Extra recirculating power |
|---|---|---|---|
| 1.0 | 1.77 | | |
| 0.7 | 1.73 | 257 g | 13.7 MW |
| 0.5 | 1.68 | | |

Each pellet also passes all of its tritium through a 1 K, 5 T polarizer for 15 minutes. The tritium hold-up and the cold load from decay heat are real costs and the proposer did count them. For scale, the startup inventory is 0.03-0.08 kg (Parisi, arXiv:2406.05970), so the 0.25 kg sitting in the polarizer is several times the whole startup inventory.

**K4, the Souers T1 problem (the decisive unknown, not costed).** Tritium beta decay makes paramagnetic centres and J = 1 molecules in solid DT. These relax the nuclear spins. Purified DT reverts within about 20-30 minutes, and deuteron DNP build-up takes tens of minutes. The 900 s dwell sits right in this race. P_D0 = 0.4 in DT is therefore not "the HD value" but an [invented] number. The proposer flags this correctly. It is what decides whether G is above 1.01 at all.

**K5, the low end.** My low point (1.52) is higher than the proposer's 1.27, because the divertor keeps recycling. The proposer's pessimistic single-chamber case is ruled out by K1. If it were built anyway, the exhaust failure would end the discharge, not just give 1.27.

## Corrected points (proposer's polarization and cost columns; my edge, K2 and K3 terms)

| Point | Settings | Li edge (mechanism) | Ordinary wall |
|---|---|---|---|
| Low | P_D0 0.2, P_T0 0.4, R_li 0.8 on main chamber, f_Li 1%, eta_pel 0.5 | **1.52** (G 0.954) | 1.77 |
| Nominal | P_D0 0.4, P_T0 0.6, R_li 0.5 on main chamber, f_Li 0.3%, eta_pel 0.7 | **1.71** (G 1.030, f_r 0.276) | 1.82 |
| High | P_D0 0.6, P_T0 0.8, R_li 0.2 on main chamber, divertor share 0.8, f_Li 0.1%, eta_pel 0.9 | **1.94** (G 1.186, f_r 0.087) | 1.84 |

Kill line on the corrected nominal (Li on the main chamber), varying only the source polarization:

| Source P_D0 / P_T0 | Li edge | Ordinary wall |
|---|---|---|
| 0.6 / 0.8 | 1.76 | 1.83 |
| 0.8 / 0.9 | 1.80 | 1.83 |
| 1.0 / 1.0 | 1.86 | 1.83 |

With nominal edge physics, even perfectly polarized fuel does not reach 2. The mechanism needs an ideal source and a main-chamber Li wall far more absorbing than nominal at the same time.

## Decisive uncertainty

The core P_D P_T that solid DT pellets reach and keep under tritium self-radiolysis: DNP build-up time against T1, set by J = 1 molecules and radiolytic centres. Second is the recycled share f_r for a reactor with a detached divertor. That one is not set by the Li wall at all.

## Cheapest experiment

A bench DNP test on solid D2/HD, then DT, at about 1 K and 5 T. Measure the build-up time of P_D and P_T by NMR against T1 over 30 minutes. A D-only stage costs about US$1-3M [invented] in an existing frozen-spin-target lab; the tritium stage needs a tritium-licensed cryostat. If P_D P_T stays below about 0.3 in DT, all polarized-fuel concepts drop out of Q_eng contention for ARC-class tokamaks.

## Deep simulation

Not needed for the kill. If the swarm reopens it, the useful one is a SOLPS-ITER-class 2-D edge plus neutral model of ARC (or a reduced 2-point model with a kinetic-neutral Monte Carlo in numpy). Run a liquid-Li main chamber and a detached tungsten divertor, and output the core-ionized share of recycled neutrals and f_r against divertor neutral pressure.
- Size: about 10^6 neutral histories, under an hour, under 4 GB.
- What it tests: whether f_r can drop below about 0.3 while the divertor stays detached. That is the only route by which the Li edge adds anything.
