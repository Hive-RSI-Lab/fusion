# Skeptic review of the concept search

LAB.md keeps a result *unreviewed* until someone who did not build it has checked it. Here the
reviewers were fresh Opus agents that had not built the families. Each one got the ranked rows, the
code and the ledger, and was told to refute each row. A reviewer rescored every row from its stored
parameters with the harness's own scorer, then removed or corrected each assumption the row leans
on and scored it again. The reviewers did not edit the repository. Their findings were fixed by the
builder, and the sweep was rerun.

| round | run | evaluations | tokamak baseline (solid) | speculative rows above it | solid rows above it | reviewers |
|---|---|---:|---:|---:|---:|---|
| 1 | `full1` | 532,040 | Q_eng 4.28 | 16 | 0 | A (invented hybrids and pulsed +dc), B (tokamak and stellarator rows) |
| 2 | `full3` | 498,080 | Q_eng 4.15 | 5 | 0 | C (the top 10 by Q_eng) |
| after 2 | `full4` | 498,080 | Q_eng 4.155 | 6 (all in families C reviewed) | 0 | none new; see the last section |
| 3 | `full5` | 712,800 | Q_eng 3.80 as stored (4.37 re-optimised by D) | 10 | 0 | D (top rows and the best small row per family) |
| 4 | `full7` | 5,836,160 | Q_eng 4.370 | 5 | 0 | E (the same rows on `full7`) |
| 5 | `full8` | 8,666,240 | Q_eng 4.36 | 3 counted (5 before F's parent check) | 0 | F (top rows and the best small row per family on `full8`) |

No solid design beat the tokamak baseline in any run. Every row above it is speculative.

## Round 1: `full1`

### Verdicts

"Corrected" is the reviewer's own rescore with the faulty assumption removed or held to its data.

| design | stored Q_eng | verdict | corrected Q_eng | main reason |
|---|---:|---|---|---|
| inv_aneutronic_frc_twdec | 10.4 | REFUTED | ~0.35 (1.5 to 2.3 at f_tau 30) | needed confinement 300x the Slough FRC fit, whose data reach ~3x; electron surplus credited to direct conversion |
| inv_endplug_linked_mirror | ~5.6 | SPECULATIVE | ~5.6 if ISS04 holds | no burn if bumpy-torus 1/ν transport applies to the linked mirror |
| inv_assist_magfi | 5.62 | SPECULATIVE | ~4.8 at fast-ignition gain 300, ~3.8 at 150 | rests on the fast-ignition coupling and short-pulse laser, both S |
| inv_wildcard_liquid_stell | 4.99 | REFUTED | ~4.0 | ISS04 renormalisation past its data, no exhaust limit |
| laser_icf+dc | 4.92 | REFUTED | ~4.0 direct, ~3.0 indirect drive | a venetian-blind converter was attached to a spherical chamber |
| mtf+dc | 4.86 | REFUTED | ~2.4 | the same converter bug, plus liner and field energy not booked |
| inv_wildcard_bs_stellamak | 4.56 | REFUTED | ~4.3 | confinement H up to 1.6 allowed, past the data |
| tokamak (solid baseline) | 4.28 | SPECULATIVE | 3.48 | P_sep/R 44 MW/m against a 50 MW/m code limit; ARC designs to 32, EU-DEMO 17, demonstrated detached ~10 |
| stellarator+hotion (solid) | ~4.3 | REFUTED | 2.93 (speculative) | Ti/Te 1.15 is impossible: ion-electron transfer exceeded the whole alpha power |
| tokamak+fuel+dc | 5.53 | SPECULATIVE | 4.80 (about 4.5 detached) | converter credited with radiated power, 3x what crosses the separatrix |
| tokamak+fuel | ~4.6 | SPECULATIVE | n/a | H98 1.39 and Ip 29 MA, both outside IPB98; fuel chose D-T, so it is the tokamak |
| tokamak+spin | 4.58 | SPECULATIVE | 4.48 at a 1.3x boost, infeasible without spin | the flat 1.5x spin boost needs 100% polarisation of D and T that survives in the plasma |
| tokamak+hotion | ~4.6 | SPECULATIVE | 4.46 at Ti/Te 1.2 | Ti/Te 1.72 not supported by the ion power balance |
| tokamak (speculative) | ~4.6 | SPECULATIVE | n/a | H98 1.41 and Ip 26 MA, flagged |
| stellarator+spin | ~4.3 | SPECULATIVE | 3.93 without spin | spin carries the whole gain; P_fus 18.7 GW, far outside ISS04 |
| tokamak+fuel+mirrorwall | ~4.5 | SPECULATIVE | infeasible at wall reflectivity 0.6 to 0.8 | needs Rw 0.9 on a neutron-damaged first wall |
| stellarator+fuel | ~4.3 | SPECULATIVE | 3.83 at a 1% heating floor | above the baseline only on the stellarator's lower heating floor |
| stellarator+hotion (speculative) | ~4.3 | REFUTED | 3.98 at most | Ti/Te 1.83 impossible by the ion power balance |
| stellarator (speculative) | ~4.3 | SPECULATIVE | 3.82 at a 1% heating floor | same heating-floor effect; R0 17 m, outside ISS04 |

Values marked ~ are rounded from the round-1 table; the reviewers' own rescores are exact.

### Code issues the reviewers found, and what was done

| # | issue | fix in round 2 |
|---|---|---|
| A1 | Direct conversion was attached to closed spherical chambers (laser ICF, MTF) with no S flag | dc runs only on open-field-line exhaust; pulsed families lost their +dc combos; dc on a sphere is S |
| A2 | The fixed site load scaled as R², so a small pulsed plant carried ~1 MW of overhead; direct-converted power escaped the variable site load | site load floor of 8 MW; the variable load covers thermal plus direct-converted power |
| A3 | No exhaust limit outside the tokamak | P_sep/R limit added to the stellarator, the liquid-wall stellarator, the stellamak and the linked mirror |
| A4 | Confinement margins allowed 1.6x ISS04 or H 1.6, past the data (~1.15 to 1.2) | confinement margins end at 1.2x the scaling |
| A5 | Chamber clearing used a fixed 6 Hz cap whatever the yield per shot | clearing is flagged above 400 MJ per shot |
| A6 | Pulsed driver heat recovery was netted into Q_sci (MTF showed 89 against a physical 8.8) | Q_sci uses the power that actually enters the plasma; MTF books its field energy |
| A7 | No first-wall radiation heat-flux check on open and FRC systems | not fixed; listed in the README's known limits |
| B1 | The divertor converter was fed the whole alpha plus heating power, including radiation that lands on the first wall | converter input capped at its share of P_sep |
| B2 | The spin, wall and dc add-ons did not pass their effect through the scaling hook, so the 1-sigma test could not see them | each add-on's effect now goes through `ctx.use`, so the push reaches it |
| B3 | Hot-ion mode had no ion-electron equilibration check in the tokamak and stellarator | an ion power balance margin (`ion_heating_balance`) was added to both |
| B4 | The stellarator had no exhaust limit | as A3, with the ARC limit borrowed |
| B5 | The tokamak exhaust limit of 50 MW/m was above every reference design | lowered to ARC's 32 MW/m; tungsten seeding `c_W` is now a swept parameter |
| B6 | Heating floors differed (tokamak 1%, stellarator 0.5% of P_fus), which alone lifted four stellarator rows past the baseline | both floors 1% |
| B7 | No tritium breeding check in the tokamak and stellarator | not fixed; listed in the README's known limits |
| B8 | The fuel add-on at D-T duplicates the base family, and the stored reasons were cut to three | the report counts tokamak+fuel at D-T as a tokamak; reasons are kept whole |

The FRC model also gave the electron surplus at the end plates to the direct converter. Reviewer A
showed that this heat arrives as heat, not as an ion stream, so it now goes to the thermal cycle. The
confinement multiplier `f_tau` is now swept from 0.3 to 30 rather than 300, and is flagged above the
data's ~3.

### What the fixes changed

`full1` to `full3`: the tokamak baseline fell from 4.28 to 4.15 under the 32 MW/m exhaust limit,
and the rows above it went from 16 to 5. frc_twdec fell from 10.4 to 1.85, mtf from ~4.9 (with
dc) to 3.0, and the stellarator rows from ~4.3 to 1.9 to 2.7.

## Round 2: `full3`

Reviewer C took the ten best rows by Q_eng from `full3`: the five speculative rows above the
baseline, the solid baseline, and the next four.

### Verdicts

"As scored" is the `full3` value. "Corrected" is C's re-optimisation (differential evolution seeded
with the row's point) with the named assumption removed or corrected, 2–3 seeds, infeasible points
rejected.

| # | family | class | Q_eng as scored | corrected Q_eng | verdict | why |
|---|---|---|---:|---|---|---|
| 1 | inv_assist_magfi | speculative | 5.64 | 4.74 (target gain capped at a HiPER-class level, $G \le 100\,(E_d/0.25\ \mathrm{MJ})^{0.4}$) | SPECULATIVE | Gain 870 on a 3.6 GJ shot, far past any data. It stays high only through the ledger ceiling (~6.3 for D-T FLiBe) and a 20 GW plant; capping yield at 400 MJ gives 5.03. |
| 2 | inv_endplug_linked_mirror | speculative | 4.70 | 4.23 (f_ren 0.6); none feasible at f_ren 0.5 | REFUTED | The mirror cells make 0.03% of the fusion power: it is a racetrack stellarator at 10.2 T needing f_ren 1.11 (W7-X class). |
| 3 | inv_wildcard_liquid_stell | speculative | 4.63 | 3.67 (n ≤ 3e20); 4.02 (Sudo limit as is) | REFUTED | Runs at n 5.6e20, 2.2× past the ISS04 database, with 98% of the input power radiated. |
| 4 | tokamak+spin | speculative | 4.45 | 4.03 (IPB98 kept in range, spin kept) | REFUTED | The gain comes from Ip 27.5 MA and H 1.15, outside IPB98. Spin is worth ~0.1 because the divertor limit binds. |
| 5 | tokamak+fuel+dc | speculative | 4.37 | 4.23 (dc off); 4.155 (IPB98 in range) | REFUTED | The edge is direct conversion on a divertor that must run detached at a few eV: nothing is left to convert. |
| 6 | tokamak+fuel | speculative | 4.20 | 4.155 (Ip ≤ 20, H ≤ 1.05) | REFUTED | Still D-T: the plain tokamak at Ip 30 MA plus search noise. |
| 7 | tokamak (baseline) | solid | 4.15 | 3.21 (P_sep/R 17, EU-DEMO) | HOLDS (internally) | Inside the IPB98 range (Ip 19.3, H 0.98). Optimistic on divertor load and dwell; see below. |
| 8 | tandem | speculative | 4.15 | 3.26 (plug power ×2); 2.69 (×3); 3.69 (dc off) | REFUTED | Already just under the baseline; the plug-power scaling is a MINIMARS paper figure the code marks ±3×. |
| 9 | inv_wildcard_bs_stellamak | speculative | 4.11 | 4.15 (pure ISS04, f_ren ≤ 1.2) | HOLDS | No gain over the baseline either way. |
| 10 | tokamak | speculative | 4.07 | 4.07 (Ip ≤ 20, H ≤ 1.05) | HOLDS | Optimiser noise; capping H at 1.05 costs nothing. |

Net: no family credibly beats 4.15. Only `inv_assist_magfi` stays above it after its main
correction, and that rests on unbuilt drivers and a gain and yield far beyond any data.

### Is 4.15 a fair baseline?

As an internal yardstick, yes: the same ledger and limits as every other family, with confinement
inside the scaling's range (R0 7.56 m, A 3.70, B0 11.9 T, Ip 19.3 MA, H 0.98, P_fus 2.63 GW, P_sep/R
29.8 against a 32 MW/m cap). It is not comparable with ARC's published ~3–4:

