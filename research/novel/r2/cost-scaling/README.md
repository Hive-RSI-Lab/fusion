# r2 cost-scaling: what is the cheapest unit that reaches $Q_{eng} > 1$?

Track: cost-scaling, round 2, revised after the independent review in `REVIEW.md` (see "Response to review" at the end).

The model is component-level:
- REBCO is priced in \$/kA·m, pulsed power in \$/J by switch class, and lasers in \$/J.
- Power conversion, blanket, buildings and the tritium plant are priced by published account rules.
- It is benchmarked on ARC.

Each r1 survivor gets two numbers:
- **Q1**, the smallest unit with $Q_{eng}\ge1$ (about 0 MWe net), and its overnight cost;
- **N50**, the smallest unit with 50 MWe net.

Both are compared with the scaled ARC-class tokamak baseline. **The N50 comparison is the fair one.** The capped tokamak baseline's smallest unit already makes about 50 MWe net, so a Q1 ratio sets a 0 MWe concept against a 50 MWe tokamak.

Rerun everything with one command from the repo root: `bash research/novel/r2/cost-scaling/run.sh`.
- It takes about 71 s on one core and 50 MB of memory, and needs the costingfe venv (see Install).
- Two reruns give byte-identical results.

Results go to `results/`:
- `cost_scaling.json`, which holds every number below;
- `summary.csv`, `scans.csv`, `tornado.csv` (Q1 tornado), `tornado_n50.csv` (N50 tornado, mirror) and `t_build_check.csv`;
- `digest.txt`.

The mirror length scan (`mirror_length.py`, MCTrans++) is a separate, slower step. Its output is snapshotted in `inputs/r2_mirror_length.csv` and `results/mirror_length.json`; see Install.

## Verdicts

**Headline.**
- **Fixed floor.** Any plant built here carries a fixed floor of about **370-414 M\$**, even at zero fusion power. That floor is buildings, fuel handling, indirects, contingency and I&C. Shrinking the fusion core cannot remove it.
- **Cheapest real $Q_{eng}=1$ unit.** It is the centrifugal mirror at an assumed 5 MV: **0.87 B\$ central, 0.64 B\$ anchored**. Every other real (non-floor) concept needs at least 0.99 B\$ central.
  - The QI and D-He3 floors are lower bounds with a zero-cost island, so they are not counted here.
- **Cheapest 50 MWe unit.** Nothing reaches 50 MWe net for less than about **1.47 B\$**: the anchored tokamak is at 1.47 B\$ and the anchored 5 MV mirror at 1.55 B\$.
- **At equal output (N50), only the 5 MV mirror beats the $H\le1.3$ tokamak, and only in the central cost world.**
  - The ratio is 0.733 central and **1.049 anchored**, so there is no anchored win. That is a change from the pre-review 0.65 / 0.93.
  - In the anchored world the ratio goes below 1 only with one favourable input: $\eta_{th}$ 0.45 (0.889) or $M$ 1.2 (0.950).
  - At 3 MV, the limit the r2 physics track accepts, the mirror is 3.08x the baseline at N50.
- **No concept is promoted.**

Ratios are overnight cost over the $H\le1.3$ tokamak baseline.
- "Central" means REBCO 100 \$/kA·m with coil factor $k_{coil}$ 4.5.
- "Anchored" means 35 \$/kA·m with factor 2. That setting lands nearest the published ARC/CFS figure.
- The **Q1 ratios are unequal-output** (the concept makes about 0 MWe, the baseline 49.5 MWe). They are kept only to show size. The N50 ratio is the decisive one.

