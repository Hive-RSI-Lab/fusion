# R1 benchmark: does our model reproduce published designs?

Before the lab trusts its 0-D model (cfspopcon 9.0.2 + `plant.py`) to rank new reactor designs, it has to reproduce designs other people already worked out. Published values and their sources are in `benchmarks.md`. To rerun: `python reactor/benchmark.py --json reactor/results/benchmark.json` (about 5 min). `results/ARC.json`, `ITER_Q10.json` and `SPARC_PRD.json` are R0 smoke runs of `run_popcon.py`, which picks the highest-Q point in each grid (ARC there: Q 163 at 163 MW). They show the toolchain runs; they are not operating points and nothing should be read from them.

## Result in one paragraph

The model reproduces the code's own reference case exactly. On published machines it gets fusion power right to within -23% to +66%, and confinement time to within ±20% where the design assumed H98 ≈ 1. Profile peaking explains only part of that spread (section 4); fuel dilution and density profiles must be fitted per machine before design scans. It does **not** reproduce published Q. At the published density and temperature the model's power balance closes with almost no external heating, so Q comes out at 50 to 2000 where the papers give 10 to 51. Q from this 0-D model is therefore not a ranking metric. Design scans (R2) will rank on fusion power, density limit, exhaust load and Q_eng with a floor on external power set separately for current drive and control. Q_plasma is reported but not trusted. Section 6 then fits each case to its own paper with the published external power held fixed: ARC V3A and ITER come within 10% on both P_fus and Q, while SPARC misses both (+47% and +53%) because of an energy-balance gap the paper does not let us close.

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
| SPARC V2 | 145 | 16.7 | 30 | 8.6 | 0.64 | 1.8 | 31 |
| ARC V3A | 1106 | 78 | 20 | 12.0 | 0.92 | 4.3 | 403 |
| ITER 500 MW | 478 | 83 | 6.5 | 11.5 | 2.77 | 3.9 | 167 |
| ARC V0 | 505 | 106 | 14.7 | 13.7 | 1.14 | 4.0 | 179 |

Q_eng and P_net are from the R4 full ledger (`plant.md`: FLiBe pumping, tritium plant, site and cooling loads counted; 50% heating wall-plug, blanket gain 1.2, 40% thermal). The first-cut ledger gave 2.2 / 5.8 / 5.2 / 5.4. These matched points need only 5 to 14 MW of heating, so they flatter Q_eng; R2 uses a current-drive floor instead.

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

## 6. Per-case fit (R1b)

Each published case is rerun with its own paper's dilution, profile shapes and peaking, Ti/Te and H98, instead of the SPARC example's settings. External power is then held at the published value. Script: `fit_cases.py`; results: `results/fit.json`. To rerun all three cases, run `heavy --quick ../.envs/sys/bin/python fit_cases.py` from `reactor/` (about 2.5 min); name cases as arguments to run only those. No setting was tuned to hit P_fus. Each one cites a page or table in the case's paper, or is marked as an assumption with the reason.

**Method.** The density is held at the published volume average and Te is scanned from 4 to 25 keV (421 points). cfspopcon gives P_in = W/τE with τE = H·τ98(P_in). The heating that balance needs is P_aux_req = P_in + f_rad·P_rad − P_alpha − P_ohm, where f_rad is the share of core radiation the paper subtracts from its loss power before τ98. cfspopcon itself subtracts none. The **operating point** is the Te where P_aux_req equals the published absorbed external power; P_fus and Q are read there. The **pinned** point is the model at the published n and T, as in section 2. Q follows each paper's definition: P_fus/(P_RF + P_ohm) for SPARC and ARC, and P_fus/P_aux for ITER.

