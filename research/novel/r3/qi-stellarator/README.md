# Round 3, track `qi-stellarator`: does a reactor-scale QI stellarator reach f_ren >= 0.9 at reactor beta?

This version answers the independent review (`REVIEW.md`). The main change is a fix to the electron-ion exchange
in `src/transport.py`. Every number below comes from the full rerun with the fixed code. See
"Response to review" at the end.

## Verdict

This track settles one input: the confinement renormalisation $f_{ren}$ that a QI reactor reaches at reactor
beta ($\langle\beta\rangle = 2.76\,\%$, Proxima Stellaris point A[^lion]). It is computed with a 1-D transport
model calibrated on W7-X.
- Kill line: $f_{ren} < 0.9$.
- Promote line: $f_{ren} \ge 1.0$ and the lab gate passes. The gate is nominal $Q_{eng} \ge 3$ (heating
  wall-plug 0.5, $\eta_{th}$ 0.40) and adverse $Q_{eng} > 1$. The adverse corner uses heating wall-plug 0.40,
  cryo $\times 2$ and an adverse plasma with $\chi_{an}\times 1.509$. House loads are held at design size.

Here $f_{ren,net} = \tau_{E,net}/\tau_{ISS04}$[^iss], with $P_{loss} = P_\alpha + P_{aux} - P_{rad}$.

| concept | verdict | $Q_{eng}$ nominal / adverse (net MWe) | decisive numbers | weakest input |
|---|---|---|---|---|
| **1. QI reactor with W7-X steady turbulent transport and a self-made density** (gas-fuelled calibration; density flat, Stellaris shape, or solved from edge pellets) | **killed** | Stellaris machine (12.74 m, 9 T) at $\beta$ 2.76 %: nominal 0.44-2.56 (-1380 to +940 MWe) over the 16 model-and-density rows. The best row is $h_{edge}$ 5 with pellet $c_{pinch}$ 1. Adverse is not needed, since nominal already fails. Sudo-density size scan (R 8-22 m, B 6-11 T): no row passes. The best is 12.74 m / 11 T / 200 MW at nominal 1.33 (+218 MWe) and adverse 0.47 (-364 MWe), \$13.4 B. | $f_{ren,net}$ 0.714-0.882 at $\beta$ 2.76 % across all 16 rows. Reaching $\beta$ takes 123-1094 MW of auxiliary heating. Refitting $C_{an}$ on W7-X for $c_{ei}$ 0.5 or 2 gives a best $f$ of 0.854 (`results/cei_recal.json`). | The isotope exponent. With $\mu = -0.5$ (favourable D-T scaling; W7-X runs on H, so the calibration does not constrain it), $f$ reaches 0.86 (pellet, no pinch). With the Stellaris shape, $\beta$ already overshoots 2.76 % at the lowest heating, at $f$ up to 0.97. Steady peaking at reactor scale is the second weak input. |
| **2. Same transport, with the W7-X post-pellet peaked density held steady** ($a/L_n(0.6)$ 1.73, peaking 1.9) | **survives**. It meets the promote numbers, but the density profile it rests on was seen only transiently in W7-X, so it is not promoted. | Smallest passing machine: **R0 12.74 m, B 11 T, a 1.30 m**, P_aux 100 MW, $P_{fus}$ 5.4 GW. Nominal **3.60 (+1858 MWe)**, adverse **2.42 (+902 MWe)**. Overnight cost \$19.0 B, COE 170 \$/MWh. Cheapest passing machine: R0 15 m, B 9 T, P_aux 50 MW, $P_{fus}$ 4.4 GW, nominal **3.60 (+1502 MWe)**, adverse **1.56 (+232 MWe)**, \$18.0 B. At the Stellaris machine itself (12.74 m, 9 T), the best nominal is 4.19 (+1083 MWe), but the adverse plasma collapses to 0.0 (-146 MWe), so it fails. | $f_{ren,net}$ 1.047-1.088 on all 33 on-target size rows, and 1.067-1.068 at the Stellaris machine. 15 rows pass the gate, all with $f \ge 1.0$ and all inside the Sudo limit. The adverse plasma gives $f$ 0.895-0.917 in the passing rows. | Whether a reactor can hold $a/L_n \approx 1.7$ in steady state, which depends on pellet penetration and the inward pinch at $a$ = 1.3 m and $n$ = 2-3e20. The neutron wall load is also high: 5.7 MW/m² at the smallest machine and 3.4 at the cheapest. |
| **3. Upper bracket: W7-X post-pellet *transient* confinement taken as steady** ("pellet-cal") | **survives**. It meets the promote numbers on a transient calibration, so it is not promoted. | Smallest and cheapest passing machine: **R0 10 m, B 11 T, a 1.02 m**, P_aux 50 MW, $P_{fus}$ 2.6 GW. Nominal **3.34 (+861 MWe)**, adverse **2.25 (+422 MWe)**, \$11.4 B, COE 219 \$/MWh. At the Stellaris machine with flat density: $f$ 1.075, nominal 1.64 (+429 MWe). | $f_{ren,net}$ 1.386-1.435 with peaked density (16 of 39 on-target rows pass), and 0.96-1.17 with the Stellaris shape, flat density or pellet-solved density. | The calibration itself. W7-X held $f \approx 1.3$ only for about $2\,\tau_E$ after pellets[^bozh]. The 2025 record is also transient[^grulke]. |

**Bottom line.**
- A QI reactor with W7-X's own steady, turbulence-dominated transport and a density it makes itself is killed.
  $f_{ren}$ is about 0.8 at reactor beta, with a ceiling of 0.88 over every variant run.
- It lives if the reactor holds a W7-X post-pellet density peaking in steady state. With that peaking, $f$ is
  1.05-1.09, and the gate passes at 12.74 m / 11 T (3.60 / 2.42) and at 15 m / 9 T (3.60 / 1.56).
