# W4 multiplier: alpha-channelling current drive on ARC

**Label: speculative.** The nominal Q_eng is 2.19, above the bar. That result rests entirely on an unvalidated assumption: a wave pair in an ARC plasma can channel at least 11% of the alpha power into electron-damped lower-hybrid waves. No experiment has shown alpha channelling at any fraction.

| Point | Q_eng |
|---|---|
| pessimistic | 1.76 |
| nominal | 2.19 |
| optimistic | 3.05, and that point also needs an H98 rise of ×1.052 (2.31 without it) |

Run from the repo root (under a second):

```
.envs/sys/bin/python research/invent/w4-alpha-channel-lhcd/model.py
```

## The mechanism

ARC's largest recirculating load is 25 MW of LHCD absorbed in the plasma, at a wall-plug efficiency of 0.36 (69.4 MWe). Alpha channelling (Fisch & Rax 1992) works with a wave that has both of these properties:

- it couples a fixed change in alpha energy to a fixed change in alpha radius (a diffusion path in energy-radius space);
- its phase velocity is set so that alphas lose energy as they diffuse outward, down their density gradient.

Under those conditions the wave is *amplified* by the alphas. If the wave also Landau-damps on electrons with a parallel phase velocity of the LH kind, the energy taken from the alphas drives current exactly like launched LHCD power. The launched LH becomes a seed, and the alphas pay for most of the current drive.

Two waves are needed: an LH wave for the electron interaction, and a high-k ion-Bernstein-class wave that breaks the alpha's magnetic moment (Herrmann & Fisch 1997). The IBW is launched ICRF-band power and is charged at the ICRF wall-plug of 0.70.

### Energy bookkeeping (the r1 double count, avoided)

The r1 direct-conversion critique killed the "alpha-flow converter" for counting alpha power twice (research/novel/r1/SUMMARY.md, section 3). Here the channelled power is **not** new power:

- Plasma heating with channelling is P_α - P_hot + P_seed + P_IBW + P_IC. The channelled P_ch is part of P_α, re-routed through the wave to electrons.
- Compared with ARC V0, the plasma loses (25 - P_seed - P_IBW) MW of launched heating, plus P_hot of alphas pushed out before they slow down.
  - P_hot lands on the first wall. It stays in the thermal cycle but is lost as plasma heating.
- At fixed P_fus and stored energy, that deficit is paid either with more ICRF (nominal and pessimistic points) or with better confinement, H98 up via IPB98's P^-0.69 (optimistic point).
- Everything launched is charged at its own wall-plug: the seed LH at 0.36, the IBW and extra ICRF at 0.70.

## Physics chain (as printed)

1. **The ARC V0 point:** P_fus 525 MW and P_α 105 MW. The current-drive requirement is unchanged: 25 MW of LH-type power must end up in electrons.
2. **Nominal assumptions:**
   - f_ch = 0.20 gives P_ch = 21.0 MW, of which 20.0 MW is used for CD;
   - the seed is 5.0 MW, capped by a wave gain of (seed + channelled)/seed ≤ 5;
   - IBW 5.0 MW;
   - hot-alpha loss f_hot 0.03, which is 3.2 MW.
3. **Heating deficit** against ARC V0 = 25 - 5 - 5 + 3.2 = **18.2 MW**.
   - Paid with ICRF, total ICRF absorbed is 31.8 MW.
   - Paid by confinement instead, it would need H98 ×1.045.
4. **Electricity:** 5.0/0.36 + (5.0 + 31.8)/0.70 = 66.4 MWe, against 88.9 MWe for ARC V0.
5. **Ledger:** **Q_eng 2.19**. P_net 143 MW, gross 263 MW, recirc 120 MW.

| Load (nominal) | MW |
|---|---|
| heating and current drive | 66.4 |
| cooling water, air, BOP | 28.3 |
| buildings, site, control | 9.6 |
| coolant pumps | 6.5 |
| fuel cycle, vacuum | 4.0 |
| cryoplant | 3.2 |
| magnet supplies | 2.0 |
| **total** | **120** |

**Dominant load.** Heating and CD is still the dominant load. Channelling moves 20 MW of current drive from 0.36 wall-plug LH to free alpha power. The plasma then needs that heating back, and the cheapest way to supply it is 0.70 ICRF. So the gain is the wall-plug difference on the replaced power, not the whole 69.4 MWe.

### Pessimistic and optimistic points

- **Pessimistic** (f_ch 0.05, f_hot 0.10, gain cap 2, IBW 10 MW):
  - channelled 5.3 MW, seed 19.7 MW, hot loss 10.5 MW;
  - deficit 5.8 MW, so ICRF is 19.4 MW;
  - heating and CD 96.8 MWe;
  - **Q_eng 1.76**, below ARC V0, because the IBW and the hot loss cost more than the channelling saves.