- **Size.** At ARC's geometry this model makes ~300 MW of fusion, needs H98 2.2–2.9 (infeasible), and
  scores Q_eng 1.1–2.1. The 4.15 comes largely from fixed loads spread over a big plant.
- **Optimistic choices.** P_sep/R 17 MW/m (EU-DEMO) gives 3.21; a 600 s dwell instead of 60 s gives
  3.83. ARC's 2026 blanket multiplication (1.11) and thermal efficiency (0.42) give 4.04 and 4.36.
- The same limits apply to every toroidal family, so the ranking mostly holds, but absolute values
  are roughly 0.4–0.9 high.
- C's hand Martin-2008 estimate puts the baseline at P_loss/P_LH 0.93 in D (~1.15 with the D-T
  isotope allowance); +fuel and +fuel+dc sit at 0.68–0.72, below threshold, yet are scored with an
  H-mode scaling. The tokamak models have no L-H check (a Known limit in the README).

### Code bugs C confirmed, and the fixes

| # | bug | fix |
|---|---|---|
| C1 | `families/mirror.py`: direct conversion on the mirror, tandem and centrifugal families never went through `dc_open`, so its efficiency sat at the ledger default 0.6, outside the sensitivity runs and the speculative check (tandem with `dc_open` ×0 still scored 4.148). The tandem also sent unconfined 3.5 MeV alphas to the converter. | `_dc()` now takes the efficiency through `ctx.use(S_DC_OPEN, …)` whenever f_dc > 0. Escaping alphas are left out of the converter's input in the mirror, tandem and `inv_endplug_cf_tandem` (a ~100 kV converter cannot stop them). Tandem: 4.148 → 4.08, and 3.63 with `dc_open` ×0. |
| C2 | `families/invented/endplug.py` (`model_linked`): the confinement multiplier reached only the reported tau; the temperature solve and the f_req margin used the bare ISS04 value, so pushing its least certain scaling changed nothing. | The multiplier on `iss04` and `inv_endplug_link_iss04` now scales the power balance, and f_req is measured against the multiplied tau. At the `full3` point, ×0.5 or ×0.8 leaves no power balance. Not fixed: the temperature solve still leaves out synchrotron, which the final balance includes, so f_req is computed from the full balance. |
| C3 | `sweep.py`: the search under-converged by ~0.3 in Q_eng. Unseeded, tokamak+fuel found 2.7 where the baseline point inside its space gives 4.155; the solid tokamak+fuel and +hotion rows were 3.885 and 3.917. | DE now runs in two waves. Plain and invented families go first; each hybrid is then seeded with its parent's best feasible and best solid point from all of the parent's DE runs, mapped into its own space (modifier knobs at the low end). The solid tokamak+fuel and +hotion rows now reach 4.155. |