- Those are the promote numbers. Promotion is still withheld, because the peaking is an assumption and was not
  measured in steady state. One measurement settles concept 2: steady reactor-scale density peaking.
- Neoclassical transport (SFINCS "DKES-like" onlyQI table, either $E_r$ root, scaled $\times 0$ to $\times 2$)
  moves $f$ by less than 0.002 at reactor scale. This holds only while the effective ripple stays at the
  onlyQI level (see Caveats).

**Power degradation.**
- In the gyro-Bohm model, the reactor heating scans give $\tau_{E,net} \propto P^{-0.82}$ to $P^{-0.62}$. ISS04
  gives $P^{-0.61}$. So $f_{ren,net}$ falls only slowly with heating, as $f \propto P^{-0.21 \dots -0.01}$.
- At W7-X the gBg variants degrade as about $P^{-0.58}$.
- The W7-X power-law fit is not size-transferable and is kept out of the verdict.

## How to rerun

```
sh run.sh                 # everything; about 6-10 h on 4 cores through `heavy` on a shared machine
RESUME=1 sh run.sh        # keep finished chunks in results/parts/
EPS=1 sh run.sh           # also recompute the DESC effective ripple of W7-X (needs .envs/desc)
```

`run.sh` runs these steps in order. Each step writes the results file shown.

| step | writes |
|---|---|
| `src/checks.py` | `results/checks.json` (unit checks and global power balance) |
| `src/bench_ntss.py` | `results/bench_ntss.json` |
| `src/bench_ntss_solver.py` | `results/bench_ntss_solver.json` (all three roots and a `matched_root` block) |
| `src/w7x.py` | `results/w7x.json`, `log_w7x.txt` |
| `src/eps_sens.py` | `results/eps_sens.json` |
| `src/reactor.py` groups `peak`, `szpk`, `scan`, `size`, then merge (`src/run_chunks.sh`) | `results/reactor_*.json/csv` |
| `src/cei_recal.py` | `results/cei_recal.json` ($C_{an}$ refitted on W7-X for $c_{ei}$ 0.5/1/2, then the concept-1 reactor rows) |
| `src/ledger.py` | `results/fren_at_beta.csv`, `sens_at_beta.csv`, `peaked_at_beta.csv`, `ledger_size.csv`, `ledger.json` |
| `src/verdict.py` | `results/verdict.json` (every number in the verdict table, the power-balance summary, the $c_{ei}$ check) |

Python is the lab's `.envs/sys` env (numpy, scipy).

### Install (DESC, only for the effective-ripple check)

```
python3 -m venv .envs/desc
.envs/desc/bin/pip install desc-opt==0.17.4      # pulls jax 0.12 (CPU)
```

In DESC 0.17.4, `eq.compute("effective ripple", ...)` refuses the call. `src/eps_eff_desc.py` uses the
`desc.objectives.EffectiveRipple` objective on the bundled `W7-X` example equilibrium instead.

Other open codes from the brief were not used:
- simsopt/VMEC: no Stellaris boundary is public.
- TORAX: tokamak geometry only.
- cfspopcon: a 0-D tokamak code. Only its Bosch-Hale and Mavrin radiation routines were copied.

## Method

**Geometry.**
- Proxima Stellaris point A[^lion] [X]: R 12.74 m, a 1.30 m, B 9 T, V 425 m³.
- Stellaris $\iota$ profile; $T_{edge}$ 0.2 keV; He 10 % [A, scanned 5-15 %]; W at $10^{-5}$.
- Flux surfaces are circular-equivalent, with $V(\rho) = V\rho^2$.
- The Stellaris monoenergetic database is not public. We use the published SFINCS "DKES-like" monoenergetic table
  `onlyQI` from the QI reactor family of Lascas Neto et al.[^ntss] (Zenodo record[^zen]) [X]. It is rescaled
  from a = 1.19 m to 1.30 m.

**Neoclassical transport** (`src/neo.py`, `src/dkes.py`).
- $D_{11}(\nu^*, E_r^*)$ is interpolated from the table. The $1/\nu$, $\sqrt\nu$ and plateau regimes are all in
  the data.
- Thermal coefficients come from energy convolution over a Maxwellian.
- $E_r$ comes from ambipolarity, $\Gamma_e(E_r) = Z\Gamma_i(E_r)$. The option `root` picks the ion root, the
  electron root, or `maxwell`. The default is `maxwell`, which equals the ion root on the onlyQI table.
- W7-X has no table here, so it uses the analytic $1/\nu$ form
  $D_{1/\nu} = \frac{4}{9\pi}(2\epsilon_{eff})^{3/2} v_d^2/\nu_D$ with $\epsilon_{eff} = 0.009$ [A].
- DESC gives $\epsilon_{eff}$ 0.0054-0.0066 for the W7-X standard configuration (`results/eps_eff_w7x.json`) [N].
  Recalibrating with 0.0061 moves $C_{an}$ from 2.498 to 2.503 (gas-cal) and from 1.141 to 1.153 (pellet-cal)
  (`results/eps_sens.json`). Neoclassical transport carries only 3.6 % of the heat at mid-radius on the gas shot.

**Anomalous transport** (`src/transport.py`, model `gBg`) [A]:
$$\chi_{i,an} = C_{an}\,\chi_{gB}(\langle T\rangle)\,F(a/L_n)\,(1+h_{edge}\rho^4)\,A_i^{\mu},\qquad
\chi_{gB} = \frac{T^{3/2} m_p^{1/2}}{e^2B^2a},\qquad \chi_{e,an} = c_{ei}\chi_{i,an},$$
$$F = \frac{1}{f_{red}} + \Big(1-\frac{1}{f_{red}}\Big)\,\frac{1-\tanh[(a/L_n - g_{crit})/w]}{2}.$$
- The switch $F$ encodes the W7-X finding that ITG-dominated transport drops by a factor of about 4-5 once the
  density gradient passes a critical $a/L_n$ near 1[^grulke] [M]. Parameters: $f_{red}$ 4.5, $g_{crit}$ 1,
  $w$ 0.15.
