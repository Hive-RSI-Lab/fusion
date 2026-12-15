# Critique: w4-hiefficiency-klystron-lhcd (W4, round r1)

**Verdict: speculative.** Corrected Q_eng is **1.98 nominal, range 1.74-2.22**. The proposer claimed 2.23 (2.05-2.40).

The proposer labelled the concept speculative too, and the ledger arithmetic is right. Two inputs are optimistic:
- the transmission efficiency for an 8 GHz line;
- the klystron efficiency, which takes a CW record not yet set at 400 MHz and applies it at 8 GHz.

The chain also omits the klystron auxiliaries. With those three corrected, the nominal sits on the bar rather than above it. It clears the bar only if a CW 8 GHz klystron reaches **≥ 0.61** efficiency including its collector, in a line no better than a well-built 0.76.

Reproduce from the repo root (under a second):

```
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/refute.py
```

refute.py imports model.py unchanged and reproduces 1.84 / 2.23 / 2.05 / 2.40 before applying corrections.

## What is sound

- The ledger use is right. Only electricity per absorbed watt changes, and the CD efficiency per absorbed watt stays as in ARC.
- No double counting.
- The ceiling of 2.67 at a lossless chain is correct, and it shows the lever is bounded.
- The HV supply at 0.95 is reasonable for PSM/IGBT supplies [extrapolated].

## Flaws, each with its effect on Q_eng

Effects are applied one at a time to the proposer's nominal 0.95 × 0.70 × 0.85 (Q_eng 2.23).

### 1. Transmission 0.85 is not reachable at 8 GHz with a standard-guide splitter tree: **2.23 → 2.14**

refute.py computes copper TE10 attenuation (Pozar, Microwave Engineering, 4th ed., Eq. 3.96):
- **0.078 dB/m for WR-112 at 8 GHz**;
- 0.017 dB/m for WR-284 at 3.7 GHz, the WEST/Tore Supra frequency.

So a standard-guide line of the WEST type loses about 4.6× more per metre at ARC's frequency. A 30 m all-standard line is already 3.3 dB (η_tr 0.46).

The line therefore has to be oversized for nearly all its length, with mode converters at both ends. The last metres through the port, including the splitter tree and a multijunction/PAM grill, stay in standard guide. That is harder for ARC's high-field-side launch, which needs a longer in-vessel run.

Computed η_tr, all including a circulator, window, 3-dB hybrids and unrecovered grill reflection:
- **0.83** best case: 2 m standard guide, 40 m oversized, 0.78 dB, 1% reflection;
- **0.75** good case: 3 m standard, 50 m oversized, 1.17 dB, 2% reflection;
- **0.66** typical case: 5 m standard, 80 m oversized, 1.65 dB, 3% reflection.

The component losses are [extrapolated] from LH line practice (circulator 0.15-0.25 dB, hybrids about 0.05 dB each) and were not opened this round.

I use **0.76 nominal (0.70-0.83)**. ARC's own invented split of 0.76 is therefore right, and the proposer's 0.85 is the optimistic end.

### 2. Klystron 0.70 at 8 GHz CW has no demonstration at any CW frequency: **2.23 → 2.10** (at 0.60)

**Measured CW LH tubes.**
- The WEST/Tore Supra TH2103C at 3.7 GHz runs at about **0.40**: about 700 kW RF for about 1.7 MW electric. Sources: IAEA LHCD WEST presentations, search-result level; and EPJ Web Conf. 157, 03009 (2017), where one in-service tube had degraded to about 0.27 (abstract read).
- The README's "45-50%" for today's CW LH klystrons is above what I found.

**Best CW klystrons anywhere**, at 400 MHz, an easy frequency. The Thales TH2167 class for the LHC and FCC is at about **0.60-0.62** measured. The high-efficiency (CSM/COM) retrofits aim for 0.67-0.70, but I found no measured CW ≥ 0.69 [search-result level; CERN HEIKA reports not opened].

**The pulsed X-band HE prototype.** It was reported by the vendor at 53-57%. CERN's own 2024 tests reached less power than specified and questioned the efficiency figure [search-result level].

**Efficiency at higher frequency.** It falls, for three reasons:
- smaller cavities have lower Q and more wall loss;
- high-efficiency interaction needs low perveance, which at fixed power means a higher voltage or a multi-beam tube;
- the 2-stage depressed collector the proposer adds gains less on a high-efficiency tube, because the spent-beam energy spread is wide (the HE interaction and the collector gains are not additive).

**Run point.** LHCD klystrons run about 1 dB below saturation to leave headroom for phase and amplitude feedback, which costs several points without a collector. That is a real reason to want the collector, but it also moves the run point below the peak efficiency.

Multi-stage depressed collectors on space TWTs do reach 0.65-0.72 at X-band, but only at about 100 W. CW collectors at the 0.5 MW class must dissipate about 200 kW of spent beam in each stage without backstreaming [extrapolated, not checked].

I use **η_k 0.60 nominal (0.50-0.70)**:
- 0.50 is ARC V0's own assumed tube, which is itself unbuilt at 8 GHz;
- 0.70 is the proposer's nominal.

