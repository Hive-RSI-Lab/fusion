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