C's design notes, not fixed: the stellamak's tokamak-confinement share uses the 23 MA equivalent
current rather than the real ~4.6 MA (pure ISS04 gives the same answer); validity limits are flags,
not hard limits (enforcing Ip ≤ 20 MA and H ≤ 1.05 removes every tokamak-hybrid gain); and Q_eng
rewards size (magfi 20 GW, liquid_stell 33 GW, tandem 13 GW of fusion against 2.6 GW for the
baseline), so the ranked table now carries P_fus next to Q_eng.

## After round 2: `full4`

`full4` reran the same 44 families and 498,080 evaluations with the C fixes (77 s). The solid
baseline is unchanged at 4.155, and no solid row beats it. Every speculative row above it belongs to
a family C reviewed, and leans on the assumption C refuted:

| family | Q_eng (`full4`) | what it leans on |
|---|---:|---|
| inv_assist_magfi | 5.64 | two S scalings; heating efficiency 0.114 outside its range; 3.6 GJ yield past the 400 MJ clearing range |
| inv_endplug_linked_mirror | 4.70 | three S scalings; ISS04 at B 10.2 T, outside 0.5–6 T |
| inv_wildcard_liquid_stell | 4.63 | three S scalings; ISS04 outside its range in a, B and n |
| tokamak+fuel+dc | 4.46 | divertor direct conversion (S); Ip 31 MA |
| tokamak+fuel (D-T; the report counts it as a tokamak, so it is not among the 6) | 4.43 | Ip 43 MA, outside IPB98 |
| tokamak+hotion | 4.37 | Ip 24 MA, H 1.15 |
| tokamak+spin | 4.34 | spin polarisation (S); Ip 32 MA |

