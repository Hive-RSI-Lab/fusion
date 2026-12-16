# W1: THz-mirror first wall on ARC (multiplier)

**Wall:** W1, radiation (bremsstrahlung and synchrotron). **Kind:** multiplier on the ARC V0 bar.
**Label: speculative.** Nominal Q_eng **1.95** (pessimistic 1.84, optimistic 2.09) against the bar of 2.0.
It reaches the bar only if ARC's own power balance carried a lossy wall (R_w ≤ 0.7) and the new wall
holds an effective synchrotron reflectivity ≥ 0.96 in service. Neither has been measured.

Run: `.envs/sys/bin/python research/invent/w1-thz-mirror-wall/model.py` (under 1 s). Every number below is printed by it.

## 1. Mechanism

Synchrotron (electron-cyclotron) emission from a 9.2 T, 27 keV plasma sits at 0.5-2.6 THz
(f_ce = 258 GHz, harmonics 2-10). Unlike bremsstrahlung, the plasma reabsorbs it at the low harmonics, so the
*net* loss depends on how much the wall sends back. Albajar's fit gives net loss ∝ √(1 − R_w).
A metal wall is a near-perfect mirror at THz: the Hagen-Rubens reflectivity of tungsten is 0.993 at 3 f_ce at 800 K.
What brings the effective R_w down to the 0.6-0.9 that systems codes assume is everything else in the cavity:
port and divertor openings, gaps, and absorbing hardware (antennas, diagnostics).

The invention is to design the vessel as a THz cavity. That means a smooth metal first wall, THz mirror plugs or
photonic-bandgap mesh in port mouths, and blanket/divertor entrances shaped as cut-off channels for the
0.5-3 THz band. Since the ICRF antenna would be removed, that absorber goes too. The net synchrotron loss
falls. At fixed τ_E the plasma needs that much less external heating, and the saving is taken out of ICRF
(13.6 MW launched, wall-plug 0.70). LHCD stays, because it carries the 2.89 MA of non-bootstrap current.

## 2. Physics chain (nominal numbers, from model.py)

1. ARC V0 profiles from Table 1 (n0 1.8e20, ⟨n⟩ 1.3e20, T0 27, ⟨T⟩ 14 keV) fitted with (1−ρ²)^α give a_n 0.385 and a_T 0.929.
2. Net synchrotron, Albajar fit: R_w 0.6 → 17.0 MW, 0.8 → 12.0, 0.9 → 8.5, 0.95 → 6.0, 0.98 → 3.8, 0.99 → 2.7 MW.
   For scale, bremsstrahlung (Stott, Zeff 1.2) is 7.0 MW. Total plasma heating is 105 MW of alpha plus 38.6 MW of auxiliary = 143.6 MW.
3. Single-bounce W reflectivity (Hagen-Rubens, R = 1 − √(8π ε0 f ρ)): 0.9970 at 300 K, 0.9934 at 800 K and
   0.9907 at 1300 K, at 3 f_ce. At 8 f_ce the values are 0.9951, 0.9893 and 0.9849.
4. Effective cavity reflectivity, R_eff = R_metal (1 − f_open) − f_absorber [invented bookkeeping]:
   0.99 × (1 − 0.02) − 0.01 = **0.960** nominal. Pessimistic is 0.910 (R_metal 0.990, 5 % open, 3 % absorbing); optimistic is 0.981 (R_metal 0.993, 0.8 % open, 0.4 % absorbing).
5. Baseline: the R_w that ARC's own power balance implied. Nominal is 0.8, which is what the cfspopcon code that the repo's ARC case runs hard-wires.
   Net synchrotron goes 12.0 → 5.4 MW, a saving of 6.7 MW, and ICRF is cut by 6.7 MW (of 13.6).
6. Ledger: H&CD load 88.9 → 79.4 MWe, recirculating power 142 → 133 MW, gross 261 → 259 MW. **Q_eng 1.952.**

