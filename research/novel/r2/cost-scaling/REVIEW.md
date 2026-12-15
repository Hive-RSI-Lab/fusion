# Review: r2 cost-scaling (independent verifier)

Scope: I reran the track from scratch, read `cost_model.py` for physics, unit and ledger errors, opened the published benchmark sources and seven of the cited sources, and recomputed the decisive numbers with my own code in `review/`. I did not edit any of the track's own files.

## Bottom line

- **The numbers reproduce exactly** and the code has no unit or formula error large enough to move a verdict.
- **One framing error does matter.** The H <= 1.3 tokamak baseline's "Q_eng = 1 unit" (R0 2.82 m) is not a Q_eng = 1 unit. It is the smallest size the H cap allows. There Q_eng is 1.79 and the unit makes about 50 MWe net [N, reproduced independently].
  - So every "Q1 ratio" sets a concept at about 0 MWe net against a tokamak at about 50 MWe net. That flatters every concept by roughly a factor of 1.5-3.
  - The fair comparison is the N50 column, which the README also gives.
- **The headline "no concept is promoted" holds.**
- **The N50 claim also holds at central inputs**: only the 5 MV mirror beats the baseline, at 0.65 central and 0.93 anchored. But the anchored 0.93 is fragile. One mirror input at its stated range end (eta_in 0.8) moves it to 1.03 [N].

## 1. Rerun

- **Exact reproduction.**
  - I ran `bash run.sh` in a scratch copy of the tree outside the repo. The copy had the track's `results/` removed and linked `reactor/`, the costingfe venv and the sibling centrifugal-mirror track.
  - `digest.txt`, `summary.csv`, `scans.csv`, `tornado.csv` and `cost_scaling.json` came out **byte-identical** to the committed results.
  - `--refresh-r2-mirror` rebuilt `inputs/r2_mirror_pareto.csv` identical to the snapshot.
  - The costingfe checkout is at 44434d9 with a clean tree, as pinned.
- **Run time.** The run took about 11 s, not the "about 50 s" the README states. This is trivial.
- **Every README table value I checked matches `cost_scaling.json` and the digest:**
  - floors 414/370/321;
  - baseline 3367/3378 (central) and 1469/1474 (anchored);
  - SFS 1256/3779;
  - mirror r2 at 5 MV 902/2211, and at 3 MV 1500/none;
  - LiquidLine 1628, MagFuse 1839, UV-FI 1221;
  - SteadyMag 0.999;
  - QI 768, D-He3 660;
  - benchmark rows 3425/5020/8211 and 5467/8276/13893.

## 2. Physics and units review of `cost_model.py`

Checked and correct:
- **IPB98 scaling.** At fixed q95, epsilon, kappa, beta and T, the required H scales as B^-1.14 R^-0.83, and P_fus scales as B^4 R^3. I re-derived both by hand.
- **Tokamak ledger closure.** The ARC blanket gain M_n = (708 - 0.2·525 - 38.6)/(0.8·525) = 1.344 closes ARC's 708 MWth.
  - My own ledger, which does not use `plant.py`, gives P_gross 112.3 MWe at R0 2.82 m. The track gives 112.26 MWe.
- **SFS energy balance.** E_th = Y·M + (1-r)E_drv and E_rec = E_drv/eta_ch - r·E_drv·eta_ch. The recovered field energy is not double-counted: it is credited on the recirculating side, and only the unrecovered part goes to heat.
- **Mirror solenoid and HV supply.**
  - The coil rule of 3.3e4 kA·m per metre gives about 3 T at r about 2.2 m. That matches B_mid = B_max/R_m = 25/8 = 3.1 T at the sibling's Pareto points.
  - The HV supply is 167 $/kW × k_hv on wall-plug MW, which is dimensionally consistent.
- **LiquidLine.** I hand-checked Q_eng at 0.5 Hz and got about 1.24, which matches.

Issues found. None of them changes a verdict.

1. **Baseline mislabel. This is a framing error that changes the Q1 comparison.** See section 5.
2. **Mirror loss channels omitted. Negligible [N].**
   - The per-metre inputs keep only `qlim_P_fus` and `qlim_P_drive`. P_CIV and the insulator leakage P_ins are dropped.
   - I backed these out of the sibling's own ledger rows, using recirc = (P_drive + P_CIV + P_ins)/0.9 + 0.05·gross with aux = 0.
     - At 5 MV they total 0.31 MW per 20 m column, 1.1 % of drive.
     - At 3 MV they total 0.36 MW, 1.2 % of drive.
   - The cost model's own ledger is in any case more pessimistic than the sibling's: DEC is excluded, and it uses M = 1.08 on total fusion against the sibling's 1.15 on neutrons. At the 5 MV point its Q_eng is 1.64 against the sibling.s 2.19.
3. **Mirror per-metre scaling from a 20 m MCTrans++ column.**
   - End (parallel) losses do not scale with length. Scaling down to 6.3 m (the 5 MV Q1 unit) is therefore optimistic.
   - Scaling up to 36.9 m (the 5 MV N50 unit) is conservative.
   - The decisive N50 claim is on the conservative side. The Q1 = 6.3 m, 0.90 B$ figure is not, and is untested.