- Defaults: $c_{ei} = 1$, $\mu = 0$, $h_{edge} = 2$ (the code default, `transport.py` line 80).
- The isotope factor $A_i^\mu$ acts only in the reactor ($A_i$ 2.5). W7-X runs at $A_i$ 1, so the W7-X fit
  does not constrain $\mu$.
- Electron-ion exchange is implicit. It is taken out of the electrons and given to the ions. Every solve
  records its global power balance.
- One coefficient $C_{an}$ is fitted per model (`results/w7x.json`):
  - **gas-cal**: $C_{an}$ = 2.498. The W7-X gas-fuelled, turbulence-dominated ECRH reference (5 MW, $\bar n$
    0.6e20) gives $f_{ren}$ = 0.70[^bozh] [M].
  - **pellet-cal**: $C_{an}$ = 1.141. The 2018 post-pellet phase gives $f_{ren}$ = 1.30[^bozh] [M].
  - **gBg 0.8 / 1.0**: the gas shot is fitted to 0.8 or 1.0 ($C_{an}$ 1.755 or 0.963). These are the
    round-2 brackets.
  - Variants around gas-cal: $f_{red}$ 8 ($C_{an}$ 3.827), no switch (1.109), $h_{edge}$ 5 (1.543). Also tried:
    the local-$T_e$ gyro-Bohm model (20.5) and the W7-X power-law fit (0.246). These two are excluded from the
    verdict. The first runs away to $\beta$ above 20 %; the second is not size-transferable.

**Sources and sinks** (`src/physics.py`).
- ECRH: a central Gaussian on electrons.
- Alpha heating: Bosch-Hale D-T $\langle\sigma v\rangle$[^bh] [X], with the Stix electron/ion split.
- Exchange: NRL formulary.
- Radiation: bremsstrahlung, Mavrin 2018 coronal line radiation (as coded in cfspopcon) [X], and synchrotron
  from Stellaris Eq. A.4[^lion] [X].

**Density.** Two options:
1. Prescribed shapes:
   - flat;
   - Stellaris $0.9(1-\rho^2)^{0.35}+0.1$[^lion] [X];
   - W7-X post-pellet $0.95(1-\rho^2)+0.05$, read off Bozhenkov 2020[^bozh] [A].
2. Solved from a pellet source at $\rho_{dep}$ 0.85 (scanned 0.7-0.85). Transport is anomalous diffusion
   $D = \chi_{an}/2$, an inward pinch $V = -c_{pinch}D/a$ with $c_{pinch}$ 0-2 [A], and neoclassical particle
   flux.

**Reactor beta.**
- `ledger.py` interpolates each heating scan to the $P_{aux}$ where $\langle\beta\rangle = 2.76\,\%$ at the
  Stellaris density.
- Peaked density: $\langle n\rangle$ is lowered to 1.8-2.6e20 so that $\beta$ crosses 2.76 % (group `peak`).
- The size scan (group `szpk`) finds $\langle n\rangle$ for $\beta = 2.76\,\%$ by a log-secant iteration in each
  machine. Coverage: R 8-18 m at the Stellaris aspect ratio 9.8, B 9 and 11 T, P_aux 0-200 MW.
- The Sudo line-average limit is checked, not imposed. All 31 passing peaked-density rows are inside it.
- "Overshoots" in the tables means the lowest-heating point of the scan is already above $\beta$ 2.76 %, so no
  interpolation exists. In that case we give the largest $f$ on the scan.

**Adverse plasma.**
- The adverse case reruns the same machine, density and heating with $\chi_{an}\times C_{ADV}$, where
  $C_{ADV} = 3.769/2.498 = 1.509$. That factor makes the W7-X gas shot read $f$ 0.60, the low end of the W7-X
  spread.
- This is strict. An ignited design point ($P_{aux}$ 0-50 MW) below R 15 m usually collapses under it.

**Plant ledger** (`src/ledger.py`, which wraps `reactor/plant.py` without editing it).
- Gross electric: $\eta_{th}(P_{fus}\cdot 1.0\text{ blanket} + P_{aux})$, on plant.py's conventions.
- Recirculating loads, scaled to the stellarator:
  - heating at wall-plug 0.5 (0.40 adverse);
  - cryo scaled by the coil cold surface, $R_0(a+1.75)$ relative to the plant.py reference, times
    $K_{CRYO}$ = 1.5 for non-planar coils [A, scanned 1-3];
  - pumping and the tritium plant on plant.py's $P_{fus}$ scaling;
  - site power scaled by footprint$^2$.
- Cost: plant.py's cost model without CS/PF coils. REBCO cost per kA·m is multiplied by $K_{COIL}$ = 2
  [A, scanned 1.5-3].
- Validity cap: $\langle\beta\rangle \le 5\,\%$ [A, scanned 4-6 %].
- The neutron wall load $\Gamma_n = 0.8P_{fus}/(4\pi^2R_0(a+0.2))$ is reported only [N].

**Ledger check at the Stellaris paper point** ($f$ = 1 assumed, ignited, 2.7 GW).
- This ledger gives nominal $Q_{eng}$ 4.02 (+949 MWe), adverse 3.79 (+930 MWe), \$12.7 B, COE 224 \$/MWh.
- With site power $\propto R_0^2$ it gives 3.49. With $K_{CRYO}$ 3 it gives 3.71.
- House loads at that point (P_gross 1264 MW):

| load | MW |
|---|---|
| cryo | 18.9 |
| pumps | 31.3 |
| tritium plant | 20.5 |
| magnets | 12.3 |
| site | 95.6 |
| cooling water, air and other BOP | 136.2 |
| **total recirculating** | **314.8** |