The tokamak-hybrid speculative values went up from `full3` (4.20–4.45) because the seeded search
pushes further past Ip 20 MA. C's corrected values hold: inside the IPB98 range each returns to the
4.155 baseline point. Tandem fell to 4.02 after the C1 fix.

## Round 3: `full5`

Reviewer D, a fresh Opus agent, reviewed `full5` (712,800 evaluations), the first run with the 500 MW
view and the calibrated ledger. It covered the top rows and the best small row of every family that
claims net power. D rescored all 58 ranked rows and all 83 small rows exactly. It then re-optimised
each row with its own longer differential evolution, with each correction applied.

### What D found

- **D1, under-converged.** With the same scorer, D's search found a solid tokamak at Q_eng 4.37 where
  `full5` had 3.80, a solid small tokamak at 2.82 where it had 2.17-2.20, and a solid small
  stellarator at 2.19 (25 M$/MWe) where it had 1.01-1.12 (173 M$/MWe or more). The cause was a
  short search (pop 40, 60 generations, one start) with a flat penalty. Fixed: feasibility comes
  first with a sloped penalty, current-to-best moves, pop 64 over 200 generations, two runs per
  objective (one seeded, one blind; three since round 4), and hybrids seeded with their parent's optimum for each
  objective.
- **D2, MTF recovered energy its own model calls lost.** `f_rec` ran to 0.9, but only the 30 % that
  couples to the target can come back. Fixed: `f_rec` is now in [0, coupled share].