4. **The mirror cryoplant is a fixed 1.5 MWe at every length.**
   - A 37 m REBCO solenoid of 1.2e6 kA·m is not obviously served by 1.5 MWe.
   - At 3 MWe the N50 unit grows from 36.9 to 37.8 m. At 6 MWe it grows to 39.8 m (`review/recompute.py`).
   - In cost, P_cryo 3 moves the anchored ratio from 0.934 to 0.964 (`review/sensitivity_n50.py`). This is small.
5. **Construction time differs by concept and feeds the CAS30 indirects.** It is 6 years for the tokamak, 5 for the mirror, 4 for SFS and 8 for QI.
   - Putting the mirror at 6 years raises its N50 from 2211 to 2270 M$ (central) and from 1378 to 1413 M$ (anchored). The anchored ratio becomes 0.96.
   - Putting SFS at 6 years raises its Q1 from 1256 to 1324 M$.
   - This is a 2-5 % bias in favour of the non-tokamak concepts. It is not tuning, but it is not argued in the README either.
6. **The QI and D-He3 floors are bounds and nothing more.** This is honestly labelled.
   - Q_prop 1.13 (QI) comes from the r2 recent-results reactor-scale point: about 2.7 GW, already including a 5 % + 20 MW house load. It is the top of the 0.99-1.13 range. At the bottom of that range (0.99) there is no Q1 unit at all.
   - Treating that value as size-invariant at 153 MW and costing the island at zero gives a valid lower bound. It is not evidence that QI is cheaper than the baseline.
   - The headline sentence "every survivor that reaches Q_eng = 1 is cheaper than the ... tokamak" should exclude these two.
7. **SteadyMag is killed on a knife edge.** It has Q_eng 0.999, against a requirement of G >= 30.05 when the central G is 30. The README states this openly. The kill survives on cost: at G = 60 the unit is 3.93 B$, above the baseline.

I found no eV/keV slip, no 4pi or factor-of-2 error, no double-counted energy beyond item 6, and no parameter tuned to make a ledger close. The anchored coil-price world (35 $/kA·m, k_coil 2) is tuned to the CFS figure, but that is stated openly and both worlds are reported.

## 3. Benchmark against published sources

| README row | Source opened | What the source says | Verdict |
|---|---|---|---|
| CFS ARC Chesterfield 2.5-3.0 B$ | Virginia Business, 2024-12-17 (virginiabusiness.com/nations-commercial-fusion-power-plant-planned-for-chesterfield/) | Garrett Hart, county economic development director: "nearly $3 billion" and "in excess of $2.5 billion"; about 400 MW | matches |
| Sorbom 2015 Table 11, 5560 M$ (2014$) | arXiv 1409.3540 (PDF) | Table 11 "Cost/weight breakdown ... (excluding the balance of plant equipment)", grand total $5.5B-$5.6B; text says "$5.56B"; Table 10 is in 2014 US dollars | matches |
| Woodruff 2026, 636.75 MWe, 2173 M$ | arXiv 2601.21724 (HTML) | Section 8 worked example: P_f 1290 MW, P_E,net 636.75 MW, TCC 2173 M$ | numbers match, labels do not (see citations) |
| ARPA-E/Bechtel 2-6 $/W at 1 GWe, exponent 0.55 | aries.pppl.gov FPA ARC17 fpn17-28 | "these 150 MWe designs might scale to $2-6 per Watt at a 1 GWe scale", "scaling factor of roughly 0.55" | matches; the back-scaling to 0.70-2.11 B$ at 150 MWe is arithmetically right |

The benchmark is real.
- **Central world.** The model overshoots the only as-announced figure, CFS's 2.5-3.0 B$, by 1.8-2.2x. That is why the anchored world exists.
- **Anchored world.** It still overshoots by 1.18-1.41x.
- **Woodruff row.** "About 2.8 per W" compares 9.4 $/W at 270 MWe with 3.4 $/W at 637 MWe. That is not like-for-like and should not be read as a model error of 2.8x.

## 4. Citations checked

Seven of the cited sources were opened. All seven support the numbers attributed to them.

- **AMPS25** (arxiv.org/html/2504.10680). Verbatim support for each figure:
  - "The DS stores approximately 80 megajoules"
  - "slightly over $6/J, or approximately $500M"
  - "the aluminum liner generates 380 MJ for a facility gain of Qf=4.75", a 1-D result
  - reducing voltage "by 3-fold, from 100 kV to 35 kV ... increase capacitor lifetime from ≈10^5 shots to ≈10^9 shots"
  - It also says the AMPS demonstration system is designed for "at least 1 shot per day". A plant needs 0.1-10 Hz.
- **CFS_VA.** Confirmed (table above).
- **ARC1.** Confirmed (table above).
- **ARPAE17.** Confirmed. The page itself calls the $/W figure a conditional extrapolation.
- **WOODRUFF26.** The numbers are confirmed but mislabelled:
  - The paper has a single author (Simon Woodruff), not "et al.".
  - The 1290 MW / 636.75 MWe / 2173 M$ case is a generic Section 8 worked example. The paper does not call it ARC-class.
  - The paper states no cost-year basis.