- **Optimistic** (f_ch 0.50, f_hot 0.01, gain cap 10, IBW 3 MW):
  - channelled 52.5 MW, used 22.5 MW, seed 2.5 MW;
  - deficit 20.6 MW, paid by confinement: H98 ×1.052 (an [invented] assumption), ICRF stays at 13.6 MW;
  - heating and CD 30.7 MWe;
  - **Q_eng 3.05**.
  - With the same wave inputs but the deficit paid by ICRF (no H98 rise, ICRF 34.2 MW), Q_eng is **2.31**. Of the 3.05, about 0.74 comes from the invented confinement gain, not from the channelling.

### f_ch scan (nominal f_hot, gain cap and IBW; deficit paid with ICRF)

| f_ch | seed LH (MW) | ICRF (MW) | Q_eng |
|---|---|---|---|
| 0.00 | 25.0 | 13.6 | 1.76 |
| 0.05 | 19.7 | 17.0 | 1.88 |
| 0.10 | 14.5 | 22.3 | 1.98 |
| 0.15 | 9.2 | 27.5 | 2.09 |
| 0.20 and above | 5.0 | 31.8 | 2.19 (gain cap reached) |

Notes on the scan:

- At f_ch = 0 the plant is ARC V0 plus a useless 5 MW IBW, so it scores 1.76.
- Break-even with the bar is at **f_ch = 0.111** with nominal f_hot 0.03, gain 5 and IBW 5 MW.
- The ideal case (no hot loss, no gain cap, no IBW cost) breaks even at 0.082.
- With f_hot 0.10, gain 2 and IBW 10 MW, the bar is never reached: f_ch = 1 gives 1.88.

## Inputs

| Input | Value (pess / opt) | Source | Tag |
|---|---|---|---|
| ARC V0 point: P_fus, LH 25 MW, ICRF 13.6 MW, wall-plugs 0.36 and 0.70 | | Sorbom et al., Fusion Eng. Des. 100, 378 (2015) Table 2; reactor/plant.py | [measured] design values |
| channelling concept, diffusion paths | | Fisch & Rax, Phys. Rev. Lett. 69, 612 (1992) | theory |
| LH alone channels poorly; needs a second wave | | Valeo & Fisch, Phys. Rev. Lett. 73, 3536 (1994) | theory |
| two-wave (IBW + mode) channelling of a large fraction of P_α, TFTR-like | | Herrmann & Fisch, Phys. Rev. Lett. 79, 1495 (1997) | theory |
| fast-ion diffusion-path evidence (TFTR mode-converted IBW) | | Fisch, Nucl. Fusion 40, 1095 (2000), review | [measured] for path physics only, no channelling to current |
| f_ch, fraction of P_α channelled | 0.20 (0.05 / 0.50) | none | [invented] |
| f_hot, alpha power lost before slowing | 0.03 (0.10 / 0.01) | none | [invented] |
| wave gain cap | 5 (2 / 10) | none | [invented] |
| IBW launched power | 5 MW (10 / 3) | none | [invented] |
| IPB98 P^-0.69 | | ITER Physics Basis NF 39, 2175 (1999), Eq. 20 | [measured] |
| H98 rise in optimistic case | ×1.052 | none | [invented] |
| ledger rules | | research/invent/common/ledger.py | as tagged there |

Citations are from memory and were not opened in this round; treat the bibliographic details as unverified.

## Sensitivity

Two single assumptions each drop it below the bar:

- **f_ch below 0.111** (nominal f_hot, gain and IBW);
- **f_hot above about 0.10, with a gain cap of 2 and 10 MW of IBW.** With those, no f_ch reaches the bar (best 1.88).

The mechanism needs two things at once: channelling must be real, *and* the IBW and hot-loss costs must be small.

## Decisive uncertainty

Can a wave pair in an ARC-class plasma channel at least 11% of P_α (≥ 12 MW) into electron-damped LH-type waves, with under 3% of P_α in alphas lost hot? Two physics points stand against it:

- **Accessibility.** At <T> = 14 keV, LH waves Landau-damp at r/a of about 0.6-0.8. The alphas are born in the core. The wave has to exist where the alphas are.
- **Parasitic damping.** LH waves are damped *by* alphas in the usual case. Channelling reverses that sign only along the right diffusion path, and only with a population inversion along it.

## Cheapest experiment

A basic-plasma test of the channelling sign and size, on the LAPD (Basic Plasma Science Facility, UCLA):

- use its fast-ion source (a lithium or helium beam at a few keV, in about 1 kG);
- launch a two-wave antenna set (a lower-hybrid-band wave plus an ion-Bernstein-band wave);
- measure the fast-ion energy-position correlation with a collimated fast-ion analyzer, and the wave-field growth versus damping as the fast-ion gradient is reversed.

This settles whether wave amplification by fast ions with net energy extraction is measurable, at roughly USD 0.3-0.5 M (a user campaign plus a new antenna).

The reactor-relevant test comes next. On a tokamak with LHCD and an ICRF-driven MeV minority tail (EAST or WEST), measure a change in LH-driven current with the IBW on and off at fixed launched LH. That costs roughly USD 2-5 M of run time and hardware.
