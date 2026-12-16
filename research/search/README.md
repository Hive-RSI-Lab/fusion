# Brute-force concept search

One harness scores any fusion machine (the built families and invented hybrids) on the same
cycle-averaged whole-plant ledger, `reactor/plant.py`, and sweeps very many of them.

Status: **reviewed** by six skeptics who did not build it (`REVIEW.md`, five rounds, A to F; every
run after a bug fix got its own reviewer). The latest run, `full8`, was reviewed by F. No solid
design beats the tokamak baseline; every row above it is speculative and was refuted or left
speculative. The baseline's lead over the stellarator holds as run but depends on two shared
assumptions (Known limits).

```
cd research
python3 -m search validate            # published machines against the models
python3 -m search calibrate           # ARC machines against reactor/plant.py
python3 -m search families            # every family and hybrid with its parameters
python3 -m search score tokamak R0=4 B0=11   # one design, full record
heavy timeout 3600 python3 -m search sweep -n 20000   # LHS + differential evolution
python3 -m search report              # results/RESULTS.md, ranked.csv, small.csv, pareto.csv, families.csv
python3 -m unittest search.tests.test_validation search.tests.test_ledger search.tests.test_calibration search.tests.test_sweep
```

Needs only python3 and numpy.

## How a machine is put together

A machine is a composition of parts. A **family** (`families/*.py`) is the confinement part: it
maps a flat parameter dict to a `ledger.Design` (fusion power, heating, driver, magnets, coils,
pulse cycle, blanket, energy recovery, fuel) plus physics numbers. **Modifiers**
(`families/hybrids.py`) bolt further parts onto any family: fuel, direct conversion, hot-ion
operation, spin polarisation, a reflecting wall. **Invented hybrids** (`families/invented/`) come
from the proposal swarm (`INVENT.md`) and may add new parts.

Every reduced-physics formula is a `scaling.Scaling` with a source (`sources.py`), a validity
range and a trust level:

| trust | meaning |
|---|---|
| M | fitted to or checked against measurements (IPB98, ISS04, Bosch-Hale, ...) |
| E | from a published design study, checked here against that study's numbers |
| S | speculative: nothing measured or designed backs it at the point it is used |

A model calls `ctx.use(scaling, value, var=x)` for every scaling it leans on; a variable outside
the scaling's range is flagged, not silently extrapolated. `ctx.margin(name, used/limit)` records
each hard limit (beta, density, field on coil, wall load, exhaust, ...). `machine.score` runs the
model and the ledger and returns one record: Q_eng, P_net, cost, size, feasible (all margins
within limits), the limiting physics, and whether the point is **speculative** (any S scaling or
any range flag). Speculative points are ranked apart and never reported as wins.

## The sweep

`sweep.py`: a Latin hypercube of n points over each family's parameter cube, then differential
evolution per family on five objectives (Q_eng; Q_eng with speculative points barred; cost of
electricity; and, with fusion power capped at 500 MW and speculative points barred, Q_eng and
overnight cost per net MW). Feasibility comes first: a point that breaks a margin, the cap or (for
the solid objectives) rests on a speculative claim scores worse than every allowed point, with a
sloped penalty that leads back into the allowed region. Each objective gets three runs of 64 points
over 200 generations (rand/1/bin, half the moves pulled toward the current best): one seeded from
the hypercube's best, two blind, so a run stuck in a poor basin cannot hold a family's best. The
gain objectives carry a cost term worth about 0.001 in Q_eng, so inputs that do not move Q_eng (a
target or shot price) settle at their cheapest. It
runs in two waves: plain and invented families first, then each modifier hybrid (`tokamak+fuel`,
...), seeded also with its parent's best feasible, best solid and best small points and its
parent's optimum for the same objective, mapped into its own parameters, so a hybrid starts no
worse than its parent. DE writes every allowed point it meets and one in 20 of the rest.
`report.py` turns a run into Pareto fronts
(Q_eng against overnight cost, and against size), a ranked table with each design's limiting
physics, and its least certain assumption, found by pushing every scaling it used one sigma the
unfavourable way (`analysis.py`).