- **D3, MTF dwell used the initial liner speed.** A liner turned round by the target's pressure
  spends 3-12 % of r_f/v near peak compression. Fixed: the dwell is 0.1 r_f/v, as an S scaling
  (`mtf_dwell`).
- **D4, uneven heating floors.** Round 1 set 1 % of P_fus for the tokamak and stellarator. Here the
  stellamak and liquid stellarator had 0.5 %, the RFP none, and the linked mirror only an NBI
  minimum. Fixed: a 1 % floor on every magnetic family.
- **D5, two consumable bounds sat below their validity floors.** These were the laser target price
  (0.10 against $0.30) and the MagLIF shot price (10 against $30). Fixed: the bounds now start at the
  floors.
- **D6, the magfi field coupling bonus.** The (1 + 2B/30) factor in `assist.py` is unvalidated, and
  it was the whole margin of the stored small magfi row. It is S and flagged, so it is disclosed
  rather than removed; D's re-optimisation without it still gives 4.0.
- **D7, linked mirror field.** The ledger was given the 4.9 T cell field while the bends run at
  10.8 T, so the magnet cost and cryoplant were sized too low. Fixed: the ledger gets the bend field.
- **D8, the 500 MW cap.** It was on flat-top power for pulsed tokamaks and on cycle-average power
  for rep-rated families. Fixed: it is on cycle-average power for every family.

D confirmed that the ledger matches `reactor/plant.py` term by term at zero difference. That checks
that the copy is faithful, not that the physics is right.

### Verdicts on `full5` (D's corrected values)