The reconstruction of the Stellaris operating point in our transport model has its own error. At the paper's
$\beta$, our profiles carry about 18 % more density and 14 % more stored energy than the paper. This affects only
this reference check, not a verdict row.

## Benchmarks

**1. NTSS QI reactor runs**[^ntss][^zen] (`results/bench_ntss.json`, `bench_ntss_solver.json`).
- The input is NTSS's own anomalous law and density.
- Each case is compared on the $E_r$ root NTSS itself uses. That root is read from NTSS's $E_r$ profile:
  - onlyQI is on the ion root ($E_r$ -0.6 to -7.7 kV/m);
  - both QI_Er cases have a core electron root ($E_r$ up to +28.6 and +40.3 kV/m).

| case | NTSS root | quantity | ours, same root | NTSS | ours, other root |
|---|---|---|---|---|---|
| onlyQI | ion | W | 503 MJ (-5.4 %) | 531 MJ | 537 MJ (electron, +1.1 %) |
| onlyQI | ion | $P_\alpha$ | 317 MW | 338 MW | 338 MW |
| onlyQI | ion | $T_{e0}$ | 32.0 keV | 33.0 keV | 37.3 keV |
| QI_Er finite $\beta$ | electron | W | 537 MJ (+14 %) | 469 MJ | 373 MJ (ion, -20 %) |
| QI_Er finite $\beta$ | electron | $P_\alpha$ / $T_{e0}$ | 477 MW / 23.2 keV | 369 MW / 18.1 keV | 218 MW / 12.2 keV |
| QI_Er vacuum | electron | W | 930 MJ (2.16x, **fails**) | 430 MJ | 353 MJ (ion, -18 %) |

- The onlyQI table drives every verdict row. On that table the solver agrees with NTSS within 5.4 % in W on
  NTSS's root, and within 1.1 % on the other root.
- On the QI_Er tables the electron root is not reproduced. Our solve lands on a hotter branch: +14 % with the
  finite-$\beta$ table, and 2.2 times NTSS with the vacuum table.
- So the two QI_Er sensitivity rows below are not benchmarked. They are kept only as a warning that a high-ripple
  table changes the answer.
- $D_{11}$ from our interpolation is 0.78-1.49 times the NTSS profile values. Our ion and electron roots
  reproduce NTSS's $E_r$ within 0.7 kV/m at r/a 0.2-0.4.
- The NTSS cases have $T_e \approx T_i$, so this benchmark cannot test the exchange term. Benchmark 3 does that.

**2. W7-X** (`results/w7x.json`, `log_w7x.txt`). The model is calibrated on the gas shot, then predicts the other
shots with no refit.

| shot | measured | gas-cal | pellet-cal | gBg no switch |
|---|---|---|---|---|
| gas-fuelled ECRH 5 MW, $\bar n$ 0.6e20[^bozh] | $f$ ~0.7 | 0.70 (calibrated). $T_{e0}$ 2.06, $T_{i0}$ 1.18 keV; neo share at mid-radius 0.036 | 0.94 ($T_{e0}$ 2.86, $T_{i0}$ 1.54) | 0.70 (calibrated) |
| 2018 post-pellet, 3.5-5 MW, $\bar n$ 0.6-0.7e20[^bozh] | $f$ ~1.3 (transient, about $2\tau_E$), $T_{i0}$ >3 keV, neo share 40-50 % | 0.96-0.97. $T_{i0}$ 1.45-1.56 keV, neo share 0.11 | 1.28-1.30 (calibrated). $T_{i0}$ 1.91-2.06 | 0.79-0.80 |
| 2025 record, $nT_i\tau$ 1.12e20 keV s m⁻³[^grulke] | 1.12 | 0.49-0.70 (P 9-12 MW) | 0.43-0.86 | 0.68 at 12 MW |

- Variant predictions for the post-pellet shots, with no refit: $f_{red}$ 8 gives 1.00-1.01, $h_{edge}$ 5 gives
  0.98-0.99, and the power-law fit gives 1.35-1.37.
- The calibrated gyro-Bohm models reproduce the steady gas shot and roughly the ISS04 power degradation
  ($\tau \propto P^{-0.58}$ against $P^{-0.61}$).
- No steady model reproduces the transient post-pellet ion temperature or the record. Ions run too cold by a
  factor of 1.5-2 in those shots.
- Refitting $C_{an}$ for a different $c_{ei}$ does not fix this. $c_{ei}$ 0.5 needs $C_{an}$ 3.504 and gives
  $T_{i0}$ 1.12 on the gas shot. $c_{ei}$ 2 needs 1.616 and gives 1.23 (`results/cei_recal.json`).

**3. Code checks** (`results/checks.json`, all pass).
- Bosch-Hale $\langle\sigma v\rangle$ is 1.136e-22 at 10 keV and 4.33e-22 m³/s at 20 keV. The table values in
  UWFDM-1268 Table 6[^bh] are 1.136e-22 and 4.330e-22.
- $p_{ei}$ is 5.32e4 against 5.46e4 W/m³ from the NRL formulary (2.5 %).
- The Stix split agrees with quadrature.
- Deep-$1/\nu$ temperature scaling: 3.996 against the analytic 4.0 (tolerance 0.02). With the plateau cap at
  3 keV the ratio is 3.54, as expected (tolerance 0.15).
- **Global power balance** (new):
  - W7-X gas shot: conducted power at the edge 4.66 MW against net sources 4.66 MW.
  - W7-X gas shot: ion conducted flux 2.311 MW against the exchange 2.311 MW.
  - Reactor peaked case: 587.9 MW against 587.9 MW.
- Over every converged reactor solve (`verdict.json` `power_balance_all_converged_solves`), the balance error is
  at most 2.0 % in 790 solves. Only 2 solves exceed 1 %, both at $\beta$ < 6 % with net sources of a few MW
  (absolute error 1-3 kW).
