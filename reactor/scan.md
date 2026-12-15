# R2 tokamak design scan

**Status: headline withdrawn, rescan under way.** The independent review (`review/R-review.md`, 2026-12-14) found the 2026-fit adverse corner (1.04) is break-even, not a pass, and that the 2026 fit was penalised twice. The lab lead's revised gate is in that file; the tables below are the pre-review run and will be replaced.

`scan/run_scan.py` runs POPCON and the plant ledger over major radius, field, edge safety factor, density and temperature. It does this for a positive-triangularity family (ARC V3A shape) and a negative-triangularity family (MANTA shape), under IPB98(y,2) and the 2026 current-dominated fit. Every point that meets the plasma, coil and wall limits goes through `plant.power_ledger` and `plant.cost` (plant.md, reviewed). Designs are ranked by overnight cost per net kWe, and the gate is checked at the adverse corner. Tags as in plant.md: [M] measured, [E] extrapolated from a design study, [A] an assumption with its reason.

```
cd reactor
heavy timeout 5400 ../.envs/sys/bin/python scan/run_scan.py                  # full scan, 4 workers (~55 min POPCON, cached after)
heavy timeout 1800 ../.envs/sys/bin/python scan/run_scan.py --systems-only   # plant side only, from the POPCON cache (~5 min)
heavy --quick ../.envs/sys/bin/python scan/run_scan.py --quick               # one machine, for a smoke test
heavy --quick ../.envs/sys/bin/python -m unittest scan.test_scan             # 26 tests
```

Output: `results/scan_tables.md` (every table below, generated) and `results/scan.json.gz` (every design, 5.5 MB). The POPCON cache is `results/scan_cache/` (3 780 files, 450 MB, git-ignored). Workers default to 4: the lab's cap is 8, but 8 workers took 5 GB and the tower's memory guard stopped the run.

## Result in one paragraph

**Nothing passes the gate as the brief reads it.** On the full ledger, no design reaches Q_eng ≥ 3 nominal and > 1 at the adverse corner with the adverse plasma held at the same density and temperature. At that same point, worse confinement and flatter profiles must be made up with heating: 528 MW (IPB98) or 358 MW (2026 fit) on the best machine, against 56 MW nominal. That breaks the installed heating, and it breaks the divertor too (q∥ 51 and 41 GW/m² against 40). The gate passes if the operator may move the adverse plasma to its own best (n, T), inside the installed heating and the same wall limits (the "re-tuned" reading). **The best point under that reading is PT, R0 9.0 m, B0 7.0 T, q* 2.6 (Ip 18.5 MA), pulsed, with 150 MW installed heating: about 2.2 GW fusion, 0.72 GWe net, cycle-averaged Q_eng 3.15 (IPB98) and 3.09 (2026 fit) nominal, and 1.62 and 1.04 at the re-tuned adverse corner, at $15,700 to 16,000 per net kWe overnight (COE about $275/MWh first of a kind).** The 2026-fit corner is thin: its re-tuned point uses 149.7 of the 150 MW installed and clears 1 by 0.04. Without the EU-DEMO-scaled site and cooling loads, the same point gives Q_eng 7.12 and 6.83 nominal, and 2.80 and 1.37 re-tuned. Without those loads the strict reading also passes, but only under the 2026 fit, best at PT R8.5 B8 q* 2.6 with 300 MW installed (7.73 nominal, 1.05 adverse). The full ledger pushes the optimum to a large, low-field machine. Compact high-field machines reach a GW of fusion at about 11 MA (R0 4 m, B0 11 to 12 T), but their net power is too small for the fixed site loads (about 187 MWe at this size) to fall below a third of gross. NT costs about 30% more per kWe than PT (H98 0.79, β_N ≤ 2.0). Steady state never reaches Q_eng 3 (best 0.86 to 1.06 nominal).

## The best point and its margins

PT, R0 9.0 m, B0 7.0 T, q* 2.6, Ip 18.5 MA, pulsed (7 200 s flat-top, 60 s dwell), 150 MW installed heating. Each scaling picks its own nominal (n, T) on the same machine. The re-tuned adverse point is the adverse plasma at its best (n, T) inside the 150 MW and the same wall limits.

