# Brute-force concept search

One harness scores any fusion machine (the built families and invented hybrids) on the same
cycle-averaged whole-plant ledger, `reactor/plant.py`, and sweeps very many of them.

Status: **reviewed** by three skeptics who did not build it (`REVIEW.md`, two rounds). No solid
design beats the tokamak baseline; every row above it is speculative and was refuted or left
speculative. The `full4` run after round 2 was not reviewed again; its rows above the baseline sit
in families round 2 covered and fail for the same reasons.

```
cd research
python3 -m search validate            # published machines against the models
python3 -m search families            # every family and hybrid with its parameters
python3 -m search score tokamak R0=4 B0=11   # one design, full record
heavy timeout 3600 python3 -m search sweep -n 20000   # LHS + differential evolution
python3 -m search report              # results/RESULTS.md, ranked.csv, pareto.csv, families.csv
python3 -m unittest search.tests.test_validation search.tests.test_ledger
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
evolution per family on three objectives (Q_eng; Q_eng with speculative points penalised; cost of
electricity), seeded from the hypercube's best. It runs in two waves: plain and invented families
first, then each modifier hybrid (`tokamak+fuel`, ...), seeded also with its parent's best feasible
and best solid point mapped into its own parameters, so a hybrid starts no worse than its parent. `report.py` turns a run into Pareto fronts
(Q_eng against overnight cost, and against size), a ranked table with each design's limiting
physics, and its least certain assumption, found by pushing every scaling it used one sigma the
unfavourable way (`analysis.py`).

The latest full run (`full4`, results in `results/RESULTS.md`): 44 families and hybrids, 4,000
hypercube points each plus differential evolution, **498,080 evaluations in 77 s** on 8 cores.
No solid design beats the tokamak baseline (Q_eng 4.15); the six rows above it are all
speculative, and `REVIEW.md` gives the skeptics' verdicts on them. The earlier runs `full1`
(532,040 evaluations) and `full3` (498,080) were each reviewed and their bugs fixed before the
next; raw records are kept in `results/raw/`, git-ignored.
Families that only exist as a renamed copy of their base (a modifier whose parameter the base
model never reads) are dropped before the sweep (`hybrids._responds`).

**Q_sci guard.** A design counts as beating the tokamak baseline only if its fusion gain
Q_sci = P_fus / P_heat is at least 1. Below that, a positive Q_eng comes from recovering the
driver's own heat (direct conversion, thermal cycle), not from fusion; such rows are listed as
"not counted".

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
- The differential evolution optimises gain only, so the best solid laser ICF row buys a very
  expensive target (about $9,000 per shot at 15.6 Hz) and shows an absurd overnight cost. Read
  cost from the Pareto front, not the ranked table.
- No L-H threshold check: the tokamak models use H-mode confinement (IPB98) even where the
  power through the edge is below the Martin-2008 threshold (round-2 reviewer: P_loss/P_LH about
  0.7-0.9 for several tokamak rows).
- Q_eng rewards size: fixed loads spread over a bigger plant, so a 20-30 GW design can outscore a
  2.6 GW one. Read P_fus beside Q_eng in `ranked.csv`.
- Validity ranges are flags, not limits: an out-of-range point is scored and labelled
  speculative. Holding IPB98 to its range (Ip <= 20 MA, H <= 1.05) removes every tokamak-hybrid
  gain.
- The linked mirror's temperature solve leaves out synchrotron; its final power balance and
  required renormalisation factor include it.
- The skeptic pass on the top designs is in `REVIEW.md`.