| row | stored | D's verdict | corrected |
|---|---:|---|---|
| solid tokamak (baseline) | 3.80 | confirmed solid, not converged | 4.37 |
| inv_assist_magfi | 5.64 | speculative, gain stands | 5.06 with its parameters in range (2.4 GW) |
| inv_endplug_linked_mirror | 4.70 | refuted | 3.81 at a 1 % heating floor |
| inv_wildcard_liquid_stell | 4.63 | refuted | 4.13 at a 1 % floor |
| tokamak+fuel+dc, +hotion, +mirrorwall, +spin | 4.03-4.37 | refuted | all below the 4.37 solid tokamak |
| inv_wildcard_bs_stellamak | 4.11 | refuted | 3.88 at a 1 % floor |
| laser_icf | 4.02 | refuted as direct drive | 3.08 on the indirect gain curve |
| tandem | 4.02 | refuted | 3.77 without its direct converter |

Small rows (500 MW or less): the tokamak (2.82, 31 M$/MWe) and stellarator (2.19, 34 M$/MWe) are
solid and net power, each on thin margin. Speculative but surviving their main correction: magfi
4.2, stellamak 2.7, tandem 2.0-2.5, laser 2.4 (indirect), linked mirror 2.4, liquid stellarator
1.9, RFP 1.5-1.7 (at 18 MA against data to 2.5 MA), MagLIF 1.6. Cannot go small: MTF (no net power
once the dwell is right) and the centrifugal mirror (no net power at 1 MV or less).

D also raised three points it did not run. The helium fraction is fixed at 5 %; at 10 % the
stored baseline point drops from 3.80 to 3.59. The Greenwald limit uses volume-average density, about 10 % looser
than the line-average form. The IEC has no wall-load check. All three are now in the README's known
limits.

`full6` ran the D1 fix before D's other fixes were in, so it is not reported; `full7` has all of them.

## Round 4: `full7`

Reviewer E, a fresh Opus agent that had seen none of rounds 1-3, reviewed `full7` (5,836,160
evaluations, all of D's fixes in). It covered the top rows and the best small row per family. It
rescored them, checked that D's fixes had landed, and removed each row's main assumption to score it
again.

### What E found

- **E1, the tokamak hybrids rode past IPB98's edge.** The hybrids above the 4.37 baseline sat at
  R0 of about 9 m, while IPB98's database ends at 8.5 m. They also ran Ip at 47-53 MA and H98 at
  1.19-1.20. The plain speculative tokamak already scores 4.71 there, and the modifiers themselves
  add between -0.7 % and +2 %. Inside the range, +dc gives 4.63, +spin 4.38, +hotion 4.37 and
  +mirrorwall 4.12. Fixed: R0 now stops at 8.5 m. The report also prints each hybrid's parent
  family at the same class, so a modifier gets credit only for what it adds.
- **E2, no L-H threshold.** IPB98 holds only in H-mode, and nothing checked that the power crossing
  the separatrix stays above the L-H threshold. With Martin 2008 times 0.8 for D-T, the baseline
  sits at P_sep/P_LH of 1.19, the small solid tokamak at 1.12, and the large speculative tokamaks at
  0.85-0.92, below the threshold. Fixed: a hard margin `LH_threshold`, P_LH/P_sep ≤ 1. P_LH is
  Martin 2008 times 2/A_mean for the isotope mix, with the plasma surface 4π² R0 a sqrt((1+κ²)/2).
  It applies to every family that uses the tokamak plasma model.
- **E3, the report kept arbitrary consumable costs.** The ranked and small tables showed the
  highest-Q point found. Inputs that do not move Q_eng, such as the target or shot price, sat
  wherever the search left them. Small laser ICF read 2367 M$ per net MWe, which is 28.7 at the price
  floor. Small MagLIF read 1587 against 115. Fixed in two places. The gain objectives now carry a
  cost term worth about 0.001 in Q_eng, so DE settles free inputs at their cheapest. The report
  then shows the cheapest of the points within 1 % of each family's best Q_eng (first 0.1 %; widened
  after `full8`, where DE's tie-break term alone left the small laser ICF row at about 1,500 M$ per
  net MWe). The baseline and the beats compare each family's best Q_eng, not the shown point's.
