# Critique: w5-he-burial-pump (W5 ash and fuel cycle, round r1, refuter)

**Verdict: killed.** Corrected Q_eng is 1.79 nominal, with a range of 1.76 to 1.96. The ARC V0 ledger bar is 1.836, so the nominal multiplier is ×0.976. Under the nominal corrections, every point in the grid of duct conductance c (1-3) and acceleration energy E_acc (100-2000 eV) comes out below the plant without the burial stage. The best configuration is not to build it.

The proposer already marked the idea as failing, with a nominal of 2.002 that clears the 2.0 bar only by its rounding margin. My corrections take it below the bar. The optimistic corner reaches 1.96, still under 2.0. No physical law is broken.

Reproduce from the repo root:

```
.envs/sys/bin/python research/invent/w5-he-burial-pump/refute.py
```

The script imports model.py unchanged, plus the sibling refute. I reproduced the proposer's numbers (pessimistic 1.417, nominal 2.002, optimistic 2.257).

## Flaws (stepwise at the proposer's nominal, c = 2, E_acc = 1000 eV)

| Step | Q_eng | Change |
|---|---|---|
| Proposer nominal | 2.002 | |
| Shared C1, C3, C4, C5 (see research/invent/w5-dir-ash-pump/critique.md) | 1.764 | −0.238 |
| B1: He retention f_ret 0.6 | 1.722 | −0.042 |
| B2: ionisation cost W_ion 150 eV | 1.714 | −0.008 |
| C2: ARC V0 baseline ash 3 % | 1.640 | −0.074 |
| Best of the grid (c 1, E_acc 300 eV) | 1.792 | |

### Corrections shared with the sibling

- **C1 (fatal on its own).** ARC V0's 13.6 MW of ICRF drives 1.1 MA of current. Sorbom et al. 2015, FED 100, 378, Sec. 3.4, says "The external power ... is assumed to be used entirely for current drive." Alpha heating cannot replace it. The burial model inherits the sibling's P_IC → 0 step, which is where most of its gain came from.
- **C2.** The 6 % He baseline comes from SPARC V2 and ARC V3A. ARC V0 is an I-mode design with L-mode-like particle transport, and its source gives no ash fraction. I take 3 % nominal and a 0-6 % range [invented].
- **C3.** No direct-internal-recycling (DIR) credit on the baseline fuel-cycle throughput, because EU-DEMO's p_fuel_cycle already comes from a KALPUREX/DIR fuel cycle.
- **C4.** Metal-foil pump (MFP) cost of 300 eV per atom [invented].
- **C5.** Neutron streaming down the wider ducts.

### B1. f_ret = 1 is an upper bound

Hot W under He ions above roughly 1000 K and 20-30 eV grows nano-fuzz and blisters, and its He retention saturates (Baldwin and Doerner 2008 NF 48 035001) [measured in linear devices]. That would also break the proposer's per-area burial capacity. I take 0.6 nominal and a 0.4-0.9 range [invented].

The R_N and sputter-yield tables come from memory and are tagged "approximately" in model.py. Their magnitudes are plausible (Eckstein IPP 9/132), but the exact values are unverified.

### B2. Ionisation cost

In a low-pressure discharge, the energy lost per ion created is about 50-300 eV (Lieberman and Lichtenberg 2005, Fig. 3.17) [measured]. 100 eV is at the favourable end; I take 150 eV nominal.

### Structural problem, independent of the numbers

Every particle the MFP misses, (1 − f_DIR)·c·Γ0/p_cD, must be ionised and accelerated. At f_DIR = 0.8 that is about 4e22 per second at c = 1, which costs about 3.4 MW at E_acc 300 eV and W_ion 150 eV. This hydrogen load is about 200 times the helium the stage exists to bury, about 2e20 per second.

The capture gain on helium is p_trap/p_cHe ≈ 1.2-2. It cannot pay for a stage that mostly ionises hydrogen. Only f_DIR above roughly 0.98 would change that, which is unmeasured.

### Not priced (cost and operations, not Q_eng)

By the proposer's own numbers, the cathode needs about 20 t/yr of fresh W, or thousands of m² of cathode annealed in batches. Tritium co-deposits in the sputtered W film, adding to the tritium inventory and the safety case.

## Corrected numbers

Nominal Q_eng over the c × E_acc grid:

| c | E_acc 100 eV | 300 eV | 1000 eV | 2000 eV |
|---|---|---|---|---|
| 1.0 | 1.788 | 1.792 | 1.744 | 1.668 |
| 1.5 | 1.788 | 1.776 | 1.696 | 1.586 |
| 2.0 | 1.770 | 1.747 | 1.640 | 1.505 |
| 3.0 | 1.717 | 1.676 | 1.529 | 1.357 |

Best of the grid in each case:

| Case | Q_eng | Assumptions |
|---|---|---|
| Nominal | 1.792 | |
| Low | 1.760 | ash 0 %, MFP 1000 eV, f_ret 0.4, W_ion 300 eV |
| High | 1.960 (c 2, E_acc 300 eV) | ash 6 %, ρ_core 0.7, f_DIR 0.95, MFP 100 eV, f_ret 0.9, W_ion 60 eV |

Even the high case is ×1.07 on the bar and under 2.0. It is also below what the sibling's plain pumping reaches with the same corrections at 6 % ash.

## Decisive uncertainty

Two things decide the result. The first is the MFP hydrogen capture f_DIR in a real divertor duct: the burial stage needs f_DIR > 0.98 before ionising the leftover hydrogen stops dominating. The second is ARC V0's actual ash fraction, as for the sibling.

## Cheapest experiment

Bench test: a plasma-driven superpermeable Nb or V foil pump on a D2/He mixture at divertor-duct pressure (about 1-10 Pa). Measure the hydrogen fraction that leaks past the foil and the He retention in a hot W cathode at 300 eV to saturation. Both are standard linear-device and vacuum-lab measurements.

## Deeper simulation

None (killed).