- 38 further solves are thermal runaways clamped at the 80 keV temperature ceiling ($\beta \ge 21\,\%$). Their
  balance is meaningless, so they are excluded. None of them is a bracket of any $\beta$ 2.76 % interpolation.

## Results

### $f_{ren}$ at reactor beta, Stellaris machine (`results/fren_at_beta.csv`)

Each cell gives $f_{ren,net}$ at $\beta$ 2.76 %, then nominal $Q_{eng}$ (net MWe).

| model | flat | Stellaris shape | pellet, $c_{pinch}$ 0 | pellet, $c_{pinch}$ 1 |
|---|---|---|---|---|
| gas-cal | 0.788; 0.61 (-695); P_aux 748 MW | 0.813; 0.77 (-346); P_aux 597 | 0.725; 0.45 (-1323); P_aux 1057 | 0.849; 1.67 (+565); P_aux 254 |
| gas-cal $f_{red}$ 8 | 0.789; 0.61 (-685) | 0.813; 0.74 (-388) | 0.714; 0.44 (-1380) | 0.830; 1.30 (+302) |
| gas-cal $h_{edge}$ 5 | 0.790; 0.61 (-689) | 0.817; 0.81 (-269) | 0.757; 0.51 (-1031) | **0.882; 2.56 (+940); P_aux 123** |
| gas-cal no switch | 0.801; 0.73 (-454) | 0.813; 0.99 (-16) | 0.779; 0.63 (-692) | 0.823; 2.22 (+922) |
| gBg gas 0.8 | 0.901; 0.91 (-103) | 0.928; 1.22 (+202) | 0.829; 0.65 (-566) | - |
| gBg gas 1.0 | 1.125; 2.08 (+557) | overshoots ($f$ max 1.17) | 1.061; 1.39 (+312) | - |
| pellet-cal | 1.075; 1.64 (+429); P_aux 189 | overshoots ($f$ max 1.10) | 0.974; 1.13 (+126) | overshoots ($f$ max 1.14) |

- The four gas-cal rows are concept 1: $f$ 0.714-0.882. The highest nominal $Q_{eng}$ there is 2.56.
- gBg 0.8 / 1.0 are the old round-2 brackets. Their calibration targets $f$ 0.8 / 1.0 on the gas shot, while
  the measured value is 0.7, so they do not enter the verdict.

### Concept 1: $C_{an}$ refitted for other $c_{ei}$ (`results/cei_recal.json`)

| density | $c_{ei}$ 0.5 ($C_{an}$ 3.504) | $c_{ei}$ 1 ($C_{an}$ 2.498) | $c_{ei}$ 2 ($C_{an}$ 1.616) |
|---|---|---|---|
| flat | 0.803; 0.53 (-852) | 0.788; 0.61 (-695) | 0.782; 0.70 (-525) |
| Stellaris shape | 0.825; 0.66 (-514) | 0.813; 0.77 (-346) | 0.808; 0.88 (-170) |
| pellet $c_{pinch}$ 0 | 0.748; 0.38 (-1458) | 0.725; 0.45 (-1323) | 0.715; 0.52 (-1120) |
| pellet $c_{pinch}$ 1 | 0.854; 1.45 (+404) | 0.849; 1.67 (+565) | 0.847; 1.97 (+737) |

Once W7-X is refitted, the electron/ion transport ratio moves reactor $f$ by at most 0.02.

### Sensitivity, one input at a time around gas-cal (`results/sens_at_beta.csv`; no refit, valid for inputs W7-X does not constrain)

| change | Stellaris shape | pellet, $c_{pinch}$ 0 |
|---|---|---|
| baseline | 0.813 | 0.725 |
| $f_{neo}$ 0 or 2; ion or electron root; $f_W$ 0 or 3e-5 | 0.805-0.832 | - |
| isotope $\mu = -0.5$ (favourable D-T effect) | overshoots ($\beta$ min 3.0 %, $f$ up to 0.97) | 0.863 |
| isotope $\mu = +0.5$ | 0.683 | never reaches $\beta$ |
| $T_{edge}$ 0.1 / 0.5 / 1 / 2 keV | 0.811 / 0.821 / 0.835 / 0.868 | 2 keV: 0.777 |
| $\langle n\rangle$ 2.5e20 / 3.8e20 | 0.805 / 0.841 | 3.8e20: 0.739 |
| $f_{He}$ 0.05 / 0.15 | 0.820 / 0.806 | - |
| ECRH deposited at $\rho$ 0.5 | 0.770 | - |
| radial grid N 48 (against 32) | 0.796 | 0.732 |
| pellet $\rho_{dep}$ 0.7 | - | 0.832 |
| pellet $c_{pinch}$ 0.5 / 2 | - | 0.758 / overshoots ($\beta$ min 6.8 %) |
| table swapped to NTSS QI_Er finite-$\beta$ or vacuum (not benchmarked, see above) | vacuum: never reaches $\beta$ (max 1.9 %) | never reaches $\beta$ |
| $c_{ei}$ 0.5 without a refit (withdrawn, see the table above) | 0.930 | 0.843 |

- The isotope exponent is the one input that could lift concept 1 over the kill line. W7-X cannot calibrate it.
- N 48 against N 32 shifts $f$ by -0.017 / +0.007. That is the grid uncertainty.

### Concept 2: peaked density at the Stellaris machine (`results/peaked_at_beta.csv`)

The adverse column uses the gas-cal $\chi\times 1.509$ curve at the same $\langle n\rangle$ and P_aux.