| | IPB98(y,2) | 2026 fit | Limit | Pass |
|---|---|---|---|---|
| n (10¹⁹ m⁻³, volume) / T (keV), nominal | 8.8 / 18 | 8.0 / 21 | | |
| P_fus / P_heat absorbed (MW) | 2 245 / 56 | 2 223 / 59 | | |
| Q_eng, cycle-averaged, nominal | **3.15** | **3.09** | ≥ 3 | yes |
| Q_eng, adverse, same (n, T) | fails: needs 528 MW heating | fails: needs 358 MW heating | > 1 | no |
| Q_eng, adverse, re-tuned | **1.62** (n 10.4, T 11, 41 MW) | **1.04** (n 10.4, T 12, 150 MW) | > 1 | yes |
| P_net (MWe) | 723 | 710 | > 0 | yes |
| Overnight cost per net kWe / COE | $15 723 / $272 per MWh | $15 959 / $276 per MWh | ranked | |
| Greenwald fraction, line (volume) | 0.90 (0.79) | 0.82 (0.72) | ≤ 1.0 | yes |
| Greenwald fraction, line, hot | 0.96 | 0.87 | ≤ 1.0 | yes |
| β_N | 2.04 | 2.16 | ≤ 2.8 | yes |
| P_SOL / P_LH | 3.85 | 4.13 | ≥ 1 | yes |
| P_SOL / R (MW/m) | 48.7 | 48.8 | reported | |
| λq Eich (mm) | 0.47 | 0.47 | | |
| q∥ upstream, nominal / hot (GW/m²) | 28.1 / 27.9 | 28.2 / 27.9 | ≤ 40 | yes |
| q∥ at λq/10 (GW/m²) | 281 | 282 | reported | needs 86% extra dissipation |
| Neutron wall load, nominal / hot (MW/m²) | 1.54 / 1.75 | 1.52 / 1.71 | ≤ 2.5 | yes |
| Coil life, nominal / hot (FPY) | 11.5 / 10.1 | 11.6 / 10.3 | ≥ 10 | yes, thin when hot |
| Coil nuclear heating (kW at 20 K) / total 20 K load (kW) | 59 / 139 | 59 / 138 | in the cryoplant | |
| TF peak field (T) | 10.8 | 10.8 | ≤ 23 | yes |
| Winding-pack J (A/mm²) / J ÷ Je | 54.9 / 0.03 | 54.9 / 0.03 | ≤ 0.7 | yes |
| HTS strain | 0.2% [A] | 0.2% [A] | < 0.4% | assumed |

Plant loads at the nominal IPB98 point, in MWe: heating wall-plug 78.8, cryoplant 21.0, pumps 26.6, CS recharge 3.3, tritium/fuel/vacuum 17.1, magnet supplies 2.0, site 71.6, cooling and BOP 115.7. The site and cooling terms (187 MWe together) are the largest; they are why the ledger favours a big machine.

The thin margins are the 2026-fit adverse corner (1.04, using all 150 MW), coil life when hot (10.1 FPY against 10), and the narrow-λq divertor.

## Strict and re-tuned readings

The brief's adverse corner is peaking ±0.4, H98 −0.15, Z_eff +0.3, heating efficiency 40% and cryo ×2. The scan reads it two ways, and reports both for every design.

- **Strict**: the adverse plasma at the nominal (n, T). With H98 0.15 lower, holding that point needs the missing confinement replaced by heating. On the headline machine that is 528 MW (IPB98) or 358 MW (2026 fit), at 40% wall-plug efficiency, against 150 MW installed. The point would also put 51 and 41 GW/m² on the divertor. **No design passes strict on the full ledger.**
- **Re-tuned**: the operator moves the adverse plasma to the best (n, T) it can reach inside the installed heating and the same plasma and wall limits. This is what a plant would do when it finds its confinement lower than designed. **479 designs pass** (229 IPB98, 250 2026 fit).

The engineering half of the corner uses `plant.r2_corner`. The scan recomputes it independently; the two agree within 0.014 in Q_eng over 4 146 designs (full) and 4 783 (no site loads), median 0.002. For the headline the r2_corner column is blank, because the strict adverse point there does not exist.