| Machine | P_fus pinned / pub (MW) | err | P_fus at operating point (MW) | err | ±15% | Q at operating point / pub | err | ±25% | Te* / pub (keV) | Heating needed when pinned / pub (MW) | err |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SPARC V2 | 142 / 140 | +1.4% | 206 | +47% | **not met** | 16.8 / 11.0 | +53% | **not met** | 8.96 / 7.3 | 1.0 / 11.1 | −91% |
| ARC V3A (code-to-code) | 1179 / 1133 | +4.1% | 1235 | +9.0% | met | 55.7 / 51 | +9.2% | met | 11.70 / 11.4 | 10.7 / 21.5 | −50% |
| ITER 500 MW (T_ped 3.8 keV, clipped) | 506 / 500 | +1.2% | 545 | +9.1% | met | 10.9 / 10 | +9.1% | met | 9.26 / 8.9 | 43.7 / 50 | −13% |

The bounds apply at the operating point, where external power is fixed. All three cases meet the P_fus bound when pinned. The section 2 errors of −23%, +30% and +66% were therefore caused by the inherited settings, not by the fusion and confinement physics. **SPARC misses both bounds once its published heating is fixed.** ARC V3A and ITER meet both.

The last two columns are the external heating the model needs to close the power balance at the published n and T (`P_aux_required_MW` in `fit.json`). This is the sharper check for high-gain machines: near ignition P_fus hardly depends on heating, so a P_fus match can hide a large heating mismatch. ARC V3A balances on half its published heating although it meets both P_fus bounds. No bound is set on this column yet.

**ARC V3A is a code-to-code case.** Its published operating point (Hillesheim et al. 2026, Figure 3) was itself computed with cfsPOPCON, the code used here, so matching it tests the inputs and settings, not the physics.

The ITER row is the clipped point: the PRF peaking ceiling (ν_T 3.0) binds, so the main case runs at T_ped 3.8 keV, not the 3.5 keV target (see Settings and sources).

Further checks at the pinned point, model / paper:

| Machine | W (MJ) | τE (s) | P_in or P_loss (MW) | P_rad (MW) | H98 needed at pub. heating | Z_eff | dilution | βN | f_GW |
|---|---|---|---|---|---|---|---|---|---|
| SPARC V2 | 20.6 / ≈22.3 (from Table 2) | 0.90 / 0.77 | 23.0 / ≈29 (Psep) | 8.2 / ≈11.8 (from Table 2) | 0.89 | 1.34 / 1.5 | 0.854 / 0.85 | 0.92 / 1.0 | 0.36 / 0.37 |
| ARC V3A | 238 / 231 | 0.96 / 0.93 | 247 / 248 | 54 / — | 0.89 | 1.35 / 1.52 | 0.854 / 0.85 | 1.78 / 1.8 | 0.89 / — |
| ITER 500 MW | 354 / 353 | 3.40 / 3.4 | 104 / 104 | 55 / 61 | 0.98 | 1.73 / 1.72 | 0.831 / — | 1.80 / 2.0 | 0.95 / — |

### Settings and sources

**SPARC V2** (Creely et al. 2020, JPP 86 865860502)
- Profiles: analytic (parabolic), with peaking ν = X0/<X>. Creely p.12 defines ν this way; Hillesheim 2026 p.12 names the parabolic profiles as the point where ARC V3A departs from Creely.
- Temperature peaking 2.5, Ti = Te: Creely Table 2 and p.13.
- Ion density peaking 1.33: Table 2. Electron density peaking 1.43: Creely p.12 sets ν_ne = ν_Angioni − 0.1 and ν_ni = ν_Angioni − 0.2, so ν_ne = ν_ni + 0.1. The Angioni scaling computed by cfspopcon gives 1.42, which agrees.
- Impurities He 6%, W 1.5e-5 and a Z = 8 lump: Creely p.13. The lump is oxygen at 3.1e-3, as in the cfsPOPCON SPARC PRD input (Body et al. 2023); this gives Table 2's dilution of 0.85 (model 0.854). With these species the model's Z_eff is 1.34, not Table 2's 1.5. Both numbers are stated as assumptions on p.13, and they cannot both hold with the species listed.
- Radiation: Post-Jensen. Creely p.13 takes impurity radiation from the average-ion model of Jensen et al. 1977, plus bremsstrahlung.
- f_rad 1.0: Creely p.10 says the P_loss used in τ98 excludes radiated power.
- H98 1.0, P_RF 11.1 MW, P_ohm 1.7 MW: Table 2. P_ohm is in Q's denominator (p.14).

