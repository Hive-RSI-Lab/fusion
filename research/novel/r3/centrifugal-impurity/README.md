# Round 3: the centrifugal mirror on impurities

Track key `centrifugal-impurity`. Everything below reruns with `sh run.sh` (about 30-60 min on a shared box; `RUN_SCANS=1 sh run.sh` also rebuilds the parameter scans and optima, several hours). Results land in `results/`. The digest is in `results/report_digest.txt` and the full numbers in `results/report.json`.

## Verdict

| Concept | Verdict | Q_eng nominal / adverse (net MWe) | Decisive numbers | Weakest input |
|---|---|---|---|---|
| Centrifugal mirror, 3 MV, realistic impurity mix | **killed** | Best 200 m column: nominal 1.43 (+44.7 MWe), adverse 0.95 (−7.1 MWe), round-2 ledger. With plant.py loads and 0.5 kW/m cryo/vacuum: 1.31 (+35.5) / 0.88 (−18.3). Long-column limit 1.79 / 1.45. Nominal Q_eng 3 is reached at no length. | Central realistic mix (W electrodes as in CMFX, TMX light-impurity floor, screened profiles): **Q_p = 3.87 < 4**. Its variants span 3.87-4.21, and the TMX light floor alone gives 4.22. The only measured centrifugal-mirror Z_eff (PSP-2, 2.4) gives 2.44. Unscreened radial profiles collapse the burn. | Radial heavy-impurity transport in the rotating frame (does $T$ peak more than $n$? anomalous $D$?), and the light-impurity floor (C, N, O) |
| Same, 5 MV | **killed** on the lab gate (Q_p itself survives) | Best 200 m: 1.75 (+76.5 MWe) / 1.11 (+15.6 MWe), ledger. plant.py loads: 1.58 (+65.2) / 1.01 (+2.0). Long-column limit 2.76 / 2.25 < 3. | Realistic central mixes give Q_p 7.08-7.30, but the best plant falls short of nominal Q_eng 3 at any length. The Q_p ≥ 4 points are thin (17 MW of fusion): they need 129-161 m to reach Q_eng 1 and give ≈1 MWe net at 200 m. | Exhaust/direct conversion efficiency (η_dc 0.6 nominal); the end-insulator leakage at 5 MV |
| Argon seeding at Z_eff 3 (round-2 claim Q_p 5.31) | **killed** | 3 MV: long-column 1.27 / 1.03, at 200 m 1.09 (+14.7 MWe) | With impurities in the ion viscosity (the drive), Ar at Z_eff 3 gives Q_p 2.53 at 3 MV and 5.14 at 5 MV, not 5.31 at ≤ 3 MV. The tolerable Ar on the TMX floor is $c_{Ar} \le 2.9\times10^{-4}$ (Z_eff +0.08), too little to act as a radiator. | Same transport input |

All Q_eng values include a 3 MW fixed house load, held at design size in the adverse corner.
- Nominal: η_th 0.40, M_n 1.15, η_dc 0.6.
- Adverse: η_th 0.33, M_n 1.08, η_dc 0.48, high insulator leakage.

The heating wall-plug of 0.5 never enters: every optimum has $P_{aux}=0$, and the drive is DC (η 0.9).

The 3 MV plant rows are upper bounds for the realistic mix. They come from the light-floor scan (`tmx`), and the realistic mix only adds metals to it. **Promotion fails twice.**
- Q_p ≥ 4 is not reached at 3 MV.
- Even the clean-floor points with Q_p ≥ 4 need 123 m (ledger) to 149 m (plant.py loads) just for Q_eng = 1. At 200 m they give 1.23 / 0.95 (+1.9 / −0.5 MWe).

## What changed from round 2