Recommendation: gate on the re-tuned reading and report the strict one beside it. The strict reading is a brute-heating test that no design with a finite heating plant passes; benchmark.md's wording ("clears Q_eng > 1 at the pessimistic corner") can be read as the plant's best at that corner. The choice is the lab lead's.

## The two scalings side by side

`results/scan_tables.md` gives every table twice, IPB98(y,2) and the 2026 current-dominated fit [IPFIT], at the same H98. On the headline machine they agree within 2% nominal, but the 2026 fit's adverse corner is much thinner (1.04 against 1.62) and needs all the installed heating. At 75 MW installed the 2026-fit re-tuned corner is 0.84, so the headline needs 150 MW; under IPB98 alone 75 MW would pass and cost $15 193 per kWe.

Some high-current PT machines (for example R10 B8, R9.5 B9 and R8.5 B9 at q* 2.6) show "–" under the 2026 fit. There nearly every point is over-ignited (alpha plus ohmic heating exceeds the losses, so no steady point exists at that H98): 0 to 7 valid points against 78 to 138 under IPB98. The fit's Ip^1.31 gives high-current machines more confinement than a fixed-H98 steady point can use. Such a machine would run at lower H98, which the scan does not search.

## Families, steady state and compact machines

| Family | Scaling | Best re-tuned pass | Installed | Q_eng nominal / adverse | $ per net kWe |
|---|---|---|---|---|---|
| PT | IPB98 | R9.0 B7 q* 2.6 | 150 MW | 3.15 / 1.62 | 15 723 |
| PT | 2026 fit | R9.5 B7 q* 2.6 | 75 MW | 3.17 / 1.01 | 14 634 |
| NT | IPB98 | R8.5 B10 q* 2.6 | 50 MW | 3.06 / 2.29 | 20 782 |
| NT | 2026 fit | R9.5 B9 q* 2.6 | 50 MW | 3.01 / 1.53 | 19 200 |

The PT IPB98 row is the headline; under IPB98 alone a cheaper PT pass exists at 75 MW ($15 193). The 2026-fit PT row is cheaper but fails under IPB98, so it is not the headline.

- **NT** costs about 30% more per kWe than PT: its lower H98 (0.79) and β_N limit (2.0) need more field. Its re-tuned adverse corner is stronger than PT's.
- **Steady state** never reaches Q_eng 3. The best steady points are at the R0 10 m edge, B0 6 to 8 T: PT 0.94 (IPB98) and 1.06 (2026 fit), NT 0.86 and 1.02 nominal. The current-drive power is the difference.
- **Pulsed** reaches at most 3.28 (PT IPB98) and 3.31 (PT 2026 fit), and 3.06 and 3.12 for NT.
- **Compact machines** do the physics but not the plant. The smallest current that gives 1 GW of fusion at Q_plasma ≥ 10 is about 11 MA (10.6 to 11.2), at R0 4 m and B0 11 to 12 T. The best pulsed Q_eng by size, PT, IPB98 / 2026 fit:

| R0 (m) | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|
| full ledger | 0.95 / 1.09 | 2.61 / 2.67 | 2.99 / 3.01 | 3.13 / 3.18 | 3.25 / 3.24 | 3.17 / 3.24 | 3.28 / 3.23 | 3.25 / 3.27 |
| no site loads | 1.19 / 1.43 | 5.59 / 5.87 | 6.93 / 7.03 | 7.34 / 7.53 | 7.68 / 7.70 | 7.67 / 7.81 | 7.85 / 7.76 | 7.78 / 7.76 |

Below 5 m the fixed site loads keep Q_eng under 3. Without them a 4 m machine would reach 5.6 to 5.9.

## With and without the site loads

As asked, the best point is also run with P_site_ref = f_site = 0 (`no_site` in scan.json.gz, second half of scan_tables.md).

| Best point, PT R9.0 B7 q* 2.6, 150 MW | IPB98 | 2026 fit |
|---|---|---|
| Q_eng nominal, full / no site | 3.15 / 7.12 | 3.09 / 6.83 |
| Q_eng re-tuned adverse, full / no site | 1.62 / 2.80 | 1.04 / 1.37 |