- **E4, magfi's limits were only flags.** The 5.73 magfi row had eta_h at 0.12, past the
  assembly scaling's 0.10 edge, and 3770 MJ shots, past the 400 MJ any chamber design takes. Both
  only flagged the row as speculative. With both in range it still scores 4.82, a target gain of
  about 400, above the published fast-ignition gain curves. Fixed: eta_h stops at 0.10, and the
  shot yield is a hard limit (`chamber_yield`, 400 MJ) for every pulsed family. The gain itself is
  disclosed in the README as a known limit, not capped.
- **E5, calibration holds only on pinned inputs.** ARC 2015 and V0 come within 10 % of
  `reactor/plant.py` only with Ip, density, P_aux and the heating mix set to the published values.
  With the family's own heating mix, V0 scores 1.83 (-24 %). With every heating system at plant.py's
  flat 0.5 wall-plug, the baseline would be 4.14. Fixed by disclosure: RESULTS.md now prints the
  baseline at 0.5 beside the per-system value, and each beats row at 0.5 too.
- **E6, one row still under-converged.** E's local search lifted small laser ICF from 3.46 to 3.58.
  Every other row was within 0.5 %. Partly addressed: DE now runs three times per objective instead
  of two (see below).
- **E7, D's fixes landed.** D2-D5, D7 and D8 are in and behave as described. The small solid
  tokamak runs 598 MW at flat top with a duty of 0.835, so it stays under the cap on average.
- **E8, documentation.** The README's latest-run paragraph described `full4`. The CSVs rounded
  parameters to five digits, so a point at its limit could rescore as infeasible. Fixed: the README is
  updated, and parameters are written at full precision.
- **E9, Q_eng above 4 is a size contest.** The plant's fixed loads set an asymptote of about 6 for
  Q_eng. Most of the gain above 4 comes from building bigger, which is why the 500 MW view exists.
  Disclosed in the README.

### Verdicts on `full7`

E found every solid/speculative label right. It confirmed the solid baseline (4.37), the small
solid tokamak (3.01) and the small solid stellarator (2.21). It also upheld these speculative rows as
fair: small magfi, small tokamak+dc and the tandem mirror. It refuted every hybrid lead over the
baseline (E1) and the magfi top row as stored (E4).

The L-H check caused a side effect. A blind DE run on the small solid tokamak now lands in the
steady-state branch (Q_eng about 0.75) in about 3 runs out of 8, while the pulsed optimum near 3.0 is
still allowed. DE therefore runs three times per family and objective in `full8` (one seeded, two
blind), and the convergence test uses three blind runs.

## Round 5: `full8`

Reviewer F, a fresh Opus agent that had seen neither the code nor earlier reviews, checked `full8`
(8,666,240 evaluations, all of E's fixes in): the top rows by Q_eng and the best small row per
family. F rescored every row exactly, confirmed the cost pick on 58 of 58 rows and the calibration
(ARC 2015 0.934, V0 1.000), and re-optimised each family with one assumption changed at a time.

### What F found

- **F1, the tokamak's lead over the stellarator is conditional.** Re-optimised: as run, 4.37
  against 3.77. With every heating system at 0.5, 4.15 against 4.05. With P_sep/R = 17 MW/m for
  both, 3.55 against 3.49. With that, a neutron wall limit of 2.5 MW/m2 and heating at 0.5, the
  stellarator leads, 3.68 against 3.42. An L-H margin of 1.2 gives 4.31 and 10 % helium ash 4.35.
- **F2, the hybrid gains are IPB98 extrapolation.** The hybrids above the baseline run Ip at
  27-51 MA, H at 1.13-1.2 and R0 near 8.4 m. The speculative hot-ion row is the tokamak+fuel design
  (T_i/T_e 1.0). With IPB98 held to its range: +dc 4.63 (+0.26), +spin 4.39 (+0.02), +hotion 4.37
  (0), +mirrorwall 4.22 (-0.15).
- **F3, the 1σ column pushes a fixed design.** A row marked infeasible at 1σ can re-optimise:
  the tokamak gives 4.31-4.46 and the stellarator 3.70-3.77 under the same pushes.
- **F4, the small tokamak's flat-top runs above the cap.** 609 MW at duty 0.74 (677 for the cost
  pick). With the cap on flat-top power: Q_eng 2.73 and 32.6 M$ per net MWe, against 2.98 and
  25.7. The stellarator is unchanged at 2.19 and 34.3.