1. **Impurities belong in the drive.** MCTrans++ builds its ion viscosity (the momentum loss the drive must replace) from the fuel ions alone. A multi-species classical viscosity (`code/transport.py`) raises it by roughly $Z_{eff}^{1.35}$. At the round-2 best point (3 MV), O at Z_eff 3 falls from Q_p 3.54 (round-2 physics) to 1.27, and Ar from 5.24 to 1.80 (`results/checks.json`). The patch (`code/patch_r3.py`) adds this as switch `MCT_S_VISC` and its kin. With every switch off, the binary prints byte-identical output to pristine MCTrans++ (`results/benchmark_patch_identity.json`).
2. **Self-consistent He ash, dilution and line radiation** (`code/mixpoint.py`): own ash alone takes the round-2 best point from 6.0 to 4.9.
3. **The round-2 "minimum plant" of ≈1.3 km was the plant with the smallest fusion power, not the shortest one.** Here the minimum plant is the shortest column with nominal Q_eng = 1. For the clean floor that is a dense point of 8-10 m, but its Q_eng stays below about 2.5 at any length.

## Method

### Chain
1. **Sources** (`code/sputter.py`, `code/insulator.py`, `code/civ.py`, `code/sources.py`):
   - CX-neutral and ion sputtering of the outer wall and end plates;
   - insulator erosion (hBN or Al2O3);
   - the critical-ionisation-velocity (CIV) neutral limit.

   Each source gives an influx per species, $S_z$ (atoms/s per 20 m column).
2. **Profiles in the rotating frame** (`code/profiles.py`). The axial part is the centrifugal plus ambipolar potential along a field line:
$$\frac{n_z(s)}{n_z(0)}=\exp\!\Big[-\frac{Z e\,\Delta\phi(s) + \tfrac12 m_z\Omega^2\big(r_0^2-r(s)^2\big)}{T_i}\Big]$$
   The radial part is the classical zero-flux condition of an impurity against the fuel: the impurity is screened when $\eta = d\ln T/d\ln n$ is large enough.
3. **Content and confinement** (`code/sources.py`). Radial diffusion in an annulus of width $w$ with classical $D$ (or $D_{an}$) and the profile drift gives $\tau_z$ and the steady content $c_z = S_z\tau_z/N_e$. When the content grows without bound, it is held for $T_{op}=1$ day.
4. **Critical concentration** (`code/critgrid.py`). For each species, a bisection at fixed geometry plus a 20-step local re-optimisation finds the $c_{crit}$ where the best Q_p = 4.
5. **Realistic mixes** (`code/realmix.py`). There are 46 combinations of wall (W / steel / graphite), source knobs (low / central / high), transport (screened, $D_{an}$ = 1 or 10 × classical, unscreened) and voltage (3, 5 MV). Each mix is run through MCTrans++ with self-consistent $T_e$, ash, dilution, radiation and pickup heating:
   - first at the TMX-optimum geometry;
   - then a 20-step local Nelder-Mead.

   The result is a lower bound on that mix's best Q_p. A mix is "collapsed" when it has no burning solution (fuel fraction ≤ 0.05 or Z_eff > 6).
6. **Plant** (`code/report.py`). MCTrans++ is linear in column length $L$, so gross $=aL+b$ and recirculating $=cL+d$. Two conventions are used:
   - the round-2 ledger, recirc $= (P_{drive}+P_{CIV}+P_{ins})/0.9 + P_{aux}/\eta_{aux} + 0.05\,P_{gross} + P_{fix}$;
   - reactor/plant.py loads, $0.0076\,P_{fus} + 0.0535\,P_{th} + p_L L + P_{fix}$, with $p_L$ = 0, 0.5, 2 kW/m [A].

   In both, $P_{fix}=3$ MW.

### Source and transport knobs [A] (scanned, `code/sources.py`)

| Knob | low | central | high |
|---|---|---|---|
| profile shape (edge/centre $n$, $T$) | 0.3, 0.1 | 0.3, 0.3 | 0.1, 0.1 |
| $D_{an}$ / classical | 1 | 0 | 0 |
| SOL decay length λ (m) | 0.005 | 0.02 | 0.05 |
| CX energy fraction on wall $f_E$ | 1 | 0.5 | 0.2 |
| prompt re-entry fraction $f_{in}$ | 0.05 | 0.1 | 0.3 |
| edge neutral multiplier | 1 | 1 | 10 |
| end-plate ion energy | 2 keV | 20 keV | 160 keV |
| end-plate distance | 10 m | 5 m | 3 m |
| insulator erosion fraction | 1e-3 | 1e-2 | 3e-2 |
| light floor C, N, O each | 0.1 % | 0.4 % (TMX bound [M]) | 0.83 % + Fe 0.05 % (PSP-2 Z_eff 2.4 [M]) |

