# Round 3: thermal-barrier tandem mirror on 17-25 T HTS chokes

Track key `tandem-mirror`. Every number below is rerun by `sh research/novel/r3/tandem-mirror/run.sh`, which writes `results/`. Where to find them:
- verdict numbers: `results/verdict.json`;
- the full search of the under-100 m window: `results/window.json` and `results/window_points.csv`;
- scan points: `results/scan_points.csv`;
- benchmarks: `results/bench.json` and `results/anomaly.json`;
- calibration sensitivity: `results/calsens.json`;
- costs: `results/costs.json`.

This README was revised after the independent review (`REVIEW.md`). The section "Response to review" lists each issue and what was done. **The review changed verdict A from "killed" to "survives" (not settled).**

## Verdict

**Track rules (from the task).**
- **Kill** if the plug needs more than 2x the MINIMARS plug heating per unit of fusion power. The measure is $\kappa$:

  $$\kappa=\frac{P_{plug,abs}/P_{fus}}{16.55/1237}$$

  Here 16.55 MW is MINIMARS's absorbed barrier ECRH, plug ECRH and NB (both ends), and 1237 MW is its fusion power.
- **Promote** if $Q_{eng}\ge1.5$ at less than 100 m overall, with house loads held at design size.

**Lab gate.** Nominal $Q_{eng}\ge3$, and adverse $Q_{eng}>1$.

**Ledger conventions.** These follow reactor/plant.py:
- heating wall-plug efficiency 0.5;
- $\eta_{th}=0.40$;
- direct conversion of end losses $\eta_{dc}=0.6$, scanned 0.5-0.7, with its reject heat returned to the thermal cycle;
- neutron wall load capped at 3.3 MW/m², the MINIMARS design value; 5.0 MW/m² is run as a sensitivity.

**Adverse corner.** Plug-loss anomaly F = 2 and radial loss $k_\perp$ = 0.5 at the same barrier depth. Heating wall-plug 0.4, cryo x2, $\eta_{dc}$ 0.5. Site, fuel and pumping loads are held at the nominal design's size.

| Concept | Verdict | $Q_{eng}$ nominal (net) | $Q_{eng}$ adverse (net) | Decisive numbers | Weakest input |
|---|---|---|---|---|---|
| **A. Thermal-barrier tandem, under 100 m overall, 17-25 T chokes** (the round-2 concept) | **survives** (not settled: promoted at $\phi_b/T_e\ge6.06$, killed below 5.80) | At the deepest GAMMA-10-measured barrier ($\phi_b/T_e$ = 6.0), 25 T, $B_c$ 3.16 T, $L_c$ 64.6 m, 99.96 m overall: **1.48 (150 MWe)**. At the MINIMARS depth 6.32, same machine: **1.61 (174 MWe)**, which meets the promote rule. At 20 T with the barrier held at 2.4 T: 1.40 (133 MWe) at 6.0, 1.52 (157 MWe) at 6.32. | At 6.0: **1.14 (53 MWe)**. At 6.32: 1.27 (93 MWe). At 20 T, barrier 2.4 T: 1.07 (31 MWe) at 6.0, 1.19 (70 MWe) at 6.32. | Full window search (`window.json`): at $\phi_b/T_e$ = 6.0 the smallest $\kappa$ of any design with $Q_{eng}\ge1$ is 1.61 (1.56 for any design), and the best design has $\kappa$ 1.91. So 6.0 is not a kill. The kill line is crossed at $\phi_b/T_e$ < 5.80; at 5.7 every design is at $\kappa\ge2.12$. Promotion needs 6.06. ECRH coupling at the TMX-U lower bound ($f_{ec}$ 0.37-0.54): $Q_{eng}$ 1.09-1.25 (40-97 MWe) at 6.0 and 1.19-1.37 (78-128 MWe) at 6.32. $Q_{eng}$ = 1 needs $f_{ec}\ge$ 0.30 at 6.0. Nothing under 100 m comes near the lab gate of 3: the maximum is 1.77, at $\phi_b/T_e$ = 7.0. | Reactor-scale barrier depth $\phi_b/T_e$: 5.8 versus 6.06 separates kill from promote. Next is the ECRH absorption into hot electrons. |
| **B. Long thermal-barrier tandem, 125-155 m overall, 25 T** | **survives**, not reactor-grade | 125 m: 1.90 (296 MWe). 155 m: 2.16 (441 MWe), the highest anywhere in the scan. Both at $\phi_b/T_e$ 6.32. | 125 m: 1.52 (207 MWe). 155 m: 1.76 (343 MWe). | At 125 m, $\kappa$ is 0.96, 1.35 and 2.69 at $\phi_b/T_e$ 6.32, 6.0 and 5.5. At 155 m it is 0.71, 1.01 and 2.01. At $f_{ec}$ 0.37: 1.45 (201 MWe) at 125 m and 1.69 (346 MWe) at 155 m. It never reaches the lab gate of 3. | Same two inputs. |
| **C. Shortest machine at $Q_{eng}$ = 1** (25 T choke, 29.8 m central cell, 65.2 m overall, 407 MW fusion) | **killed** | 1.007 (1.6 MWe) by construction | 0.78 (-62 MWe) | $\kappa$ = 3.14 even at the design depth. Overnight cost 3.07 B\$ (r2 central world) or 2.01 B\$ (anchored world). At 17-20 T with the barrier held at 2.4 T, it needs 68.7-70.4 m, has $\kappa$ 3.35-3.48 and costs 3.23-3.33 B\$. | Same, plus the r2 cost model (±50% band). |

**Bottom line.**
- Whether the plug can be held at under 100 m now depends on one unmeasured number, the reactor barrier depth $\phi_b/T_e$.
  - At the deepest depth GAMMA-10 measured (6.0), a 25 T, 99.96 m machine needs 1.6-1.9x MINIMARS's plug heating per MW of fusion. That is inside the kill line. It gives $Q_{eng}$ 1.48 (150 MWe), adverse 1.14 (53 MWe).
  - At MINIMARS's assumed 6.32 it clears the promote rule: 1.61 (174 MWe), with margin 0.11.
  - Below 5.8 it is killed.
- ECRH coupling at the TMX-U lower bound (37-54% into hot electrons) keeps $Q_{eng}$ above 1, at 1.09-1.37, but below the promote line.
- Any promotion is against the brief's line (1.5), not the lab gate. No design at any length reaches 3. The best is 2.16, at 155 m.
- Round 2's 1.06-1.09 at 60 m was on a 0.35 ECRH wall-plug. The `eta035` ledger case gives 1.05-1.27 for the valid 60 m designs here, which brackets round 2.

## Method

### Model (1-D along the field line, `src/plug.py`, `src/central.py`, `src/design.py`)