- **SUPCON25** (Energy Daily, 2025-10-09).
  - Confirms street price "15 to 30 dollars per meter", "toward 50 dollars per kA m short term" and "10 to 20 dollars per kA m longer term".
  - The conversion to 35-70 $/kA·m at 20 K / 20 T is the track's own. It should be tagged [N], not [X].
- **KRF** (ANS Nuclear News, 2026-06-10). Xcimer "targets laser costs under $100 per joule". The article describes an e-beam pumped gas laser and does not say "KrF" explicitly.

## 5. Independent recompute of the decisive numbers (`review/recompute.py`, stdlib only, does not import the track's code)

The script uses only the formulas and inputs stated in the README.

**Baseline unit (H_rel = 1.3).**
- R0 2.8209 m, B0 8.19 T, P_fus 206.2 MW, P_gross 112.3 MWe.
- With a cryoplant of 0 / 3.7 / 10 MWe: Q_eng 1.90 / 1.79 / 1.63 and P_net 53 / 50 / 43 MWe.
- The track's own JSON agrees: its "N50" unit sits at R0 2.8246 m with Q_eng 1.791. The "Q1" and "N50" units of the capped baseline are the same machine.
- The true Q_eng = 1 crossing, with no H cap, is at R0 about 2.26 m (my own ledger, needing H_rel 2.04; the track gives 2.20 m with H_rel 2.17, the gap is the cryo and house-load detail). Either way it is far below the 2.82 m unit.

**Mirror at 5 MV (p_f 7.315 MW/m, P_in 1.436 MW/m).**
- Q_eng = 1 at L 6.29 m; README 6.3 m.
- 50 MWe net at L 36.85 m, P_fus 270 MW, Q_eng 1.563; README 36.9 m and 1.5625.
- Island by hand at central prices: solenoid 547 M$, throat coils 101 M$, 5 MV supply 49 M$.

**Ratios to the baseline.**

| Comparison | Central | Anchored |
|---|---|---|
| Mirror N50 / baseline N50 | 2211/3378 = 0.655 | 1378/1474 = 0.934 |
| Mirror Q1 / baseline "Q1" | 0.268 | 0.444 |

The Q1 ratio sets a 0 MWe-net unit against a 50 MWe-net unit.

**Sensitivity of the anchored N50 margin** (`review/sensitivity_n50.py`). This is not independent: it calls the track's `mirror_r2`. The track's tornado covers only the Q1 point, so I tested the N50 point myself. Each row sets one mirror-only input to the end of its own stated range:

| Input change | Anchored ratio |
|---|---|
| k_hv 5 | 0.955 |
| k_throat 4 | 0.944 |
| c_insul 50 | 0.965 |
| P_cryo 3 | 0.964 |
| M 1.05 | 0.959 |
| **eta_in 0.8** | **1.027** |
| All of the above together | 1.163 |

In the central world the same set of changes together gives 0.831.

## Verdict by verdict

| README verdict | Holds? | Why |
|---|---|---|
| Fixed floor about 370-414 M$ at zero fusion power | **holds** | reproduced; account split is plausible |
| No real Q_eng = 1 unit below about 0.65 B$ | **holds** | reproduced |
| "Measured at the Q_eng = 1 point every survivor ... is cheaper than the H <= 1.3 tokamak" | **does not hold as worded** | the baseline's "Q1" unit has Q_eng 1.79 and about 50 MWe net. The README's "Q_eng = 1 at R0 = 2.82 m" is wrong. The comparison is unequal-output, and for QI and D-He3 it rests on zero-cost-island floors |
| Measured at 50 MWe net, only the 5 MV mirror beats the baseline in both worlds (0.65; 0.93) | **holds at central inputs, fragile in the anchored world** | reproduced. One mirror input at its range end (eta_in 0.8) gives 1.03 anchored |
| Mirror killed at V <= 3 MV in the sibling track; no 50 MWe unit within 120 m at 3 MV | **holds** | reproduced; omitted loss channels are about 1 % of drive |
| SFS survives (weak), LiquidLine, MagFuse, UV-FI survive; SteadyMag killed | **hold** | Q_eng values and threshold logic reproduce; SteadyMag's kill is on a knife edge but also fails on cost |
| QI and D-He3 survive as lower bounds | **hold as lower bounds only** | not evidence of being cheaper than the baseline |
| No concept is promoted | **holds** | and is reinforced: the only N50 win is thin in the anchored world |

## What the track should change (for its builder)

1. Relabel the capped baseline's Q1 unit as "smallest H-feasible unit (Q_eng 1.79, about 50 MWe net)". Either drop the Q1 ratios against it or mark them as unequal-output.
2. Add the N50 point to the tornado. That would show eta_in and the HV-supply inputs can flip the anchored mirror ratio.
3. Fix the WOODRUFF26 label (single author, generic worked example). Tag the SUPCON25 $/kA·m conversion [N].
4. State the per-concept construction times, or use a common one.