**ARC V3A** (Hillesheim et al. 2026, JPP doi:10.1017/S0022377826101706)
- Profiles: cfsPOPCON H-mode profiles (PRF) with an edge transport barrier (p.12).
- Temperature peaking 2.5: **assumption.** The paper does not state ν_T. Pages 11–12 list Ti/Te, a/LT and H98 as its only departures from the SPARC PRD cfsPOPCON input (Body et al. 2023), and that input uses 2.5. The PRF profile reaches 2.49.
- Ti/Te 0.9 and a/LT 1.8: p.12 (from Howard 2026). Table 4 gives 10.3 / 11.4 keV.
- ν_ne 1.52 (Angioni) and ν_ni 1.42 = ν_ne − 0.1: Table 3.
- Impurities: the SPARC PRD mix above. Page 11 calls Z_eff and dilution "equivalent to the assumptions for the SPARC PRD". Table 3 gives Z_eff 1.52 and dilution 0.85; the model gives 1.35 and 0.854, the same tension as SPARC.
- H98 0.9: Table 3.
- f_rad 0: Table 4 balances with no radiation removed, since W/τE = 231/0.93 = 248 MW = P_alpha 227 + P_RF 21.5 + P_ohm 0.8.
- Radiation model: **assumption.** The paper names none, so the cfsPOPCON default (Radas) is kept. With f_rad 0 it does not enter the power balance.

**ITER 500 MW** (ITER Technical Basis 2001, Plant Description Document ch.4)
- Profiles: PRF H-mode with a pedestal (ch.4 p.28, Table 4.5.2-1).
- Temperature peaking: set so that Te at ρ = 0.95 matches the pedestal temperature, 3–4 keV in Table 4.5.2-1. The PRF fit table stops at ν_T 3.0, which at <Te> 8.9 keV gives a pedestal temperature of 3.8 keV. Targets of 3.0 and 3.5 keV therefore both clip to ν_T 3.0, and `fit.json` flags them. The main case is therefore reported as T_ped 3.8 keV, clipped (ν_T 3.0).
- Ti/Te 8.1/8.9, Table 4.3.1-1.
- Density peaking 1.0: §1.3.7 describes a flat density profile, and 1.0 is the flattest the PRF table allows. The model gives n_e(ρ 0.95)/<n_e> = 1.06. Table 4.5.2-1's n_ped/<n> of about 0.7–0.9 is in tension with this; noted, not resolved.
- a/LT 2.5: **assumption.** It is not stated, so the cfsPOPCON default is kept.
- Impurities He 3.2%, Be 2%, Ar 0.14%: Table 4.3.1-1, 500 MW column. Helium 3.2% is the table's volume average (4.4% on axis). Be and Ar are axis values, used here as uniform concentrations (**assumption**). The table has no W or O. Model Z_eff 1.73, against Table 4.3.1-1's 1.72.
- f_rad 47/61: Table 4.3.1-1 gives P_tot 151, P_loss 104 and P_rad 61 MW, so 47 of the 61 MW is removed before τ98. Ch.4 p.7 defines P_loss as the power across the pedestal top.
- Radiation model: **assumption.** Ch.4 gives P_rad 61 MW but no model, so the default (Radas) is kept. It gives 55 MW.
- H98 1.0 and P_aux 50 MW: Table 4.3.1-1.

### Why SPARC misses