**End cell.** Going outward along the field line:
- choke $B_{ch}$ (potential 0);
- thermal barrier $B_b=B_{ch}/R_{mb0}$, with potential dip $-\phi_b$;
- plug $B_a$, at potential $+\phi_c$ above the central cell;
- outer mirror $3.74\,B_b$, as in MINIMARS 8.98/2.40.

Plug length is $L_p=\mathrm{clip}(8\,\mathrm{m}\times2.4/B_b,\ 6,\ 16)$ m. This keeps MINIMARS's 8 m at 2.4 T and scales with gyro-radius. Overall length is $L_{tot}=L_c+2(L_p+10\ \mathrm{m})$, where the 10 m covers the expander and direct-converter tank.

**Central cell** (`central.py`).
- D-T at $T_i$ = 26.7 keV and $\beta$ = 0.6, with radius $a$ = 0.361 m at 3.16 T scaled at constant flux.
- Ion end loss uses Pastukhov confinement across $\phi_c$:

  $$\tau_{\parallel i}=\frac{\sqrt\pi}{2}\,\tau_{ii}\,G(R)\,\frac{\phi_c}{T_i}\,\frac{e^{\phi_c/T_i}}{1+T_i/2\phi_c},\qquad G(R)=\frac{2R+1}{4R}\ln(4R+2)$$

- Electron loss is over $\phi_e$. A fraction of alpha power is lost directly. Bremsstrahlung is included.
- A radial loss of $k_\perp$ times the axial ion loss is scanned over 0-10.
- The cell must be ignited. `solve_ignited` finds $T_e$ and $\phi_c$.

**Barrier and plug.**
- **Barrier depth.** $\phi_b=R_B\,T_e$ with $R_B$ scanned. MINIMARS has $R_B=132/20.9=6.32$ [X]. GAMMA-10 measured 5-6 [M].
- **Plug potential.** It comes from the Cohen strong-ECRH relation (UCRL-89286 eq. 3)[^tmxu1]:

  $$\frac{\phi_c}{T_e}=\Big[\tfrac{3\sqrt\pi}{4}\,\tfrac{R_{pb}-1}{R_{pb}}\,\tfrac{n_p}{n_b^*}\,e^{\phi_b/(T_e(R_{mb}-1))}\Big]^{2/3}-\ln\frac{n_c}{n_b^*},\qquad n_b^*=n_c e^{-\phi_b/T_e}$$

  The code solves this for the plug density $n_p/n_c$ that the sloshing ions must supply.
- **Plug powers** (`plug()`):
  - sloshing-ion NB absorption (425 keV beams, trapping current $I_{trap}$ from a pitch-angle trapping integral);
  - hot-electron ECRH (212 keV mean; collisional loss from a Monte-Carlo loss table in `hot_mc.py`/`ktable.py`, plus synchrotron);
  - warm-electron plug ECRH (Pastukhov electron loss across the barrier);
  - plug beta.
- **Other heating loads.** Mantle ECRH scales from MINIMARS's 19.9 MW at the same beta. The drift-pump antenna is 30 MW x $I_{trap}/157$ A (MINIMARS ANTENA estimate, 15 MW per plug [X]).
- **Loop.** The central and plug solutions are iterated to self-consistency (12 damped steps).
- **Valid point.** A point is valid if:
  - a state exists;
  - plug $\beta\le0.7$;
  - the last step changes plug power by less than 5%;
  - the neutron wall load $0.8P_{fus}/(2\pi(a+0.17\,\mathrm{m})L_c)$ is at most 3.3 MW/m². That is the MINIMARS design value, 3.28 MW/m² (UCID-20559 [X]).

  The wall-load cap was added after the review. A 5.0 MW/m² cap is run as a sensitivity case; it is the blanket inherent-safety limit quoted in UCID-20559 ch. 18 [X].

**Anomaly knobs.** `F` multiplies the collisional hot-electron and warm-electron plug loss; $k_\perp$ is the radial loss term.

**Calibration** (`bench.py` writes `calibration`). Run raw on MINIMARS's published state, the model's individual plug channels differ from MINIMARS Table 3-1 by 0.3-5x. Each channel therefore gets one factor fixed on MINIMARS[^mm]:

| Channel | Factor |
|---|---|
| hot ECRH | 0.641 |
| warm ECRH | 4.90 |
| NB | 2.68 |
| trapping current | 0.294 |
| axial-loss rate | 1.57 |
| prompt alpha-loss share | 0.607 |

So the model **reproduces MINIMARS by construction**. What it adds is how the plug cost moves, compared with MINIMARS, when choke field, central-cell length and field, barrier depth, anomaly and radial loss change. It cannot test whether MINIMARS itself is right. The experiments test that (benchmark section).

### Ledger (`design.ledger`, round-2 `common.generic_ledger` = reactor/plant.py constants)

$$Q_{eng}=\frac{P_{gross}}{P_{recirc}},\quad P_{gross}=\eta_{th}\,(P_{th}+0.9P_{pump})+\eta_{dc}P_{end},\quad P_{th}=1.2\,P_n+P_{th,x}+(1-\eta_{dc})P_{end}$$

The last term returns the direct converter's reject heat to the thermal cycle. It was added after the review and is worth about +0.03 on $Q_{eng}$; the `nodecheat` case drops it.

$$P_{recirc}=\frac{P_{EC,abs}/f_{ec}+P_{NB,abs}/f_{nb}+P_{dp}}{\eta_{heat}}+P_{cryo}+P_{pump}+p_{fuel}P_{fus}+P_{mag}+P_{site}+f_{site}P_{th}$$

**Nominal values.**
- $\eta_{heat}$ = 0.5, $\eta_{th}$ = 0.40, $\eta_{dc}$ = 0.6.
- ECRH absorption $f_{ec}$ = 0.95 (MINIMARS cavity assumption [X]).
- NB trapping $f_{nb}$ = 0.193 [X].

**House loads, scaled to the mirror's geometry.** They are the round-2 tandem formulas, not zero:
- cryo from cold surface ($2\pi\cdot2.2\,\mathrm{m}\cdot L_{cold}$ plus throats, scaled from ARC);
- site load from plan footprint, scaled from EU-DEMO's 70.6 MW;
- pumping, fuel cycle and magnet supplies on plant.py constants.

**Adverse corner.**
- Plasma: F = 2, $k_\perp$ = 0.5.
- Plant: $\eta_{heat}$ = 0.4, cryo x2, $\eta_{dc}$ = 0.5.
- Site, fuel and pumping loads are held at the nominal design's size.
- `adv_plant` is the same plant corner applied to the nominal plasma.

**Extra ledger cases** in every row of `scan_points.csv`:

| Case | Change from nominal |
|---|---|
| `dc05`, `dc07` | $\eta_{dc}$ 0.5, 0.7 |
| `nodrift` | no drift pump |
| `fec054`, `fec037` | $f_{ec}$ = 0.54, 0.37: hot-electron absorption from TMX-U, a measured lower bound (storage plus loss, UCRL-89286 Table III) |
| `fec020` | $f_{ec}$ = 0.20: risk case, below the TMX-U lower bound. This was the old 'measured' case, which misread the build-up rate as the absorption. |
| `nodecheat` | no reject heat from the direct converter (the pre-review ledger) |
| `eta035` | ECRH wall-plug 0.35 (round 2's value) |

### Scan (`src/scan.py`, `src/window.py`, `src/calsens.py`)

**Design scan** (`scan.py` → `scan_points.csv`, 444 rows).
- Choke groups:
  - 25 T, 20 T and 17 T with mirror ratio $R_{mb0}$ = 10;
  - 20 T and 17 T with the barrier field held at 2.4 T.
- Central-cell field $B_c$ 2.0-4.0 T; central-cell length $L_c$ 30-150 m.
- At the best points, sensitivity in $R_B$, F and $k_\perp$.
- Shortest machine at $Q_{eng}$ = 1 and 1.5, by bisection in $L_c$.

**Window search** (`window.py` → `window.json`, `window_points.csv`). Added after the review.
- The review found that the old kill at $R_B$ 6.0 rested on one point ($L_c$ 60 m, $B_c$ 3.16 T). It also found that the $L_c$ grid jumped from 60 to 75 m, which skipped the 95-100 m part of the window.
- `window.py` searches the whole under-100 m window:
  - every choke group;
  - $B_c\in$ {2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.16, 3.3, 3.5} T;
  - $L_c\in$ {45, 55 m, window edge}, where the window edge is the longest $L_c$ with $L_{tot}\le$ 99.96 m: 64.6 m at 25 T and 57.4-64.0 m for the others;
  - $R_B\in$ {5.5, 5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.32, 7.0}.
- For each $R_B$ it reports:
  - the best $Q_{eng}$ design;
  - the smallest $\kappa$ among designs with $Q_{eng}\ge1$ ("viable"), and among all valid designs;
  - the $f_{ec}$ that the best design needs for $Q_{eng}$ = 1 and 1.5;
  - $Q_{eng}$ at the TMX-U lower-bound coupling, $f_{ec}$ 0.37-0.54.
- The $R_B$ thresholds where the kill and promote rules switch are found by linear interpolation between grid values.
- This is done for both wall caps, 3.3 and 5.0 MW/m².

**Calibration sensitivity** (`calsens.py` → `calsens.json`). Added after the review.
- Each of the six calibration factors is set to 0.5x and 2x its MINIMARS value, one at a time. For the axial-loss rate it is 0.7x and 1.4x; for the prompt alpha-loss share it is 0.5 and 0.7.
- Each case is rerun at:
  - MINIMARS geometry;
  - the window-best design at $R_B$ 6.32;
  - the window-best design at $R_B$ 6.0.
- It reports $\kappa$, and $\kappa_{rel}=\kappa/\kappa_{MINIMARS}$ under the same perturbation, which is what the calibration claims to hold.

## Benchmark

### MINIMARS design point (24 T choke, 90 m, 3.16 T)[^mm]

| Quantity | Model (calibrated) | MINIMARS Table 3-1 [X] |
|---|---|---|
| $P_{fus}$ | 1206 MW | 1237 MW |
| $T_e$ | 20.8 keV | 20.9 keV |
| $\phi_c$ | 112 kV | 111 kV |
| $\phi_e$ | 158 kV | 158 kV |
| plug $\beta$ | 0.336 | 0.332 |
| trapping current | 156 A | 157 A |
| plug heating absorbed | 16.5 MW | 16.55 MW |
| $Q_p$ | 33.1 | 33.6 |
| $Q_{eng}$ | 1.86 (lab ledger, 291 MWe; `calsens.json` → `results.base.MINIMARS`) | 5.68 (MINIMARS's own ledger) |

**Uncalibrated model** (`bench.json` → `minimars`):
- hot ECRH 20.4 vs 13.1 MW;
- warm ECRH 0.43 vs 2.10 MW;
- NB 0.50 vs 1.35 MW;
- trapping current 533 vs 157 A;
- ignited at 905 MW, $T_e$ 25.9 keV.

Most of the gap from 5.68 to 1.86 is the lab's ledger:
- round-2 house loads, including a 69 MW footprint site load;
- heating wall-plug 0.5;
- the drift pump counted as heating.

The plasma model is not the cause. Round 2 found the same pattern (2.29 vs 5.35).

### GAMMA-10 (measured)[^g10a][^g10b]

| Test | Model | Measured / published |
|---|---|---|
| Cohen relation vs GAMMA-10's closed form, same inputs | ratio 1.016 | — |
| $T_e$ needed for $\phi_c$ = 0.8 / 0.7 kV at $\phi_b$ = 0.26 kV | 0.041 / 0.042 keV | 0.043-0.052 keV [M] |
| Electron Pastukhov loss vs GAMMA-10 consolidated formula | 0.69x, all $x$, both regimes | — |
| Barrier depth $\phi_b/T_e$ | design 6.32 | 5-6 [M] |
| Injected plug ECH / classical warm-electron loss | 7-730 | — |
| Ion Pastukhov $\tau$ = 96 / 45 ms reproduced at | $T_i$ = 0.45 / 0.25 keV | — (consistency check, not a fit) |
| Radial/axial loss with strong shear | — | $k_\perp<0.25$; 0.5 with weak shear [M] |

**Readings.**
- **Potentials.** The plug potential physics (the Cohen relation) is right to within its measured $T_e$.
- **Electron loss.** Our electron loss is 30% low against the GAMMA-10 formula. That makes the plug cheaper, so the kill result is conservative.
- **Plug power.** GAMMA-10 needed 7-730x more plug ECH than the classical loss the barrier holds back. Plug power in experiments is set by absorption and coupling, not by the classical loss.

### TMX-U (measured)[^tmxu1][^tmxu2][^tmxu3]

| Test | Model | Measured [M] |
|---|---|---|
| Hot-electron loss, west plug (UCRL-89286 Table III) | 1.5-4.4 kW classical, 12 cases of $W_h$, $n_e$, $f_{cold}$ | 18-27 kW (ratio 4-19) |
| Hot-electron decay time | 46 ms (our classical), 20 ms (authors' classical) | 20 ms; the authors conclude the loss is classical, so $F_{hot}\approx$ 0.4-1 |
| ECRH power absorbed by trapped hot electrons | design 0.95 | **37-54%** of 90 kW incident: storage 15-22 kW plus losses 18-27 kW (Table III). This is a lower bound, because about a third of the power is unaccounted for. The 15-22% that the paper quotes is the rate at which stored energy builds up, not the absorption. |
| Radial/axial loss under strong plugging | — | $k_\perp$ 2.5-20; 1.8-3.6 with floating end walls |

**What these mean for the model.**
- **Hot-electron loss.** The absolute Monte-Carlo hot-electron loss misses TMX-U by 4-19x. The authors' own classical estimate does match the measured decay. That is why the model uses a per-channel calibration to MINIMARS, not the absolute Monte Carlo, and why F (a loss multiplier over that calibration) is scanned.
- **ECRH coupling.** The measured coupling goes into the ledger as $1/f_{ec}$, run as `fec037` and `fec054`. That is 1.76-2.57x more injected ECRH than MINIMARS assumed (`verdict.json` → `injected_ECRH_factor_at_measured_coupling`).
- **Correction.** The pre-review README used 0.20 here, read from the 15-22% storage rate. The review was right, and this is corrected. 0.20 is kept only as the risk case `fec020`.

## Results

### Under 100 m: the full window search (wall cap 3.3 MW/m², `window.json`)

The decisive table. "Best" is the highest-$Q_{eng}$ valid design under 100 m. At every $R_B$ it is the 25 T choke at $B_c$ 3.16 T, $L_c$ 64.6 m, 99.96 m overall.

| $R_B=\phi_b/T_e$ | Best: $Q_{eng}$ nom (net) | Best: adverse (net) | Best: $\kappa$ | Smallest $\kappa$, designs with $Q_{eng}\ge1$ | Smallest $\kappa$, any valid design | $f_{ec}$ needed for $Q_{eng}$ 1 / 1.5 | $Q_{eng}$ at $f_{ec}$ 0.37 / 0.54 (net) | Rule outcome |
|---|---|---|---|---|---|---|---|---|
| 5.5 | 1.19 (78 MWe) | 0.90 (-48 MWe) | 3.75 | 3.04 | 2.67 | 0.54 / — | 0.86 (-82) / 1.00 (+1) | killed |
| 5.7 | 1.32 (114 MWe) | 1.00 (-0.2 MWe) | 2.82 | 2.36 | 2.12 | 0.41 / — | 0.96 / 1.11 | killed |
| 5.8 | 1.37 (128 MWe) | 1.05 (20 MWe) | 2.46 | 2.00 ($B_c$ 2.4 T, $Q_{eng}$ 1.01) | 1.91 | 0.37 / — | 1.00 / 1.16 | at the kill line |
| 5.9 | 1.43 (140 MWe) | 1.09 (38 MWe) | 2.16 | 1.79 | 1.72 | | | survives |
| **6.0** (deepest GAMMA-10 measurement) | **1.48 (150 MWe)** | **1.14 (53 MWe)** | 1.91 | **1.61** ($B_c$ 2.4 T, $Q_{eng}$ 1.05, 9 MWe) | 1.56 ($B_c$ 2.2 T, $Q_{eng}$ 0.89) | 0.30 / — | **1.09 (40) / 1.25 (97)** | survives |
| 6.1 | 1.52 (159 MWe) | 1.18 (68 MWe) | 1.70 | | | | | promoted |
| 6.2 | 1.55 (165 MWe) | 1.22 (79 MWe) | 1.53 | | | | | promoted |
| **6.32** (MINIMARS) | **1.61 (174 MWe)** | **1.27 (93 MWe)** | 1.35 | 1.20 | 1.18 | 0.25 / 0.73 | 1.19 (78) / 1.37 (128) | promoted |
| 7.0 | 1.77 (198 MWe) | 1.45 (136 MWe) | 0.80 | | | | | promoted |

At the best design for $R_B$ 6.0: $P_{fus}$ 864 MW, $Q_p$ 20.2, wall load 3.21 MW/m². For $R_B$ 6.32: 869 MW, $Q_p$ 23.9, wall load 3.22 MW/m².

**Thresholds** (linear interpolation in $R_B$):
- **Kill** ($\kappa>2$ for every design with $Q_{eng}\ge1$): $R_B$ < **5.80**. Taken over all valid designs, it is 5.76.
- **Promote** ($Q_{eng}\ge1.5$ under 100 m): $R_B$ ≥ **6.06**.
- **Promote margin at 6.32**: 1.606 - 1.5 = 0.11.
- **Lab gate** ($Q_{eng}$ 3): never met. The maximum under 100 m is 1.77, at $R_B$ 7.0.
- **ECRH coupling.** No $f_{ec}$ in 0-0.95 reaches $Q_{eng}$ 1.5 at $R_B\le$ 6.0. At 6.32 it needs 0.73, above the TMX-U lower bound of 0.37-0.54.

**Per choke group at $R_B$ 6.32 and 6.0**, best design at the window edge:

| Choke | $L_c$ (m), $B_c$ (T) | 6.32: $Q_{eng}$ (net) | 6.32: adverse (net) | 6.32: $\kappa$ | 6.0: $Q_{eng}$ (net) | 6.0: adverse (net) | 6.0: $\kappa$ | 6.0: smallest $\kappa$ with $Q_{eng}\ge1$ |
|---|---|---|---|---|---|---|---|---|
| 25 T | 64.6, 3.16 | 1.61 (174) | 1.27 (93) | 1.35 | 1.48 (150) | 1.14 (53) | 1.91 | 1.61 |
| 20 T, barrier 2.4 T | 64.0, 3.16 | **1.52 (157)** | 1.19 (70) | 1.59 | 1.40 (133) | 1.07 (31) | 2.17 | 1.83 |
| 17 T, barrier 2.4 T | 64.0, 3.16 | 1.47 (149) | 1.14 (55) | 1.73 | 1.37 (127) | 1.05 (19) | 2.27 | 1.94 |
| 20 T, $R_{mb0}$ 10 | 60.8, 3.16 | 1.32 (111) | 1.03 (14) | 2.20 | 1.14 (49) | 0.89 (-46) | 3.13 | 2.66 |
| 17 T, $R_{mb0}$ 10 | 57.4, 2.8 | 1.02 (5) | 0.81 (-68) | 3.08 | 0.87 (-37) | — | 4.19 | none |

**What this shows by choke.**
- **20 T with the barrier at 2.4 T** meets the promote rule at $R_B$ 6.32, and is not killed at 6.0.
- **17 T with the barrier at 2.4 T** survives at both depths.
- **At $R_B$ 5.8** the two barrier-2.4 T groups give 1.30 and 1.28 nominal, adverse 0.99 and 0.97. Their smallest viable $\kappa$ is 2.33 and 2.43, so they are killed there.

**Wall cap 5.0 MW/m² (sensitivity).**
- Higher $B_c$ becomes allowed. The best design moves to $B_c$ 3.5 T, at wall load 4.5 MW/m².
- At $R_B$ 6.32: 1.74 (267 MWe), adverse 1.36 (158 MWe), $\kappa$ 1.44.
- At $R_B$ 6.0: 1.56 (228 MWe), adverse 1.19 (97 MWe), $\kappa$ 2.09. This promotes on $Q_{eng}$, and is still not killed, because a viable design at $\kappa$ 1.61 exists.
- The promote threshold falls to $R_B$ 5.92; the kill threshold is unchanged at 5.80.
- **This case is not used for the verdict.** MINIMARS's own design value was 3.28 MW/m².

### Power flow at the window-best design, $R_B$ 6.32 (MW; `verdict.json` → `best_point_breakdown_MW`)

| Item | MW |
|---|---|
| $P_{fus}$ | 868.5 |
| $P_{th}$, including 28.7 MW of direct-converter reject heat | 1035.4 |
| Direct-conversion output | 43.1 |
| $P_{gross}$ | 461.0 |
| ECRH absorbed, plug | 14.4 |
| ECRH absorbed, mantle | 20.7 |
| ECRH injected | 37.0 |
| NB absorbed | 1.3 |
| NB injected | 6.5 |
| Drift pump | 27.6 |
| Heating wall-plug | 142.2 |
| Cryo | 8.1 |
| Site (footprint) | 72.8 |
| Other house loads | 64.0 |
| $P_{recirc}$ | 287.1 |
| $P_{net}$ | **173.9 MWe** |
| $Q_{eng}$ | 1.61 |

### Calibration sensitivity (`calsens.json`)

Each factor is varied one at a time, as set out in the Scan section.

| Case | $R_B$ 6.32: $\kappa$ | $R_B$ 6.32: $\kappa_{rel}$ | $R_B$ 6.32: $Q_{eng}$ | $R_B$ 6.0: $\kappa$ | $R_B$ 6.0: $\kappa_{rel}$ | $R_B$ 6.0: $Q_{eng}$ |
|---|---|---|---|---|---|---|
| base | 1.35 | 1.32 | 1.61 (174) | 1.91 | 1.86 | 1.48 (150) |
| hot ECRH x0.5 | 0.84 | 1.32 | 1.66 | 1.27 | **2.00** | 1.53 |
| hot ECRH x2 | 2.36 | 1.32 | 1.49 | 3.14 | 1.76 | 1.37 |
| warm ECRH x2 | | | | 2.20 | 1.93 | 1.45 |
| NB x2 | | | | 2.08 | | 1.40 |
| prompt alpha-loss share 0.7 | | | | 2.10 | | 1.43 |
| trapping current x2 | no ignited state | | | no ignited state | | |
| all valid cases, range | 0.84-2.36 | 1.313-1.328 | 1.49-1.76 | 1.27-3.14 | 1.76-2.00 | 1.37-1.63 |

**Readings.**
- **The relative number holds.** At 6.32, $\kappa_{rel}$ (plug cost compared with MINIMARS under the same perturbation) holds at 1.31-1.33 whatever the factor. The absolute $\kappa$ moves 0.84-2.36, because each factor moves MINIMARS's own plug cost too.
- **Factors MINIMARS cannot fix.** The kill rule is written against MINIMARS's published 16.55 MW, so the absolute $\kappa$ applies. A factor that MINIMARS's own numbers cannot fix (for example, hot-electron loss 2x higher) crosses the kill line at 6.0 ($\kappa$ 3.14).
- **$\kappa_{rel}$ at 6.0.** It crosses 2 only in one case, hot x0.5, at 2.00.
- **Trapping current x2.** No ignited state exists at either depth: plug beta reaches 0.35-0.44, and the trapping current is 313-357 A. MINIMARS geometry still solves.

### Scan-grid best design under 100 m, per choke ($L_c$ ≤ 60 m; nominal plasma: $R_B$ 6.32, F 1, $k_\perp$ 0)

The window search above supersedes these rows: they stop at $L_c$ 60 m. They are kept because the ledger cases are listed for every row.

| Choke | $L_c$ / $L_{tot}$ | $P_{fus}$ | $Q_p$ | $\kappa$ | $Q_{eng}$ nom (net) | adverse (net) | `fec037` (net) | `fec054` | `fec020` | `eta035` | `nodrift` | $\eta_{dc}$ 0.5 / 0.7 | `nodecheat` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 T, $B_c$ 3.16 T | 60 / 95.4 m | 808 MW | 22.1 | 1.46 | 1.54 (151 MWe) | 1.21 (72 MWe) | 1.14 (55) | 1.31 | 0.86 | 1.27 | 1.89 | 1.53 / 1.56 | 1.51 |
| 20 T, barrier 2.4 T | 60 / 96 m | 810 MW | 21.1 | 1.70 | 1.46 (138 MWe) | 1.14 (52 MWe) | 1.09 (37) | 1.25 | 0.83 | 1.19 | 1.85 | 1.44 / 1.48 | 1.43 |
| 17 T, barrier 2.4 T | 60 / 96 m | 810 MW | 20.3 | 1.85 | 1.42 (129 MWe) | 1.10 (39 MWe) | 1.06 (24) | 1.21 | 0.80 | 1.15 | 1.83 | 1.40 / 1.43 | 1.39 |
| 20 T, $R_{mb0}$ 10 | 60 / 99.2 m | 818 MW | 20.0 | 2.23 | 1.31 (107 MWe) | 1.03 (10 MWe) | 1.01 (2) | 1.14 | 0.78 | 1.05 | 1.76 | 1.30 / 1.33 | 1.28 |
| 17 T, $R_{mb0}$ 10, $B_c$ 2.5 T | 45 / 87.6 m | 307 MW | 10.6 | 3.60 | 0.82 (-41 MWe) | 0.65 (-90 MWe) | 0.63 (-116) | 0.71 | 0.51 | 0.66 | 1.02 | 0.81 / 0.83 | 0.79 |

**Notes.**
- At 17 T with $R_{mb0}$ = 10 the barrier field is only 1.7 T, and plug beta runs past 0.7 at longer central cells.
- $B_c$ = 2.0 T never ignites.

### Sensitivity at the scan-grid best points ($L_c$ 60 m; $Q_{eng}$ on the nominal ledger)

| | $R_B$ 7.0 | 6.32 | 6.0 | 5.5 | 5.0 |
|---|---|---|---|---|---|
| 25 T, $\kappa$ / $Q_{eng}$ | 0.87 / 1.71 (176 MWe) | 1.46 / 1.54 | 2.06 / 1.41 (128 MWe) | 4.05 / 1.14 (56 MWe) | 8.4 (invalid) |
| 20 T (barrier 2.4 T), $\kappa$ / $Q_{eng}$ | 1.06 / 1.63 | 1.70 / 1.46 | 2.33 / 1.34 | 4.45 / 1.09 | — |
| 17 T (barrier 2.4 T), $\kappa$ / $Q_{eng}$ | 1.24 / 1.56 | 1.85 / 1.42 | 2.43 / 1.32 | 4.42 / 1.08 | — |

The pre-review README read the 2.06 at $R_B$ 6.0 as the kill. At 64.6 m the same design gives 1.91, and the window holds viable designs down to 1.61 (see the window table). $\kappa$ falls roughly as $1/L_c$, so the jump in the $L_c$ grid decided that verdict.

**Anomaly and radial loss** (25 T / 60 m, $R_B$ 6.32):

| Case | $\kappa$ | $Q_{eng}$ |
|---|---|---|
| F 2, $k_\perp$ 0.5 | 2.46 | 1.43 (125 MWe) |
| F 3 | 3.33 | 1.37 |
| F 5 | 5.0 | 1.25 |
| $k_\perp$ 3 | 1.57 | 1.49 |
| $k_\perp$ 10 | 1.70 | 1.44 |

At 17-20 T with the barrier at 2.4 T and $k_\perp$ = 10, $\kappa$ is 1.95-2.06.

### Long machines (25 T, $B_c$ 3.16 T, $R_B$ 6.32) — concept B

| $L_c$ / $L_{tot}$ | $P_{fus}$ | $Q_p$ | $\kappa$ (7.0 / 6.32 / 6.0 / 5.5) | nom (net) | adverse (net) | `fec037` (net) | `fec054` | `eta035` | $\kappa$ at F 2, $k_\perp$ 0.5 |
|---|---|---|---|---|---|---|---|---|---|
| 90 / 125.4 m | 1205 MW | 33.3 | 0.57 / 0.96 / 1.35 / 2.69 | 1.90 (296 MWe) | 1.52 (207 MWe) | 1.45 (201 MWe) | 1.65 | 1.60 | 1.64 |
| 120 / 155.4 m | 1602 MW | 44.5 | 0.43 / 0.71 / 1.01 / 2.01 | 2.16 (441 MWe) | 1.76 (343 MWe) | 1.69 (346 MWe) | 1.90 | 1.87 | 1.23 |

At 155 m, `fec020` gives 1.32 (214 MWe) and `nodrift` gives 2.50.

### Shortest machines and cost (round-2 cost model; overnight, M\$; nominal $R_B$ 6.32) — concept C

| Target | Choke | $L_c$ / $L_{tot}$ | $P_{fus}$ | $Q_p$ | $\kappa$ | nom (net) | adverse (net) | central | anchored |
|---|---|---|---|---|---|---|---|---|---|
| $Q_{eng}$ = 1 | 25 T | 29.8 / **65.2 m** | 407 MW | 10.8 | 3.14 | 1.007 (1.6) | 0.78 (-62) | **3066** | **2013** |
| $Q_{eng}$ = 1 | 20 T, barrier 2.4 T | 32.7 / 68.7 m | 447 MW | 11.2 | 3.35 | 1.004 (0.9) | 0.78 (-69) | 3226 | 2160 |
| $Q_{eng}$ = 1 | 17 T, barrier 2.4 T | 34.4 / 70.4 m | 472 MW | 11.3 | 3.48 | 1.001 (0.2) | 0.78 (-73) | 3329 | 2253 |
| $Q_{eng}$ = 1 | 20 T, $R_{mb0}$ 10 | 46.4 / 85.6 m | 638 MW | 14.9 | 3.09 | 1.10 (33) | 0.87 (-50) | 4035 | 2722 |
| $Q_{eng}$ = 1 | 17 T, $B_c$ 2.5 T | 63.6 / 106.2 m | 430 MW | 15.6 | 2.35 | 1.002 (0.6) | 0.80 (-58) | 3634 | 2256 |
| $Q_{eng}$ = 1.5 | 25 T | 57.3 / 92.6 m | 771 MW | 21.1 | 1.53 | 1.50 (138) | 1.18 (60) | 4307 | 2744 |
| $Q_{eng}$ = 1.5 | 20 T, barrier 2.4 T | 62.9 / 98.9 m | 848 MW | 22.2 | 1.62 | 1.50 (152) | 1.18 (65) | 4583 | 2954 |
| $Q_{eng}$ = 1.5 | 17 T, barrier 2.4 T | 66.1 / 102.1 m | 890 MW | 22.4 | 1.67 | 1.50 (160) | 1.16 (64) | 4737 | 3071 |
| $Q_{eng}$ = 1.5 | 20 T, $R_{mb0}$ 10 | 74.8 / 114.0 m | 1014 MW | 25.4 | 1.73 | 1.50 (182) | 1.17 (77) | 5272 | 3430 |
| $Q_{eng}$ = 1.5 | 17 T, $B_c$ 2.5 T | 148.3 / 190.9 m | 986 MW | 37.3 | 0.94 | 1.50 (171) | 1.23 (92) | 6444 | 3790 |

**Notes.**
- **20 T, $R_{mb0}$ 10 at $Q_{eng}$ = 1.** It lands at 1.10, not 1.00, because shorter central cells at that choke give no valid state.
- **Every $Q_{eng}$ = 1 machine** has $\kappa\ge2.35$, so all are killed by the plug rule even at the design barrier depth. Their adverse corner is below 1.
- **Window-best designs** (99.96 m) cost 4638 / 2939 M\$ at $R_B$ 6.32 and 4742 / 3042 M\$ at $R_B$ 6.0 (central / anchored).

## Limits of this model

- **Calibrated to MINIMARS.** Each plug channel is calibrated to MINIMARS, so the model shows the change from MINIMARS, not an independent check of it. The raw channels disagree with MINIMARS by 0.3-5x, and the raw hot-electron loss disagrees with TMX-U by 4-19x.
  - `calsens.json` shows that the relative plug cost at $R_B$ 6.32 holds to ±1% whichever factor is changed (0.5-2x).
  - The absolute $\kappa$, which the kill rule uses, moves 0.84-3.14.
  - With the trapping-current factor doubled, no ignited state is found at reactor size.
- **Wall load.** It is capped at 3.3 MW/m², the MINIMARS value. The best designs at both $R_B$ sit at 3.2 MW/m², right on the cap. A 5 MW/m² first wall raises $Q_{eng}$ by about 0.1-0.15, but it was not a qualified design point in MINIMARS.
- **Simplifications.**
  - 1-D along the field line, with flat temperatures and a fixed radial profile.
  - $T_i$ fixed at 26.7 keV and $\beta$ fixed at 0.6.
  - No MHD stability: interchange is assumed held by the quadrupole/anchor, as in MINIMARS.
  - No microstability (e.g. sloshing-ion loss-cone modes).
  - No Fokker-Planck solution of the sloshing ions or the trapped barrier ions. The trapping current comes from a pitch-angle integral, calibrated.
- **Barrier depth is an input.** $\phi_b/T_e$ is set, not computed, and the verdict now turns on it within a narrow band: kill below 5.80, promote at 6.06 and above. Computing it needs a bounce-averaged Fokker-Planck code for barrier-ion pumping, which we did not have.
- **Errors that favour the concept.**
  - The electron Pastukhov loss is 0.69x the GAMMA-10 formula.
  - The kill measure counts only absorbed plug power; coupling losses enter $Q_{eng}$, not $\kappa$.
- **Window grid.**
  - $R_B$ steps are 0.1, with 0.12 between 6.2 and 6.32; the thresholds are interpolated.
  - $B_c$ steps are 0.14-0.2 T.
  - $L_c$ is only {45, 55 m, window edge}. Since $\kappa$ falls with $L_c$, the edge is where $\kappa$ is smallest for nearly every design.
- **Full run.** `run.sh` caches every point (`results/scan_cache.json`, `results/window_cache.json`). Deleting the caches forces a clean recompute: about 445 scan points and about 1000 window points, 0.2-3 s each. The script runs in resumable 4-minute chunks.

## What would change this verdict

1. **A measured or Fokker-Planck-computed barrier depth at reactor parameters.** This alone settles A.
   - At or above 6.06 with MINIMARS-like pumping, A is promoted on the brief's rule (25 T, 99.96 m, about 1.5-1.6).
   - At 5.8 or below it is killed.
   - The tool is a bounce-averaged Fokker-Planck code for barrier ions with drift pumping (a successor to MINIMARS's TDFP/FPPAC). It should be benchmarked on GAMMA-10's 5-6.
2. **ECRH absorption into hot electrons in a reactor-size cavity.**
   - At $R_B$ 6.0, $Q_{eng}$ = 1 needs $f_{ec}\ge$ 0.30. TMX-U's lower bound of 0.37-0.54 clears that, at 1.09-1.25.
   - No $f_{ec}$ up to 0.95 reaches 1.5 at 6.0.
   - At 6.32, promotion needs $f_{ec}\ge$ 0.73.
3. **A drift pump that costs far less than 15 MW per plug.** The `nodrift` case gives 1.89 at 25 T / 95 m, and 2.50 at 155 m. It still does not reach the lab gate of 3.
4. **Central-cell length.** $\kappa$ falls about as $1/L_c$ at fixed plug physics, because plug power is roughly fixed while fusion power grows with the central cell. So a looser length limit moves every rule outcome: the 125-155 m machines (B) have $\kappa$ 1.0-1.35 at $R_B$ 6.0. The pre-review statement that the kill "depends only on plug physics" was wrong.
5. **A different site-load convention.** The footprint rule gives 73 MW. A round-1-style 10 MW per 50 m rule would cut it to about 20 MW. A hand check puts that at about +0.3 on $Q_{eng}$. That moves the promote and $Q_{eng}$ numbers, not $\kappa$.

## Response to review

The review is in `REVIEW.md` (kept unchanged), and its reproduction script is in `review/`. Every item is accepted. Each was fixed in code and rerun; the numbers below come from the rerun.

1. **The kill at $R_B$ 6.0 rested on one point, and the $L_c$ grid skipped 95-100 m.** *Accepted; this changes the verdict.*
   - New `src/window.py` searches the whole under-100 m window: five choke groups, nine $B_c$ values, $L_c$ up to the 99.96 m edge, nine $R_B$ values from 5.5 to 7.0.
   - It reproduces the reviewer's numbers at 25 T, $L_c$ 64.6 m, $R_B$ 6.0:
     - $\kappa$ 1.558 at $B_c$ 2.2 T (review: 1.56);
     - $\kappa$ 1.905 at 3.16 T (review: 1.91);
     - every design at $R_B$ 5.7 has $\kappa\ge$ 2.120 (review: 2.12).
   - The smallest $\kappa$ among designs that make net power ($Q_{eng}\ge1$) is 1.61 at $R_B$ 6.0, so A is **not killed at 6.0**. The kill line falls at $R_B$ 5.80; over any valid design it is 5.76.
   - Verdict A changes from "killed" to "survives (not settled)".
2. **The promote margin and the smallest $\kappa$ at 6.32 were understated.** *Accepted.*
   - At the window edge (25 T, $B_c$ 3.16 T, 99.96 m): $Q_{eng}$ 1.606 (174 MWe), adverse 1.266 (93 MWe), $\kappa$ 1.35.
   - The promote margin is 0.11. The reviewer had 0.07 (1.574) before the direct-converter heat fix of item 7, which adds 0.03.
   - The smallest $\kappa$ is 1.18 over any valid design (review: 1.18), and 1.20 over designs with $Q_{eng}\ge1$.
   - The reviewer's reading is adopted: promoted at 6.32, surviving at 6.0, killed below 5.8. The promote threshold is $R_B$ 6.06.
   - The reviewer's 3.5 T point (1.71) is now excluded by the wall cap (item 5). It appears only in the 5 MW/m² sensitivity, at 1.74.
3. **TMX-U ECRH coupling misread (15-22% is the build-up rate, not the absorption).** *Accepted; the citation was wrong.*
   - From UCRL-89286 Table III: storage 15-22 kW plus losses 18-27 kW, out of 90 kW incident, gives 37-54%. That is a lower bound.
   - The ledger cases are now `fec037` and `fec054` (TMX-U), with `fec020` kept as a risk case. The `fec042` midpoint is dropped. `src/anomaly.py` records the corrected reading.
   - The claim "with measured coupling a machine under 100 m does not reach $Q_{eng}$ = 1" is withdrawn. At the window best, $Q_{eng}$ is 1.09-1.25 (40-97 MWe) at $R_B$ 6.0, and 1.19-1.37 (78-128 MWe) at 6.32.
   - The injected-power penalty is 1.76-2.57x, not 4.3-6.3x.
4. **$\kappa$ scales about as $1/L_c$; "depends only on plug physics" was wrong.** *Accepted.*
   - Check: 2.063 × 60/64.6 = 1.916, against the model's 1.905.
   - Item 4 of "What would change" is rewritten, and the window search (item 1) evaluates the window edge on purpose.
5. **Wall load was computed but not enforced.** *Accepted.*
   - `valid()` now rejects points above `WALL_MAX` = 3.3 MW/m², the MINIMARS design value (UCID-20559 Table 3-1, 3.28 MW/m² [X]). This removes $B_c\ge$ 3.3 T at the window edge.
   - `WALL_MAX_HI` = 5.0 MW/m² (UCID-20559 ch. 18 inherent-safety limit [X]) is run as a separate window sensitivity. It is reported and not used for the verdict.
   - The verdict designs (3.16 T) sit at 3.21-3.22 MW/m² and are unaffected.
6. **The calibration factors fit MINIMARS and were never perturbed.** *Accepted.*
   - New `src/calsens.py` perturbs each of the six factors, one at a time, at MINIMARS geometry and at both window-best designs.
   - The relative plug cost $\kappa_{rel}$ is robust: 1.313-1.328 at 6.32, 1.76-2.00 at 6.0.
   - The absolute $\kappa$ is not robust: 0.84-2.36 at 6.32, 1.27-3.14 at 6.0.
   - With trapping current x2 there is no ignited reactor state.
   - This is now stated in Limits, and the calibration remains a weak input.
7. **The direct converter's reject heat was missing from the ledger.** *Accepted.*
   - $(1-\eta_{dc})P_{end}$ is now added to $P_{th}$: 28.7 MW at the window best, worth +0.03 on $Q_{eng}$.
   - The `nodecheat` case keeps the old ledger. At 25 T / 95.4 m it gives 1.510, which reproduces the reviewer's independent ledger (1.510, 142 MWe).
   - MINIMARS on the lab ledger moves from 1.83 to 1.86 (291 MWe).
8. **Citation note (Cho FEC2004 reports $\phi_c$ about 3x higher than in 1992-2002).** *Noted, not used.*
   - The model does not take $\phi_c$ as an input. It computes $\phi_c$ from $\phi_b/T_e$ and $T_e$ through the Cohen relation, so a higher measured $\phi_c$ at GAMMA-10's $T_e$ does not enter directly.
   - The verdict input stays $\phi_b/T_e$. For it the track uses Saito 2001's measured 5-6.
   - Whether the 2004 high-$\phi_c$ discharges also had a deeper barrier relative to $T_e$ was not extracted. It is a cheap next check: a measured value at or above 6.06 would promote A on this model.
   - The sources list now records the result.

**Rerun.** After the fixes, `sh research/novel/r3/tandem-mirror/run.sh` was run end to end from the caches: rc 0, 7 min 24 s on a shared queue.
- `verdict.json`, `costs.json`, `bench.json` and `anomaly.json` came out byte-identical to the previous run.
- `window.json`, `calsens.json`, `scan.json` and `scan_points.csv` differ only in per-point timing fields (`t_s`, `wall_s`). `calsens.py` has no cache and recomputes every case.
- `scan_points.csv` (444 rows) is the old scan, re-evaluated with the new ledger and wall cap.

## Sources

[^mm]: MINIMARS interim report, UCID-20559 vol. 1, Table 3-1 (design point, plug power split, 3.28 MW/m² wall load); ch. 18 (blanket inherent safety, < 5 MW/m²): https://inis.iaea.org/records/44xmb-yqr86/files/17075114.pdf [X]. MINIMARS summaries: https://www.osti.gov/biblio/6072665, https://www.osti.gov/biblio/5521261 [X].
[^tmxu1]: TMX-U thermal-barrier results, UCRL-89286 (Cohen strong-ECRH relation eq. 3; west-plug hot-electron storage and loss powers, Table III; 15-22% build-up efficiency): https://www.osti.gov/biblio/5808168 [M].
[^tmxu2]: TMX-U thermal barrier, radial and axial confinement under plugging: https://www.osti.gov/biblio/6441174 [M].
[^tmxu3]: TMX-U further reports: https://www.osti.gov/biblio/5003365, https://www.osti.gov/biblio/6986276 [M].
[^g10a]: Saito et al., GAMMA-10 potential formation, J. Plasma Fusion Res. Series 4 (2001) 61 ($\phi_b/T_e$ "five through six"; $\phi_c$ 0.7-0.8 kV): https://www.jspf.or.jp/JPFRS/PDF/Vol4/jpfrs2001_04-061.pdf (also https://inis.iaea.org/records/8pqrf-1xf74) [M].
[^g10b]: Cho et al., GAMMA-10, IAEA FEC 2004 EX/9-6Rd (consolidated potential scaling; strong-shear radial confinement; $\phi_c$ about 3x the 1992-2002 values at higher ECH power, noted and not used): https://www-pub.iaea.org/MTCD/Meetings/PDFplus/fusion-20-preprints/EX_9-6Rd.pdf [M].
[^wham]: WHAM first plasma with 17 T HTS magnets (ANS Nuclear Newswire): https://ans.org/news/article-6242/wham-realta-gets-first-plasma-with-17-tesla-magnets-in-mirror-fusion-test [M].

Classical (no-barrier) tandem comparison and Hammir: arXiv 2411.06644 [X]. Lab ledger and house loads: reactor/plant.py and research/novel/r2/killed-second-look (common.py, tandem.py). Cost model: research/novel/r2/cost-scaling.

**Assumptions [N], with the range scanned:**

| Assumption | Nominal | Range scanned |
|---|---|---|
| Barrier depth $R_B$ | 6.32 | 5.0-7.0 |
| Anomaly F | 1 | 1-5 |
| $k_\perp$ | 0 | 0-10 |
| $\eta_{dc}$ | 0.6 | 0.5-0.7 |
| $f_{ec}$ | 0.95 | 0.20-0.95, plus the threshold solve |
| Calibration factors | MINIMARS values | 0.5-2x (axial 0.7-1.4x, alpha share 0.5-0.7) |
| Wall cap | 3.3 MW/m² | 3.3 and 5.0 MW/m² |
| Expander and direct-converter tank | 10 m per end | not scanned |

## Files

| File | Role |
|---|---|
| `run.sh` | Reruns everything. Uses `heavy --quick` in 4-minute resumable chunks, through `results/scan_cache.json` and `results/window_cache.json`. |
| `src/plug.py` | 1-D end-cell physics. |
| `src/central.py` | Central-cell balance. |
| `src/design.py` | Coupled solve, ledger including direct-converter reject heat, and wall-load caps. |
| `src/hot_mc.py`, `src/ktable.py` | Hot-electron Monte-Carlo loss table → `results/hot_K.json`. |
| `src/bench.py` | MINIMARS, GAMMA-10 and TMX-U benchmarks plus calibration → `results/bench.json`. |
| `src/anomaly.py` | Measured anomaly inputs, with TMX-U coupling corrected → `results/anomaly.json`. |
| `src/scan.py` | Design scan → `results/scan.json`, `results/scan_points.csv`. |
| `src/window.py` | Full search of the under-100 m window, both wall caps → `results/window.json`, `results/window_points.csv`. |
| `src/calsens.py` | Calibration-factor sensitivity → `results/calsens.json`. |
| `src/costs.py` | Round-2 cost model → `results/costs.json`. |
| `src/summary.py` | Rule checks → `results/verdict.json`. |
| `REVIEW.md`, `review/` | The independent review and its check script; not edited by the track. |
| `PROGRESS.md` | Step log. |

**Environment.**
- Physics: python 3.12 with numpy and scipy, in the repo's `.envs/sys` environment.
- Costs: the round-2 `costingfe` venv at `.envs/costingfe`.
- No other install is needed. The open mirror code already built in the lab (MCTrans++, in the round-2 centrifugal-mirror folder) is a 0-D centrifugal-mirror model with no thermal-barrier plug, so the plug model was written here.