## 3. Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| ARC geometry, B, n, T, P_fus, P_LH, P_IC | R 3.3, a 1.13, κ 1.84, 9.2 T, n0 1.8e20, T0 27 keV, 525 / 25 / 13.6 MW | Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, Table 1 (reactor/benchmarks.md) | [measured] (design values) |
| Profile exponents | a_n 0.385, a_T 0.929 | derived from ⟨n⟩/n0 and ⟨T⟩/T0 above | [extrapolated] (profile shape assumed) |
| Net synchrotron loss | Albajar fit | Albajar, Johner, Granata, NF 41 (2001) 665, as coded in TORAX (research/invent/common/physics.py) | [extrapolated] above R_w ≈ 0.9 (the √(1−R_w) form is used up to 0.98) |
| Bremsstrahlung | Stott relativistic form | physics.brems_stott (Wesson 5.35e-37 coefficient) | [measured] |
| Baseline R_w in ARC's balance | 0.9 / 0.8 / 0.6 | 0.8: cfspopcon `formulas/radiated_power/synchrotron.py` code (the docstring says 90 %, after Stott PPCF 47 (2005) 1305; the code sets 0.8, after Zohm, Phil. Trans. R. Soc. A 377 (2019) 20170437). 0.6: ITER and PROCESS practice (PROCESS default ssync 0.6, from memory) | [extrapolated]. ARC's own value has not been found |
| W resistivity | 5.3e-8 (300 K), 2.5e-7 (800 K), 5.0e-7 (1300 K) Ω m | CRC Handbook (deliberately high at 800 and 1300 K: the tabulated values are about 1.9e-7 and 3.6e-7) | [measured] |
| Hagen-Rubens reflectivity | R = 1 − √(8π ε0 f ρ) | Born & Wolf, Principles of Optics, §14.4 (good-conductor limit, valid where ωτ ≪ 1, true for W below ~5 THz) | [measured] |
| Wall-average metal R (bounce-averaged over the band, with oblique incidence and polarization) | 0.990 / 0.990 / 0.993 | below the 800 K Hagen-Rubens values of step 3 | [extrapolated] |
| Open-area fraction | 0.05 / 0.02 / 0.008 | none | [invented] |
| Absorbing-hardware fraction | 0.03 / 0.01 / 0.004 | none | [invented] |
| ICRF wall-plug | 0.70 | reactor/plant.py | [extrapolated] |
| LHCD wall-plug | 0.36 | reactor/plant.py | [extrapolated] |
| τ_E unchanged when P_aux falls with P_rad | loss power P_heat − P_rad is unchanged | IPB98 convention, ITER Physics Basis NF 39 (1999) 2175 | [extrapolated]. Under the convention that does not subtract radiation, τ_E rises and the result improves |
| All other plant loads | ledger defaults | research/invent/common/ledger.py | as tagged there |

## 4. Ledger result

| Point | Baseline R_w → R_eff | Synchrotron saved | ICRF cut | Q_eng | P_net |
|---|---|---|---|---|---|
| ARC bar | n/a | n/a | n/a | 1.84 | 119 MW |
| Pessimistic | 0.90 → 0.91 | 0.4 MW | 0.4 MW | **1.843** | 119 MW |
| Nominal | 0.80 → 0.96 | 6.7 MW | 6.7 MW | **1.952** | 126 MW |
| Optimistic | 0.60 → 0.98 | 13.2 MW | 13.2 MW | **2.085** | 133 MW |

The dominant load is still heating and current drive: 79.4 MWe nominal, of which LHCD alone is 69.4 MWe.
The mechanism adds no new channel. The synchrotron power that is no longer lost was heat on the wall, and it
is replaced by alpha heating that stays in the plasma. The wall thermal power drops with the ICRF power,
which the ledger counts (gross 261 → 259 MW).

**Hard ceiling.** Every W1 lever on ARC acts by cutting ICRF. With ICRF at zero, Q_eng is **2.094**, even with zero synchrotron and zero bremsstrahlung (see rejected/w1.md row 8).

## 5. Sensitivity

The bar needs a **9.2 MW** synchrotron saving. Q_eng grid (rows: baseline R_w; columns: R_eff reached):