| model | $\langle n\rangle$ (1e20) | $f_{ren,net}$ | P_aux (MW) | $Q_{eng}$ nominal (MWe) | $Q_{eng}$ adverse (MWe) |
|---|---|---|---|---|---|
| gas-cal | 1.8 | 1.068 | 345 | 1.23 (+227) | 0.73 (-299) |
| gas-cal | 2.2 | 1.067 | 74 | 2.90 (+915) | 0.09 (-305) |
| gas-cal | 2.6 | overshoots ($f$ max 1.07) | - | - | - |
| gas-cal $\times 1.509$ (adverse plasma) | 1.8 / 2.2 / 2.6 | 0.923 / 0.922 / 0.926 | 776 / 382 / 181 | 0.61 / 1.24 / 2.06 | - |
| gas-cal $f_{red}$ 8 | 1.8 / 2.2 | 1.113 / 1.114 | - | 1.53 (+430) / 3.92 (+1036) | - |
| gBg gas 1.0 | 1.8 | 1.207 | 82 | 2.67 (+801) | - |
| pellet-cal | 1.8-2.6 | overshoots ($f$ max 1.49) | - | - | - |

### Size scan with peaked density and $\beta$ held at 2.76 % (`results/ledger_size.csv`)

Selected rows. Every row listed has $\beta$ on target and is inside the Sudo limit.

| model | R0 (m) | B (T) | P_aux | $f$ | $P_{fus}$ (GW) | $Q_{eng}$ nom (MWe) | $Q_{eng}$ adv (MWe) | cost (\$B) | $\Gamma_n$ (MW/m²) | passes |
|---|---|---|---|---|---|---|---|---|---|---|
| gas-cal | 10 | 11 | 100 | 1.060 | 3.05 | 2.90 (+962) | 1.28 (+123) | 12.5 | 5.1 | no |
| gas-cal | 12.74 | 9 | 0 | 1.069 | 3.04 | 4.19 (+1083) | 0.00 (-146) | 13.3 | 3.2 | no (adverse collapses) |
| gas-cal | 12.74 | 9 | 100 | 1.066 | 2.82 | 2.57 (+832) | 1.03 (+17) | 13.5 | 3.0 | no |
| gas-cal | 12.74 | 11 | 50 | 1.052 | 5.57 | 4.22 (+2006) | 2.88 (+928) | 19.0 | 5.9 | yes |
| gas-cal | **12.74** | **11** | **100** | **1.053** | **5.41** | **3.60 (+1858)** | **2.42 (+902)** | **19.0** | 5.7 | **yes (smallest)** |
| gas-cal | **15** | **9** | **50** | **1.060** | **4.40** | **3.60 (+1502)** | **1.56 (+232)** | **18.0** | 3.4 | **yes (cheapest)** |
| gas-cal | 15 | 9 | 100 | 1.061 | 4.26 | 3.03 (+1364) | 1.75 (+452) | 18.0 | 3.3 | yes |
| gas-cal | 18 | 9 | 0 | 1.055 | 6.72 | 4.47 (+2442) | 3.34 (+1261) | 24.8 | 3.7 | yes |
| gas-cal | 18 | 11 | 0 | 1.047 | 11.3 | 5.13 (+4261) | 4.58 (+3241) | 34.4 | 6.2 | yes |
| pellet-cal | 8 | 11 | 50 | 1.405 | 1.52 | 2.73 (+464) | 1.35 (+86) | 8.0 | 3.8 | no |
| pellet-cal | 10 | 11 | 0 | 1.394 | 2.78 | 4.64 (+1022) | 3.15 (+413) | 11.5 | 4.6 | yes |
| pellet-cal | **10** | **11** | **50** | **1.396** | **2.58** | **3.34 (+861)** | **2.25 (+422)** | **11.4** | 4.3 | **yes (smallest, cheapest)** |
| pellet-cal | 12.74 | 9 | 50 | 1.403 | 2.44 | 2.91 (+763) | 1.87 (+327) | 12.6 | 2.6 | no (just) |
| pellet-cal | 15 | 9 | 50 | 1.399 | 3.47 | 3.21 (+1132) | 2.36 (+667) | 16.4 | 2.7 | yes |

- Gas-cal: 33 rows are on target, with $f$ 1.047-1.088. 15 of them pass.
- Pellet-cal: 39 rows are on target, with $f$ 1.386-1.435. 16 of them pass.
- $f$ falls slightly with $R$ and $B$, because gyro-Bohm scaling favours size a little less than ISS04 does.
- Small machines at low P_aux have no burning branch at $\beta$ 2.76 % (thermal bistability). The iteration then
  lands on an ignited branch at $\beta$ 5-13 %, or collapses. Those rows are flagged off target and never pass:
  7 gas-cal rows and 1 pellet-cal row.
- The gas-cal row at 10 m / 9 T / 100 MW is on target but outside the Sudo limit.
- In the Sudo-density size scans with the Stellaris density shape, gas-cal and pellet-cal never pass. The best
  pellet-cal row is 22 m / 6 T / 100 MW at $f$ 1.091, giving 2.40 (+1146) / 0.48 (-342).
- The only Stellaris-shape row that passes is the gBg-1.0 bracket at 10 m / 11 T / 50 MW: $f$ 1.138, 4.95
  (+2923) / 1.38 (+117). It sits at $\langle n\rangle$ 5.3e20, $\beta$ 4.99 % (the 5 % validity cap),
  $P_{fus}$ 7.8 GW and $\Gamma_n$ 12.9 MW/m². That is an extreme operating point on a calibration W7-X does not
  support, so it is not counted.

## Caveats

- **Grid.** The size grid is R 8/10/12.74/15/18 m and B 9/11 T, so "smallest" means smallest on that grid.
- **Strict adverse case.** The adverse rerun holds density and heating at nominal. A plant would add heating or
  density control, so the adverse $Q_{eng}$ near ignition is a lower bound.
- **Geometry.**
  - The monoenergetic table comes from a sibling QI reactor, not from Stellaris itself. With the onlyQI table,
    neoclassical transport does not change the verdict.
  - With the two NTSS "QI_Er" tables (1/$\nu$ $D_{11}$ about 100 times larger) the plasma never reaches $\beta$
    2.76 %. Our electron-root solve on those tables is not benchmarked (see Benchmark 1).
  - Every verdict here therefore assumes that Stellaris has an effective ripple at the onlyQI level [A]. This was
    not checked on the Stellaris boundary.