Walls and electrodes:
- **W** is W/W/W with an hBN insulator. W-coated grounding electrodes are what CMFX uses [M][^cmfx].
- **steel** is Fe with an Al2O3 insulator.
- **graphite** is C walls, W electrodes and an hBN insulator.

Note that "central" uses the *unscreened-shape* transport knob in the matrix, and the realistic-mix runs then apply each transport variant explicitly.

## Benchmarks

| Model | Published | Ours |
|---|---|---|
| MCTrans++ r3 binary, switches off | pristine MCTrans++ 32bcd23[^mct] output | byte-identical at 3 points (sha256 in `results/benchmark_patch_identity.json`) |
| Reactor point, Schwartz et al. 2023 Table 5[^sch] | $T_e$ 56, $T_i$ 45 keV, Mach 4.5 | 56.3, 44.7, 4.54 (`results/reference.json`) |
| Multi-species viscosity, Braginskii[^brag] | $\eta_1$ 0.51, $\kappa_\perp$ 4.66 (Z = 1) | 0.512, 4.677 |
| Axial impurity limits, Kolmes, Ochs, Fisch 2025[^kol25] | 0.5, −0.75, −0.833 | exact (`results/profiles.json`) |
| Radial screening thresholds, Kolmes et al. 2018[^kol18] | −2, −1.333 | exact |
| Annulus diffusion time vs $w^2/12D$ | analytic | 14.817 vs 14.780 (0.25 %) |
| Sputter yields D→Fe, D→W, Eckstein fit vs measured (Jacob et al. 2016[^jac]) | measured Table 1 | mean log ratio Fe −0.07 (max 0.32), W −0.04 (max 0.28). Yamamura (RustBCA formulas[^rbca]) −0.32 / −0.62, so the Eckstein fit is used |
| Length linearity of MCTrans++ | — | 2.874 / 2.870 / 2.870 MW/m at 10 / 20 / 40 m |
| Bosch-Hale DT reactivity | Bosch & Hale 1992 | rel. error 1.4e-4 |

## Results

### 1. Best Q_p for each light-impurity floor ($B_{max}$ 25 T, multi-start Nelder-Mead; `results/optimum.json`)

| floor | 3 MV | 3.5 MV | 4 MV | 4.5 MV | 5 MV |
|---|---|---|---|---|---|
| clean + own ash | 5.96 | 7.86 | 9.21 | 8.47 | 10.67 |
| trace (CNO 0.1 % each) | 5.90 | 6.86 | 7.66 | 9.01 | 10.01 |
| TMX (CNO 0.4 % each)[^tmx] | **4.22** | 5.11 | 5.94 | 6.61 | 7.29 |
| PSP-2 (Z_eff 2.4)[^psp] | 2.49 | 2.98 | 3.44 | 3.95 | 4.43 |
| O at Z_eff 3 | 1.82 | 2.22 | 2.63 | 3.05 | 3.52 |
| Ar at Z_eff 3 | 2.53 | 3.15 | 3.78 | 4.41 | 5.14 |

The floor 4 → 4.5 MV dip is a Nelder-Mead local optimum. It is kept as printed.

### 2. Critical concentrations at Q_p = 4 (`results/critical.json`)

| floor, V | W | Fe | Ar | CNO each | O | C | B | Al |
|---|---|---|---|---|---|---|---|---|
| TMX, 3 MV | 2.8e-5 | 1.5e-4 | 2.9e-4 | (floor) | | | | |
| clean, 3 MV | 2.2e-4 | ≥ 2.7e-4 | 2.1e-3 | 3.6e-3 | 9.3e-3 | 1.6e-2 | 2.2e-2 | 3.9e-3 |
| TMX, 5 MV | 4.2e-4 | 2.1e-3 | | | | | | |
| clean, 5 MV | 6.8e-4 | 3.3e-3 | 6.3e-3 | 1.0e-2 | | | | |

### 3. Rotating-frame profiles (`results/profiles.json`)

**Axial.** Heavy ions are pushed out of the throat and toward the midplane. At the mirror throat C sits at 1.6e-8 of its midplane density and W at 1e-144, so all impurity content is in the central cell.