Without the site loads the ranking changes:
- 2 471 designs pass re-tuned. The best under both scalings is the same machine at 75 MW: 7.12 / 6.83 nominal, 2.80 / 1.20 adverse, $12 146 / $12 294 per kWe.
- 44 designs pass strict, all PT, all 2026 fit, all pulsed at 150 to 300 MW installed. The cheapest is R8.5 B8 q* 2.6 at 300 MW: Q_eng 7.73 nominal and 1.05 at the strict corner (281 MW heating, q∥ 39.8 GW/m²), $14 784 per kWe. No design passes strict under both scalings.

## Grid edges

- **q* 2.6** is the grid's floor, and nearly every top design sits on it, the headline included. Lower q* (higher current) would likely help further, but 2.6 is already well below ARC V3A's 3.36 and nearer the range where disruptions become likely, so the floor is kept.
- **R0 10 m** is the grid's top. The headline is interior (9.0 m), but several top designs are at 10 m within about 4% of its cost, and the best steady points are there too.
- **B0 and T**: the headline is interior. Some IPB98 high-field designs sit at T 28 to 30 keV, the top of the temperature axis.

## How the scan works

1. **Machines.** R0 3.0 to 10.0 m in 0.5 m steps, B0 6 to 12 T in 1 T steps, and three edge safety factors q* (3.36, ARC V3A's value at 12 MA; 3.0; and 2.6, the floor). The plasma current follows from q* and the shape (ITER Physics Basis q*, as cfspopcon computes it). That makes 315 machines per family. The scan reproduces ARC V3A's 12.0 MA at R0 4.62 m, B0 11.4 T, q* 3.36 [ARC3] and MANTA's 9.99 MA against its stated 10 MA at R0 4.55 m, B0 11 T [MANTA]; both are unit tests.
2. **Two families.**
   - *Positive triangularity (PT):* ARC V3A's shape (ε 0.255, κ_A 1.6, δ95 0.36), cfspopcon's H-mode PRF profiles, H98 0.89, β_N ≤ 2.8, and P_SOL must stay above the L-H threshold [ARC3].
   - *Negative triangularity (NT):* MANTA's shape (ε 0.264, κ_A 1.4, δ −0.5 at the separatrix), analytic profiles, MANTA's own H98 0.79, β_N ≤ 2.0, and no L-H requirement, since NT runs an L-mode edge [MANTA].
   - Both start from R1b's fitted ARC V3A settings: density peaking 1.52 (electrons) and 1.42 (ions), Ti/Te 0.9, a/L_T 1.8, temperature peaking 2.5, and ARC V3A's impurity mix (He 6%, W 1.5e-5, O 3.1e-3; Z_eff about 1.35) [ARC3, benchmark.md section 6].
3. **POPCON.** cfspopcon 9.0.2 over a 25 × 27 grid of volume-average density (0.15 to 1.0 of the Greenwald density) and temperature (4 to 30 keV), for each machine, family, scaling and plasma variant: 3 780 runs. A point whose alpha and ohmic heating already exceed the loss power is over-ignited, which cfspopcon hides by clipping the auxiliary power at zero; those points are dropped.
4. **Two confinement scalings, side by side.** IPB98(y,2), and the 2026 current-dominated fit [IPFIT]: τ_E = 0.1226 × 0.8958 × Ip^1.308 × P^−0.492 × R^1.052 (high-Z wall, MA, MW, m; no density, field or shape term). Each family's H98 multiplies both. Every design is evaluated under each scaling, and the headline is the cheapest design that passes under **both**.
5. **Plant side.** Each valid (n, T) point becomes a `plant.OperatingPoint` and goes through `plant.power_ledger` and `plant.cost` (plant.md, reviewed). Ranking is overnight cost per net kWe from `plant.cost`, at the installed heating, not at the absorbed heating of the point.
   - *Pulsed:* the CS supplies the flux. Its flux scales from ARC V3A's 215 Wb with R0² (same CS field and build). Flat-top comes from cfspopcon's flux balance, capped at 2 h and at least 300 s. Ramps run at 0.5 MA/s, with a 60 s dwell. ICRF heating is at least P_fus/50, about ARC V3A's 23 MW at 1 133 MW. Q_eng is the ledger's cycle average over ramp-up, flat-top, ramp-down and dwell.
   - *Steady state:* no transformer. The non-inductive current I_p(1 − f_BS) is driven at γ_CD = 0.3 × 10²⁰ A/(W m²) (ECCD, ITER class), so P_CD = n20 R0 I_CD / γ_CD. The absorbed heating must cover both P_CD and the ohmic power it replaces. ECRH carries the current-drive share; ICRF carries the rest.
   - *Installed heating:* each design is built with 20, 30, 50, 75, 100, 150, 200 or 300 MW of absorbed heating. At each level the scan picks the (n, T) point with the lowest $/kWe that fits.
6. **Adverse corner.** The corner is goals.md's: peaking −0.4, H98 −0.15, Z_eff +0.3 (as extra oxygen), heating wall-plug efficiency 40% and cryoplant power ×2.
   - The plasma side comes from a separate cfspopcon run per machine. Peaking −0.4 moves the temperature peaking and both density peakings.
   - The engineering side is `plant.r2_corner`'s: η_heat 0.40, and P_cryo held at twice the nominal design's (rounded up to 0.1 MW).
   - The adverse point is the **same (n, T)** as the nominal one: the plant is run at its operating point and the plasma turns out worse there. It must still be a valid point (Greenwald, β_N, L-H for PT, flat-top or current drive), its heating must fit the installed heating, and it must stay inside the same wall limits (NWL, coil life, q∥).
   - A second reading re-tunes the adverse plasma: the operator moves to the adverse plasma's best (n, T) on the same machine, which must be a valid point inside the same wall limits with its heating inside the installed heating.
   - `plant.r2_corner` itself, which keeps the nominal pulse and heating mix, is reported as a cross-check.
7. **Gate and selection.** The gate is read two ways, and both are reported.
   - *Strict:* the coils are within limits, nominal Q_eng ≥ 3, and the same-(n, T) adverse point exists, fits the installed heating and gives Q_eng > 1.
   - *Re-tuned:* the same, except that the adverse point is the re-tuned one from item 6.
   - At each installed-heating level the scan keeps the cheapest (n, T) point that passes the strict reading, the cheapest that passes the re-tuned reading, and the cheapest whatever the gate, so the report can show what each reading costs. A third run at peaking +0.4 ("hot", all three peakings, nominal H98) must also stay inside the wall limits: a point whose hot twin breaks NWL, coil life or q∥ is not a candidate.
8. **Ledger cases.**
   - The full ledger, which is the one used for ranking.
   - A second ledger with the EU-DEMO-scaled site and cooling loads set to zero (`P_site_ref = f_site = 0`), as plant.md's Limitations item 1 suggests.

## Limits

| Margin | Limit | Tag and source |
|---|---|---|
| Greenwald fraction, line average | ≤ 1.0 | [E] n_GW is defined on the line-average density. cfspopcon reports the volume average, so the scan multiplies it by the line/volume ratio of cfspopcon's own profile at that peaking: 1.146 PT and 1.185 NT nominal (1.04 adverse, 1.22 to 1.31 hot). ARC V3A runs at 0.87 volume, 1.00 line [ARC3] |
| β_N | ≤ 2.8 PT, ≤ 2.0 NT | [A] LAB: ARC V0 runs 2.59 [ARC1] and ARC V3A 1.8 thermal [ARC3]; 2.8 leaves a margin under the no-wall limit. NT's 2.0 is set lower because NT's ideal limit is lower [MANTA] |
| H98 | 0.89 PT, 0.79 NT | [E] ARC3 (model value; the brief's ceiling), MANTA |
| P_SOL / P_LH | ≥ 1 (PT only) | [E] Martin 2008 threshold with isotope-mass correction (cfspopcon's default) |
| q∥ upstream at the Eich λq | ≤ 40 GW/m², nominal and hot | [A] LAB: ARC V3A's own value in this model (40 GW/m² at 1 144 MW, f_GW 0.87), so no design asks more of its divertor than ARC V3A does [ARC3] |
| q∥ at λq / 10 (narrow case) | reported, with the extra dissipated fraction that brings it back to 40 GW/m² | [E] research/watch.md: ST40 measured a heat channel up to 10 times narrower than Eich. At the q∥ limit the narrow case needs 90% more dissipation than ARC V3A plans; it is a design risk the divertor must carry, not a scan filter |
| Neutron wall load | ≤ 2.5 MW/m², nominal and hot | [A] LAB: benchmark.md ranks on NWL but sets no limit; ARC V0 runs about 2 [ARC1] |
| Coil lifetime | ≥ 10 full-power years, nominal and hot | [E] ARC V0's REBCO reaches its fluence limit after 9 FPY at its wall load [ARC1]; scaled as 1/NWL on the same surface (plant.py's plasma-edge area). This binds before the NWL limit: it caps NWL at about 1.77 MW/m² |
| Coil nuclear heating | in the 20 K load and the cryoplant | [E] plant.py: 3.3e-5 of the neutron power reaches the cold mass (14 kW at 420 MW, ARC1 Table 4); reported per design |
| TF peak field | ≤ 23 T | [E] ARC V0's design peak [ARC1] |
| Winding-pack J / REBCO Je(B, 20 K) | ≤ 0.7 | [A] LAB: J scales from ARC V0's ~520 A/mm² as B_peak / R_inboard; Je 1 170 A/mm² at 20 T, ∝ B^−0.7 |
| HTS strain | < 0.4% irreversible | [A] not computed: plant.py sizes the TF structure at its allowable stress, and the scan assumes that holds the 0.2% design strain at every point. A strain model is open work |
| Pulsed flat-top | ≥ 300 s | [A] LAB: below this the thermal cycling and dwell share dominate |

## Limitations

1. **CS flux and CS energy are not linked.** Flat-top uses a CS flux of 215 Wb × (R0/4.62)², independent of B0, while the ledger charges plant.py's E_CS = 0.03·R0³ GJ per pulse. The dwell is a fixed 60 s, so a bigger swing raises the recharge power instead of lengthening the dwell. Pulsed Q_eng is therefore uncertain by the CS recharge term, which is small next to the site loads at these sizes.
2. **Steady-state current drive is optimistic and does not matter.** γ_CD 0.3 × 10²⁰ A/(W m²) is at the top of the ECCD range. Even so, no steady point comes close to the gate (the best are at the R0 10 m edge), so a more realistic 0.2 would only widen the gap. Steady points are a mask (P_heat ≥ P_CD), not a self-consistent current closure.
3. **NWL ≤ 2.5 never binds.** Coil life ≥ 10 FPY caps NWL at about 1.77 MW/m² first. The 2.5 limit is kept only so the table shows it.
4. **HTS strain is assumed, not computed** (see Limits). A TF strain model is open work.
5. **The narrow-λq case is reported, not gated.** At λq/10 every point needs about 90% more dissipation than at the Eich width; no 0-D scan can say whether a divertor gives that. The exhaust design carries it.
6. **The pulsed heating floor P_fus/50** follows ARC V3A's heating, which allows Q_plasma near 50 at the floor. A larger floor raises installed heating and cost.
7. **0-D physics.** POPCON points are steady 0-D balances on fixed profile shapes. No transport model, no pedestal model, no disruption or ELM limit, and no density limit beyond Greenwald (the edge-collisionality limit in research/watch.md is not checked).
8. **Grid edges.** The best designs sit on the q* 2.6 floor, and several are on the R0 10 m edge (see Grid edges). The optimum along q* is not found; it is held by a floor chosen for disruption risk, not by a computed limit.
9. **Over-ignition under the 2026 fit.** High-current machines have few or no valid points under the 2026 fit at fixed H98, because the plasma would heat itself past a steady point. The scan does not search lower H98 for them, so those machines are missing rather than failed.
10. **Radiative collapse is filtered out.** Points where impurity radiation takes all the heating (no power crosses the separatrix) are dropped as not operating points. The filter was added after the review, when such NT points broke the divertor arithmetic.
11. **Cost per kWe is overnight, first of a kind.** Ranking uses plant.cost as reviewed in plant.md; the absolute dollars carry that ledger's uncertainty.

## Review

An independent Opus agent that did not build the scan read run_scan.py, popcon.py and the tests, and reran `evaluate_machine` on the cache of the first grid. It raised 12 findings. What was done:

| # | Finding | Done |
|---|---|---|
| 1 | The adverse gate was passed by moving the adverse plasma to its best (n, T) anywhere on the grid; the brief reads as the same operating point | The strict gate now uses the adverse plasma at the same (n, T). The re-tuned value is kept as a second, separately labelled reading, held inside the installed heating and the same wall limits. Both are reported |
| 2 | The cheapest point per installed-heating level was chosen before the gate, so passing designs were missed | Selection now keeps, per level, the cheapest strict pass, the cheapest re-tuned pass and the cheapest point whatever the gate; a test checks that the per-point pass check agrees with the design gate |
| 3 | Coil life mixed two surface areas, so NWL read about 16% high against its own ARC reference | Both NWL and the ARC V0 reference use plant.py's surface; tested on an exact ARC copy (9 FPY) |
| 4 | "Peaking −0.4" moved only the temperature peaking | The variants now move the temperature peaking and both density peakings |
| 5 | The hot variant (peaking +0.4) was not gated | Hot-variant NWL, coil life and q∥ are wall limits every candidate must meet |
| 6 | The narrow-λq case was reported only, with a meaningless dissipation metric | Kept as a reported case (λq/10, from the ST40 measurement in research/watch.md); the dissipation it needs is now stated against the q∥ limit. Not gated (Limitations 5) |
| 7 | The dissipation metric used the outboard-midplane flux, so it read 0.998 everywhere | Replaced by the extra dissipated fraction that brings q∥ at λq/10 back to the q∥ limit |
| 8 | CS flux and CS energy are not linked, and the dwell is fixed | Not changed; Limitations 1 |
| 9 | Greenwald was checked on the volume-average density | Now on the line average, through the line/volume ratio of cfspopcon's own profile at each peaking; tested |
| 10 | HTS strain is a constant | Labelled [A] in the Limits and margins tables; Limitations 4 |
| 11 | γ_CD 0.3 is optimistic and steady points never come near the gate | Kept, stated in Limitations 2; the scan confirms steady state stays far below the gate |
| 12 | NWL ≤ 2.5 never binds; the pulsed heating floor P_fus/50 is weak | NWL noted as implied by coil life (Limitations 3). P_fus/50 is at or above benchmark.md's starting floor (10% of P_fus/Q_target) for any Q_target ≥ 5; kept (Limitations 6) |

The reviewer also checked and found correct: Z_eff +0.3 from the extra oxygen, P_CD units, Greenwald density units, absorbed versus launched heating, and the engineering side of the adverse corner against `plant.r2_corner`.

After the review, two changes were made: points with no power across the separatrix (radiative collapse) are dropped, and the narrow-λq dissipation guards against a zero q∥. Both have tests (26 in all).

The results and this file were reviewed in `review/R-review.md` (18 findings); the rescan answering them replaces this run.

## Sources

- **ARC1**: Sorbom et al., Fusion Eng. Des. 100 (2015) 378, arXiv:1409.3540 (ARC V0).
- **ARC3**: Hillesheim et al., J. Plasma Phys. 92 (2026) E69, doi:10.1017/S0022377826101706 (ARC 2026, V3A).
- **MANTA**: MANTA Collaboration, MANTA: a negative-triangularity NASEM-compliant fusion pilot plant, arXiv:2405.20243.
- **IPFIT**: Revisiting confinement scalings and fusion performance, arXiv:2604.22728 (the 2026 current-dominated fit; research/watch.md).
- **ST40**: ST40 overview, Nucl. Fusion, doi:10.1088/1741-4326/ae4a3c (narrow heat-flux channel; research/watch.md).
- **CFSPOPCON**: cfspopcon 9.0.2, Commonwealth Fusion Systems, github.com/cfs-energy/cfspopcon.
- **PLANT**: reactor/plant.md (reviewed), the power ledger and cost model.
- **LAB**: Lab choice for this scan; reason given in the Limits table.