- **Ion temperature.**
  - In the concept-2 and concept-3 passing rows, $T_{i0}/T_{e0}$ is 0.87-1.22, close to the 0.95 Stellaris
    assumed[^lion].
  - In the concept-1 heating scans with several hundred MW of ECRH, the ions run colder: $T_i/T_e$ 0.2-0.9 near
    $\beta$ 2.76 %.
  - In W7-X the model underpredicts the post-pellet $T_{i0}$ by 1.5-2 times.
- **Neutron wall load.** It is reported but not gated. At the smallest concept-2 machine (5.7 MW/m²) it is about
  2-3 times what is usually assumed for blanket materials. That figure is an assumption, not a cited limit.
- **Power balance.** The 38 runaway solves clamped at 80 keV are unphysical. They lie far above reactor $\beta$
  and do not enter any interpolation.

## What would change this verdict

1. **Steady density peaking at reactor scale.** This decides between concept 1 (killed) and concept 2 (meets the
   promote numbers). Two ways to test it:
   - a pellet-penetration and particle-pinch model for $a$ = 1.3 m and $T_{ped}$ of a few keV;
   - W7-X long-pulse pellet discharges that hold $a/L_n \gtrsim 1.5$ for many $\tau_E$.

   If steady peaking holds, concept 2 is promoted at 12.74 m / 11 T (3.60 / 2.42) or 15 m / 9 T (3.60 / 1.56).
2. **The D-T isotope exponent in QI turbulence.** A gyrokinetic run (GENE, stella or GX class) at reactor
   $a/L_n$, $a/L_T$ and $T_i/T_e$ would settle it, and would also test the $F(a/L_n)$ switch. $\mu = -0.5$ would
   lift concept 1 to $f$ 0.86-0.97, past the kill line. $c_{ei}$ is no longer a lever once W7-X is refitted.
3. **A steady W7-X discharge at $f \ge 1$** (not after pellets, not transient). That would turn the concept-3
   calibration into a measured base and promote the 10 m / 11 T machine.
4. **A wall-load limit of about 3.5 MW/m².** That would drop every 11 T machine. Concept 2 would rest on 15 m /
   9 T (3.4 MW/m², adverse 1.56) and concept 3 on 15 m / 9 T (2.7 MW/m², 3.21 / 2.36).
5. **The effective ripple of the Stellaris boundary itself** (DESC/simsopt plus a DKES, SFINCS or MONKES run). If
   it sits near the NTSS "QI_Er" configurations rather than onlyQI, every concept here would be killed on
   neoclassical losses.

## Response to review

`REVIEW.md` is kept unchanged. Each issue and what was done:

1. **Electron-ion exchange created energy (changes the verdict).** Agreed and fixed.
   - Fix: in `src/transport.py` the implicit exchange is now taken out of the electrons (`pe_nx = pe`; it was
     `pe + pei`).
   - Diagnostics: every solve records `P_cond_e`, `P_cond_i`, `P_src_net`, `P_exch` and `balance_rel`, and every
     reactor row carries them.
   - Rerun: the whole chain was rerun with `sh run.sh`.
   - Results match the reviewer's FIX=1 numbers to the printed digits:

     | quantity | new value |
     |---|---|
     | $C_{an}$ (gas-cal / pellet-cal) | 2.498 / 1.141 |
     | $C_{ADV}$ | 1.509 |
     | concept 2, smallest pass (12.74 m / 11 T / 100 MW) | 3.60 (+1858) / 2.42 (+902), \$19.0 B |
     | concept 2, cheapest pass (15 m / 9 T / 50 MW) | 3.60 (+1502) / 1.56 (+232), \$18.0 B |
     | concept 2, passing rows | 15 |
     | concept 3 (10 m / 11 T / 50 MW) | 3.34 (+861) / 2.25 (+422), \$11.4 B |

   - Verdicts: concept 1 stays killed, now at $f$ 0.714-0.882. Concept 2 now meets the numeric promote line, at
     $f$ 1.05-1.09. It is held at "survives" because its density profile is the W7-X post-pellet profile, which
     was measured only transiently. This is the same reason concept 3 is not promoted. The verdict table and the
     "What would change" list say this plainly.
2. **NTSS root pairing was reversed.** Agreed and fixed.
   - `src/bench_ntss_solver.py` now runs all three roots, reads NTSS's own root from its $E_r$ profile, and
     writes a `matched_root` block.
   - Paired correctly: onlyQI is -5.4 % in W, QI_Er finite-$\beta$ is +14 %, and QI_Er vacuum fails at 2.16x.
     This agrees with the reviewer (503 / 931 MJ).
   - The README now says that the onlyQI table, which drives every verdict, is benchmarked. The QI_Er
     electron-root behaviour is not reproduced, so the QI_Er sensitivity rows are marked as not benchmarked.
   - The README also says that NTSS cannot test the exchange term, because those cases have $T_e \approx T_i$.
3. **No global power-balance check; marginal $1/\nu$ check; Bosch-Hale references "from memory".** Fixed.
   - `src/checks.py` now has three global power-balance checks (W7-X conducted against net sources, ion flux
     against exchange, reactor case). All balance to the printed digit.
   - `src/verdict.py` summarises the balance over all 790 converged reactor solves: max error 2.0 %. The 38
     runaways clamped at 80 keV are excluded, and none of them brackets a verdict interpolation.
   - The marginal $1/\nu$ check is replaced by a deep-$1/\nu$ check (3.996 against 4, tolerance 0.02) plus a
     separate plateau-bent check.
   - The Bosch-Hale references are now UWFDM-1268 Table 6[^bh] (opened). Its coefficients are the ones coded in
     `physics.py`.
4. **README said the $h_{edge}$ default was 0; the code says 2.0.** Fixed in the README (Method). The code was
   right, and no number changes.