**Radial.** The result depends on the relative peaking $\eta=d\ln T/d\ln n$.
- With $T$ more peaked than $n$ (edge/centre $n$ 0.3, $T$ 0.1), impurities are screened: core/edge 0.005-0.07.
- With $T$ as peaked as $n$, the classical flux pushes heavy ions inward: O is enhanced ×5-30, and W has no steady state (its content grows ≈10 $c_{edge}$ per $\tau_i$).

Classical $D \approx 1.5$-$2.8\times10^{-5}$ m²/s. This is the single input that splits "survives" from "collapses".

### 4. Realistic mixes, MCTrans++ Q_p (`results/realmix.json`)

**3 MV.** Q_p, with Z_eff without ash in brackets. "Budget" is $\sum c/c_{crit}$ for the metals on the TMX floor.

| Sources | Transport | W walls | steel | graphite |
|---|---|---|---|---|
| central | screened | **3.87** (1.67; budget 1.60) | 4.06 (1.58) | 4.17 (1.53) |
| central | screened, $D_{an}$ = 1× | 4.10 | 4.15 | 4.21 |
| central | $D_{an}$ = 10× | 4.08 | 4.21 | 4.20 |
| central | unscreened | collapse (Z_eff 75) | collapse (20) | collapse (8.5) |
| low (CNO 0.1 %) | screened / $D_{an}$ | 5.70-5.72 | 5.70-5.80 | 5.80-5.81 |
| low | unscreened | collapse | collapse | 2.57 |
| low + TMX light floor | screened | 4.19 | 4.18 | 4.22 |
| high (PSP-2 floor) | screened | collapse (8.4) | 1.36 | 1.84 |

Light floor alone: TMX 4.22, PSP-2 2.44.

**5 MV:**
- central screened 7.08 (W), 7.20 (steel), 7.28 (graphite); all transport variants with a sink give 7.08-7.30;
- unscreened: W and steel collapse, graphite 2.61;
- TMX floor alone 7.29, PSP-2 4.30.

So the Z_eff a centrifugal mirror sees comes out as:
- 1.5-1.7 at 3 MV when C, N, O sit at the TMX bound and heavy ions are screened;
- 1.1 if the light floor were ten times cleaner than anything measured in a mirror;
- 2.4-8 when the floor is PSP-2-like or heavy ions are not screened.

The light floor carries most of the Z_eff. The metals take the last 5-10 % of Q_p.

### 5. Plants (`results/report.json`, `plants_scan`; P_fix 3 MW)

$L^*$ is the shortest column with nominal Q_eng = 1. "Long" is the $L\to\infty$ limit $a/c$.

| Floor, V, convention | $L^*$ | long nom / adv | best at 200 m: nom (net MWe) / adv (net MWe) |
|---|---|---|---|
| TMX 3 MV, ledger | 11 m | 1.79 / 1.45 | 1.43 (+44.7) / 0.95 (−7.1) |
| TMX 3 MV, plant.py + 0.5 kW/m | 15 m | 1.35 / 1.09 | 1.31 (+35.5) / 0.88 (−18.3) |
| TMX 3 MV, Q_p ≥ 4 only | no point | — | — |
| clean 3 MV, ledger | 8 m | 2.53 / 2.06 | 1.67 (+66.4) / 1.00 (+0.2) |
| clean 3 MV, Q_p ≥ 4 only, ledger | 123 m | 2.53 / 2.06 | 1.23 (+1.9) / 0.95 (−0.5) |
| clean 3 MV, Q_p ≥ 4 only, plant.py + 0.5 kW/m | 149 m | 1.73 / 1.39 | 1.12 (+1.0) / 0.85 (−1.4) |
| PSP-2 3 MV, ledger | 30 m | 1.26 / 1.01 | 1.12 (+14.9) / 0.64 (−105) |
| O Z_eff 3, 3 MV, ledger | 616 km | 1.02 / 0.83 | 0.95 (−9.5) / 0.64 |
| TMX 5 MV, ledger | 4 m | 2.76 / 2.25 | 1.75 (+76.5) / 1.11 (+15.6) |
| TMX 5 MV, plant.py + 0.5 kW/m | 5 m | 1.82 / 1.46 | 1.58 (+65.2) / 1.01 (+2.0) |
| TMX 5 MV, Q_p ≥ 4 only, ledger / plant.py | 129 / 161 m | | 1.20 (+1.7) / 0.89; 1.08 (+0.7) / 0.80 |
| clean 5 MV, ledger | 3 m | 3.67 / 3.01 | 2.11 (+73.1) / 1.58 (+42.0); Q_eng 3 at 14 km |