| Concept | Verdict | $Q_{eng}$ (conditions) | Smallest $Q_{eng}=1$ unit, overnight central (anchored) | Q1 ratio, unequal-output (central; anchored) | N50 ratio (central; anchored) | Weakest input |
|---|---|---|---|---|---|---|
| Centrifugal mirror, r2 physics, $V\le5$ MV | **survives** | 1.60 max (MCTrans++, $q_{max}$ 10 MW/m², DEC excluded) | 1 module x 5.0 m, 45 MW fusion: 868 M\$ (636) | 0.258; 0.433 | **0.733; 1.049** | Whether a 5 MV drive is credible; then $\eta_{th}$, $\eta_{in}$, $M$ and $q_{max}$ |
| same, $V\le3$ MV (the r2 physics track's limit) | survives here, but killed by the r2 physics track ($Q_p<4$) | 1.12 max | 2 x 11.9 m, 103 MW: 1832 M\$ (1099) | 0.544; 0.748 | 3.079; 3.592 (10 x 19.2 m) | $Q_p\le2.9$ at 3 MV |
| same, r1 inputs ($p_f$ 5, $P_{in}$ 1 MW/m) | survives | 1.53 max | 1 x 8.7 m, 44 MW: 989 M\$ (684) | 0.294; 0.465 | 1.028; 1.304 | $p_f$ (needs $\ge2.50$ MW/m) |
| SFS Z-pinch, long column with field recovery | **survives** (weak) | 1.12 max; needs recovery $r\ge0.661$, yield $\ge10.75$ MJ/m, drive $\le11.41$ MJ/m | L 3.0 m, 2.62 Hz, 35 MJ bank, 98 MW: 1324 M\$ | 0.393; 0.901 | 1.179; 2.700 | Bank shot life (needs $\sim10^9$ shots) and $c_{bank}$ |
| LiquidLine (AMPS-class) | **survives**; one chamber gives at most 14.7 MWe net | 1.24 at the 0.5 Hz cap; needs $f_{2D}\ge0.624$ | 0.161 Hz x 304 MJ, 49 MW: 1628 M\$ | 0.484; 1.108 | none | 2-D yield factor; driver \$/J |
| MagFuse (L = 1 cm) | **survives** at gain $G\ge28.5$ | 1.25 at $G$ 37; 0.79 at $G$ 22 | 0.129 Hz x 400 MJ, 51 MW: 1839 M\$ | 0.546; 1.252 | none | Gain $G$; driver \$/J |
| UV-FI (e-beam-pumped laser, assumed KrF, plus Brillouin ignitor) | **survives**; one chamber gives at most 26.9 MWe net | 1.14 at 10 Hz; needs $\eta_d\ge0.060$, $Y\ge38.9$ MJ, $E_L\le1.32$ MJ | 1.84 Hz x 45.3 MJ, 84 MW: 1253 M\$ | 0.372; 0.853 | none | Laser $\eta_d$ and yield $Y$ |
| SteadyMag IFE | **killed** | 0.999 max (needs $G\ge30.05$ or $\eta_L\ge0.080$) | none; at $G$ 60 the Q1 unit is 4039 M\$ and N50 4478 M\$, above the baseline | none | none (1.33 at $G$ 60) | Target gain |
| QI stellarator (floor) | **survives, lower bound only** | 1.026 at the source's 2385 MW (this ledger, $f_{ren}$ 0.8); 2.12 at $f_{ren}$ 1.0 | at least 1378 M\$ at 556 MW (island at zero cost) | at least 0.409; 0.938 | none (at most 32.3 MWe) | Heating fraction $h$ ($f_{ren}$), $\eta_h$; no size scaling |
| D-He3 spherical tokamak, $T_e\approx T_i$ (floor) | **survives conditionally, lower bound only** | 1.030 at $H$ 2.0 (615 MW); 0.72 at $H$ 1.8 | at least 572 M\$ at 269 MW (island at zero cost) | at least 0.170; 0.389 | none (at most 9.5 MWe) | $H\approx2.0$ needed; He-3 supply |

**Baseline.** The baseline is the ARC-class tokamak, scaled down at a fixed inboard build.
- **Capped at $H\le1.3$.** The smallest unit the cap allows is $R_0$ 2.82 m, $B_0$ 8.19 T, $P_{fus}$ 206 MW.
  - **This is not a $Q_{eng}=1$ unit.** It has $Q_{eng}$ 1.79 and 49.5 MWe net.
  - It costs 3367 M\$ central and 1469 M\$ anchored. The 50 MWe unit is essentially the same machine ($R_0$ 2.82 m, $B_0$ 8.20 T): 3378 / 1474 M\$.
- **Uncapped.** The true $Q_{eng}=1$ crossing is at $R_0$ 2.20 m, $B_0$ 6.25 T, 33 MW, for 1858 M\$ (847 anchored). It needs $H_{rel}$ 2.17, which is not credible.
  - This is the only equal-output Q1 comparison. Its ratio is `Q1_ratio_vs_uncapped` under `vs_baseline` in `results/cost_scaling.json`, and the "Q1 vs uncapped" column in the ratio table below.

## Method

All code is in `cost_model.py`. It imports `reactor/plant.py` unchanged and 1costingfe at a pinned commit.

**Energy ledger.** The same ledger is used for every concept, with the same load categories as `plant.power_ledger`:

$$Q_{eng}=\frac{P_{gross}}{P_{recirc}},\qquad P_{gross}=\eta_{th}\,(P_{th,core}+0.9\,P_{pump}),\qquad P_{pump}=f_{pump}P_{th,core}$$

$$P_{recirc}=P_{drive}+P_{cryo}+P_{pump}+\max(P_{fuel}^{min},\,0.0076P_{fus})+P_{mag}+\max(P_{site}^{min},\,9.6\,(P_{th}/708)^{2/3})+0.0435P_{th}$$

The floors $P_{site}^{min}=5$ MWe and $P_{fuel}^{min}=2$ MWe are [N]. They matter at small size; without them a small plant would get its site load free.

**Concept cores** [N]. Inputs are taken from the r1 write-ups and critiques, or from the r2 sibling tracks.

- **Tokamak.**
  - Fusion power and field scale as
    $$P_{fus}=525\,(R/3.3)^3(B_0/9.2)^4,\qquad B_0=B_{coil}\,\frac{R-a-d_{in}}{R},\qquad a=R/2.92.$$
  - The confinement needed relative to ARC follows from IPB98 at fixed $q_{95}$, $\epsilon$, $\kappa$, $\beta$ and $T$:
    $$H_{rel}=(B_0/9.2)^{-1.14}(R/3.3)^{-0.83}.$$
  - The ledger and island come from `plant.power_ledger` / `plant.cost`, with the REBCO price and coil factor overridden.
- **SFS.**
  - Per pulse, the thermal energy is $E_{th}=YM+(1-r)E_{drv}$ and the recirculated energy is $E_{rec}=E_{drv}/\eta_{ch}-rE_{drv}\eta_{ch}$.
  - The column length is $L=\max(L_{min},\,fL/f_{max})$.
  - The bank is $E_{drv}L/\eta_{ch}$ at $c_{bank}$ \$/J, which includes SiC switches with ring-back.
- **Centrifugal mirror** (revised).
  - The plasma column of total length $L$ is built from $n$ equal modules of length $l=L/n$. Each module has two throat coils, one insulator stack and one end plasma dump pair.
  - Fusion power is $p_f(l)L$. The absorbed drive is $P_{in}(l)L+nP_{CIV+ins}(l)$, and the thermal power is $MP_{fus}+P_{drive}$. The drive draws $P_{drive}/\eta_{in}$ from the grid.
  - Direct energy conversion (DEC) is excluded.
  - Coils cost $3.3\times10^4$ kA·m per metre of central solenoid, plus $2n$ throat coils of $4.5\times10^4$ kA·m times $k_{throat}$.
  - The HV supply costs 167 \$/kW x $k_{hv}$ on wall-plug MW, plus $n\,c_{insul}$ for insulator stacks.
  - The end dumps cost $n\cdot60\,(P_{th}/n/1000)^{0.5}$ M\$.
  - **Cryoplant** (new). It is scaled from `plant.py`'s ARC heat loads by cold surface area $2\pi R_{cold}L+nA_{throat}$, with $R_{cold}=2.2$ m [N] and $A_{throat}=11.3$ m² [N], plus the ARC share of neutron heating on the coils. It is times $k_{cryo}$ (0.5-2 scanned).
  - **r2 physics variant** (`mirror_r2_3MV`, `mirror_r2_5MV`).
    - The Pareto front ($p_f$ vs $Q_p$ at $V\le3$ and $\le5$ MV) of the r2 centrifugal-mirror track's MCTrans++ scan is snapshotted in `inputs/r2_mirror_pareto.csv`. That scan uses bh_O, valid points, the nominal ledger, $\eta_{dc}$ 0.6 and qlim exhaust.
    - `mirror_length.py` reruns MCTrans++ for each Pareto point at 32 lengths from 2 to 120 m. It puts each run through the sibling's own ledger, CIV and insulator code at end heat-flux limits $q_{max}$ = 5 / 10 / 20 MW/m².
    - The cost model reads $p_f(l)$, $P_{in}(l)$ and $P_{CIV+ins}(l)$ from that table (`inputs/r2_mirror_length.csv`), interpolated at the module length $l$. Modules are only allowed up to the longest $l$ that meets $q_{max}$.
    - For each point and each $n$ = 1..12 the solver finds the cheapest Q1 and N50 unit, and the code keeps the cheapest.
    - A scratch check with $n\le16$ gave identical N50 tornado ratios (2.429 / 2.974 central, 2.877 / 3.416 anchored). So $n\le12$ does not bind. That check is a scratch run, not a track result.
  - **Length finding** (from `inputs/r2_mirror_length.csv`).
    - Below the heat-flux limit, MCTrans++ gives per-metre $p_f$ and $P_{in}$ that do not depend on length:
      - 5 MV point "9.055": $p_f$ 9.02-9.06 MW/m, $P_{in}$ 1.950-1.953 MW/m and $Q_p$ 4.62-4.64 at every length from 2 to 18 m.
      - 5 MV point "7.315": $P_{in}$ 1.434-1.436 and $Q_p$ 5.09-5.12 from 2 to 20 m.
      - 3 MV point "4.335": $P_{in}$ 1.519-1.522 and $Q_p$ 2.85 from 2 to 20 m.
    - The parallel (end) loss is set by collisional scattering out of the confining potential, per unit volume, not by transit along $L$. So the 20 m column can be scaled down without optimism.
    - What does grow with $L$ is the end heat flux, because the end area is fixed. For "9.055", $q_{end}$ is 1.07 MW/m² at 2 m, 9.59 at 18 m and 10 at 20 m. At 20 m the qlim exhaust has to expand the flux, and $P_{in}$ jumps to 3.708 MW/m ($Q_p$ 2.44); that is the snapshot label of this point.
    - So long columns are penalised, and the model now does that through $q_{max}$ and modules.
    - The chosen 5 MV units run at $l$ = 5.0 m (Q1) and 16.9 m (N50), both with $Q_p\approx4.62$-4.64. `digest.txt` still prints the 20 m label "$Q_p$ 2.44" to identify the point.
- **Pulsed inertial (LiquidLine, MagFuse).**
  - Per shot, the recirculated energy is $E_{rec}=E_s/\eta_{ch}+E_{aux}$ and the thermal energy is $MY+f_{dh}\eta_{ch}E_s$, with $f_{dh}=0$ (the critic's value).
  - The driver costs $c_{drv}$ \$/J stored. There is also an RTL/target factory and a 3 m spherical chamber.
- **Laser IFE (UV-FI, SteadyMag).**
  - The driver draws $E_L f/\eta_d$, and the laser costs \$/J of $E_L$.
  - SteadyMag also carries a steady 20 T solenoid of $3.4\times10^6$ kA·m.
- **Floors (QI stellarator, D-He3 ST)** (revised). There is no validated size scaling for either, so each gets a lower bound only.
  - The heating power is $P_h=hP_{fus}$ at the source's heating fraction $h$, heating efficiency $\eta_h$, $\eta_{th}$ and $M$. These are held fixed at all sizes.
  - The result is put through this track's ledger, so the house loads are this track's own and are not double-counted with the source's.
  - The fusion island is costed at zero. Size is capped at the source's design point (QI 2385 MW, D-He3 615 MW).
  - QI: $h$ 0.259 at $f_{ren}$ 0.8 (0.083 at 1.0), $\eta_h$ 0.6, $\eta_{th}$ 0.42, D-T.
  - D-He3: $h$ 0.168 at $H$ 2.0 with $T_e=T_i$ (0.096 with $f_{ch}\le0.35$; 0.285 at $H$ 1.8), $\eta_h$ 0.4, $\eta_{th}$ 0.45, no blanket.

**Plant accounts.** All costs are in M\$, 2024-25 US\$. The `plant.py` prices are 2024\$ and costingfe's are 2025\$; mixing them shifts results by under 3 %.

- The fusion island is costed from components: coils at $C_{coil}=\text{kA·m}\times c_{REBCO}\times k_{coil}$, where the default $k_{coil}=3\times1.5$ is the `plant.py` rule (manufacturing x structure). Chambers use ARC areal masses and lean `plant.py` metal prices.
- The rest of the plant follows the 1costingfe rules:
  - CAS21 buildings;
  - CAS22.02-07: heat transfer, cryoplant, radwaste, fuel handling (floor 60 M\$), other reactor plant, I&C (floor 20 M\$);
  - remote handling, at 0.55x for non-toroidal machines;
  - installation;
  - CAS23-26 balance of plant;
  - CAS27 FLiBe;
  - CAS28 digital twin;
  - CAS29 contingency;
  - CAS10, CAS30, CAS40, CAS50.
- Every power-scaled account is sized on gross electric power.
- **Construction time** (revised). A common $T_{build}$ of 6 yr is used for every concept, scanned 4-8 [N]. The CAS30 indirects depend on it. The old per-concept times are kept only as a check (`t_build_check.csv`).

**Solver.** For each concept the code builds a log grid on the size axis, then bisects to the first feasible point with $Q_{eng}\ge1$ (for Q1) or $P_{net}\ge50$ MW (for N50).
- Feasible means within the rep-rate cap, $H_{rel}$ under the cap for the tokamak, or module length within the heat-flux limit for the mirror.

**Sensitivity.**
- Each input has a scanned low/high range, given in `results/cost_scaling.json` under `inputs`.
- The Q1 tornado scans one input at a time for every concept. The new N50 tornado does the same for the 5 MV mirror ratio in both cost worlds, plus two all-adverse combinations.
- Thresholds give the value of each key physics input at which $Q_{eng}=1$ is just reached at maximum size.

## Benchmark

ARC benchmarks are run through the same accounts. The `plant.py` column is `plant.py`'s own `cost()` at the same operating point.

| Case | REBCO \$/kA·m | $P_{net}$ MWe | This model, M\$ | `plant.py`, M\$ | Model / `plant.py` |
|---|---|---|---|---|---|
| ARC 2015 (Sorbom) | 50 | 140 | 3425 | 3509 | 0.98 |
| ARC 2015 | 100 | 140 | 5020 | 4766 | 1.05 |
| ARC 2015 | 200 | 140 | 8211 | 7279 | 1.13 |
| ARC 2026 (repo case) | 50 | 363 | 5467 | 5554 | 0.98 |
| ARC 2026 | 100 | 363 | 8276 | 7767 | 1.07 |
| ARC 2026 | 200 | 363 | 13893 | 12191 | 1.14 |
| 1costingfe `CostModel.forward`, ARC inputs | 50 / 100 / 200 | 270 | 2540 / 3139 / 4339 | n/a | n/a |
| 1costingfe `CostModel.forward`, ARC inputs | 50 / 100 | 636.75 | 3601 / 4200 | n/a | n/a |

Comparison with published figures:

| Published figure | Value | Closest model value | Ratio |
|---|---|---|---|
| CFS ARC, Chesterfield VA, about 400 MW, county official [^CFS_VA] [X] | 2.5-3.0 B\$ | ARC 2026 at REBCO 50, $k_{coil}$ 4.5: 5467 M\$. Anchored (35, 2): 3533 M\$ | 1.8-2.2; 1.18-1.41 |
| Woodruff 2026, generic worked example: 1290 MW fusion, 636.75 MWe [^WOODRUFF26] [X] | 2173 M\$ (3.4 \$/W) | 1costingfe forward with ARC inputs at the same 636.75 MWe: 3601 (REBCO 50) to 4200 M\$ (REBCO 100) | 1.66-1.93 (not like-for-like: generic example vs ARC inputs) |
| Sorbom 2015 Table 11, fabricated core, 2014\$ x CPI [^ARC1] [X] | 7367 M\$ (core only) | `plant.py` "fabricated" basis: core 10,230 M\$ | 1.39 |
| ARPA-E/Bechtel 2017, 2-6 \$/W at 1 GWe, scaled at exponent 0.55 to 150 MWe [^ARPAE17] [X] | 0.70-2.11 B\$ | ARC 2015, REBCO 50, 140 MWe: 3425 M\$ | 1.6-4.9 |
| r2 mirror track's own MCTrans++ results at 20 m [^R2CM] | 9 Pareto points | `mirror_length.py` rerun at 20 m (`benchmark_20m` in `results/mirror_length.json`) | all 9 $Q_p$ reproduced to 4 digits (for example 5.094 vs 5.0938, 2.442 vs 2.4420) |

ARC 2026 overnight cost and coil cost over the coil grid (M\$):

| REBCO \$/kA·m | $k_{coil}$ 2 | $k_{coil}$ 3 | $k_{coil}$ 4.5 |
|---|---|---|---|
| 35 | 3533 / 559 | 3970 / 838 | 4625 / 1257 |
| 50 | 3907 / 798 | 4531 / 1197 | 5467 / 1796 |
| 100 | 5155 / 1596 | 6404 / 2394 | 8276 / 3591 |

**Reading.**
- The model reproduces `plant.py` within 2-14 % on both ARC cases, as it should, since it shares that island model.
- It sits 1.8-2.2x above the vendor-side ARC figure (1.2-1.4x anchored), and 1.6-4.9x above the 2017 ARPA-E band.
- At equal size, costingfe sits 1.66-1.93x above the Woodruff worked example. That example is generic, not ARC, and has no stated cost year.
- Absolute costs are therefore conservative by up to about 2x. Concept-to-baseline ratios are more robust, because every concept shares the same non-island accounts.

## Results

### Fixed floor (zero fusion island, $P_{fus}\to1$ MW)

| Case | Overnight, M\$ |
|---|---|
| D-T, superconducting (cryoplant included) | 414 |
| D-T, no magnets | 370 |
| D-He3, superconducting | 321 |

Breakdown, all in M\$:

| Account | D-T, no magnets | D-T, superconducting |
|---|---|---|
| buildings | 155 | 169 |
| fuel handling | 60 | 60 |
| CAS30 indirects | 53 | 61 |
| pre-construction | 35 | 35 |
| contingency | 24 | 28 |
| I&C | 20 | 20 |
| CAS50 | 13 | 15 |
| digital twin | 5 | 5 |
| cryoplant | n/a | 18.5 |

### Minimum units, central world (REBCO 100 \$/kA·m, $k_{coil}=4.5$, $T_{build}$ 6 yr)

| Concept | $Q_{eng}$ peak | Q1 unit | Q1 $P_{fus}$, MW | Q1 overnight, M\$ | N50 unit | N50 overnight, M\$ | N50 \$/kWe |
|---|---|---|---|---|---|---|---|
| Tokamak, uncapped ($H_{rel}$ 2.17 at Q1) | 2.13 | $R_0$ 2.20 m, $B_0$ 6.25 T | 33 | 1858 | $R_0$ 2.82 m, $B_0$ 8.20 T | 3378 | 67,555 |
| Tokamak, $H\le1.0$ (ARC itself; $Q_{eng}$ 1.97, 140 MWe) | 2.13 | $R_0$ 3.30 m, $B_0$ 9.20 T | 525 | 5021 | same | 5021 | 35,754 |
| **Tokamak, $H\le1.3$ (baseline; smallest H-feasible unit, $Q_{eng}$ 1.79, 49.5 MWe)** | 2.13 | $R_0$ 2.82 m, $B_0$ 8.19 T | 206 | **3367** | $R_0$ 2.82 m, $B_0$ 8.20 T | **3378** | 67,555 |
| SFS | 1.116 | L 3.0 m, 2.62 Hz, 35 MJ bank | 98 | 1324 | L 8.1 m, 10 Hz, 94 MJ | 3981 | 79,618 |
| Mirror, r1 inputs | 1.530 | 1 x 8.7 m, cryo 0.84 MWe | 44 | 989 | 3 x 19.5 = 58.5 m, cryo 5.39 MWe | 3471 | 69,417 |
| Mirror, r2, $V\le3$ MV | 1.119 | 2 x 11.9 = 23.7 m, CIV+ins 0.28 MW, cryo 2.21 MWe | 103 | 1832 | 10 x 19.2 = 192.1 m, CIV+ins 3.43 MW, cryo 17.46 MWe | 10401 | 208,010 |
| **Mirror, r2, $V\le5$ MV** | 1.602 | 1 x 5.0 m, CIV+ins 0.07 MW, cryo 0.55 MWe | 45 | **868** | 2 x 16.9 = 33.7 m, $Q_{eng}$ 1.455, CIV+ins 1.07 MW, cryo 3.37 MWe | **2476** | 49,513 |
| LiquidLine | 1.240 | 0.161 Hz x 304 MJ | 49 | 1628 | none (at most 14.7 MWe) | n/a | n/a |
| MagFuse | 1.254 | 0.129 Hz x 400 MJ, 108 MJ stored | 51 | 1839 | none (at most 20.2 MWe) | n/a | n/a |
| UV-FI | 1.135 | 1.84 Hz x 45.3 MJ | 84 | 1253 | none (at most 26.9 MWe) | n/a | n/a |
| SteadyMag | 0.999 | none | n/a | n/a | none | n/a | n/a |
| QI stellarator, floor | 1.026 (at 2385 MW) | lower bound | 556 | at least 1378 | none (at most 32.3 MWe) | n/a | n/a |
| D-He3 ST, floor | 1.030 (at 615 MW) | lower bound | 269 | at least 572 | none (at most 9.5 MWe) | n/a | n/a |

Both r2 mirror units use the Pareto point with $p_f$ 9.055 MW/m. At the module lengths used, that point runs at $P_{in}\approx1.95$ MW/m and $Q_p\approx4.62$-4.64 (see Method).

Q1 cost by account group (M\$):

| Concept | Core | CAS22 plant | Buildings | BOP | Other (CAS10/27-50) |
|---|---|---|---|---|---|
| Tokamak $H\le1.3$ | 1873 | 139 | 209 | 48 | 1098 |
| SFS | 593 | 95 | 174 | 22 | 439 |
| Mirror, r1 inputs | 348 | 104 | 178 | 10 | 349 |
| Mirror, r2, 3 MV | 829 | 129 | 190 | 26 | 658 |
| Mirror, r2, 5 MV | 276 | 100 | 178 | 10 | 304 |
| LiquidLine | 811 | 88 | 164 | 10 | 555 |
| MagFuse | 962 | 88 | 165 | 11 | 613 |
| UV-FI | 467 | 92 | 171 | 18 | 506 |

The r2 mirror Pareto points, central world. Each Q1 and N50 entry is the cheapest choice over $n$ = 1..12 modules. "lmax" is the longest module that meets $q_{max}$ 10 MW/m². The $P_{in}$ and $Q_p$ columns are the 20 m snapshot values.

| $V_{max}$ | $p_f$ MW/m | $P_{in}$ at 20 m | $Q_p$ at 20 m | lmax, m | $Q_{eng}$ peak | Q1: $n$, L m, M\$ | N50: $n$, L m, M\$ |
|---|---|---|---|---|---|---|---|
| 3 MV | 0.266 | 0.092 | 2.90 | 120 | 0.722 | none | none |
| 3 MV | 2.387 | 0.831 | 2.87 | 45 | 1.097 | 2, 50.3, 2742 | 10, 422.9, 18250 |
| 3 MV | 4.335 | 1.52 | 2.85 | 22 | 1.119 | 2, 23.7, 1832 | 10, 192.1, 10401 |
| 3 MV | 4.355 | 1.88 | 2.32 | 20 | 0.996 | none | none |
| 5 MV | 0.819 | 0.154 | 5.33 | 120 | 1.281 | 1, 81.1, 3423 | 5, 579.8, 21169 |
| 5 MV | 3.27 | 0.634 | 5.16 | 50 | 1.546 | 1, 13.7, 1155 | 2, 91.7, 4364 |
| 5 MV | 7.315 | 1.436 | 5.09 | 25 | 1.602 | 1, 5.7, 885 | 2, 38.5, 2583 |
| 5 MV | 7.94 | 1.82 | 4.36 | 22 | 1.467 | 1, 6.0, 907 | 2, 40.9, 2755 |
| 5 MV | 9.055 | 3.708 | 2.44 | 20 | 1.519 | 1, 5.0, 868 | 2, 33.7, 2476 |

### Anchored world (REBCO 35 \$/kA·m, $k_{coil}=2$)

Only the coil-bearing concepts move. SFS, LiquidLine, MagFuse, UV-FI and the floors are unchanged.

| Concept | Q1 overnight, M\$ | N50 overnight, M\$ | N50 \$/kWe |
|---|---|---|---|
| Tokamak, uncapped | 847 | 1474 | 29,490 |
| Tokamak, $H\le1.0$ | 2326 | 2326 | 16,562 |
| **Tokamak, $H\le1.3$ (baseline)** | **1469** | **1474** | 29,490 |
| Mirror, r1 inputs | 684 | 1922 | 38,441 |
| Mirror, r2, 3 MV | 1099 | 5296 | n/a |
| Mirror, r2, 5 MV | 636 | 1547 | 30,943 |

### Ratio to the baseline ($H\le1.3$ tokamak)

Columns:
- **Q1** is the concept's Q1 over the baseline's smallest unit. This is unequal-output: about 0 vs 49.5 MWe.
- **Q1 vs uncapped** is the concept's Q1 over the uncapped tokamak's Q1. This is equal-output, but the tokamak there needs $H$ 2.17.
- **N50** is equal-output.

| Concept | Central: Q1 / Q1 vs uncapped / **N50** | Anchored: Q1 / Q1 vs uncapped / **N50** |
|---|---|---|
| SFS | 0.393 / 0.712 / **1.179** | 0.901 / 1.564 / **2.700** |
| Mirror, r1 inputs | 0.294 / 0.532 / **1.028** | 0.465 / 0.808 / **1.304** |
| Mirror, r2, 3 MV | 0.544 / 0.986 / **3.079** | 0.748 / 1.298 / **3.592** |
| Mirror, r2, 5 MV | 0.258 / 0.467 / **0.733** | 0.433 / 0.751 / **1.049** |
| LiquidLine | 0.484 / 0.876 / none | 1.108 / 1.923 / none |
| MagFuse | 0.546 / 0.990 / none | 1.252 / 2.172 / none |
| UV-FI | 0.372 / 0.674 / none | 0.853 / 1.480 / none |
| QI floor (lower bound) | 0.409 / 0.742 / none | 0.938 / 1.627 / none |
| D-He3 floor (lower bound) | 0.170 / 0.308 / none | 0.389 / 0.675 / none |

### Thresholds for $Q_{eng}=1$ at maximum size (other inputs at central values)

- **SFS.**
  - Thresholds: $r\ge0.661$, $Y\ge10.75$ MJ/m, $E_{drv}\le11.41$ MJ/m.
  - At 2.6-10 Hz a bank fires about $10^8$ shots/yr (hand estimate). The AMPS capacitor ($10^5$ shots) is far short; $10^9$ shots would be about a decade.
- **Mirror, r1 inputs.** $p_f\ge2.50$ MW/m, or $P_{in}\le2.16$ MW/m.
- **LiquidLine.** $f_{2D}\ge0.624$, or $E_s\le106.5$ MJ.
- **MagFuse.** $G\ge28.5$.
- **UV-FI.** $E_L\le1.318$ MJ, $\eta_d\ge0.060$, $Y\ge38.9$ MJ.
- **SteadyMag.** $G\ge30.05$ or $\eta_L\ge0.0801$. The central values sit on the edge, at 30 and 0.08.
- **QI floor.** $h\le0.2695$ (the central value is 0.259).
- **D-He3 floor.** $h\le0.1755$ (the central value is 0.168).

### Tornado: Q1 overnight cost, input at low / high (M\$, central world; `tornado.csv`)

- **Tokamak (uncapped):**
  - REBCO 35-300: 1080-4254 (N50 1913-7885)
  - $H$ cap 1.0 / 1.3: 5021 / 3367
  - $k_{coil}$ 2-6: 1193-2258
  - $d_{in}$: 1723-2020
  - site floor: 1816-2088
  - $T_{build}$ 4-8: 1760-1957
- **SFS:**
  - $c_{bank}$: 918-1973 (N50 2879-5743)
  - $L_{min}$: 1072-1827
  - $E_{drv}$ 7: 1013; at 14 there is no Q1 ($Q_{max}$ 0.86)
  - $Y$ low: no Q1
- **Mirror, r1 inputs:**
  - REBCO: 754-1711 (N50 2279-7139)
  - $p_f$ 3.4 / 7: 1662 / 845 (N50 none / 2307)
  - $\eta_{th}$ 0.35 / 0.45: 1152 / 902 (N50 5132 / 2877)
  - $\eta_{in}$ 0.8 / 0.95: 1048 / 968 (N50 4112 / 3326)
  - $k_{cryo}$ 0.5-2: 964-1042 (N50 3327-4004)
  - $L_{mod}$ 12 / 50: N50 3886 / 3259
- **LiquidLine:**
  - $c_{drv}$: 1253-2754
  - $E_s$: 1411-1901
  - $f_{2D}$ 0.6: no Q1
- **MagFuse:**
  - $c_{drv}$: 1333-3360
  - $G$ 22: no Q1 ($Q_{max}$ 0.79)
- **UV-FI:**
  - $\eta_{th}$ 0.40: 1649
  - $E_L$ 0.52: 1009 (N50 1456); at 2.68 there is no Q1
  - $Y$ 60: 1134 (N50 1783); at 30 there is no Q1
  - $\eta_d$ 0.1: 1134 (N50 1785); at 0.05 there is no Q1
  - $c_{las}$: 1147-1430
- **SteadyMag** (no Q1 at central inputs; these are the inputs that revive it):
  - $G$ 60: Q1 4039, N50 4478
  - $\eta_L$ 0.15: Q1 4089, N50 4736
  - $M$ 1.2: Q1 4524
  - $f_{pump}$ 0.005: Q1 4744
  - $P_{cryo}$ 1.5: Q1 4670
  - Every revived unit costs more than the baseline (3367 / 3378).
- **QI floor:**
  - $h$ at $f_{ren}$ 1.0: 538 (N50 824)
  - $M$ 1.2: 693 (N50 1696)
  - $\eta_{th}$ 0.45: 768 (N50 2250)
  - $\eta_h$ 0.4: no Q1 ($Q_{max}$ 0.73)
  - $P_{cryo}$ 1.5-6: 1193-1714
  - $f_{pump}$ 0.03: no Q1
- **D-He3 floor:**
  - $h$ low ($f_{ch}\le0.35$): 406 (N50 598)
  - $h$ at $H$ 1.8: no Q1 ($Q_{max}$ 0.72)
  - $\eta_h$ 0.5: 434 (N50 763)
  - $f_{pump}$: 549-831
  - $P_{cryo}$: 516-694

### Tornado: N50 ratio, 5 MV mirror over the $H\le1.3$ tokamak (`tornado_n50.csv`)

Each row sets one input to the low / high end of its range.

| Input (low-high) | Central (base 0.733) | Anchored (base 1.049) |
|---|---|---|
| $\eta_{th}$ 0.35-0.45 | 1.074 / 0.611 | 1.420 / 0.889 |
| $\eta_{in}$ 0.8-0.95 | 0.898 / 0.699 | 1.223 / 1.003 |
| $q_{max}$ 5-20 MW/m² | 0.886 / 0.676 | 1.157 / 1.004 |
| $M$ 1.05-1.2 | 0.793 / 0.654 | 1.092 / 0.950 |
| REBCO 35-300 | 0.921 / 0.593 | (fixed at 35) |
| $k_{coil}$ 2-6 | 0.877 / 0.688 | (fixed at 2) |
| $k_{cryo}$ 0.5-2 | 0.711 / 0.817 | 1.013 / 1.138 |
| $c_{insul}$ 5-50 M\$ | 0.719 / 0.761 | 1.017 / 1.113 |
| $f_{pump}$ 0.005-0.03 | 0.723 / 0.800 | 1.036 / 1.100 |
| $k_{hv}$ 1-5 | 0.721 / 0.744 | 1.023 / 1.076 |
| $k_{throat}$ 1-4 | 0.677 / 0.789 | 1.029 / 1.069 |
| site floor 3-10 MWe | 0.733 / 0.786 | 1.049 / 1.083 |
| $T_{build}$ 4-8 yr | 0.734 / 0.732 | 1.050 / 1.049 |
| fuel-handling, I&C, fuel-load floors | 0.730-0.746 | 1.044-1.055 |
| all mirror inputs adverse | 2.429 (10 x 9.3 m at $q_{max}$ 5, cryo 18.6 MWe) | 2.877 |
| all inputs adverse | 2.974 (12 x 9.9 m) | 3.416 |

### Construction-time check (`t_build_check.csv`)

The table compares the common 6 yr with the old per-concept times, in M\$.

| Concept (old $T_{build}$) | Q1, 6 yr -> old | N50, 6 yr -> old |
|---|---|---|
| SFS (4 yr) | 1324 -> 1256 | 3981 -> 3779 |
| Mirror r1, central (5 yr) | 989 -> 963 | 3471 -> 3380 |
| Mirror r1, anchored | 684 -> 667 | 1922 -> 1873 |
| UV-FI (5 yr) | 1253 -> 1221 | n/a |
| QI floor (8 yr) | 1378 -> 1444 | n/a |
| Mirror r2 5 MV, central (5 yr) | 868 -> 846 | 2476 -> 2412 |
| Mirror r2 5 MV, anchored | 636 -> 620 | 1547 -> 1508 |

### Floor source check (`floor_source_check` in the JSON)

These are the QI source's own rows, for comparison with this track's ledger.
- At $f_{ren}$ 0.8, with a house load of 5 %+20 / 10 %+50 / 15 %+50 MW, the source gives $Q_{eng}$ 1.13 / 1.05 / 0.99 at 2385 MW fusion (618 MW heating).
- At $f_{ren}$ 1.0 the same rows give 2.68 / 2.21 / 1.99. At 1.15 they give 7.82 / 4.8 / 3.87.
- This track's ledger at the same size gives 1.026 (32.3 MWe net). That is inside the source's range, so the house loads are not double-counted.
- D-He3 gives 1.030 at its 615 MW design point (9.5 MWe net).

## Sources

Every cited unit cost is listed with its date and tag. [M] means measured, [X] extrapolated or modelled by the source, and [N] new (this track or a sibling track). The full input table (central value, scanned range, tag and source key) is written to `results/cost_scaling.json` under `inputs`.

Unit costs used:
- **REBCO.** 100 \$/kA·m central, scanned 35-300.
  - Street tape price \$15-30/m, 2025 [^SUPCON25] [X]. The conversion to about 35-70 \$/kA·m at 20 K / 20 T is this track's own [N].
  - About 50 \$/kA·m short-term target and 10-20 longer term, 2025 [^SUPCON25] [X].
  - Market range 150-300 \$/kA·m, 2025-26 [^COSTINGFE] [X].
- **Coil fabrication** [X]. $k_{coil}=4.5$, scanned 2-6, from `plant.py` [^PLANT].
- **Pulsed power** [X].
  - AMPS bank at \$6/J for 80 MJ, with \$\pm\$100 kV bricks and a capacitor life of about $10^5$ shots, 2025 [^AMPS25].
  - Capacitor tiers: 20-50 \$/J lab, 5-15 FOAK, 1.5-4 NOAK [^CAPTIER].
  - Derated capacitors with SiC ring-back at 2.7-9 \$/J [^PPCRIT].
  - Central values: 12 \$/J for SFS, 6 \$/J for the Z drivers.
- **Lasers** [X].
  - Xcimer's design target is under 100 \$/J for an e-beam pumped gas laser, 2026-06 [^KRF]. The article does not say KrF; treating it as KrF is the r1 concept's assumption [N]. 1costingfe uses about 40 \$/J.
  - DPSSL: 210-700 \$/J, 2022 [^DPSSL].
- **HVDC converter** [X]. 167-178 \$/kW, 2024 [^HVDC]. The largest operating DC line is \$\pm\$1100 kV [^DCLINE] [M].
- **Power conversion, blanket, buildings, tritium plant and indirects** [X]. These use the 1costingfe CAS21-CAS50 rules in 2025\$ [^COSTINGFE], with FLiBe and metal prices from `plant.py` [^PLANT].

[^SUPCON25]: Compact-fusion REBCO demand and price study, *Superconductivity* (2025), doi 10.1016/j.supcon.2025.100188, as reported by Energy Daily, 2025-10-09. https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html [X]; the \$/m to \$/kA·m conversion is [N]
[^COSTINGFE]: 1costingfe open costing framework, commit 44434d9: constants, CAS rules, docs/account_justification (2025-26). https://github.com/1cfe/1costingfe [X]
[^CAPTIER]: Capacitor \$/J tiers in the 1costingfe CAS220107 justification (2025-26). https://github.com/1cfe/1costingfe [X]
[^DPSSL]: DPSSL 210-700 \$/J (Haefner 2022, via the 1costingfe laser justification). https://github.com/1cfe/1costingfe [X]
[^HVDC]: HVDC converter stations 167-178 \$/kW (MISO MTEP24, via 1costingfe), 2024. https://github.com/1cfe/1costingfe [X]
[^ARC1]: Sorbom et al., "ARC: a compact high-field fusion nuclear plant", *Fusion Eng. Des.* 100 (2015), 2014\$. https://arxiv.org/abs/1409.3540 [X]
[^CFS_VA]: Virginia Business, CFS ARC at Chesterfield, about 400 MW. A county official is quoted as "nearly \$3 billion" and "in excess of \$2.5 billion", 2024-12-17. https://virginiabusiness.com/nations-commercial-fusion-power-plant-planned-for-chesterfield/ [X]
[^WOODRUFF26]: S. Woodruff (single author), arXiv 2601.21724, 2026-01. Section 8 generic worked example: 1290 MW fusion, 636.75 MWe, total capital cost \$2,173M. It is not labelled ARC-class, and no cost year is stated. https://arxiv.org/abs/2601.21724 [X]
[^ARPAE17]: ARPA-E/Bechtel 2017 costing of 150 MWe fusion designs: "might scale to \$2-6 per Watt at a 1 GWe scale", scaling factor about 0.55 (FPA ARC17). https://aries.pppl.gov/FPA/ARC17/fpn17-28.shtml [X]
[^AMPS25]: Pacific Fusion AMPS, arXiv 2504.10680, 2025-04: 80 MJ stored at slightly over \$6/J (about \$500M); 1-D yield 380 MJ; capacitor life about $10^5$ shots, about $10^9$ if the voltage is cut 3x; the demonstrator is designed for at least 1 shot per day. https://arxiv.org/html/2504.10680 [X]
[^KRF]: ANS Nuclear News on Xcimer, 2026-06-10: laser cost target under \$100/J for an e-beam pumped gas laser (the article does not name KrF). https://www.ans.org/news/article-8111/ [X]
[^DCLINE]: Largest operating DC line, \$\pm\$1100 kV (Changji-Guquan), as cited with its URL in `research/novel/r1/small-scale.critique.md`. [M]
[^PLANT]: `reactor/plant.py` (this repo): ARC reference cases, lean material prices, the coil rule, ARC cryogenic heat loads, site-load scaling (2026). [X]
[^PPCRIT]: `research/novel/r1/pulsed-power.critique.md`: SFS held-radius drive 7.38 MJ per 0.75 m, recovery 0.8, derated capacitors 2.7-9 \$/J. [N]
[^SSCRIT]: `research/novel/r1/small-scale.critique.md`: centrifugal mirror at 3.4-7 MW/m, 1 MW/m input, about 4.96 MV. [N]
[^R2CM]: `research/novel/r2/centrifugal-mirror/`: `results/ledger_points_bh_O.csv.gz`, `verdict.json` and the `code/` MCTrans++ driver, ledger, CIV and insulator models (snapshot 2026-12-14). It is a 0-D MCTrans++ scan, bh_O variant, 20 m column, with $q_{max}$ 5 / 10 / 20 MW/m². That track kills the concept on its own rule, $Q_p<4$ at $V\le3$ MV. [X]
[^INCRIT]: `research/novel/r1/inertial.critique.md`: LiquidLine, MagFuse and UV-FI power chains. [N]
[^MFCRIT]: `research/novel/r1/materials-frontier.critique.md`: SteadyMag magnet $3.4\times10^6$ kA·m, $\eta_L$ 0.05-0.15, $G$ 12-36 needed for $Q=1$. [N]
[^RECENT]: `research/novel/r2/recent-results/README.md`: QI stellarator at 2385 MW fusion, 618 MW heating at $f_{ren}$ 0.8, $Q_{eng}$ 0.99-1.13 at $f_{ren}$ 0.8 and 1.99-2.68 at 1.0. [N]
[^HOTION]: `research/novel/r2/hot-ion-dhe3/README.md`: the electron-cooled D-He3 ST is killed; the $T_e\approx T_i$ fallback at 615 MW, with heating fractions by $H$ factor. [N]

Concept physics inputs come from the critiques [^PPCRIT] [^SSCRIT] [^INCRIT] [^MFCRIT] and the r2 sibling tracks [^R2CM] [^RECENT] [^HOTION].

Inputs with no source key are assumptions [N]; their scanned range is in the tornado. They are:
- the SFS gun cost, 0.5-3 \$/J;
- the rep-rate caps;
- the mirror insulator stack, 5-50 M\$ per module;
- the throat-coil structure factor, 1-4;
- the mirror cryo factor $k_{cryo}$, 0.5-2, with $R_{cold}$ 2.2 m and $A_{throat}$ 11.3 m²;
- the end-dump cost rule;
- the common $T_{build}$, 4-8 yr;
- the module cap $n\le12$.

## What would change this verdict

- **Mirror.**
  - Promotion would need two things.
    - First, a physics source (the r2 mirror track or newer) must show that a 5 MV drive is credible. At 3 MV the mirror is 3.08x the baseline at N50.
    - Second, the anchored N50 ratio must go below 1. Today it is 1.049, and it goes below 1 only with $\eta_{th}$ 0.45 (0.889) or $M$ 1.2 (0.950).
  - A credible DEC on the end loss would raise $Q_{eng}$ above 1.60. It is the most direct lever and is not modelled.
  - A higher end heat-flux limit helps: $q_{max}$ 20 gives 0.676 central and 1.004 anchored.
- **The plant floor.** The 370-414 M\$ comes from costingfe's building and indirect rules, which are sized for gigawatt plants.
  - A credible small-plant rule that halved buildings and indirects would cut every Q1 unit by about 150-200 M\$ (hand estimate).
  - The ranking would not change.
- **SFS.** A ring-back bank shown at $r\ge0.8$ over about $10^9$ shots, at 5 \$/J or less, would make SFS the cheapest pulsed option.
  - That still would not beat the baseline at 50 MWe (1.18 central), because $Q_{eng}$ never exceeds 1.12.
- **LiquidLine / MagFuse.**
  - A driver at 3 \$/J or less cuts Q1 by about 0.4-0.5 B\$.
  - Raising the rep-rate cap above 0.5 Hz would let one chamber reach 50 MWe.
  - $f_{2D}<0.62$ or $G<28.5$ kills either one outright.
- **UV-FI.** $\eta_d\ge0.10$ or $Y\ge60$ MJ brings it to 50 MWe at about 1.78 B\$ (0.53 central N50 ratio). With $\eta_d<0.06$ it is killed.
- **SteadyMag.** A demonstrated $G\ge60$ or $\eta_L\ge0.15$ revives it on $Q_{eng}$. Its 50 MWe unit then costs 4.5-4.7 B\$ central, above the baseline.
- **Floors.**
  - The QI and D-He3 numbers are lower bounds; a real island model can only raise them.
  - QI at $f_{ren}$ 1.0 reaches N50 at 0.82 B\$ or more, before any island cost. D-He3 needs $H\approx2.0$; at $H$ 1.8 it is killed.
  - A size-scaling confinement model for each is the next step.
- **The baseline itself.** If confinement at $H_{rel}\approx2$ were shown, the uncapped tokamak would reach Q1 at 0.85-1.86 B\$. It would still reach 50 MWe at the same 1.47-3.38 B\$, because the 50 MWe point is the same machine.

## Install (open code)

The code uses 1costingfe (MIT), pinned to commit 44434d9. `.envs/` is git-ignored. From the repo root:

```bash
mkdir -p .envs && cd .envs
git clone -q https://github.com/1cfe/1costingfe.git costingfe-src
cd costingfe-src && git checkout -q 44434d9fa95a1105621edc9927a8abe587703e81 && cd ..
python3 -m venv costingfe
costingfe/bin/pip install -q -e ./costingfe-src
cd ..
bash research/novel/r2/cost-scaling/run.sh                       # about 71 s, one core
bash research/novel/r2/cost-scaling/run.sh --refresh-r2-mirror   # also rebuild inputs/r2_mirror_pareto.csv from the sibling track
```

`run.sh` runs the model from the track folder, because costingfe ships a `types.py` that shadows the standard library if Python runs from inside the costingfe source tree. `reactor/plant.py` is imported read-only.

**Mirror length scan.** This step is optional; its output is snapshotted in `inputs/r2_mirror_length.csv`.
- It needs the MCTrans++ binary and code of the sibling track `research/novel/r2/centrifugal-mirror/` (see that track's install). Its modules import under either `python3` or the costingfe venv.
- It uses 4 processes (set `SCAN_PROCS` to change that) and writes scratch under `$TMPDIR/a8917-r2-cost-scaling/mct`.
- Its run time was not recorded in this revision.

```bash
heavy timeout 3600 python3 research/novel/r2/cost-scaling/mirror_length.py          # writes inputs/r2_mirror_length.csv, results/mirror_length.json
heavy timeout 600  python3 research/novel/r2/cost-scaling/mirror_length.py --quick  # decisive 5 MV point only
```

**Limits.**
- All models are 0-D. Concept island costs come from components, not from engineering designs.
- The MCTrans++ length scan is 0-D too. Its length independence below the heat-flux limit is a model result, not a measurement.
- The tokamak scale-down holds the inboard build and $Q_{sci}$ fixed.
- The QI and D-He3 entries are floors. They keep the source's heating fraction at every size and cost the island at zero.
- Costs are overnight only: no financing, O&M or replacement. The SFS bank replacement is reported as bank life, not costed.

## Response to review

`REVIEW.md` is kept as written. Each item below lists what was changed in code and what the rerun gives.

| # | Review issue | What I did | Result after rerun |
|---|---|---|---|
| 1 | Baseline mislabel: the $H\le1.3$ "Q1 unit" has $Q_{eng}$ 1.79 and about 50 MWe net, so the Q1 ratios are unequal-output | **Fixed.** Relabelled everywhere as "smallest H-feasible unit ($Q_{eng}$ 1.79, 49.5 MWe)". Q1 ratios are marked unequal-output. An equal-output Q1 ratio against the uncapped tokamak is added (`Q1_ratio_vs_uncapped` under `vs_baseline` in `cost_scaling.json`). Verdicts now rest on N50. The headline sentence "every survivor ... is cheaper at Q1" is removed. | The reviewer's numbers are confirmed by the code: $Q_{eng}$ 1.79 and 49.5 MWe at $R_0$ 2.82 m; N50 is the same machine (3378 vs 3367 M\$). |
| 2 | Mirror CIV and insulator losses dropped | **Fixed.** `mirror_length.py` evaluates them with the sibling's own `civ.py` and `insulator.py` at each length. The cost model adds $nP_{CIV+ins}(l)$ to the drive. | 0.07 MW at the 5 MV Q1 unit and 1.07 MW at the N50 unit (1.6 % of the 66 MW drive). Small, as the reviewer found. |
| 3 | Per-metre scaling from a 20 m column: end losses do not scale with $L$, so scaling down is optimistic and untested | **Tested with MCTrans++ itself** (`mirror_length.py`, 2-120 m, all 9 Pareto points, $q_{max}$ 5 / 10 / 20). The 20 m rerun reproduces all 9 snapshot $Q_p$ to 4 digits. | Per-metre $p_f$ and $P_{in}$ are flat in $L$ below the heat-flux limit. For example, the 5 MV "9.055" point has $Q_p$ 4.62-4.64 from 2 to 18 m. So scaling down is not optimistic in MCTrans++. The real length effect is the opposite one: end heat flux grows with $L$. That is now modelled through the $q_{max}$ limit and multiple modules, each with its own throat coils, insulator and dumps, for $n$ = 1..12. With $n\le16$ the result is unchanged (scratch check). This raised the 5 MV N50 from 2211 to 2476 M\$. |
| 4 | Mirror cryoplant fixed at 1.5 MWe at every length | **Fixed.** Area-scaled from `plant.py` ARC heat loads, times $k_{cryo}$ 0.5-2 (scanned). | 0.55 MWe at Q1 and 3.37 MWe at N50 (17-24 MWe for 90-120 m columns). The $k_{cryo}$ swing on the N50 ratio is 0.711-0.817 central and 1.013-1.138 anchored. |
| 5 | Construction time differs by concept (4-8 yr) and biases CAS30 by 2-5 % | **Fixed.** A common 6 yr for all concepts, scanned 4-8. The old values are kept only as a check (`t_build_check.csv`). | 5 MV mirror N50: 2412 -> 2476 central, 1508 -> 1547 anchored; SFS Q1: 1256 -> 1324. The swing on the N50 ratio is 0.732-0.734. |
| 6 | QI / D-He3 floors are bounds only. $Q_{prop}$ 1.13 already includes a house load and is the top of its range. Exclude the floors from the headline. | **Fixed.** The floors are rebuilt from the source's heating fraction, $\eta_h$, $\eta_{th}$ and $M$ through this track's own ledger, so there is no double-counted house load. Size is capped at the source design point. Both are excluded from the headline. | QI: $Q_{eng}$ 1.026 at 2385 MW (inside the source's 0.99-1.13), Q1 at least 1378 M\$ at 556 MW, no N50. D-He3: 1.030 at $H$ 2.0, Q1 at least 572 M\$, no N50; at $H$ 1.8 it is killed (0.72). The old "QI 0.23 / 0.64" ratios are withdrawn. |
| 7 | SteadyMag killed on a knife edge ($Q_{eng}$ 0.999) | **Kept the kill, and argued it on cost.** The Q1 tornado now reports cost wherever an input revives it. | $G$ 60: Q1 4039, N50 4478 M\$ (1.33x the baseline). $\eta_L$ 0.15: 4089 / 4736. Every revival is above the baseline 3367 / 3378. In the anchored world the magnet would cost about 1.3 B\$ less (hand check: $3.4\times10^6$ kA·m x (450-70) \$). That gives about 2.7 B\$ against the 1.47 B\$ baseline, so the kill holds. |
| S1 | Relabel the baseline; drop or mark the Q1 ratios | Done (see 1). | |
| S2 | Add the N50 point to the tornado | **Done.** `tornado_n50.csv` covers the 5 MV mirror ratio in both worlds, plus all-adverse combinations. | The reviewer's concern is confirmed and goes further: the anchored base is now 1.049 (no win), and $\eta_{in}$ 0.8 gives 1.223. The central win (0.733) survives every single input except $\eta_{th}$ 0.35 (1.074). |
| S3 | Fix the WOODRUFF26 label; tag the SUPCON25 conversion [N] | **Done.** WOODRUFF26 is now single author, a generic Section 8 worked example, no cost year. The SUPCON25 \$/kA·m conversion is tagged [N]. KRF is now an e-beam pumped gas laser, with KrF marked as the r1 assumption [N]. | |
| S4 | State the per-concept construction times or use a common one | Common 6 yr (see 5). | |
| B | Woodruff "about 2.8 per W" is not like-for-like (270 vs 637 MWe) | **Fixed.** costingfe is now also run at 636.75 MWe. | 3601-4200 M\$ against 2173 M\$: 1.66-1.93x. This is still not like-for-like (generic example vs ARC inputs), and it is labelled so. |
| R | Run time "about 50 s" vs 11 s measured | **Restated.** | The revised run (module search and N50 tornado) takes 71 s, and two reruns are byte-identical. |

**The reviewer's probe, rerun on the revised code.** `review/sensitivity_n50.py` is kept unchanged and still runs. Its `P_cryo 3` case now overrides the area-scaled cryoplant with a fixed 3 MWe, which is slightly less than the 3.37 MWe computed, so the ratio falls a little.

| Case | Central | Anchored |
|---|---|---|
| central inputs | 0.733 | 1.049 |
| $k_{hv}$ 5 | 0.744 | 1.076 |
| $k_{throat}$ 4 | 0.789 | 1.069 |
| $c_{insul}$ 50 | 0.761 | 1.113 |
| $P_{cryo}$ 3 | 0.728 | 1.042 |
| $\eta_{in}$ 0.8 | 0.898 | 1.223 |
| $M$ 1.05 | 0.793 | 1.092 |
| $\eta_{th}$ 0.35 | 1.074 | 1.420 |
| all mirror-adverse ends | 1.060 | 1.387 |

In the pre-review model the anchored ratio was 0.934 and the reviewer's all-adverse case gave 1.163.

**Why the anchored ratio moved from 0.934 to 1.049.**
- The common $T_{build}$ accounts for about 0.026 of it.
- The rest comes from three changes: two modules (each with throat coils, an insulator stack and end dumps), the area-scaled cryoplant, and CIV + insulator loss.
- The reviewer was right that the anchored N50 win was fragile. After these fixes it is gone.