Pinned at Creely's n and T, the model reproduces P_fus (+1.4%). However, it closes the power balance with 1.0 MW of external heating instead of 11.1. At the published heating it settles 1.7 keV hotter, where P_fus is 206 MW. Equivalently, the model needs H98 = 0.89 at the published point, where the paper uses 1.0.

Creely's own Table 2 locates the difference:
- **Power across the separatrix.** Psep·B0/R0 = 191 MW·T/m gives Psep ≈ 191 × 1.85 / 12.2 ≈ 29 MW. The total heating is P_alpha 28 + P_RF 11.1 + P_ohm 1.7 ≈ 40.8 MW, so the paper radiates about 11.8 MW. Post-Jensen in cfspopcon radiates 8.2 MW (Radas, 8.9).
- **Stored energy.** τE 0.77 s × 29 MW ≈ 22.3 MJ, and β = 0.012 is consistent with 21.5–23.4 MJ. The model's W is 20.6 MJ (−8%).
- **Confinement scaling.** The model's τ98 constant agrees with Creely's (τE 0.77 s at 29 MW implies C ≈ 7.86, against 7.81 in cfspopcon). The scaling is not the problem.

The model therefore loses about 10 MW less than the paper at the same n and T. SPARC runs near Q 11 on a small external power, so that gap moves the operating temperature a long way. Two variants were tried and rejected because each moves the error the wrong way or contradicts the paper:
- Profile-integrated W gives β ≈ 0.014, while Creely's β 0.012 matches flat <n><T>.
- Line-averaged density in τ98 is what Creely eq. 4.1 uses, but it moves the result away.

Closing the gap would mean adding about 3.6 MW of radiation with no paper basis, or lowering H98 to 0.89 against Table 2. Both would be fits to P_fus, so neither was done. **The SPARC bound is not met, and the cause is this energy-balance gap, not dilution or peaking.**

### Other findings

- **Density peaking matters more than temperature peaking for ITER.** With Angioni density peaking (ν_ne 1.36) instead of ITER's flat profile, P_fus is 657 MW pinned and 928 MW at the operating point, +31% and +86%. The section 2 error of +66% was mostly this. For ARC the Angioni value, 1.43, is close to the paper's 1.52, giving 1113 MW pinned and 1098 MW at the operating point. For SPARC it gives 1.42 (141 / 220 MW).
- **ITER pedestal spread.** At a pedestal temperature of 4.0 keV (ν_T 2.48), P_fus is 517 MW and Q 10.3 at the operating point, or 491 MW pinned. Lower pedestal temperatures cannot be reached in the PRF table. The ITER result is therefore 517–545 MW across the reachable part of the 3–4 keV range.
- **Edge argon seed is a diagnostic only.** cfspopcon adds an edge argon concentration after the core physics (SPARC 0.0055, ARC 0.028, ITER 0.004) to hold the separatrix power limit. It does not feed back into dilution, Z_eff or P_rad. `fit.json` reports it apart from the core impurities, which carry no seed.
- **For R2:** use these settings for the nearest published machine. Prefer each paper's own density profile over Angioni. Treat P_fus near a SPARC-like point, small external power and high Q, as uncertain by about ±50% until TORAX checks the radiation and stored energy.

## What changes because of this

1. R2 design scans report Q_plasma but rank on P_fus, f_GW, P_SOL/R, neutron wall load and Q_eng. External power is held at or above a current-drive floor: start at 10% of P_fus/Q_target and refine it with TORAX.
2. Before R2 ranks anything, an R1b step fits each published case's dilution (Z_eff, helium ash), density peaking and temperature peaking to its paper, aiming for P_fus within ±15%. R2 candidates then use the fitted settings of the nearest published machine, and the top designs are checked in TORAX, which computes profiles instead of assuming them.
3. Each R2 candidate is rerun with peaking ±0.4, H98 ±0.15 and Z_eff ±0.3. A design survives only if it still clears Q_eng > 1 at the pessimistic corner.