The realistic-mix points themselves sit at the Q_p-optimal geometry: $n_e = 1.2\times10^{18}$ m⁻³ and 1.6 kW/m of fusion. Their own $L^*$ is 7.2 km at 3 MV and 1.8 km at 5 MV (ledger), and Q_eng at 200 m is 0.06 (`plants_realistic`). High Q_p and high power density are different points, and no point at 3 MV has both.

### 6. What an impurity scheme would have to achieve (`results/report.json`, `pumping`, `argon`, `neutrals`)

**Pumping (3 MV, W walls, central sources, screened).**
- Core W is 4.4e-5 against $c_{crit}$ 2.8e-5, with natural $\tau_z$ = 182 s.
- A removal channel must hold the effective W confinement at ≤ 114 s, i.e. an extra sink with $\tau_p \le 306$ s ≈ 0.8 $\tau_i$. Equivalently, the W source must drop ×1.6.
- High sources need $\tau_p \approx 5$ s (0.013 $\tau_i$) for W, or 16-24 s for Fe; that is not credible.
- Unscreened profiles need a sink at all, since the content otherwise grows without bound.
- Even perfect metal pumping leaves the TMX light floor at 4.22. That is 5 % margin, wiped out by ash or neutral uncertainty. So the real target is the light floor: C, N, O each $\lesssim 0.1$ % (the "low" row, Q_p 5.7) instead of the 0.4 % TMX measured.

**Argon seeding.**
- Tolerable core Ar on the TMX floor at 3 MV: $c_{Ar}\le2.9\times10^{-4}$ (2.1e-3 on a clean floor, 6.3e-3 at 5 MV).
- That translates to a core influx $S_{max} = c_{crit}N_e/\tau_z$:
  - 2.5e11 /s (unscreened shape, classical $D$, $\tau_z$ = 8e4 s);
  - 3.4e13 /s (screened, $\tau_z$ 585 s);
  - 4.9e14 /s ($D_{an}$ = 10×).
- With the computed expander-to-core reach $f_{reach} = 1.8\times10^{-3}$, the expander puff limit is $5.6\times10^{-7}$ to $1.1\times10^{-3}$ Pa m³/s per 20 m column.
- Argon cannot be the radiator that round 2 assumed: at Z_eff 3 it costs more than half of Q_p.

**Neutrals.**
- CX drag alone takes the TMX point from 4.22 to 4 at 1.17× the MCTrans++ edge neutral density ($n_0/n_e = 3.7\times10^{-8}$).
- CMFX infers $n_0 \approx 2.4\times10^{14}$ m⁻³ at $n_e \approx 3\times10^{18}$[^cmfx], i.e. $n_0/n_e$ 2.2e3 times higher.
- The CIV limit puts core neutrals below 6e13 m⁻³ (`results/civ.json`).

**End insulator (3 MV, nominal).**
- 3 m long, 33 Gy/s, 8.9 kW leakage per end. In the high case 6 MW per end, which is what the adverse corner carries.
- CMFX attributes its arcing to the insulator design[^cmfx].

## Caveats
- The `mixpoint.py` guard against a truncated MCTrans++ print was added after `optimum.json`, the scans and most critgrid jobs ran. It only changes cases that had crashed, so those files are unaffected.
- `report.py` once double counted insulator heat in the plant.py convention (adverse corner only). It is fixed, and every number here is from after the fix.
- `floor|3|Fe` is a lower bound: the bisection never left Q_p ≥ 4 on its bracket.
- The realistic-mix Q_p is a 20-step local search from the TMX optimum, so it is a lower bound on each mix's best Q_p. The full multi-start costs about 10 h per mix on a shared box. Metal sources are evaluated at the TMX point.
- Radial transport is classical (plus a scanned anomalous $D$) in a 1-D annulus. No gyrokinetic or kinetic model of impurities in a supersonically rotating plasma exists in an open code we could run here.