| baseline \ R_eff | 0.90 | 0.93 | 0.95 | 0.96 | 0.97 | 0.98 | 0.99 |
|---|---|---|---|---|---|---|---|
| 0.6 | 1.988 | 2.016 | 2.038 | 2.051 | 2.067 | 2.085 | 2.094 |
| 0.7 | 1.944 | 1.971 | 1.992 | 2.005 | 2.019 | 2.037 | 2.060 |
| 0.8 | 1.895 | 1.920 | 1.940 | 1.952 | 1.966 | 1.982 | 2.004 |
| 0.9 | n/a | 1.859 | 1.878 | 1.889 | 1.901 | 1.916 | 1.937 |

- **The baseline accounting decides it.** If ARC's 13.6 MW of ICRF was sized against a power balance with
  R_w ≥ 0.8, the wall must reach 0.99, which is the bare-metal value with no holes, and the mechanism is below the bar.
  If ARC carried R_w ≈ 0.6 (ITER practice), an R_eff of 0.92 is enough.
- The pessimistic point (baseline 0.9, R_eff 0.91) is the case where systems codes were already right
  about a good wall. Then there is nothing to win.
- Albajar's √(1−R_w) form is used beyond its fitted range. If the real loss flattens above R_w ≈ 0.9
  (for example because polarization scrambling gets worse as the light makes more passes), the optimistic column overstates the saving.

## 6. Decisive uncertainty

The in-service effective THz reflectivity of a full first wall, with ports, gaps, divertor slots, launchers,
He-induced W "fuzz" and redeposited layers, compared with the R_w that ARC's design power balance already assumed.
The W skin depth at 1 THz is 0.25 µm. A micrometre-thick fuzz layer (Baldwin & Doerner, NF 48 (2008) 035001,
fuzz forms at 1000-2000 K under He ions above ~20 eV) is thicker than that, so the THz light sees the porous layer,
not bulk metal. Roughness alone is harmless: the scattering loss is (4πσ/λ)² ≈ 2e-3 for 1 µm roughness at 300 µm.

## 7. Cheapest experiment

THz time-domain or FTIR reflectance (0.3-3 THz) of W coupons before and after exposure in an existing linear
plasma device (He fuzz, D, Be/B redeposits). A second check is a cavity ring-down Q measurement of a metal
vessel mock-up at 0.3-1 THz with port-area fractions of 0.5-5 %. That gives R_eff directly, as a photon lifetime.
Rough cost is USD 30-80k: instrument time at a university THz lab plus coupon exposure at a linear device.
Pass criterion: exposed-coupon R > 0.99, and mock-up R_eff ≥ 0.96 at ≥ 2 % open area.

## 8. Honest status

- Prior art: wall reflectivity is a known systems-code input, and polished or reflective walls have been discussed
  since the 1980s alongside Dawson-Kaw. What is new here is treating the vessel as a THz cavity whose openings are
  engineered, and taking the saving out of the ICRF wall-plug load. Even at its best this is a ≤ 0.25 lift on ARC, capped at 2.094.
- Stacked with the asymmetric wall (research/invent/w1-syncd-arc), the nominal is 1.980. That is still below the bar.

## Deep simulation

A 3-D backward Monte Carlo photon-transport model of the ARC vessel. It uses local relativistic EC emission for
harmonics 2-10 in X and O modes, a polarisation-resolved Fresnel wall with a roughness BRDF, black divertor throats with a
detached-plasma absorber, and the LHCD, ICRF and port openings. The model puts the unmodified wall and the mirror wall on
one footing.

Results:
- The mirror saves 1.32 ± 0.05 MW (1.28-1.47 MW across the cases), so **Q_eng is 1.858 (1.857-1.860)**, below the bar.
- The unmodified vessel already behaves like R_w 0.942, not 0.8.
- √(1−R_w) holds roughly above 0.9. The local exponent is 0.58-0.59, so the loss falls a little faster than the fit says.

Details, validation and assumptions are in [deep/deep.md](deep/deep.md).