### 3. Klystron auxiliaries are left out: **2.23 → 2.21**

An electromagnet-focused CW tube draws its focusing solenoid (5-15 kW per 0.5 MW tube), its heater, its ion pumps and the collector-cooling pump power. That is 1-3% of beam power [extrapolated], and none of it is in η_ps × η_k × η_tr. I use 2% nominal (1-3%).

The collector cooling pumps scale with the heat the tube rejects, and the ledger's generic cooling load does not see it.

### 4. Context the README does not state: the ARC bar is already an unbuilt chain

The measured chain today is about 0.40 × 0.95 × 0.80 = **0.30**, which gives Q_eng **1.68** on the same ledger. ARC V0's 0.36 already assumes an 8 GHz CW klystron at 0.50, which nobody has built.

So the first 0.06 of wall-plug improvement in this lever is needed just to make the ARC bar itself true. The invention's credit over the bar starts above that point.

This does not change the Q_eng the ledger reports. It does mean the "approach" is weaker than the table suggests.

## Corrected numbers (refute.py)

| Point | η_ps × η_k × η_tr / (1 + aux) | η_LH | Q_eng |
|---|---|---|---|
| proposer nominal | 0.95 × 0.70 × 0.85 | 0.565 | 2.23 |
| **corrected nominal** | 0.95 × 0.60 × 0.76 / 1.02 | 0.425 | **1.98** |
| corrected low | 0.95 × 0.50 × 0.70 / 1.03 | 0.323 | **1.74** |
| corrected high | 0.97 × 0.70 × 0.83 / 1.01 | 0.558 | **2.22** |
| measured chain today | 0.95 × 0.40 × 0.80 | 0.304 | 1.68 |

Klystron efficiency scan, with PS 0.95, line 0.76 and auxiliaries 2%:

| η_k | 0.45 | 0.50 | 0.55 | 0.60 | 0.65 | 0.70 | 0.75 |
|---|---|---|---|---|---|---|---|
| Q_eng | 1.73 | 1.82 | 1.91 | 1.98 | 2.05 | 2.12 | 2.18 |

**The bar is reached at η_k = 0.61**, including the collector, CW, at 8 GHz.

## Verdict

**Speculative.** The corrected nominal (1.98) *approaches* the bar. It beats the bar only on an unvalidated source: a CW, 0.5-1 MW, 8 GHz klystron at ≥ 0.61 with a depressed collector. No CW tube at any frequency has measured 0.69, and the best CW tubes in the LH band measure about 0.40.

The physics is not in doubt, so this is not killed. But the multiplier over ARC V0 is small: +0.14 nominal, +0.38 at best. Its realistic role is to make ARC V0's own assumed 0.36 true, plus a few points more.

## Decisive uncertainty

What is the CW efficiency, including the depressed collector and at the backed-off run point used for feedback control, of a 0.5-1 MW klystron at 5-8 GHz designed with core-stabilisation or COM bunching?
- Below 0.61, the lever does not clear the bar.
- Second order: the 8 GHz line efficiency, 0.66-0.83 computed, set mostly by how many metres of standard guide the high-field-side port forces.

## Cheapest experiment

1. **Desk study (weeks):** run a large-signal 1-D/2.5-D klystron simulation of an 8 GHz CW HE design plus a collector trajectory simulation; see the next section. It shows whether ≥ 0.65 electronic efficiency is reachable at a perveance that a 0.5 MW CW gun allows.
2. **Then hardware (USD 2-4 M, the proposer's estimate, plausible):** retrofit an existing CW LH tube (3.7 GHz WEST class or 4.6 GHz EAST class) with an HE interaction circuit and a 2-stage collector. Measure CW wall-plug efficiency against output power, including the solenoid, on an existing LH test bed.
3. **Measure the line separately.** Transmission at 8 GHz in a mock-up of the oversized line plus port can be measured at low power on a bench.

## Deeper simulation

**What to run.** A 1-D/2.5-D large-signal klystron simulation of an 8 GHz, 0.5 MW CW high-efficiency tube:
- KlyC-class disk-model or 2.5-D code, or an open PIC code such as WarpX in 2-D RZ on the 8 GHz GPU;
- core-stabilisation or COM bunching;
- 6-10 cavities;
- scan perveance 0.2-0.6 µA/V^1.5;
- drive back-off 0-2 dB.

**Couple it to a collector simulation.** Pass the spent-beam energy distribution to a 2-D electrostatic trajectory solver for a 2-4 stage depressed collector, which gives the recovered fraction and the backstreaming. Wall losses come from the cavity Q at 8 GHz with real copper.

**Size.** 2-D RZ PIC with about 1e5-1e6 macroparticles over a few hundred RF periods is minutes on the GPU. The 1-D/disk model runs a perveance-and-back-off scan of about 100 points in under 1 h on CPU. Memory is under 4 GB.

**What it resolves.** The total tube efficiency, electronic efficiency plus collector recovery minus cavity loss, at the backed-off run point. That is the one number that decides between 1.82 and 2.18.