The latest full run (`full8`, results in `results/RESULTS.md`): 44 families and hybrids, 4,000
hypercube points each plus differential evolution, **8,666,240 evaluations in 1,452 s** on 12
cores. No solid design beats the tokamak baseline (Q_eng 4.36); the three rows that count as
beating it (magfi, tokamak+fuel+dc, tokamak+spin) are all speculative, and two more hybrids above it
add nothing to their speculative parent. `REVIEW.md` gives the skeptics' verdicts on them. Every earlier reported run
(`full1`, `full3`, `full5`, `full7`) was reviewed and its bugs fixed before the next; raw records
are kept in `results/raw/`, git-ignored.
Families that only exist as a renamed copy of their base (a modifier whose parameter the base
model never reads) are dropped before the sweep (`hybrids._responds`).

**Q_sci guard.** A design counts as beating the tokamak baseline only if its fusion gain
Q_sci = P_fus / P_heat is at least 1. Below that, a positive Q_eng comes from recovering the
driver's own heat (direct conversion, thermal cycle), not from fusion; such rows are listed as
"not counted".

## Calibration against the plant ledger

The harness scores every family on the assumptions of `reactor/plant.py`: the same house loads,
cryoplant, 300 s dwell with 60 s ramps, and wall-plug efficiency for each heating system (ICRF
0.70, LHCD 0.36, ECRH 0.35, NBI 0.25). `python3 -m search calibrate` puts plant.py's own machines
through it, and `tests/test_calibration.py` fails if either ARC case drifts past 10%:

| machine | plant.py | harness | ratio | if all heating were 0.5 | harness, the family's own heating mix |
|---|---:|---:|---:|---:|---:|
| ARC 2015 | 1.97 | 1.84 | 0.93 | 2.00 | 1.83 |
| ARC V0 | 2.41 | 2.41 | 1.00 | 2.00 | 1.83 |
| pulsed example | 2.60 | 2.60 | 1.00 | 2.25 | 2.60 |

Two things to know before quoting these. The V0 match holds only with V0's own heating mix pinned:
plant.py prices all 38.6 MW of it as ICRF at 0.70. A swept tokamak drives its current with LHCD at
0.36 and scores 1.83 on the same plasma. And a flat 0.5 for all heating puts V0 at 2.00, 17% under
plant.py, so it is not the default; `ETA_HEAT = 0.5` in `ledger.py` switches it on.

## Small machines

Q_eng rewards size, so `results/RESULTS.md` ("Small machines") and `results/small.csv` give each
family's best design at 500 MW of fusion or less, for Q_eng and for overnight cost per net MWe,
solid and speculative apart. `ranked.csv` carries both as columns.

Which families can go small, from `full8` (cycle-average fusion power at or under 500 MW):

- **Solid: only the tokamak and the stellarator make net power under the cap.** The tokamak
  reaches Q_eng 2.99 (156 MW net, 4.4 m, 26 M$ per net MWe; its cheapest design is 20 M$ per net
  MWe at Q_eng 2.4), limited by central-solenoid flux and vertical stability. The stellarator
  reaches 2.21 (129 MW net, 7.1 m, 34 M$ per net MWe; cheapest 25), limited by the coil-to-plasma
  gap. Capping costs the tokamak about 30 % of its Q_eng (4.36 uncapped) and the stellarator
  about 40 % (3.81).
- **No other solid family makes net power at any size the sweep allows**: laser ICF (best
  Q_eng 0.33), mirror (0.22), FRC (0.19), staged Z-pinch, dense plasma focus and IEC (under 0.1).
- **Speculative rows that would go small** if their unvalidated scalings held: the magnetised
  fast-ignition hybrid (Q_eng 4.19 at 2.5 m, 17 M$ per net MWe at its cheapest), direct-drive
  laser ICF (3.39, 26 M$ per net MWe), the tokamak with direct conversion on the divertor (3.38)
  and the tandem mirror (2.64). The only machines under 2 m with Q_eng above 1 are pulsed FRCs
  (1.5 m), which just about break even (3 MW net at best).
- The cheapest solid design that makes net power costs about 2.6 billion dollars overnight (a
  tokamak, 93 MW net; the speculative centrifugal mirror gets 1 MW net for 1.4 billion). Nothing in
  the search makes net electricity at the scale of a machine one person builds.

## Validation

`python3 -m search validate`; each case is a unit test in `tests/test_validation.py`. All within
tolerance on the current code:

| machine | family | quantities checked | model / published |
|---|---|---|---|
| ITER Q=10 | tokamak | P_fus, W, H_req, beta_N, f_GW | 0.86 to 1.03 |
| SPARC V2 | tokamak | P_fus, W, H_req, beta_N, f_GW, P_rad | 0.84 to 1.17 |
| ARC 2015 | tokamak | P_fus, H_req, beta_N, f_GW, f_bs, P_aux | 0.90 to 1.10 |
| W7-X 20241204.072 | stellarator | tau_E (ISS04), f_ren | 0.98, 1.02 |
| GDT with ECRH | mirror | mean electron energy | 1.21 |
| MINIMARS | tandem mirror | central-cell P_fus | 0.64 |
| MCTrans++ reactor point | centrifugal | Te, Ti, Mach, beta, P_in, Q_sci, P_alpha | 0.77 to 1.08 |
| C-2W | FRC | stored energy, NBI power | 1.07, 1.03 |
| FuZE 200 kA | sheared-flow Z-pinch | T, D-D neutron yield | 1.47, 0.99 |
| PF-1000, FN-II | dense plasma focus | D-D neutron yield | 1.82, 0.89 |
| NIF N221204, NIF April 2025 | laser ICF | yield, wall-plug laser energy | 0.98 to 1.00 |
| MagLIF on Z (2014) | MagLIF | D-D neutrons | 1.00 |
| HOMER | gridded IEC | neutron rate, neutrons per watt | 1.00, 1.01 |

How much each check proves differs, and the weak ones are named here:

- **Inputs, not predictions.** NIF and MagLIF take the target gain or yield as an input, so their
  yield rows are bookkeeping; only the wall-plug laser energy is a real check. HOMER's rate law
  is set from the same shot it is checked on.
- **Calibrated on the data they check.** The C-2W, FuZE and dense plasma focus models were fitted
  to the published points they are tested against. They show the code reproduces its inputs, not
  that the model extrapolates. The focus yield law keeps rising above about 2 MA, where measured
  yields level off.
- **Real tests.** ITER, SPARC and ARC check the model against each design team's own analysis
  (they are designs, not measurements); W7-X checks ISS04 against a 2024 shot outside its 2004
  fit set; GDT is a measurement; MINIMARS and MCTrans++ are other codes' reactor points.

## Known limits

- Costs: the ledger is anchored on the ARC cost model; for other geometries it scales by surface
  and volume, and a tungsten divertor is charged for every geometry, including ones without a
  divertor (`ledger.py`, the `m_div` lines), which slightly penalises open and pulsed systems.
  The FRC, pinch and focus families' own driver costs are unsourced estimates.
- Some sources in the FRC, pinch and focus modules were written by agents and not each opened and
  checked; the scalings that matter most are marked S or carry wide sigmas.
- The invented families (`INVENT.md`) use S scalings throughout, so none of their points can be
  solid.
- No tritium breeding check in most families; only the invented small spherical tokamak
  computes a TBR. The He-3 supply and its cost are not modelled for D-He3.
- Exhaust: the tokamak limit is ARC's design value, P_sep/R = 32 MW/m, already about 3x the highest
  detached value shown; the stellarator, stellamak, liquid-wall stellarator and linked mirror
  borrow the same limit, with no stellarator divertor design behind it.
- No first-wall radiation heat-flux check; only neutron wall load is checked, so open and FRC
  designs with heavy bremsstrahlung or synchrotron pass unchecked.
