# W4 multiplier: high-efficiency klystrons and a low-loss line for ARC's LHCD

**Label: speculative.** This is the least exotic lever on the wall, but its nominal result rests on an unbuilt source: a CW, MW-class klystron at ARC's LH frequency (about 8 GHz) with an efficiency of at least 0.57. Nothing like it has been built.

| Point | LHCD wall-plug | Q_eng |
|---|---|---|
| pessimistic | 0.456 | 2.05 |
| nominal | 0.565 | 2.23 |
| optimistic | 0.698 | 2.40 |
| ceiling (lossless RF chain) | 1.00 | 2.67 |

The current-drive physics is untouched. Only the electricity per absorbed watt changes.

Run from the repo root (under a second):

```
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/model.py
```

## The mechanism

ARC V0 draws 69.6 MWe for 25 MW of LHCD absorbed (Sorbom 2015, Table 2), an overall wall-plug of 0.36. The chain has three stages:

- grid to HV DC supply, η_ps;
- the klystron, η_k;
- transmission, splitters and coupler into the plasma, η_tr.

A split consistent with ARC's product is 0.95 × 0.50 × 0.76 = 0.361. The ledger then gives Q_eng 1.84, the bar point.

The proposal replaces the source and the line:

- **The source:** klystrons with bunching-optimised high-efficiency interaction (the core-oscillation method or bunch-align-collect, developed for accelerator klystrons) plus a multi-stage depressed collector that recovers spent-beam energy. This is the technique that took gyrotrons from about 35% to about 50%.
- **The line:** oversized low-loss waveguide with fewer splitters, taking η_tr from 0.76 to 0.85.

## Physics chain (as printed)

1. Nominal η_LH = 0.95 × 0.70 × 0.85 = **0.565**, so the LHCD draws 44.2 MWe instead of 69.3 MWe.
2. ICRF is unchanged: 13.6 MW absorbed at 0.70.
3. Ledger: **Q_eng 2.23**. P_net 144 MW, gross 261 MW, recirc 117 MW. Heating and CD fall from 88.7 to 63.7 MW.

| Load (nominal) | MW |
|---|---|
| heating and current drive | 63.7 |
| cooling water, air, BOP | 28.2 |
| buildings, site, control | 9.6 |
| coolant pumps | 6.5 |
| fuel cycle, vacuum | 4.0 |
| cryoplant | 3.2 |
| magnet supplies | 2.0 |
| **total** | **117** |

Heating still dominates. Even a lossless RF chain (η_LH = 1) gives only **Q_eng 2.67**, the ceiling of this lever.

### Points and scan

| Case | η_ps × η_k × η_tr | η_LH | LHCD MWe | Q_eng |
|---|---|---|---|---|
| ARC V0 split | 0.95 × 0.50 × 0.76 | 0.361 | 69.3 | 1.84 |
| pessimistic | 0.95 × 0.60 × 0.80 | 0.456 | 54.8 | 2.05 |
| nominal | 0.95 × 0.70 × 0.85 | 0.565 | 44.2 | 2.23 |
| optimistic | 0.97 × 0.80 × 0.90 | 0.698 | 35.8 | 2.40 |

| η_LH | 0.36 | 0.40 | 0.45 | 0.50 | 0.565 | 0.60 | 0.70 | 0.80 |
|---|---|---|---|---|---|---|---|---|
| Q_eng | 1.84 | 1.93 | 2.03 | 2.13 | 2.23 | 2.28 | 2.41 | 2.51 |

## Inputs

| Input | Value (pess / opt) | Source | Tag |
|---|---|---|---|
| LHCD 25 MW absorbed for 69.6 MWe; ICRF 13.6 MW for 19 MWe | | Sorbom et al., Fusion Eng. Des. 100, 378 (2015) Table 2; reactor/plant.py | [measured] design values |
| split of 0.36 into 0.95 × 0.50 × 0.76 | | consistent with the product | [invented] |
| HV supply efficiency | 0.95 (0.95 / 0.97) | standard pulse-step-modulator and IGBT supplies | [extrapolated] |
| klystron efficiency, CW at about 8 GHz | 0.70 (0.60 / 0.80) | High-efficiency klystron programme at CERN (HEIKA; Syratchev et al.; Baikov et al., IEEE Trans. Electron Devices, core-oscillation method). Reported gains are for L-band and pulsed X-band tubes, not CW 8 GHz. | [extrapolated] |
| transmission and coupling | 0.85 (0.80 / 0.90) | oversized-waveguide losses of a few tenths of a dB over tens of metres, plus splitters and coupler | [invented] |
| CD efficiency per absorbed watt | unchanged | | [measured] (as ARC) |
| ledger rules | | research/invent/common/ledger.py | as tagged there |

Klystron citations are from memory and were not opened this round; treat them as unverified.

## Sensitivity

- The single assumption that drops it below the bar is an overall LHCD wall-plug under **0.433**. For example, a klystron at 0.57 with η_tr 0.80 sits right at the bar.
- The source efficiency is the whole result. Transmission is second.

## Decisive uncertainty

Is a CW klystron of 0.5-1 MW at 5-8 GHz with at least 60% efficiency buildable, with a depressed collector that survives CW spent-beam power?

- Today's CW LH klystrons (3.7-5 GHz, Tore Supra/WEST and EAST class) run near 45-50%.
- High-efficiency bunching has been shown in pulsed tubes.

## Cheapest experiment

Retrofit one existing CW LH klystron design with a high-efficiency interaction circuit and a two-stage depressed collector, then run it at CW on an existing LH test bed (for example WEST's 3.7 GHz test stand or EAST's 4.6 GHz) for efficiency versus output power.

- Rough cost: USD 2-4 M, mostly tube development with a vendor.
- A cheaper first step, about USD 0.1 M, is a large-signal 2.5-D simulation (KlyC, or the open MAGIC-class codes) of an 8 GHz CW core-oscillation design with a collector. It would show whether 0.70 is even reachable at that frequency and power.

## Combining

This multiplier stacks with the alpha-channelling multiplier (w4-alpha-channel-lhcd), because it cheapens the seed LH. It is moot for the inductive concept (w4-inductive-ignited-arc), which has no LHCD.

## Deep simulation

See [deep/deep.md](deep/deep.md). The simulation is an 8 GHz tube with a 0.8 MW beam and 0.5 MW RF. It couples a 1-D large-signal disk code to a 2-D electrostatic multi-stage depressed collector solver, and each solver was validated on analytic cases. The scan covered perveance 0.2-0.6 µA/V^1.5, 6-10 cavities, drive back-off and copper Q0.

- **Best total tube efficiency at the run point.** η_k is 0.777 at 1 dB output back-off: K 0.5, 6 cavities, 4 stages. That gives Q_eng 2.21, against the bar of η_k 0.61 and Q_eng 2.00.
- **All 15 design and collector pairs.** η_k is 0.69-0.78.
- **Without a depressed collector.** The backed-off interaction efficiency is only 0.52-0.59.
- **Verdict: partly holds, speculative.** No collector met the 0.5 % back-streaming limit: back-streaming is 2-10 % at the run point. The interaction efficiency also comes from a 1-D code that has not been checked against PIC.