## Install
- MCTrans++ is reused from the round-2 build (`research/novel/r2/centrifugal-mirror`, upstream github.com/ianabel/MCTrans at 32bcd23).
- `code/build_r3.sh` copies it to `.envs/mctrans/MCTrans-r3`, applies `code/patch_r3.py` and rebuilds; `run.sh` calls it only when the binary is missing.
- Python needs numpy and scipy only. Mavrin radiation coefficients are copied from the open TORAX tables into `code/atomic.py`.

## What would change this verdict
1. **A measured radial impurity profile in CMFX or WHAM** (CXRS of C/O or W, against $T_i(r)$ and $n(r)$). If $T$ is shown to peak well above $n$ and the light floor is ≤ 0.1 % each, then 3 MV Q_p is 5.7. That would pass the track's Q_p line but not the lab gate: the long-column limit at 3 MV is ≤ 2.5.
2. **Edge neutrals.** A measured $n_0/n_e$ within 1.2× of the MCTrans++ value, not the ≈2000× CMFX infers.
3. **A larger direct-conversion efficiency** or a shorter exhaust path. The gate shortfall (long-column 1.79 at 3 MV, 2.76 at 5 MV) is set by drive power against fusion power, not by impurities. Q_eng nominal ≥ 3 needs Q_p ≈ 7-8 *at a dense point*, which no mix reaches at ≤ 5 MV.
4. **A kinetic impurity model** (Gkeyll-class) showing inward pinch suppression in the rotating frame, with no sink needed.

## Sources
Tags: [M] measured, [X] modelled by the source, [N] new (ours), [A] assumption.

[^cmfx]: CMFX first results, arXiv 2505.23047, https://arxiv.org/abs/2505.23047. Used for: W-coated grounding electrodes [M]; arcing attributed to the insulator design [M]; inferred edge neutral density 2.35-2.4e14 m⁻³ [X]; Z_eff 3 assumed in their POPCON [A]; $n \approx 3\times10^{18}$ m⁻³ [M].
[^mct]: Schwartz, Abel et al., MCTrans++, arXiv 2304.01496, https://arxiv.org/abs/2304.01496; code https://github.com/ianabel/MCTrans.
[^sch]: Same paper, Table 5 reactor column [X].
[^psp]: PSP-2 Z_eff ≈ 2.4 [M] (Volosov 2009), as quoted in arXiv 2304.01496, section on prior experiments.
[^tmx]: O. T. Strand, "Study of impurities in the Tandem Mirror Experiment using extreme-ultraviolet spectroscopy", 1982, https://www.osti.gov/biblio/5012308. C, N, O, Ti "less than 0.4 % for each species" [M].
[^kol25]: Kolmes, Ochs, Fisch, arXiv 2504.18634, https://arxiv.org/abs/2504.18634 (axial impurity distribution in rotating mirrors) [X].
[^kol18]: Kolmes, Ochs, Fisch, arXiv 1801.06591, https://arxiv.org/abs/1801.06591 (radial impurity transport, rotating plasma) [X].
[^brag]: S. I. Braginskii, Rev. Plasma Phys. 1 (1965), transport coefficients for Z = 1 [X].
[^jac]: W. Jacob, K. Sugiyama, K. Schmid et al., "Sputtering of iron, chromium and tungsten by energetic deuterium ion bombardment", Nucl. Mater. Energy (2016), doi 10.1016/j.nme.2016.05.016 (publisher page refused access; numbers read from the open preprint EUROfusion WPPFC-PR(16)15940). Table 1 yields [M], Eckstein fit parameters [X].
[^rbca]: Yamamura & Tawara 1996 formula as coded in RustBCA (formulas.py, materials.py) [X].
- WHAM impurity survey (Yu, 2025), https://wippl.wisc.edu/wp-content/uploads/2025/06/Yu_WHAM_Impurities.pdf. C, F, and tentatively Fe, O, Cu, N in WHAM; the source rate grows with heating power [M, qualitative].
- MCX rotation (EPS 2007), https://lac913.epfl.ch/epsppd3/2007/pdf/P2_098.pdf [M].
- Mavrin 2018 radiation fits, doi 10.1080/10420150.2018.1462361, as tabulated in TORAX [X].