- Site load floor of 8 MW is LAB judgment (EU-DEMO's 70.6 MW scaled to a 3 m plant).
- The ranked and small tables show, for each family, the cheapest point within 1 % of its best
  Q_eng. Cost is a tie-break there, not an objective; the cost columns of `small.csv` and the
  Pareto front are where cost is optimised.
- H-mode access: the tokamak models (and every family built on them: the small spherical
  tokamak, the tokamak hybrids) refuse a point whose separatrix power is below the Martin-2008
  L-H threshold, scaled by 2/A for the fuel mix. The margin sits at the threshold itself; ITER
  plans for about 1.2 to 1.5 times it, and at 1.2 the solid baseline would be barely allowed.
- Q_eng rewards size: fixed loads spread over a bigger plant, so a 20-30 GW design can outscore a
  2.6 GW one. The plant's fixed loads and conversion losses set an asymptote of about 6, so most
  of the gain above 4 is size, not physics. Read P_fus beside Q_eng in `ranked.csv`, or use the
  500 MW view (`small.csv`).
- Most validity ranges are flags, not limits: an out-of-range point is scored and labelled
  speculative. Three are hard limits because a family rode past them: the tokamak major radius
  stops at 8.5 m (IPB98's database edge), the magnetised fast-ignition heating efficiency at 0.10
  (the assembly scaling's edge), and a pulsed shot at 400 MJ (no published chamber takes more;
  HYLIFE-II is designed for 350). The heating-efficiency limit is a parameter bound, not a margin
  the solver reports. The 8.5 m cap covers the tokamak and its hybrids only; the stellamak runs to
  12 m and the hot-ion tokamak to 9 m, all flagged speculative (round-5 reviewer).
- The tokamak hybrids above the baseline get there through IPB98 extrapolation (plasma current
  27-51 MA, H 1.13-1.2, R0 near 8.4 m). Held inside IPB98's range, direct conversion on the
  divertor keeps +0.26 in Q_eng; spin adds +0.02, the speculative hot-ion row is the plain
  tokamak design (T_i/T_e 1.0) and the mirror wall loses 0.15 (round-5 reviewer).
- **The tokamak's lead over the stellarator is conditional.** Re-optimised by the round-5
  reviewer: as run, 4.37 against 3.77; every heating system at 0.5, 4.15 against 4.05; exhaust
  limit P_sep/R = 17 MW/m for both, 3.55 against 3.49; that limit plus a neutron wall limit of
  2.5 MW/m2 and heating at 0.5, the stellarator leads, 3.68 against 3.42. The lead comes from ICRF
  at 0.70 against ECRH at 0.35 and from the shared ARC divertor limit; an L-H margin of 1.2 (4.31)
  or 10 % helium ash (4.35) barely moves it. One-sigma pushes with the design re-optimised leave
  the tokamak at 4.31-4.46 and the stellarator at 3.70-3.77; the ranked table's 1σ column pushes
  the fixed design instead, so its "infeasible" overstates how fragile a row is.
- The magnetised fast-ignition family sits at the chamber limits (400 MJ shots at 6 Hz,
  2,400 MW). Within its own model its lead is robust (5.09; 4.26 with every target scaling pushed
  one sigma; 4.65 with heating efficiency at most 0.06) and comes from carrying no magnets,
  cryoplant or heating; it stays speculative because the model itself is unvalidated.
- The magnetised fast-ignition family's target gain is not capped by the published fast-ignition
  gain curves; inside every hard limit its best rows reach target gains of several hundred,
  above those curves. Its rows are speculative.
- Heating wall-plug: plant.py prices each heating system at its own efficiency, and so does the
  harness. With every heating system at plant.py's flat 0.5, the solid baseline reads lower;
  `results/RESULTS.md` prints both numbers.
- Convergence: the small direct-drive laser ICF row was under-converged in `full7` (a local search
  lifted it about 3 %); every other row checked was within 0.5 %. `full8` runs three evolution
  runs per objective instead of two.
- The linked mirror's temperature solve leaves out synchrotron; its final power balance and
  required renormalisation factor include it.
- Helium ash is fixed at 5 % of the fuel density in the tokamak, stellarator and tandem. A helium
  confinement time five times the energy confinement time gives nearer 10 %; at 10 % the solid
  tokamak baseline point drops by about 0.2 in Q_eng and turns speculative (round-3 reviewer).
- The Greenwald limit is checked on volume-average density, about 10 % looser than the usual
  line-average form.
- The gridded IEC has no wall-load margin; no IEC design makes net power, so no claim rests on it.
- Heating systems differ by family: the pulsed tokamak heats with ICRF (wall-plug 0.70), the
  stellarator with ECRH (0.35). At one wall-plug of 0.5 for both, the small tokamak reads about 0.1
  lower and the small stellarator about 0.1 higher, so part of the gap between them is this choice.
- The magnetised fast-ignition family's (1 + 2B/30) coupling bonus from the seed field is an
  unvalidated S scaling; its rows are speculative for it among other reasons.
- The 500 MW cap is on cycle-average fusion power for every family, so a pulsed tokamak's flat-top
  power can run above 500 MW: the small tokamak's is 609 MW at duty 0.74. Capping flat-top power
  instead gives Q_eng 2.73 and 33 M$ per net MWe (against 2.98 and 26); the stellarator, which
  runs steady, is unchanged (round-5 reviewer).
- Q_eng above 1 is needed to make a plant but not enough. In the small table, MagLIF (Q_eng 1.30,
  4.5 MW net) and the pulsed FRC with spin and direct conversion (1.02, 2.5 MW net) sit under the
  cap only because a single driver limits them (MagLIF: 400 MJ at 0.1 Hz is 40 MW of fusion);
  neither is a power plant.
- The skeptic pass on the top designs is in `REVIEW.md`.