- **F5, two small rows are not plants.** MagLIF (1.30, 4.5 MW net) and the pulsed FRC with spin and
  direct conversion (1.015, 2.5 MW net) sit under the cap because one driver limits them (MagLIF:
  400 MJ at 0.1 Hz is 40 MW of fusion). With the site floor at 2 MW, MagLIF reaches 1.49.
- **F6, magfi sits at the chamber limits** (400 MJ at 6 Hz, 2,400 MW). Within its own model the
  lead holds: 5.09, 4.26 with every target scaling pushed, 4.65 with eta_h at most 0.06. It leads
  because it carries no magnets, cryoplant or heating.
- **F7, two hard limits are narrower than they read.** eta_h ≤ 0.10 is a parameter bound, not a
  reported margin. The 8.5 m cap covers the tokamak only: the stellamak runs to 12 m (4,178
  feasible points above 8.5, all speculative) and the hot-ion tokamak to 9 m.
- **F8, documentation.** The README status still described two rounds and `full4`.
- **F9, the 0.5-heating value is for the shown design** (4.10), not re-optimised (4.15).
- **F10, solid rows with no net power fill the tables.**

### What was done

F's findings change no stored number, so they were handled in the report and the docs and the sweep
was not rerun:

- The report removes a hybrid from the beats when its best Q_eng does not exceed its parent's at
  the same class ("the modifier adds nothing"), and lists speculative parents above the baseline as
  not counted (the baseline's own machine outside its scalings' ranges). This drops +hotion and
  +mirrorwall (F2).
- The ranked header states that the tokamak's lead depends on the heating efficiencies and the
  divertor limit, and prints the best solid stellarator at 0.5 heating beside the baseline (F1, F9).
- The report says the 1σ column pushes a fixed design (F3), and the small section says Q_eng above
  1 is needed but not enough and that a pulsed tokamak's flat-top runs above the cap (F4, F5).
- The README carries F1, F2, F4, F5, F6 and F7 as known limits, and its status is current (F8).
- Not done: the cap stays on cycle-average power, which round 3 asked for, with F4's flat-top
  numbers disclosed; the R0 cap was not extended to the stellamak and hot-ion tokamak, since their
  rows above 8.5 m are already speculative; F10 is left as is, since the net-power column shows it.

### Verdicts on `full8`

| row | verdict |
|---|---|
| tokamak+fuel, solid baseline 4.36 | HOLDS as run; lead over the stellarator conditional (F1) |
| magfi 5.09 | SPECULATIVE (robust within its unvalidated model) |
| tokamak+fuel+dc 4.71 | SPECULATIVE (+0.26 inside IPB98's range) |
| tokamak+spin 4.69 | REFUTED as a gain (+0.02 inside IPB98's range) |
| tokamak+hotion 4.64 | REFUTED as a gain (the plain tokamak design) |
| mirrorwall 4.57 | REFUTED as a gain (-0.15) |
| small solid tokamak 2.98 | HOLDS (2.73 with a flat-top cap) |
| small solid stellarator 2.21 | HOLDS |
| small magfi, laser ICF, tandem mirror | SPECULATIVE (laser needs target gain 135 against a measured 4.2 or less) |
| centrifugal mirror, cheapest net-positive | SPECULATIVE |
| small MagLIF, pulsed FRC+spin+dc | REFUTED as "can go small" (not plants, F5) |
| no solid design beats the baseline | HOLDS as run, fragile under F1's assumptions |
