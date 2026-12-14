# R1 benchmark: does our model reproduce published designs?

Before the lab trusts its 0-D model (cfspopcon 9.0.2 + `plant.py`) to rank new reactor designs, it has to reproduce designs other people already worked out. Published values and their sources are in `benchmarks.md`. To rerun: `python reactor/benchmark.py --json reactor/results/benchmark.json` (about 5 min). `results/ARC.json`, `ITER_Q10.json` and `SPARC_PRD.json` are R0 smoke runs of `run_popcon.py`, which picks the highest-Q point in each grid (ARC there: Q 163 at 163 MW). They show the toolchain runs; they are not operating points and nothing should be read from them.

## Result in one paragraph

The model reproduces the code's own reference case exactly. On published machines it gets fusion power right to within -23% to +66%, and confinement time to within ±20% where the design assumed H98 ≈ 1. Profile peaking explains only part of that spread (section 4); fuel dilution and density profiles must be fitted per machine before design scans. It does **not** reproduce published Q. At the published density and temperature the model's power balance closes with almost no external heating, so Q comes out at 50 to 2000 where the papers give 10 to 51. Q from this 0-D model is therefore not a ranking metric. Design scans (R2) will rank on fusion power, density limit, exhaust load and Q_eng with a floor on external power set separately for current drive and control. Q_plasma is reported but not trusted.

## 1. Code check: cfspopcon's own SPARC case

`cases/SPARC_PRD` is cfspopcon's regression case. Our run gives Q 12.7436, P_fus 115.82 MW, <n_e> 2.5e20, <T_e> 9.14 keV, matching the regression file to all printed digits. The install is correct.

## 2. Published machines, pinned at the published density and temperature

This is the like-for-like test: the same machine, the same volume-averaged n_e and T_e as the paper, and the same H98. Errors are ours/published − 1.

| Machine (source) | H98 | P_fus ours / pub (MW) | err | τE ours / pub (s) | err | P_aux ours / pub (MW) | Q ours / pub |
|---|---|---|---|---|---|---|---|
| SPARC V2 [SPARC] | 1.0 | 108 / 140 | -23% | 0.90 / 0.77 | +17% | 0.5 / 11.1 | 51 / 11 |
| ARC V3A [ARC3] | 0.9 | 1473 / 1133 | +30% | 0.87 / 0.93 | -7% | 0.0 / 21.5 | ignited / 51 |
| ITER 500 MW [ITER] | 1.0 | 831 / 500 | +66% | 2.98 / 3.4 | -12% | 0.0 / 50 | ignited / 10 |
| ARC V0 [ARC1] (secondary) | 1.8 | 413 / 525 | -21% | 1.22 / 0.64 | +90% | 7.2 / 38.6 | 75 / 13.6 |

What the table shows:
- **Fusion power** at a fixed average n and T depends on the profiles and on fuel dilution. All cases inherit the SPARC example's profile shapes and impurity mix, and the errors point in different directions for different machines. Section 4 shows that temperature peaking accounts for only part of this; dilution and the density profile account for the rest.
- **Confinement** (IPB98 × H) agrees to within 20% wherever the paper used H98 ≈ 1. ARC V0's published τE of 0.64 s doesn't match its own H98 = 1.8; that paper set external power by current drive rather than power balance, so it is only a secondary check.
- **External power.** The papers carry 11 to 50 MW of RF or neutral beams for current drive, profile control and margin. A 0-D power balance doesn't need it and drops it, which is why Q runs away. A design that counts on Q > 50 from this model would be fooling itself.

## 3. Matched-fusion-power points

These let the model choose n and T freely while requiring P_fus within ±5% of the published value. It finds them for every machine, but at lower density and higher temperature than published. For example, ITER comes out at 6.5e19 and 11.5 keV against the published 11.3e19 and 8.9 keV. It then needs only 5 to 14 MW of external heating. The model is optimistic in a consistent direction.

| Machine | P_fus (MW) | Q | n_e (1e19) | T_e (keV) | τE (s) | Q_eng (plant.py) | P_net (MW) |
|---|---|---|---|---|---|---|---|
| SPARC V2 | 145 | 16.7 | 30 | 8.6 | 0.64 | 2.2 | 39 |
| ARC V3A | 1106 | 78 | 20 | 12.0 | 0.92 | 5.8 | 439 |
| ITER 500 MW | 478 | 83 | 6.5 | 11.5 | 2.77 | 5.2 | 185 |
| ARC V0 | 505 | 106 | 14.7 | 13.7 | 1.14 | 5.4 | 197 |

## 4. Profile-peaking sensitivity

Each machine was rerun at its published density and temperature with temperature peaking 1.5, 1.8, 2.1 and 2.5 (`peaking_scan.py`, results in `results/peaking_scan.json`). Cells give P_fus in MW and the error against the published value.

| Machine | pub P_fus (MW) | 1.5 | 1.8 | 2.1 | 2.5 | swing 1.5→2.5 |
|---|---|---|---|---|---|---|
| SPARC V2 | 140 | 77 (-45%) | 88 (-37%) | 98 (-30%) | 108 (-23%) | +40% |
| ARC V3A | 1133 | 1280 (+13%) | 1383 (+22%) | 1444 (+27%) | 1473 (+30%) | +15% |
| ITER 500 MW | 500 | 660 (+32%) | 730 (+46%) | 786 (+57%) | 831 (+66%) | +26% |
| ARC V0 | 525 | 371 (-29%) | 401 (-24%) | 413 (-21%) | 413 (-21%) | +11% |

**Peaking does not explain the error.** Over a realistic range it moves fusion power by only 11 to 40%, and no single setting fits all four machines. SPARC and ARC V0 stay low even at the most peaked profile, while ITER and ARC V3A stay high even at the flattest. The rest of the gap must come from inputs that differ from paper to paper and that our cases set uniformly: fuel dilution by helium ash and impurities (Z_eff), the density profile, and whether a paper's "average temperature" is volume-averaged or density-weighted. The section 2 explanation that blamed profile shape was wrong and has been corrected.

Until each case is fitted on those inputs, the model's fusion power carries an uncertainty of about -45% to +66% at a given n and T. R2 treats that band as a real error bar.

## 5. Plant and systems codes

- **`plant.py`** (thermal cycle, recirculating power) on ARC V0's published P_fus and P_aux gives a net of 171.5 MWe against the paper's 190 (-10%).
- **PROCESS** (UKAEA systems code, commit 9536f7a) runs its `large_tokamak` reference to Q 10.9 and 400 MWe net, as documented.
- **TORAX 2.0** (1-D transport) runs its `basic_config` reference in 5 s on CPU (final Q 3.2, H98 0.66). It is ready for profile-resolved checks of the 0-D points, the next step after this one.

## What changes because of this

1. R2 design scans report Q_plasma but rank on P_fus, f_GW, P_SOL/R, neutron wall load and Q_eng. External power is held at or above a current-drive floor: start at 10% of P_fus/Q_target and refine it with TORAX.
2. Before R2 ranks anything, an R1b step fits each published case's dilution (Z_eff, helium ash), density peaking and temperature peaking to its paper, aiming for P_fus within ±15%. R2 candidates then use the fitted settings of the nearest published machine, and the top designs are checked in TORAX, which computes profiles instead of assuming them.
3. Each R2 candidate is rerun with peaking ±0.4, H98 ±0.15 and Z_eff ±0.3. A design survives only if it still clears Q_eng > 1 at the pessimistic corner.