5. **Not every concept-1 variant was rerun with the fix.** The full rerun covers every variant:
   - pellet $c_{pinch}$ 0: 0.725 for gas-cal, 0.714-0.779 across variants;
   - the Sudo-density size scan: no pass; best nominal 1.33 (+218), adverse 0.47 (-364).

   The concept-1 ceiling over all 16 rows is 0.882 ($h_{edge}$ 5, pellet $c_{pinch}$ 1). That is above the
   reviewer's best of 0.849, so the margin to the 0.9 kill line is narrower than either the review or the old
   README stated, but it is still below the line.

   We also found that the $c_{ei}$ 0.5 sensitivity row (0.930) was an artefact: it changed $c_{ei}$ without
   refitting W7-X. The new `src/cei_recal.py` refits $C_{an}$ for $c_{ei}$ 0.5, 1 and 2. The concept-1 maximum
   is then 0.854. The unrefitted row is marked as withdrawn.

   The isotope exponent $\mu$ is the one remaining input that W7-X cannot constrain. With $\mu = -0.5$, $f$
   reaches 0.86-0.97, so it is named as concept 1's weakest input.

**Citation items.**
- arXiv 2405.12058 now carries its real title.
- The Zenodo database is described as SFINCS "DKES-like" coefficients.
- The 1.12e20 keV s m⁻³ triple product is credited to Grulke et al. (FEC 2025), not the IPP press release. The
  press release stays listed for the record discharge itself.
- The Stellaris-reconstruction mismatch (+18 % density, +14 % W) is stated beside the ledger check.

**Other corrections found while redoing the tables.**
- The He fraction is 10 %, not the 5 % the README said.
- The house-load line "total BOP 136.2" was the cooling-water, air and BOP item. The total recirculating power
  at that point is 314.8 MW.
- The $T_i/T_e$ caveat is updated for the fixed exchange.

**Reviewer scripts.** The scripts in `review/` patch the text `pe_nx = pe + pei` behind an assert. That line is
gone now, so `review/fix_rerun.py` and the scripts built on it stop at the assert when run against the fixed code.
They are left unedited as the reviewer's record. Their FIX=1 numbers are reproduced by `run.sh` itself.

## Sources

[^lion]: Lion et al., "Stellaris: a high-field quasi-isodynamic stellarator for a prototypical fusion power plant", Fusion Eng. Des. (2025); point A, Tables 4-5, Eq. 3, Eq. A.4. https://publikationen.bibliothek.kit.edu/1000179851/172386752
[^bozh]: Bozhenkov et al., "High-performance plasmas after pellet injections in Wendelstein 7-X", Nucl. Fusion 60 (2020) 066011, https://doi.org/10.1088/1741-4326/ab7867 [M]. Text read from a copy; doi opened.
[^grulke]: Grulke et al., "Overview of Wendelstein 7-X high-performance operation" (IAEA FEC 2025; Nucl. Fusion 66, 2026). https://www.ornl.gov/publications/overview-of-wendelstein-7-x-high-performance-operation/ [M]. Source of the 1.12e20 keV s m⁻³ triple product (about 2 s) and the critical $a/L_n$ near 1.
[^ipp]: IPP press release on the 2025 W7-X record discharge (no numeric triple product). https://www.ipp.mpg.de/5532945/w7x [M]
[^iss]: Yamada et al., "Characterization of energy confinement in net-current free plasmas using the extended International Stellarator Database" (ISS04), Nucl. Fusion 45 (2005) 1684. https://iopscience.iop.org/article/10.1088/0029-5515/45/12/024 . $\tau_{ISS04} = 0.134\,a^{2.28}R^{0.64}P^{-0.61}\bar n_{19}^{0.54}B^{0.84}\iota_{2/3}^{0.41}$.
[^ntss]: Lascas Neto et al., "Electron root optimisation for stellarator reactor designs" (2024), https://arxiv.org/abs/2405.12058 [X].
[^zen]: SFINCS "DKES-like" monoenergetic databases and NTSS profiles for that paper: https://zenodo.org/records/11302192 [X].
[^bh]: Bosch and Hale fits and tabulated D-T reactivity, as reproduced in UWFDM-1268, Table 6: https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1268.pdf [M]

Further inputs:
- DESC 0.17.4 (`desc-opt` on PyPI) with its bundled W7-X example equilibrium.
- Mavrin 2018 and Bosch-Hale fits as coded in cfspopcon 9.0.2 [X].
- Sudo density limit $n_{c} = 0.25\sqrt{PB/(a^2R)}$ (1e20 m⁻³, MW, T, m) [A, textbook form].
- Round 2: `research/novel/r2/SUMMARY.md`, `recent-results`, `killed-second-look`, `cost-scaling`,
  `blanket-gain`.
- Lab ledger: `reactor/plant.py`.

Assumptions and the ranges scanned:

| assumption | value | range scanned |
|---|---|---|
| $K_{CRYO}$ | 1.5 | 1-3 |
| $K_{COIL}$ | 2 | 1.5-3 |
| coil gap $D_{COIL}$ | 1.75 m | - |
| $\beta_{max}$ | 5 % | 4-6 % |
| $c_{pinch}$ | - | 0-2 |
| $\rho_{dep}$ | - | 0.7-0.85 |
| $\mu$ | 0 | -0.5 to +0.5 |
| $c_{ei}$ | 1 | 0.5-2 (with $C_{an}$ refitted) |
| $f_{red}$ | 4.5 | 1, 4.5, 8 |
| $h_{edge}$ | 2 | 0 (no switch fit), 2, 5 |
| $f_{He}$ | 0.10 | 0.05-0.15 |
| $T_{edge}$ | 0.2 keV | 0.1-2 keV |
| W7-X $\epsilon_{eff}$ | 0.009 | 0.006-0.018 |
| W7-X density shapes | read off the papers | - |
