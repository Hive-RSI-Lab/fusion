# R-review: independent review of the reactor track (R1 to R4)

Reviewed 2026-12-14 at commit 507b8cd by an agent on Fable that built none of it. An Opus helper read the papers behind R1; what rests on its reading alone is marked "helper-read".

Scope: `reactor/benchmark.md`, `benchmarks.md`, `tools.md`, `plant.md`, `plant.py`, `scan.md`, `scan/`, `results/`.

Every number under "Evidence" comes from a rerun with `review/r_review_checks.py` (commands at the end) or from a calculation shown in the row. The scan's own Review section (`reactor/scan.md`, 12 findings on the code, already answered) is not repeated here.

## Verdict

The arithmetic is sound. The scan reproduces byte for byte, the tests pass, and the headline machine's numbers follow from the stated assumptions. **The headline overstates the adverse corner.** Three things should change before it is quoted:

1. **The 2026-fit corner (1.04) is break-even, not a pass.** It is 24 MWe net on 604 MWe gross, with all 150 MW of installed heating in use at 0.97 of the Greenwald limit. `plant.md` gives its own tolerance on Q_eng as ±20%. Four separate one-line changes of assumption put it below 1 (finding 1).
2. **That thin corner is partly self-inflicted.** The scan multiplies the 2026 fit by H98 0.89, a factor calibrated against IPB98, on top of the fit's own 0.8958 wall factor. Used as published, the same machine gives 3.16 nominal and 1.71 at the re-tuned corner, and needs 75 MW installed instead of 150 (finding 2). Which is right is the lab lead's call; the write-up should show both.
3. **The nominal gate (Q_eng ≥ 3) passes by 3 to 5%,** and fails under any one of: 50% heating wall-plug (the R1 benchmark's own value), a 600 s dwell, 38% thermal efficiency, or blanket gain 1.1 (finding 4).

The strict reading fails under every variant tried (best 0.92). Cost is quoted on the lean basis only; the fabricated basis is 4.4 times higher (finding 5).

A fair one-line headline: *PT, R0 9.0 m, B0 7.0 T, 18.5 MA, pulsed: Q_eng about 3.1 nominal (passes ≥ 3 by 3 to 5%); under adverse physics, re-tuned, 1.6 on IPB98 (181 MWe) and break-even (0.94 to 1.04, at most 24 MWe) on the 2026 fit with H98 0.89 applied, or 1.5 to 1.7 with the fit as published; the strict reading fails everywhere.*

## Is the re-tuned reading fair?

Yes as the gate, no as it is reported.

- **For it.** The R1 rule (`reactor/benchmark.md:143`) says each candidate "is rerun" at the pessimistic corner and must clear Q_eng > 1. It does not say density and temperature are held. The strict reading asks the plant to hold its nominal point with 358 to 528 MW of heating, which no operator would do. The question the gate exists for (does the plant still make net power if the physics disappoints?) is the re-tuned one. The extra installed heating is paid for: cost uses installed, not absorbed, heating (`run_scan.py:400`).
- **Against how it is used.** The re-tuned point is the best case of the adverse plasma: the maximum of Q_eng over the whole (n, T) grid, found with perfect knowledge, at 0.97 of the line Greenwald limit, using every installed megawatt, on a ledger whose cooling, pump and fuel-cycle loads shrink in proportion to power (finding 3). A gate that takes the best case of the worst case needs margin, and the 2026-fit corner has 4%.
- **What it delivers.** At the re-tuned corner the plant makes 181 MWe (IPB98) or 24 MWe (2026 fit) against 710 to 723 MWe nominal. "Passes" means 3 to 25% of nameplate. `scan.md` should say so next to the number (finding 11).

Recommendation: keep the re-tuned gate, report net MWe and Greenwald fraction with it, and require Q_eng > 1 with the design-sized loads held, or a stated margin (for example ≥ 1.2).

## Lab lead's answers (a8917, 2026-12-14)

The review is accepted. R2's pass is withdrawn until the rescan below lands; R2 is reopened in the lab's goals.

**The gate, revised** (replaces the R2 reading):

- Nominal: Q_eng ≥ 3 with one heating wall-plug value for R1 and R2 (0.5, the R1 benchmark's), a 300 s dwell (the solenoid recharge must fit inside installed power), thermal efficiency 0.40.
- Adverse: the re-tuned reading stays, but it must clear Q_eng > 1 with cooling, pump, fuel-cycle and site loads **held at design size**, on both scalings. Net MWe and line Greenwald fraction are printed beside every adverse Q_eng.
- Every operating point, nominal or adverse, keeps line Greenwald ≤ 0.90.
- The 2026 fit is used as published (H 1.0 nominal, 0.85 adverse). The double-penalised form (H 0.89 / 0.74) is kept as a sensitivity column, not dropped, so the choice stays visible.

| # | Answer |
|---|---|
| 1 | Agreed: the 1.04 corner was break-even. Withdrawn as a pass; the revised gate (loads held) would have failed it. |
| 2 | Agreed on the physics: H98 is defined against IPB98(y,2) and the fit carries its own wall factor. Rescan the 2026-fit half with the fit as published; show the double-penalised result beside it. |
| 3 | Agreed: adverse loads are held at design size in the gate; the "loads scale" figure is printed as the upper end. |
| 4 | Agreed: wall-plug 0.5 and dwell 300 s become the scan defaults, so the 3 to 5% margin is no longer hidden behind optimistic defaults. The sensitivities go in a table beside the headline. |
| 5 | Lean and fabricated cost both reported; rank by lean (the ranking does not change). |
| 6 | Pass mark reworded "ARC V3A class". Report P_sep·B/R and the radiated fraction needed to bring q∥ to 10 GW/m²; not a gate yet. |
| 7 | State the coil margin; add the pulse count per 30 years as a column. R3 neutronics replaces the 1/NWL scaling. |
| 8 | Add the heating mismatch at each pinned point to the calibration table; mark ARC V3A as code-to-code. |
| 9 | Report the ITER main case as T_ped 3.8 keV, clipped. |
| 10 | Accepted as fixed. |
| 11 | Add the row "P_net, adverse re-tuned". |
| 12 | Headline says tritium self-sufficiency is untested until R3. |
| 13 to 16 | Fix as proposed. |
| 17, 18 | Accepted as fixed. |

## Findings

Severity: **B** blocks the headline as written, **N** changes a number or a pass mark, **m** minor. Status: **fixed** (by the reviewer in the review commit, or after the lab lead's answers in the R2 rescan commit, as each note says) or **lead** (a judgment call left to the lab lead).

| # | Sev | Where | What is wrong | Evidence | Fix | Status |
|---|---|---|---|---|---|---|
| 1 | B | `reactor/scan.md:19,31`; `scan/run_scan.py:358-369` | The 2026-fit re-tuned corner, Q_eng 1.04, is presented as a pass. Its margin is smaller than the model's stated tolerance and it flips under small changes. | Rerun: 1.041, net 24 MWe on 604 MWe gross, P_heat 150 of 150 MW, line Greenwald 0.97, P_fus 1 183 MW (53% of nominal). `plant.md:57` gives ±20% on Q_eng. One change at a time: line-Greenwald cap 0.85 → 0.985; blanket gain 1.1 → 0.985; thermal efficiency 0.38 → 0.989; cooling and site load held at design size → 0.961; adverse P_fus −5% → 1.001; dwell 600 s → 1.005. The IPB98 corner is robust (1.26 to 1.62 over the same changes). | Report the 2026-fit corner as break-even. Gate with a margin, or say in the headline that the pass rests on IPB98 alone. | fixed in the R2 rescan: revised gate (adverse Q_eng > 1 on both scalings, loads held, line Greenwald ≤ 0.90); net MWe and Greenwald fraction printed beside every adverse Q_eng; sensitivity table beside the headline |
| 2 | N | `scan/run_scan.py:55,59`; `scan/popcon.py:26-30`; `reactor/scan.md:66,120,145` | Each family's H98 (0.89 PT, 0.79 NT) multiplies the 2026 fit as well as IPB98. H98 is a factor relative to IPB98(y,2), calibrated in R1 against IPB98; the 2026 fit already carries its own high-Z wall factor 0.8958. The fit is penalised twice, and this is what makes its adverse corner thin. | Rerun of the headline machine with the fit as published (H 1.0 nominal, 0.85 adverse): nominal 3.16 (715 MWe); re-tuned adverse 1.69 at 75 MW installed (271 MWe), 1.71 at 100 MW or more (314 MWe); with design-sized loads held 1.48 and 1.56; cost $15 297/kWe at 75 MW against $15 959 at 150 MW. Strict still fails (0.916). | Lead's call which is right. Either way show both in `scan.md`, and rerun the 2026-fit half of the scan if the published form is adopted (not done here: only the headline machine was rerun). | fixed in the R2 rescan: the 2026 fit used as published (H 1.0 nominal, 0.85 adverse); the double-penalised form kept as a sensitivity column |
| 3 | N | `scan/run_scan.py:275-277`; `plant.py:108,115` | The adverse ledger changes only heating wall-plug and cryo. Cooling and balance of plant (4.35% of thermal), pumps and the fuel cycle fall in proportion to power, though the plant is built for nominal and the adverse plasma runs at higher density (more fuelling and pumping, not less). | 2026 fit, nominal → adverse, MWe: cooling 114.7 → 66.2, pumps 26.4 → 15.2, fuel cycle 16.9 → 9.0. Holding cooling and site at design size: 0.961 (−25 MWe); holding pumps and fuel cycle too: 0.939 (−40 MWe). IPB98: 1.329 and 1.259. Linear scaling is defensible for variable-speed pumps, so the truth lies between 0.94 and 1.04. | Report the corner as a range between "loads scale" and "loads held", or hold the fuel-cycle load at least. | fixed in the R2 rescan: the gate holds cooling, pump, fuel-cycle and site loads at design size; "loads scale" shown as the upper end |
| 4 | N | `reactor/scan.md:29`; `plant.py:76,88-93`; `scan/run_scan.py:98` | The nominal gate passes by 5% (IPB98) and 3% (2026 fit), inside the ±20% tolerance, and rests on three favourable defaults: ICRF wall-plug 70% (the R1 benchmark's `Plant` uses 50%, and the comment at `plant.py:91-93` says DEMO targets about 50%), a 60 s dwell, 40% thermal. | Nominal Q_eng, IPB98 / 2026 fit: as scanned 3.152 / 3.089; wall-plug 0.5 → 2.88 / 2.81; dwell 300 s → 3.07 / 3.01; dwell 600 s → 2.98 / 2.92; thermal 0.38 → 2.99 / 2.93; blanket gain 1.1 → 3.03 / 2.96; line-Greenwald cap 0.85 → 2.93 (IPB98). Recharging the solenoid's 21.9 GJ in 60 s needs 405 MW; `plant.md`'s own pulsed example uses 300 s. | State the margin and these sensitivities beside the headline. Use one wall-plug value across R1 and R2, or say why they differ. | fixed in the R2 rescan: heating wall-plug 0.5 (R1 and R2), dwell 300 s, thermal 0.40; sensitivity table beside the headline |
| 5 | N | `reactor/scan.md:33`; `plant.md:50,214-223` | Cost is quoted on the lean basis only. `plant.md` shows the fabricated basis is the one that matches ARC's own published TF structure cost, and `scan.md` never mentions it. | Headline machine: lean $15 723 / $15 959 per kWe, overnight $11.4 B, COE $272 / $276 per MWh. Fabricated: $69 088 / $70 295 per kWe, overnight $50.0 B, COE $1 191 / $1 212 per MWh. The ranking holds: the headline machine is cheapest of the 71 designs that pass re-tuned on both scalings, on either basis. | Add the fabricated figures to the margins table as the upper bound. | fixed in the R2 rescan: lean and fabricated bases both reported, ranked by lean |
| 6 | N | `reactor/scan.md:147`; `scan/run_scan.py:91` | The divertor limit (q∥ ≤ 40 GW/m²) is referenced to ARC V3A, an unbuilt design, so the "yes" in that row says only "no worse than ARC V3A". The headline sits far beyond anything operated, with little core radiation. | Same model, ITER-like plasma (15 MA, P_fus 506 MW): q∥ 3.0 GW/m², P_sep·B/R 44 MW·T/m. Headline: q∥ 28 GW/m², P_sep·B/R 342 MW·T/m, P_SOL 440 MW, core radiation 65 to 67 MW. That is about 9 times and 8 times the ITER-like values. | Report P_sep·B/R and the radiated fraction the divertor needs; add a seeded-radiation variant (not run here). Word the pass mark as "ARC V3A class". | fixed in the R2 rescan: worded "ARC V3A class"; P_sep·B/R and the radiated fraction for q∥ 10 GW/m² reported (not a gate) |
| 7 | N | `scan/run_scan.py:93,111,308`; `reactor/scan.md` limits table | Coil life passes by 3% in the hot variant, on a 1/NWL scaling from ARC V0's 9 years. Pulsed fatigue is not counted. | Stored record: 11.6 FPY nominal, 10.33 FPY hot (NWL 1.71 MW/m²) against the 10 FPY limit. Calculation: a 7 334 s cycle at capacity factor 0.8 is about 3 440 pulses a year, about 100 000 over 30 years, on a 21.9 GJ solenoid. | State the margin; add a cycle count to the pulsed limits. R3 neutronics should replace the 1/NWL scaling. | fixed in the R2 rescan: coil margin stated; pulses per 30 years reported (fatigue not modelled) |
| 8 | N | `reactor/benchmark.md` section 6; `results/fit.json` | The calibration check is weak for high-gain machines: it holds heating at the published value and compares P_fus, but near ignition P_fus hardly depends on heating. | `fit.json`: at ARC V3A's published point the model balances with 10.7 MW of heating against 21.5 MW published (half), yet the case passes on P_fus. Checked against the paper: ARC V3A's published point was itself made with cfsPOPCON, so the case is closer to a code-to-code check than to a test against independent physics. | Add an acceptance check on heating at the pinned point, or on `H98_needed`, and say which cases are code-to-code. | fixed: heating needed at each pinned point added to the calibration table (no bound set yet); ARC V3A marked code-to-code |
| 9 | N | `reactor/benchmark.md` section 6; `fit_cases.py`; `results/fit.json` | The ITER main case is a clipped point: the peaking ceiling (3.0) binds, so the T_ped 3.5 keV target is not reached. | `fit.json` `ITER_Q10/tped_spread`: targets 3.0 and 3.5 keV give identical results (peaking 3.0, P_fus 545.5 MW, Q 10.91, achieved T_ped 3.80 keV, `clipped_at_prf_limit` 1). Only the 4.0 target differs (517 MW, Q 10.35). | Report the case as T_ped 3.8 keV (clipped), or raise the ceiling. | fixed: reported as T_ped 3.8 keV, clipped (`benchmark.md`, `fit_cases.py`, `fit.json`) |
| 10 | N | `reactor/results/benchmark.json`; `reactor/benchmark.md:35-37`; `reactor/plant.md:258` | `benchmark.json` still held the first-cut ledger's Q_eng and P_net (ARC V3A matched 5.79 against 4.34 now). The table in `benchmark.md` section 3 had been edited by hand and was slightly off. `plant.md` limitation 9 said the reverse of the current state. | Regenerated with `benchmark.py --json`: 24 of 204 values differ, all Q_eng or P_net. Matched points: SPARC 1.80 / 31.3 MWe, ARC V3A 4.34 / 402.7, ITER 3.86 / 167.3, ARC V0 4.00 / 178.8. | **Fixed:** json regenerated; table corrected (SPARC 1.7 / 29 → 1.8 / 31, ARC V3A 401 → 403, ITER 3.8 / 166 → 3.9 / 167); limitation 9 rewritten; new test `test_benchmark_json_matches_ledger` recomputes every stored row from the ledger (it fails on the old file, 12 of 12 rows). | fixed |
| 11 | m | `reactor/scan.md:26-34` | The margins table gives nominal P_net only. The net power at the corner that decides the gate is missing. | 181 MWe (IPB98) and 24 MWe (2026 fit) against 723 and 710 nominal. | Add a row "P_net, adverse re-tuned". | fixed in the R2 rescan: row "P_net, adverse re-tuned" added |
| 12 | m | `reactor/scan.md` Limitations | Tritium is not in any gate. | Calculation: 2 223 MW of fusion burns about 125 kg of tritium per full-power year (about 100 kg a year at capacity factor 0.8). Breeding ratio and start-up inventory wait on R3. | Say in the headline that tritium self-sufficiency is untested until R3. | fixed in the R2 rescan: the headline says tritium self-sufficiency is untested until R3; tritium burned per full-power year reported |
| 13 | m | `reactor/scan.md:145`; `reactor/benchmark.md:130` | H98 0.89 is cited as "ARC3 (model value; the brief's ceiling)". It is two per-case solves (`fit.json` `H98_needed`: SPARC 0.8935, ARC V3A 0.8882), and `benchmark.md:130` rejects the SPARC one as a fit to P_fus. | `fit.json`; `benchmark.md:130`. Checked against the paper: the ARC V3A paper states H98 0.9 itself. | Cite the ARC V3A paper's own 0.9. | fixed: `scan.md` cites the ARC V3A paper's H98 0.9 |
| 14 | m | `reactor/benchmark.md:112`; `fit_cases.py:79` | The ITER helium fraction 3.2% is called an axis value in `benchmark.md` and an average in `fit_cases.py`. | The two lines disagree. Checked against the paper: the ITER table gives axis / average as 4.4 / 3.2, so "average" is right and no assumption is needed. | Correct the label in `benchmark.md:112` after checking the table. | fixed: `benchmark.md` and `fit_cases.py` say 3.2 % volume average (4.4 % on axis) |
| 15 | m | `reactor/scan.md:114` | q* 3.36 is called "ARC V3A's value at 12 MA". | Checked against the paper: the paper's table gives 3.23; 3.36 is the model's q* under cfspopcon's definition. | Say "the model's q* for ARC V3A at 12 MA". | fixed: `scan.md` says the model's q* for ARC V3A at 12 MA (the paper gives 3.23) |
| 16 | m | `reactor/benchmark.md:65`; `fit_cases.py:16` | The two rerun commands disagree (`heavy timeout 1500` against `heavy --quick`). | `fit_cases.py` ran to the end under `heavy --quick` and rewrote `results/fit.json` byte-identical. | Use `heavy --quick` in both. | fixed: both say `heavy --quick` |
| 17 | m | `reactor/plant.md:21` | Test count said 31; there were 32. | `unittest test_plant`: 32 before this review, 33 with the new test. | **Fixed** (now 33). | fixed |
| 18 | m | `reactor/scan.md:27` | Density unit in the margins table read 10²⁰ m⁻³; the values (8.8, 8.0) are in 10¹⁹. | Stored record: 8.0 × 10¹⁹ m⁻³ at Greenwald fraction 0.72 (a = 2.30 m, 18.5 MA). 8 × 10²⁰ would be seven times the limit. | **Fixed.** | fixed |

## Checked and found correct

- `scan.test_scan` (26 tests) and `test_plant` (33 tests) pass.
- The systems stage rerun from the cache (`run_scan.py --systems-only`, 2 520 cases, 13 523 designs) rewrites `results/scan_tables.md` byte-identical to the stored copy. Stored gate counts: strict 0, re-tuned 479.
- The headline machine reproduces from the cache through `evaluate_machine`: 3.152 / 3.089 nominal, 1.618 / 1.041 re-tuned adverse, 723 / 710 MWe.
- Hand checks on the headline: Greenwald fraction 0.717; 2026-fit τ_E 2.11 s at 504 MW loss power with H 0.89; adverse Z_eff +0.29; neutron wall load 1.5 MW/m².
- `results/fit.json` reproduces byte-identical from `fit_cases.py`.
- Cost ranking does not depend on the basis (finding 5).
- The ledger is conservative against ARC's own claim: `plant.md` shows it reads 26% below ARC 2026's published Q_eng of 5, and says so.
- Helper-read against the papers: the 2026 fit's coefficients and wall factor; the SPARC, ARC V3A, ITER, ARC 2015 and MANTA targets in `benchmarks.md`; SPARC correctly marked "not met".

## Not checked

- The full POPCON stage was not rerun; the cache in `results/scan_cache/` was taken as given. Only the headline machine was recomputed from POPCON (finding 2).
- The 2026 fit is used at 18.5 MA. Helper-read: the paper does not state its parameter ranges and mentions JET up to 5.1 MA. Nothing here tests the extrapolation.
- Capacity factor 0.80 with a one-year vessel life (`plant.py:329,331`): COE scales as 1/CF and the replacement outages were not costed against it.
- `P_magnet_ps` (2 MW) and `f_coil_nuc` are not scaled with machine size. Lean unit costs were not checked against sources.
- `reactor/tools.md` has uncommitted edits by another agent and `reactor/neutronics/` is in progress; neither was reviewed.
- No seeded-radiation or detachment run (finding 6).

## How to rerun

From `reactor/`:

```
heavy --quick ../.envs/sys/bin/python ../review/r_review_checks.py ledger cost   # findings 1, 3, 4, 5
heavy --quick ../.envs/sys/bin/python ../review/r_review_checks.py divertor      # finding 6
heavy --quick ../.envs/sys/bin/python ../review/r_review_checks.py h1            # finding 2
heavy --quick ../.envs/sys/bin/python benchmark.py --json results/benchmark.json # finding 10
heavy --quick ../.envs/sys/bin/python -m unittest test_plant scan.test_scan
heavy timeout 1800 ../.envs/sys/bin/python scan/run_scan.py --systems-only       # rewrites results/scan_tables.md
```

`r_review_checks.py` needs `results/scan.json.gz` and the scan cache, and writes only under `$TMPDIR`.

## Sources the helper opened

- 2026 current-dominated confinement fit: [arXiv 2604.22728](https://arxiv.org/html/2604.22728)
- ARC V3A: [doi 10.1017/S0022377826101706](https://doi.org/10.1017/S0022377826101706)
- SPARC overview: [Journal of Plasma Physics](https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/overview-of-the-sparc-tokamak/DD3C44ECD26F5EACC554811764EF9FF0)
- ITER plasma performance tables: [OSTI 20238294](https://www.osti.gov/etdeweb/servlets/purl/20238294)
- ARC 2015: [arXiv 1409.3540](https://arxiv.org/abs/1409.3540)
- MANTA: [arXiv 2405.20243](https://arxiv.org/abs/2405.20243)
