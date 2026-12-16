# Round 3, track `hybrids`: seven hybrids aimed at the losses that kill the round-2 survivors

Rerun everything with `sh run.sh` from this folder (`sh run.sh --force` recomputes the cached per-case parts). All
verdict numbers below are read from `results/` (the summary is `results/ranking.csv`; every case is listed in
`results/tables.md`).

## Verdict

Lab gate: nominal $Q_\mathrm{eng}\ge 3$ (heating wall-plug 0.5, $\eta_\mathrm{th}=0.40$) **and** adverse
$Q_\mathrm{eng}>1$. The adverse corner is plant.py `r2_corner` (wall-plug 0.40, cryo $\times 2$, house loads held at
the nominal design size) plus each concept's own adverse physics, listed in its row. House loads (cryo, pumping, tritium
plant, magnet and pulsed-power supplies, site) come from the reactor/plant.py conventions, scaled to each machine's
geometry. A hybrid that does not beat its own parent in the same box by more than 3 % is killed. The parent is the same
code with the hybrid's added mechanism switched off. G, whose claim is a smaller plant, must also pass the gate at a
$P_\mathrm{fus}$ at least 10 % below its parent's (best of 8 optimiser seeds each). This rule was fixed after seeds 1-2
and before seeds 3-8 were run.

| rank | concept | verdict | $Q_\mathrm{eng}$ nominal (net MWe) | $Q_\mathrm{eng}$ adverse (net MWe) | decisive numbers | weakest input |
|---|---|---|---|---|---|---|
| 1 | **G**: thermal-barrier tandem mirror whose end cells run on alpha power channelled out of the central cell | killed (adds too little; promoted before review) | 4.28 (+2051) at $P_\mathrm{fus}$ 5.00 GW, 235 m overall; $\phi_c/T$ solved self-consistently, no dumped surplus | 1.50 (+979), with plug power $\times 3$ ($f_\mathrm{phys}=3$) | Parent in the same model: 4.02 (+2003) / 1.48 (+947), so G's robust objective is +6.4 % (passes the 3 % rule). Smallest gate pass, best of 8 seeds each: G **1907 MW** (+682 / +0 MWe, 171 m) against the parent's **2043 MW** (+737 / +122, 169 m), only 6.7 % smaller, below the 10 % size rule. The plugs take only 3-5 % of $P_\alpha$, so channelling saves about 40 MWe at 5 GW. Fails at 1 GW (2.41 / 0.80), inside the round-2 box (2.58 / 0.86) and at adverse $f_\mathrm{phys}=10$ (2.36 / 0.75). The pre-review 1588 against 2142 MW gap came from spending a dumped surplus (review issue 1). | The plug law $n_p(\phi_c)$ (Cohen relation with MINIMARS barrier dip $L_b$ 4.2 [X], scanned 2-6) and the plug ECRH wall-plug efficiency 0.5 [N]: at 0.325 G is 17.7 % smaller (1908 against 2320 MW, best of 4 seeds) and +11.5 % on the objective, so it would pass both rules; the verdict flips on this input. The channelled share needs a wave path from central cell to end cells that no source identifies [N]. |
| 2 | **D**: QI stellarator in hot-ion mode via alpha channelling to ions plus ash pumping | killed (adds nothing) | 3.96 (+695) at 1.99 GW | 1.32 (+251), $f_\mathrm{ren}$ 0.8, $k_i$ 1.5, wave loss 0.2 | With $T_i/T_e$ free for **both**, the parent gives 4.08 (+706) / 1.36 (+282) at 2.00 GW. Classical electron-to-ion transfer does the job without waves. The earlier gain (3.81 / 1.36 against 2.85 / 1.88) came from pinning the parent at $T_i=T_e$. | ISS04 confinement renormalisation $f_\mathrm{ren}$ (1.0 nominal, 0.8 adverse). Shared with the parent, so it is not a hybrid question. |
| 3 | **E**: long-column SFS Z pinch plus a direct converter on the end outflow, with a Be/FLiBe blanket | killed | 2.55 (+136) at 353 MW, anchor adiabat, wall load ≤ 3 MW m$^{-2}$ | 0.88 (−22): yield ×0.3, 1 % C, field recovery 0.5, direct converter 0.34 | Parent with the same blanket ($M_n$ 1.59): 2.42 (+124) / 0.81 (−38). The converter adds +0.13 nominal and +0.07 adverse, which is not enough. 3.58 / 1.08 is reached only at a neutron wall load of 42.8 MW m$^{-2}$. On the FuZE adiabat: 0.92 / 0.25. On the measured Levitt 2024 adiabat: 0.47 (−308) / 0.17 (−830). | Pinch adiabat $K=Ta^{4/3}/N^{2/3}$ (anchor [X]). Direct-converter efficiency 0.60 nominal [X] / 0.34 adverse [N]. |
| 4 | **A**: centrifugal mirror with alpha channelling into the rotation drive | killed | 1.87 (+880) at 3.59 GW, 3 MV | 1.07 (+82), O 3 %, $\varepsilon$ 0.20 | Parent 1.45 (+550) / 1.06 (+61). Passes only at 5 MV (3.17 / 1.56), above round 2's 3 MV ceiling. At 3 MV it needs $\varepsilon\ge0.8$ for nominal 3.25. | Insulator voltage (3 MV). Channelled share $\varepsilon$. |
| 5 | **B**: tandem central cell with rotating (centrifugal) end plugs | killed | best 1.71 (+2408) at 10.6 GW | not run (fails nominal) | 1159 valid states, 46,360 evaluations. Only 26 states beat a plain rotating mirror of the same length. | Plug voltage ceiling, which B inherits from A's parent. |
| 6 | **C**: diamagnetic-bubble ($\beta\to1$) GDT with helical (SMOLA-type) plugs | killed | 0.91 (−264) at 5 GW | 0.23 (−24,791): ×10 resistivity, $\rho_i$ layer floor, no plug gain | Nominal-only optimum: 4.42, collapsing to 0.16 adverse. Parent bulk GDT: 0.20 / 0.16. | Boundary-layer width $\lambda$ (classical against kinetic). Helical plug factor $S$. |
| 7 | **F**: plasma-jet liner imploding a mirror-held magnetised target | killed | 0.22 (−43,877) | 0.10 (−103,235) | Target gain 0.07 at LH17-calibrated coupling $\eta_c$ 0.44. The cliff at $\eta_c$ 0.34-0.35 is never reached in a cylinder that keeps mirror end loss. | Liner-target coupling $\eta_c$. |

No hybrid survives and none is promoted. G was promoted before review. Once the central-cell potential is solved self-consistently for both machines (review issue 1), G still passes the gate, but it beats its own parent by only 6.4 % in the robust objective and is only 6.7 % smaller, so it is killed under the size rule. That kill rests on the plug ECRH wall-plug efficiency: at round 2's 0.325 G is 17.7 % smaller (1908 against 2320 MW) and +11.5 % on the objective, which would pass both rules, but it would still need a wave path from central cell to end cells that no source identifies. The finding the lab can use is the parent thermal-barrier tandem. In this model it passes at 2.0-2.4 GW, but only with a free radius of 0.6-1.0 m, plug ECRH at wall-plug 0.5, a 25 T choke and $\beta$ up to 0.6, and it fails inside the round-2 box. That is the round-4 question below. D dies on a mechanism check. That check is shown in full because it is the kind of artefact that can promote a hybrid falsely.

## The hybrids: physics case for each

Each hybrid takes a round-2 survivor or weak survivor, names the loss that kills it in round 2[^r2], and adds one
mechanism from another concept aimed at that loss. Each is checked against the work the lab has already done:
research/invent (the hybrids there are not repeated here) and the research/search harness families.

**A. Centrifugal mirror plus alpha channelling into the rotation drive.**
- *Loss attacked:* round 2 killed the centrifugal mirror at a 3 MV insulator. The drive power for viscous and parallel
  losses at the Mach number needed for confinement exceeds what a 3 MV electrode can supply cheaply.
- *Mechanism:* Fetterman & Fisch[^ff10] showed that waves can extract alpha energy as $E\times B$ potential energy
  in a rotating plasma ("alpha channelling to rotation"). Up to about 60 % is possible in principle[^zf10]. This
  replaces electrode power with fusion power. Channelling also takes energy from the alphas, so less of it heats the
  electrons.
- *Model:* MCTrans++[^mct], patched so that the channelled share is removed from electron heating, re-solves the
  operating point.
- *Outcome:* channelling halves the electrode power but leaves the voltage ceiling, viscous heating and the parallel
  loss at the throat. A inherits the parent's 3 MV wall.

**B. Tandem mirror with rotating end plugs.**
- *Loss attacked:* the tandem's plugs need expensive neutral-beam and ECRH power.
- *Mechanism:* centrifugal confinement in short, rotating end cells makes the plug potential electrostatically.
  The central cell is a plain tandem cell.
- *Outcome:* the plugs inherit the same voltage ceiling and their own parallel end loss. The brute force found no state
  with nominal $Q_\mathrm{eng}\ge3$.

**C. Diamagnetic-bubble GDT plus helical plugs.**
- *Loss attacked:* a gas-dynamic trap needs a length of kilometres for reactor $n\tau$.
- *Mechanism:* Beklemishev's diamagnetic confinement[^bek] puts the plasma into a field-free bubble. The particle
  time is then set by a thin resistive boundary layer, $\tau_n\approx(\sqrt{15}/4)(a/\lambda)\tau_\mathrm{GDT}$, a
  gain of $a/\lambda\sim10^3$. The SMOLA helical mirror[^smola] cuts the axial flux further, by a factor $S$.
- *Outcome:* the gain rests on the layer staying at the classical resistive width. With the layer at a few ion Larmor
  radii (his own caveat) the gain is gone, and the plug factor needs collisional multiple-mirror action, which fails at
  10 keV.

**D. QI stellarator in hot-ion mode via alpha channelling.**
- *Loss attacked:* in round 2 the QI stellarator fails at $f_\mathrm{ren}=0.8$, because ISS04 $\tau_E\propto P^{-0.61}$.
- *Mechanism:* at fixed $\beta$, putting more of the pressure in hot ions gives more fusion per pascal. Channelling
  waves move alpha energy straight to ions and expel cooled alphas, giving shorter ash residence $\rho=\tau_\mathrm{He}^*/\tau_E$.
- *Model:* two-species 0-D power balance with signed Spitzer exchange $P_{ie}$, Sudo density limit, $\beta\le5\,\%$ and
  wave losses charged at the heating wall-plug.
- *Outcome:* channelling looks like a gain when the parent is pinned at $T_i=T_e$. Once both machines may choose
  $T_i/T_e$, the parent reaches the same point through $P_{ie}$. The hybrid search space contains the parent
  ($f_\mathrm{ch}=0$, $\rho=3$), and its best is 3 % below the parent's, which is optimiser scatter. Channelling adds
  nothing, so D is killed.

**E. SFS pinch plus end-outflow direct converter.**
- *Loss attacked:* the long-column SFS pinch[^shum] loses its axial outflow (enthalpy, flow energy and the column's
  remaining heat) through the electrodes, and the parent sends that power to a 40 % thermal cycle.
- *Mechanism:* a magnetic-nozzle or grid direct converter, as on the TMX ends (48 % net measured[^barr83]; 65 %
  projected for a two-stage Venetian blind[^ucrl73]), recovers it at a higher efficiency. A Be/FLiBe blanket raises
  $M_n$ from 1.2 to 1.59.
- *Model:* the round-3 sibling's 0-D pulse model, copied verbatim; its anchor design point is reproduced to $1.6\times10^{-4}$.
- *Outcome:* the converter acts only on the end losses, about a fifth of the pulse energy, so it cannot lift the
  adverse corner above 1.

**F. Plasma-jet liner onto a mirror-held magnetised target.**
- *Loss attacked:* the PJMIF target is unmagnetised, so conduction to the liner sets the gain needed; the mirror's
  steady confinement is too short.
- *Mechanism:* compress a mirror-confined, pre-magnetised target with a jet-formed liner.
- *Model:* a thin-shell 0-D model benchmarked on LH17[^lh17]. The model is optimistic (see benchmark).
- *Outcome:* the cylinder converges as $a^{-2}$, which is much weaker than a sphere. The mirror ratio collapses as the
  compressed field approaches the throat field, so the end loss opens during the compression. F inherits both parents'
  losses: target gain 0.07.

**G. Thermal-barrier tandem plus channelled alpha power in the end cells.**
- *Loss attacked:* the round-2 tandem is conditional at 1.06-1.09 because the end cells (sloshing ions and ECRH) and
  the barrier pumping are bought at 25-50 % wall-plug.
- *Mechanism:* use waves in the central cell to extract a share $\varepsilon$ of the born alpha power and deliver it to
  the end-cell plasma, replacing wall-plug plug power. Any surplus returns to central-cell ions. The trapped-ion pumping
  power $P_\mathrm{trap}$ is **not** reduced, and wave losses ($0.05\,\varepsilon P_\alpha$) are paid at the heating wall-plug.
- *Outcome:* this attacks the one recirculating power that does not shrink with size in a tandem. Once the
  confining potential is solved self-consistently (review issue 1), the plugs need only 3-5 % of $P_\alpha$. G then
  beats its parent by 6.4 % in the robust objective but is only 6.7 % smaller, so it is killed under the size rule.

## Method

Every concept uses the same pipeline (src/common.py):

1. A Latin hypercube of 4000 points over the design box. Log-scaled variables are sampled in log space.
2. A batched $(1+\lambda)$ evolution strategy from the best 16 points: 40 generations, $\lambda=64$, step 0.08 of the box.
3. A Powell polish of the best point.

**Objectives:**
- `robust`: maximises $\min(Q_n/3,\,Q_a)$, so a design is judged on whichever half of the gate binds.
- `nomonly`: nominal only, reported to show what an adverse corner removes.
- `minP` (G): minimises $P_\mathrm{fus}$ subject to $Q_n\ge3$ and $Q_a\ge1$.

**Evaluations per case:**

| concept | evaluations per case | why fewer |
|---|---|---|
| C, D, G | 44,960 | — |
| B | 46,360 | — |
| A | 4180 | each point is a MCTrans++ solve |
| E, F | 6800 | pulse ODE models |

Spearman rank correlations of every input against the objective are stored with each case.

**Ledger:** src/ledger.py is a copy of reactor/plant.py's house-load ledger. It reproduces plant.py to a relative error
$\le 2.2\times10^{-16}$ on its own test points. The engineering gain is

$$Q_\mathrm{eng}=\frac{\eta_\mathrm{th}\,(M_n P_n + P_\alpha + P_\mathrm{heat}) + \eta_\mathrm{dc}P_\mathrm{dc}}{P_\mathrm{heat}/\eta_h + P_\mathrm{house}},$$

with per-concept terms (end-loss converter in E and G, drive electrodes in A and B). House loads are sized at the
nominal design and **held** at the adverse corner:
- cryo $\times2$ at the adverse corner;
- pumping 1 % of $P_\mathrm{th}$;
- fuel cycle $0.0076\,P_\mathrm{fus}$;
- magnet supplies;
- site floor plus footprint scaling plus $0.0435\,P_\mathrm{th}$.

Net electric power is $P_\mathrm{gross}-P_\mathrm{recirc}$. A tandem's footprint is its overall length times the
blanket radius, not a torus.

**Blanket multiplier $M_n$:** the lab default 1.2 is used where the hybrid does not claim a blanket (A, C, D, G).
E and F claim the round-2 Be/FLiBe blanket gain, 1.59 nominal and 1.2 adverse. Their parents get the same blanket
(E's parent had $M_n$ 1.2 before review; fixed, review issue 6). Sensitivity cases at 1.59 are reported for A
(2.19 / 1.02) and G (smallest gate pass 1.30 GW, against 1.54 GW for the parent, self-consistent model).

## Benchmarks

| model | published result | this folder | file |
|---|---|---|---|
| MCTrans++ (A, B), commit 32bcd23 plus the round-2 patch plus the alpha-channel patch | arXiv 2304.01496 reference case: $T_e$ 56.3, $T_i$ 44.7 keV, Mach 4.54[^mct] | $T_e$ 56.3, $T_i$ 44.7 keV, Mach 4.54 against the paper's 56 / 45 keV. The "identical" check at $\varepsilon=0$ is the patched code against the unpatched code's own output (code against code), not against the paper. Drive power: the code reports 62.5 MW against the paper's $P_\mathrm{in}\approx20$ MW (Table 5: $P_{\parallel i}$ 8.6, $P_\mathrm{CX}$ 2.1, $P_\mathrm{visc}$ 9.0 MW). The difference is the parallel term: the build counts the parallel loss at the throat, $R_\mathrm{exh}=R_\mathrm{max}$ (the paper's pessimistic option), giving $6\times8.6=51.4$ MW at $R_m=18/3=6$, while the table uses $R_\mathrm{exh}=R_\mathrm{min}$. 51.4 + 8.95 + 2.1 = 62.5 MW. $P_\alpha$ 24.9 and $P_\mathrm{visc}$ 8.95 MW match the paper's 25 and 9.0. At $\varepsilon=0.39$: $T_e$ 49.8, $T_i$ 49.2, Mach 4.83 (electron heating cut, as intended) | results/bench_mctrans.json |
| Bubble GDT (C) | Beklemishev 2016 example: $\lambda$ 0.2 mm, $\tau_\mathrm{GDT}$ 50 µs, $\tau_E$ 0.1 s, $n\tau_E$ $1.4\times10^{21}$[^bek] | ratios 1.02, 1.02, 0.91, 0.89 | results/hyb_C.json `benchmark` |
| QI stellarator (D) | Stellaris A design[^stellaris]: $\tau_E$ 1.46 s | ISS04 model at the published point: 1.257 s (−14 %, pessimistic). Classical alpha ion share at 10 keV: 0.17 (Stix) | results/hyb_D.json `benchmark` |
| QI stellarator (D) on the lab ledger at the fixed published point | round 2: 2.0-2.7 at $f_\mathrm{ren}$ 1, 0.99-1.13 at 0.8 | 1.67 (+429) at 8 keV, 1.54 at 10 keV, 0.99 at 14 keV. At $f_\mathrm{ren}$ 0.8: 0.90. Adverse 0.73. This model is **harsher** than round 2's | results/check_D_stellaris.json |
| SFS pinch (E): sibling r3/sfs-long-column anchor design | $Q$ 2.594 (+100.0 MWe) / 0.5713 (−67.96) | reproduced to relative error $\le1.6\times10^{-4}$ | results/hyb_E.json `benchmark` |
| Liner model (F) | LH17[^lh17]: case 2a $G$ 22, 2b (no alpha) $G$ 0.577, 2c (Bohm) $G$ 0.84, 2d $G$ 2.41 | calibrated $\eta_c$ 0.439 on 2b: 0.578. Then 2a 46.6 and 2d 39.5 (model too optimistic, ×2 to ×16). The model has no Bohm term, so 2c gives 46.6 | results/hyb_F.json `benchmark` |
| Liner model (F): physics constants | Bosch-Hale $\langle\sigma v\rangle$(10 keV) $1.136\times10^{-22}$; ideal ignition 4.3 keV[^ign]; bremsstrahlung $5.34\times10^{-37}$ (NRL) | $1.5\times10^{-4}$, $2\times10^{-4}$, $1.1\times10^{-3}$ relative error | results/hyb_F.json |
| Tandem (G) | MINIMARS published $Q_\mathrm{eng}$ 5.35[^mm]; round-2 tandem model points | round-2 model with MINIMARS efficiencies: 4.60. With lab efficiencies: 2.29. The three round-2 points are reproduced exactly except bremsstrahlung (+6 %, this folder adds $Z_\mathrm{eff}$ and the relativistic term) | results/hyb_G.json `benchmark` |

Every benchmarked model is either close (MCTrans, C, the E sibling, the G points) or errs in favour of the concept
(F by ×2 to ×16; G's lab-efficiency tandem is below MINIMARS). The exception is D, where the model is harsher than
round 2 at the published Stellaris point. D's kill does not rest on that bias, because it compares hybrid and parent
inside the same model. F is killed even though its model is optimistic.

## Results

The headline cases follow; `results/tables.md` lists every case, with its best design point.

### G: tandem plus channelled alpha power in the end cells (results/hyb_G_phic.json; superseded: results/hyb_G.json)

**Model after review (src/hyb_g_phic.py).** The track's first model (src/hyb_g_tandem.py) pinned the confining
potential at $\phi_c/T=4.4$ (MINIMARS) and made plug power independent of $\phi_c$. Its optima were over-ignited: the
central cell had a surplus of 100-570 MW that left as end loss. G could spend part of that surplus on its plugs and
the parent could not (review issue 1). The revised model treats G and the parent the same way:
- $X=\phi_c/T$ is free at the nominal point and $X_a$ at the adverse corner (range 1.5-7).
- Plug density follows the thermal-barrier relation of Cohen 1983 and Matsuda-Rognlien, quoted in UCRL-89771 p. 11[^tmxu]:
  $\phi_c=T_e\{[(n_p/2n_c)(n_c/n_b)^{4/3}]^{2/3}-\ln(n_c/n_b)\}$. Hence $n_p\propto(X+L_b)^{3/2}$ with
  $L_b=\phi_b/T_e=4.2$, from the MINIMARS barrier dip of 126 kV at 30 keV [X]; scanned 2-6.
- Plug ECRH power scales as $n_p^2$ and plug beta as $n_p$. The Pastukhov end loss uses $X$.
- Barrier pumping $P_\mathrm{trap}$ does not depend on $n_p$ at fixed $n_c/n_b$ (scanned: scaled as $n_p^2$, the case `trapS`).
- A Boltzmann plug with no barrier, $n_p\propto e^{X/x_{ep}}$ with $x_{ep}$ 1-2, is the bracket where plug power is negligible.
- **No surplus may be dumped.** Steady state requires $S=(1-f_p)P_\alpha-P_\mathrm{to\,end}-(P_\mathrm{trap}+P_\mathrm{ax}+P_\mathrm{br})\le0$
  in both phases. A deficit is paid by central-cell heating at $\eta_h$.
- The temperature factors are now physics-based [N]. $P_\mathrm{trap}\propto(T/30)^{-0.5}$ ($\nu_{ii}\propto T^{-1.5}$
  times energy per pumped ion $\propto T$). $P_\mathrm{ec}$ has no $T$ factor, because it is set by the plug ions.
  Scans: −0.5 on both (`Tboth05`), 0 on both (`T0`), and $T$ allowed up to 60 keV (`T60`).

Identity checks: with $\phi_c$ pinned and the surplus dumped (`fixed_dump`), the new code gives G 1556 MW and the
parent 2149 MW, against the track's 1588 and 2142. With $\phi_c$ pinned and no dump (`fixed_closed`), nothing passes:
G 4.00 (+1906) / 0.75 (−1211) at 4748 MW, parent 3.03 (+1860) / 0.67 (−2041) at 4978 MW. That reproduces review
issue 2.

**Seed scatter.** The optimiser is stochastic, and smallest gate-passing $P_\mathrm{fus}$ varies by up to 20 %
between seeds, so G and the parent are each run with eight seeds. rank.py takes the best of the eight for each, by
the same rule for both: highest robust objective, and smallest gate-passing $P_\mathrm{fus}$.

| case (best of 8 seeds) | $Q_n$ | net$_n$ MWe | $Q_a$ | net$_a$ MWe | $P_\mathrm{fus}$ MW | overall length m | notes |
|---|---|---|---|---|---|---|---|
| **G robust** (seed 5) | 4.28 | +2051 | 1.50 | +979 | 4999 | 235 | $X$ 2.56 / 5.48, $T$ 32.5 keV, $a$ 0.95 m, $\beta$ 0.53; channelled 30 MW = 3.0 % of $P_\alpha$ |
| parent robust (seed 7) | 4.02 | +2003 | 1.48 | +947 | 4942 | 230 | objective 1.34 against G's 1.43: **G +6.4 %** |
| **G minP** (seed 3) | 3.00 | +682 | 1.00 | +0 | **1907** | 171 | channelled 18 MW = 4.7 % of $P_\alpha$; $X$ 2.67 |
| parent minP (seed 7) | 3.00 | +737 | 1.11 | +122 | **2043** | 169 | **G 6.7 % smaller: below the 10 % size rule** |

Across the eight seeds, G's minP ranges over 1907-2309 MW (median 2067) and the parent's over 2043-2406 MW (median
2215). G's robust objective ranges over 1.32-1.43 and the parent's over 1.30-1.34.

Variants: one seed each, so the scatter above applies.

| variant | G $Q_n$ / $Q_a$ (net MWe), robust | parent, robust | G minP MW | parent minP MW |
|---|---|---|---|---|
| Cohen, $L_b$ 4.2 (seed 1) | 4.22 (+2041) / 1.41 (+861) | 3.93 (+2014) / 1.38 (+822) | 2186 | 2255 |
| $L_b$ 2 | 4.21 / 1.43 | 4.07 / 1.37 | 2137 | 2181 |
| $L_b$ 6 | 4.06 / 1.35 | 3.90 / 1.31 | 2092 | 2381 |
| $P_\mathrm{trap}\propto n_p^2$ (`trapS`) | 4.27 / 1.42 | 3.87 / 1.34 | 1731 | 2199 |
| $T$ factor −0.5 on both (`Tboth05`, the track's original) | 4.22 / 1.41 | 3.95 / 1.31 | 2148 | 2385 |
| no $T$ factor (`T0`) | 4.27 / 1.43 | 3.95 / 1.37 | 2265 | 2350 |
| $T\le60$ keV (`T60`) | 4.12 / 1.38 ($T$ 46.8) | 3.83 / 1.28 | 2165 | 2424 |
| Boltzmann plug, $x_{ep}$ 2 (best of 3 seeds) | 4.27 / 1.42 | 4.30 / 1.47 | 2127 | 1855 |
| Boltzmann plug, $x_{ep}$ 1 | 4.20 / 1.42 | 4.26 / 1.47 | 1808 | 1933 |
| round-2 ECRH efficiency 0.325 (`r2eff`, best of 4 seeds) | 4.28 (+2039) / 1.49 (+934) | 3.84 (+1995) / 1.30 (+676) | 1908 | 2320 |
| $a\le0.5$ m (MINIMARS radius) | 3.60 (+1248) / 1.21 (+341) at 3.2 GW | 3.38 / 1.17 | 2031 | 2335 |
| round-2 box ($a\le0.5$, $\le1.5$ GW, $\eta_\mathrm{ec}$ 0.325) | 2.58 (+488) / 0.86 (−156) **fails** | 2.40 / 0.81 | — | — |
| 1 GW | 2.41 (+313) / 0.80 (−169) **fails** | 2.08 / 0.70 | — | — |
| $M_n$ 1.59 / 1.4 | 4.60 / 1.55 | 4.39 / 1.48 | 1297 | 1539 |
| adverse $f_\mathrm{phys}$ 10 (minP) | 2.36 (+631) / 0.75 (−479) at 2018 MW **fails** | 2.39 / 0.75 | — | — |
| adverse channelling off, $\varepsilon_a=0$ (minP) | 3.00 (+781) / 1.05 (+65) at 2186 MW | | 2186 | |

**What the self-consistent model shows.**
1. Once surplus cannot be dumped, every optimum runs at $X\approx2.4$-2.8, not 4.4. The central cell balances itself
   by leaking more ions, and the plugs need only 15-35 MW. Optima no longer sit at the 40 keV bound in the robust
   cases ($T$ 31-40 keV). With $T$ up to 60 keV allowed, G picks 46.8 keV and gains nothing.
2. G's edge is real but small. The plugs take only 3-5 % of the alpha power. G channels that and saves its ECRH
   wall-plug draw, $\approx P_\mathrm{ec}/\eta_\mathrm{ec}$. It gives up the direct-converter recovery of the same
   power, $\approx0.6\,P_\mathrm{ec}$, and pays the 5 % wave loss. For 30 MW that is about 60 − 18 − 3 ≈ 40 MWe at 5 GW,
   or 2 % of the net, but 6.4 % in the robust objective, because the nominal $Q$ is a ratio over a small
   recirculating power. In the Boltzmann bracket, plug power is 1-11 MW and G ties its parent.
3. G's claimed advantage was a smaller plant. It is 6.7 % smaller than the parent (best of 8 against best of 8),
   which is below the 10 % rule fixed after seeds 1-2 and before seeds 3-8 were run. G is therefore **killed**. It
   adds too little to its parent to be a separate concept. With the round-2 ECRH efficiency 0.325 it is 17.7 % smaller (1908 against 2320 MW, best of 4 seeds each) and +11.5 % on the objective, which would pass both rules (see
   "What would change").
4. The parent tandem is the stronger finding. In this model it passes the gate at 2.0-2.4 GW, about 170-210 m overall,
   with free radius 0.6-1.0 m, plug ECRH at wall-plug 0.5 and $\beta$ up to 0.6. It fails inside the round-2 box
   ($a\le0.5$ m, $\le1.5$ GW, $\eta_\mathrm{ec}$ 0.325) and at 1 GW, and it fails at adverse $f_\mathrm{phys}=10$.
   Round 2's tandem result of 1.06-1.09 came from that smaller box and its lower efficiencies. It does not show that
   tandems fail.

Channelling at the adverse corner is a wash (review issue 3). There $S<0$, so every MW sent to the plugs lowers the
external ECRH by 1 MW and raises central-cell heating by 1 MW, both at $\eta_h$, and the wave loss is added on top.
`adv_eps0` therefore gives the same adverse $Q$ (1.05 against 1.04). The share pays only where $\eta_\mathrm{ec}<\eta_h$ (`r2eff`).

**Superseded first model (results/hyb_G.json, src/hyb_g_tandem.py; kept for the record).** Pinned $\phi_c$,
surplus dumped. G robust 4.39 (+2063) / 1.53 (+1005), parent 3.77 (+1989) / 1.84 (+1275). G minP 1588 MW against the
parent's 2142 MW. The reviewer showed (review/g_throttle.py) that a parent allowed to spend its own surplus on its
plugs passes at 1521 MW, so that 26 % size gain was an artefact.

### D: QI stellarator plus channelling (results/hyb_D.json, results/check_D_split.json, results/check_D_sens.json)

| case | $Q_n$ | net$_n$ | $Q_a$ | net$_a$ | $P_\mathrm{fus}$ | point |
|---|---|---|---|---|---|---|
| **D_split_2000MW** ($T_i/T_e$ free) | 3.96 | +695 | 1.32 | +251 | 1986 | R 9.4 m, A 6.0, B 9.9 T, $T_i/T_e$ 0.98, $f_\mathrm{ch}$ 0.13, $\rho$ 1.48 |
| **parent_split_2000MW** ($T_i/T_e$ free, $f_\mathrm{ch}=0$, $\rho=3$) | 4.08 | +706 | 1.36 | +282 | 1998 | R 9.8 m, A 6.1, B 10 T, $T_i/T_e$ 0.96, $P_{ie}=-76$ MW (electrons heat ions) |
| D_robust_2000MW (parent pinned $T_i=T_e$) | 3.81 | +689 | 1.36 | +277 | 1997 | $f_\mathrm{ch}$ 0.23 |
| parent_QI_2000MW (pinned $T_i=T_e$) | 2.85 | +615 | 1.88 | +491 | 2000 | the artefact: with $P_{ie}=0$ the electron share of the alpha heat never reaches the ions |
| D_robust (5 GW) | 4.68 | +1835 | 2.84 | +1698 | 4987 | $f_\mathrm{ch}\approx0$: at 5 GW the hybrid already chooses no channelling |
| parent_QI (5 GW, pinned) | 4.68 | +1841 | 2.89 | +1738 | 5000 | |
| parent_split_5000MW ($T_i/T_e$ free) | 4.68 | +1841 | 3.26 | +1815 | 5000 | R 13.6 m, $T_i/T_e$ 0.94, $P_{ie}=-101$ MW |

The pinned comparison seemed to promote D: at the pinned 2 GW point, $Q_n$ needs $f_\mathrm{ch}\ge0.125$ to reach 3
(check_D_sens). The cause is that with $T_i\equiv T_e$, $P_{ie}=0$, so the 83 % of classical alpha heat that lands on
electrons at 10 keV cannot reach the ions. Freeing $T_i/T_e$ lets
$$P_{ie}=\tfrac32 n_e (T_i-T_e)/\tau_{eq}\,V<0$$
carry it at no cost.

A side result for the QI track, not for this one: on this model a QI box at R 9.8 m, B 10 T, A 6 passes at 2 GW. But
the same model at the published Stellaris point gives only 1.67 / 0.73. Any QI pass therefore depends on a larger,
higher-field machine than Stellaris, and on $f_\mathrm{ren}\ge0.92$ nominal and $\ge0.72$ adverse
(check_D_sens at the 2 GW hybrid point: 0.9 nominal gives 2.76 and 0.7 adverse gives 0.91; the thresholds are linear interpolations).

### E: SFS pinch plus direct converter (results/hyb_E.json)

Three adiabats for the pinch: the Shumlak reactor-scaling anchor [X], the FuZE 200 kA point [M] and the
Levitt et al. 2024 measured point (250 kA, $a$ 6 mm, $n$ $5\times10^{22}$ m$^{-3}$, $T$ 1.5 keV) as used by the round-3 sibling.
The neutron wall load is capped at 3 MW m$^{-2}$ except in the `no_wallcap` rows. The parent is the same pulse model
with no converter ($\eta_\mathrm{dc}=0$) and the same Be/FLiBe blanket ($M_n$ 1.59 nominal, 1.2 adverse). Before review the parent had $M_n$ 1.2 at nominal, which made the converter look better than it is (review issue 6). The parent rows below are the rerun.

| case | $Q_n$ | net$_n$ MWe | $Q_a$ | net$_a$ MWe | $P_\mathrm{fus}$ MW | house MW | notes |
|---|---|---|---|---|---|---|---|
| **E_robust_anchor** | 2.55 | +136 | 0.88 | −22 | 353 | 59 | $I_\mathrm{pk}$ 2.0 MA, length 10 m |
| parent_robust_anchor | 2.42 | +124 | 0.81 | −38 | 351 | 60 | (2.10 / 0.70 with $M_n$ 1.2, before review) |
| E_nominal_anchor | 2.62 | +135 | 0.56 | −112 | 349 | 60 | nominal-only optimum |
| E_robust_anchor_no_wallcap | 3.58 | +1408 | 1.08 | +111 | 2989 | 280 | wall load 42.8 MW m$^{-2}$: not a buildable blanket |
| parent_robust_anchor_no_wallcap | 3.27 | +972 | 1.02 | +17 | 2307 | 229 | 28.3 MW m$^{-2}$: passes, but not a buildable blanket either |
| E_robust_fuze | 0.92 | −16 | 0.25 | −245 | 219 | 47 | |
| parent_robust_fuze | 0.90 | −26 | 0.22 | −367 | 353 | 65 | |
| E_robust_meas | 0.47 | −308 | 0.17 | −830 | 167 | 52 | |
| parent_robust_meas | 0.34 | −390 | 0.13 | −881 | 168 | 57 | |
| E_robust_meas_no_wallcap | 0.47 | −309 | 0.17 | −830 | 168 | 52 | the wall cap is not binding on the measured adiabat |

On every adiabat the converter adds 0.02-0.31 to $Q_n$ and 0.04-0.07 to $Q_a$ against a parent with the same blanket, and the adverse corner stays below 1 at a buildable wall load.
On the measured adiabat the best plant is far below break-even. The sibling's anchor design, placed on this folder's
ledger without re-optimising, gives 2.19 (+88) / 0.53 (−81) (results/hyb_E.json `benchmark.lab_ledger_same_machine`).

### A and B: rotating mirrors (results/hyb_A.json, results/hyb_B.json)

| case | $Q_n$ | net$_n$ | $Q_a$ | net$_a$ | $P_\mathrm{fus}$ | notes |
|---|---|---|---|---|---|---|
| A_robust_3MV | 1.87 | +880 | 1.07 | +82 | 3594 | $B$ 25 T, $R_m$ 7.9, $L$ 79 m, $\varepsilon$ 0.39 used |
| parent ($\varepsilon=0$) | 1.45 | +550 | 1.06 | +61 | 3105 | |
| A, $M_n$ 1.59 | 2.19 | +1273 | 1.02 | +26 | 3594 | |
| A at 5 MV | 3.17 | +1567 | 1.56 | +526 | 4720 | voltage beyond the round-2 ceiling |
| A, $\varepsilon$ cap 0.5 / 0.65 / 0.8 (nominal) | 2.22 / 2.41 / 3.25 | | 1.12 / 1.05 / 1.09 | | | needs $\varepsilon\ge0.8$, beyond the 0.6 upper estimate[^zf10] |
| A, clean pickup (no free impurity) | 1.20 | +105 | 0.77 | −80 | 1067 | |
| B best (nominal only) | 1.71 | +2408 | — | — | 10600 | 46,360 evaluations |

The channelling split is
$$P_\mathrm{electrode}=\max(0,\,P_\mathrm{visc}+x\,P_\parallel+P_\mathrm{cx}-\varepsilon P_\alpha)/0.9,$$
with the heating kept equal to $(1-f_\mathrm{prompt}-\varepsilon)P_\alpha$, re-solved in MCTrans++.

### C: bubble GDT (results/hyb_C.json)

| case | $Q_n$ | net$_n$ | $Q_a$ | net$_a$ | notes |
|---|---|---|---|---|---|
| C_robust | 0.91 | −264 | 0.23 | −24,791 | $L$ 300 m |
| C_nominal | 4.42 | +1812 | 0.16 | −405,242 | needs a classical layer and $S=3.3$ |
| C, adverse plug works ($S$ 3.3) | 1.24 | +498 | 0.37 | −6514 | |
| C, kinetic layer floor nominal | 0.55 | −2806 | 0.23 | | |
| parent bulk GDT | 0.20 | −164,174 | 0.16 | | |

### F: liner on a mirror target (results/hyb_F.json)

| case | $Q_n$ | net$_n$ | $Q_a$ | net$_a$ | notes |
|---|---|---|---|---|---|
| F_robust | 0.22 | −43,877 | 0.10 | −103,235 | target gain 0.07, $P_\mathrm{fus}$ 1984 MW (averaged) |
| F, closed ends (no mirror loss) | 0.25 | −4222 | 0.11 | −10,196 | gain 0.19: even without end loss the cylinder fails |
| parent (no field) | 0.20 | | 0.10 | | |

## Round-4 brief: no hybrid promoted; the parent tandem question

No hybrid from this track is promoted. G was promoted before review. Under the self-consistent potential model it beats
its parent by too little (6.7 % smaller, +6.4 % robust objective) to be a separate concept. The question this track
leaves for round 4 is about the **parent** thermal-barrier tandem, which passes the gate in this model at 2.0-2.4 GW.

**Question.** Does a thermal-barrier tandem at a central-cell radius of 0.6-1.0 m, $\beta\le0.6$, a 25 T choke and plug
ECRH at wall-plug 0.5 still pass the gate when the plug and barrier power come from a kinetic model rather than the
Cohen scaling of MINIMARS?

**Work.**
1. Replace the scaled MINIMARS plug with a bounce-averaged Fokker-Planck plug and barrier model: sloshing-ion
   distribution, ECRH-heated hot electrons, trapped-ion pumping and Pastukhov potentials. Example codes: CQL3D-m, or
   a written 2-D $(v,\theta)$ solver. Benchmark it on the TMX-U and GAMMA-10 barrier data. This sets $f_\mathrm{phys}$
   and the $n_p(\phi_c)$ law, which are the parent's weakest inputs.
2. Settle the plug ECRH wall-plug efficiency (gyrotron plus transmission at 0.5 against round 2's 0.325). It moves the
   parent's smallest gate pass from 2043 to 2320 MW (best of 8 and best of 4 seeds).
3. Check MHD stability of a $\beta\approx0.6$ central cell at 0.6-1.0 m radius.
4. Only if a wave path is identified that carries central-cell alpha energy to the end cells (ion-cyclotron or
   ion-Bernstein waves to a resonance in the transition region, ray-traced) **and** $\eta_\mathrm{ec}$ turns out low:
   re-run G. The r2eff case shows that G's edge grows as $\eta_\mathrm{ec}$ falls (17.7 % smaller at 0.325, against 6.7 % at 0.5).

**Kill criteria (parent tandem).**
- The kinetic plug power exceeds 3× the Cohen/MINIMARS value at the 2 GW design.
- It fails at adverse $f_\mathrm{phys}=10$, as it already does in this model (0.75).

**Promote criteria.**
- Gate met ($\ge3$ nominal, $>1$ adverse with house loads held) at $P_\mathrm{fus}\le2.5$ GW with the kinetic plug model.
- Or $Q_\mathrm{eng}\ge1.5$ at $<100$ m overall (the round-3 tandem criterion). No point in this model reaches it:
  every gate pass is at least 169 m long.

## What would change these verdicts

- **G:**
  - It would revive if a wave path exists **and** the plug ECRH wall-plug efficiency is well below the heating
    wall-plug 0.5. At $\eta_\mathrm{ec}=0.325$ (round 2), G's smallest gate pass is 1908 MW against 2320 MW
    for the parent (17.7 % smaller, best of 4 seeds each; objective +11.5 %), which passes both the 3 % and the 10 % rules. It also gains if the barrier pumping scales with plug density (`trapS`: 1731 against
    2199 MW, one seed).
  - It stays dead if the plug power is a small share of $P_\alpha$ (Boltzmann bracket: G ties its parent).
  - The parent tandem fails if the plug power is above about 3× MINIMARS, if $\beta\approx0.6$ at 0.6-1.0 m radius is
    unstable, or if it is held to round 2's box (2.40 / 0.81).
- **D:**
  - It would revive only with an ion-heating channel that classical $P_{ie}$ cannot reproduce. One example is a
    regime where the ion channel is much better confined than the electron channel, with a positive $k_i$ bonus for
    $T_i>T_e$, which this model does not credit.
  - Measured QI confinement at reactor $\nu^*$ decides the parent's $f_\mathrm{ren}$, not the hybrid.
- **E:**
  - It needs either an adiabat about 2× better than the Shumlak anchor, or a nominal converter at $\ge0.8$ together
    with an adverse corner above 0.6.
  - A higher wall-load limit does not count: 42.8 MW m$^{-2}$ is not a blanket.
- **A, B:** a 5 MV insulator, or $\varepsilon\ge0.8$ (beyond theory).
- **C:** a measured classical-width boundary layer in a $\beta\approx1$ bubble at reactor $T$.
- **F:** a spherical, not cylindrical, liner on a closed magnetised target. That is a different concept, the round-2 PJMIF.

## Response to review

REVIEW.md is kept unchanged. Each issue, and what was done about it:

1. **G's edge comes from spending an over-ignition surplus that exists only because $\phi_c/T$ is pinned at 4.4
   (changes verdict).** Accepted and fixed in code. src/hyb_g_phic.py makes $\phi_c/T$ free at both the nominal and
   adverse points, for G and parent alike. It ties plug density to $\phi_c$ through the Cohen thermal-barrier relation
   (UCRL-89771 p. 11), forbids any dumped surplus ($S\le0$ in both phases), and runs eight optimiser seeds per machine.
   This is the "parent solved at a self-consistent, lower $\phi_c$" that the reviewer asked for. It replaces their
   throttle stand-in. Result: G's smallest gate pass is 1907 MW against 2043 MW for the parent (6.7 %), and the robust
   objective is 1.43 against 1.34 (+6.4 %). G clears the 3 % objective rule but fails the 10 % size rule (G's claim
   was a smaller plant), so **G is killed**. The verdict changed from promoted to killed. The reviewer's throttle
   result (parent 1521 MW against G 1588 MW) points the same way.
   The kill depends on $\eta_\mathrm{ec}=0.5$: the `cohen_r2eff` cases (0.325, best of 4 seeds each) give G 1908 MW
   against 2320 MW (17.7 %) and +11.5 % on the objective, which would pass both rules. This is stated in the verdict row.
2. **With no nominal surplus allowed, nothing passes up to 5 GW (changes verdict).** Reproduced: `fixed_closed` gives
   G 4.00 / 0.75 at 4748 MW and parent 3.03 / 0.67 at 4978 MW. The closed model with $\phi_c$ pinned is not
   self-consistent, though: a central cell with $S<0$ at $X=4.4$ would lower its potential. With $X$ free, both
   machines pass again near 2 GW (issue 1). The reviewer's bracket is right for a pinned potential. The free-$X$
   result is the physical one, and the verdict rests on it.
3. **At the adverse corner channelling is a wash.** Accepted. With $S<0$, a MW sent to the plugs is a MW of external
   ECRH saved and a MW of central-cell heating added, both at $\eta_h$, plus the 5 % wave loss. The new
   `adv_eps0` case gives 3.00 (+781) / 1.05 (+65) at 2186 MW, against 1.04 (+56) with channelling. The README no
   longer claims that the adverse $\varepsilon$ of 0.20 tests anything. The share pays only where
   $\eta_\mathrm{ec}<\eta_h$.
4. **The parent baseline is far more optimistic than round 2's 1.06-1.09, partly through plug-scaling terms the
   README never mentions.** Accepted and now documented. The terms are:
   - $(a/0.5)^2$: the plug flux-tube cross-section, which scales the plug volume and so the plug power at fixed density.
   - The $(T/30)^{-0.5}$ factor: replaced by physics-based exponents (−0.5 on $P_\mathrm{trap}$, 0 on $P_\mathrm{ec}$)
     and bracketed (`T0`, `Tboth05`, `T60`). None of the three changes the G-against-parent picture. Optima no longer
     sit at the 40 keV bound in the robust cases.
   - Radius and efficiency: $a\le0.5$ gives G 3.60 / 1.21 at 3.2 GW and the parent 3.38 / 1.17. The round-2 box
     ($a\le0.5$, $\le1.5$ GW, $\eta_\mathrm{ec}$ 0.325) fails for both (2.58 / 0.86 and 2.40 / 0.81).
   - $B_\mathrm{ch}$ still sits near its 25 T bound, and $\beta$ reaches its 0.6 bound in about half the parent optima.
     Both are listed as weakest inputs of the parent tandem.
   The README now states that the parent tandem's pass (2.0-2.4 GW) needs a radius of 0.6-1.0 m, plug ECRH at
   wall-plug 0.5, a 25 T choke and $\beta$ up to 0.6, and that it fails inside the round-2 box.
5. **G's eps cap of 0.39 is borrowed from a different mechanism, so it should be [N].** Accepted: retagged [N] for G
   in the footnote and the verdict row. In the self-consistent model G channels only 3-5 % of $P_\alpha$, so the cap
   never binds. The trapS variant, at 16 %, is the exception.
6. **E, F and C asymmetries.**
   - E: fixed. The parent now has the same Be/FLiBe blanket ($M_n$ 1.59 nominal) as the hybrid (src/hyb_e_sfs.py
     `PAR_NOM`), and the four parent cases were rerun. Anchor parent: 2.42 (+124) / 0.81 (−38) at 351 MW (2.10 / 0.70 before), against the hybrid's 2.55 (+136) / 0.88 (−22).
     The converter now adds +0.13 / +0.07 instead of +0.45 / +0.18. E stays killed: it fails the gate itself. Without the wall cap the parent alone passes at 28.3 MW m$^{-2}$ (3.27 / 1.02), which is not buildable either.
   - F: no hybrid-against-parent asymmetry. Both use the same `NOM` ($M_n$ 1.59) and the same adverse ($M_n$ 1.2).
     The nominal-against-adverse $M_n$ step is the lab's round-2 blanket convention, and it applies to both.
   - C: the $\lambda\le a/10$ check at nominal only favours the hybrid. C_robust already fails nominal (0.91), and with
     the kinetic floor at nominal (`C_nom_kinetic_floor`) $Q_n$ is 0.55, so the kill is conservative and unchanged.

**Citations** (all accepted):
- MINIMARS is now cited as UCRL-92631 / CONF-851102-44, 1985 conference paper (OSTI 6072665).
- Stellaris's first author is J. Lion.
- Fetterman & Fisch: [X] for A, [N] for G.
- MCTrans++: the $\varepsilon=0$ identity is now described as code against code. The 62.5 MW drive is reconciled with
  the paper's 20 MW: the build sets $R_\mathrm{exh}=R_\mathrm{max}$, which makes the parallel term $6\times8.6=51.4$ MW
  ($51.4+8.95+2.1=62.5$). Paper-matching quantities ($T_e$, $T_i$, $P_\alpha$, $P_\mathrm{visc}$) are listed separately.

## Codes, install and rerun

- **MCTrans++**[^mct] (A, B): built in .envs/mctrans. Exact steps:
  1. `curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C .envs/mm bin/micromamba`
  2. `.envs/mm/bin/micromamba create -y -p .envs/mctrans -c conda-forge --override-channels "sundials>=6" netcdf-cxx4 boost-cpp toml11`
  3. `git clone https://github.com/ianabel/MCTrans.git .envs/mctrans/MCTrans-r3hyb`
  4. `git -C .envs/mctrans/MCTrans-r3hyb checkout 32bcd2354f4a6592365ca37e51196d0a286bc162`
  5. Write `Makefile.local` with `SUNDIALS_DIR`, `NETCDF_DIR` = .envs/mctrans and `TOML11_DIR`, `BOOST_DIR` = .envs/mctrans/include.
  6. Apply round 2's `patch_mctrans.py` (research/novel/r2 centrifugal-mirror folder), then `src/cf/patch_alpha_channel.py`.
     The latter adds the environment variable `MCT_ALPHA_CHANNEL`, the share of alpha power withheld from electron heating.
  7. Run `make -j4 MCTrans++`.
- **Python** (numpy, scipy): .envs/sys/bin/python. Models written here, in src/:
  - the 0-D bubble GDT (C);
  - the two-species QI power balance (D);
  - the thin-shell liner (F);
  - the vectorised tandem ledger (G).

  Copied in, with provenance in each file: the round-2 tandem model (src/tandem/) and the round-3 sibling SFS model (src/e_sfs/).
- **What a full code would add:**
  - D: a 1-D transport code (TORAX-class) with a stellarator confinement model would give profile effects.
  - F: a 1-D radiation-MHD code would add liner thickness, Rayleigh-Taylor growth and mix. All of these lower gain, so F's kill stands.
  - G: a bounce-averaged Fokker-Planck plug and barrier model, which would replace the Cohen scaling and $f_\mathrm{phys}$.
- **`run.sh` steps:**
  0. ledger identity
  1. MCTrans benchmark
  2. A and B
  3. C
  4. D, its checks and the split check
  5. E
  6. F
  7. G, first model (pinned $\phi_c$, superseded; kept for the identity check)
  7b. G, self-consistent model: `hyb_g_phic.py all`, 107 cases (G and parent, 8 seeds, variants), results/hyb_G_phic.json
  8. `rank.py`, which writes results/ranking.csv
  9. `tables.py`, which writes results/tables.md

  Heavy steps go through `heavy`. The finished per-case parts in results/*_parts are reused unless `--force` is given.

## Sources

[^r2]: Round-2 summary, research/novel/r2/SUMMARY.md (verdict table and round-3 table). Values used: QI 0.99-1.13 at $f_\mathrm{ren}$ 0.8 and 2.0-2.7 at 1.0; tandem 1.06-1.09; centrifugal mirror killed at 3 MV; PJMIF 3.95 optimistic / 2.11; SFS 1.215 on the FuZE adiabat; blanket $M\approx1.59$.
[^ff10]: A. J. Fetterman and N. J. Fisch, "Alpha channeling in rotating plasma with stationary waves", Phys. Plasmas 17, 042112 (2010), https://w3.pppl.gov/~fisch/fischpapers/2010/Fetterman.POP10.pdf [X]; also PRL 101, 205003 (2008), https://w3.pppl.gov/~fisch/fischpapers/2008/fetterman.PRL08.pdf. The 0.39 is the share of the 3.5 MeV alpha energy (1.38 MeV) that goes into the $E\times B$ rotation potential of a rotating mirror through stationary fields: [X] for hybrid A, which uses exactly that mechanism. For hybrid G, which needs the energy carried out of the central cell into separate end-cell plasmas, no wave path is identified, so G's cap of 0.39 is [N] (an assumption borrowed from A). It does not bind: in the self-consistent model G's optima channel an effective 3-5 % of $P_\alpha$ (16 % in the `trapS` variant). 0.20 adverse [N].
[^zf10]: A. I. Zhmoginov and N. J. Fisch, Fusion Sci. Technol. (2010), https://w3.pppl.gov/~fisch/fischpapers/2010/Zhmoginov.FST.2010.pdf and PPPL-4304, https://bp-pub.pppl.gov/pub_report/2008/PPPL-4304.pdf: up to about 60 % [X].
[^mct]: I. G. Abel et al., MCTrans++, arXiv:2304.01496, https://arxiv.org/abs/2304.01496; code https://github.com/ianabel/MCTrans (commit 32bcd23).
[^bek]: A. D. Beklemishev, "Diamagnetic 'bubble' equilibria in linear traps", Phys. Plasmas 23, 082506 (2016), https://arxiv.org/abs/1606.05454 [X].
[^smola]: A. V. Sudnikov et al., SMOLA helical mirror, IAEA FEC 2020 poster, https://conferences.iaea.org/event/214/contributions/17403/attachments/10207/14388/Sudnikov_SMOLA_poster.pdf [M] (effective $R>10$ behind $R\sim3$ at 4 eV); D. Yakovlev et al., FEC 2020, https://conferences.iaea.org/event/214/contributions/17402/attachments/10035/14121/FEC2020_Yakovlev.pdf.
[^stellaris]: J. Lion et al., "Stellaris: a high-field quasi-isodynamic stellarator for a prototypical fusion power plant", https://publikationen.bibliothek.kit.edu/1000179851 [X]. ISS04: H. Yamada et al., Nucl. Fusion 45, 1684 (2005) (metadata only).
[^shum]: U. Shumlak et al., SFS Z-pinch reactor scaling, IAEA FEC 2020, https://conferences.iaea.org/event/214/contributions/17405/attachments/10483/15006/iaea2020_shumlak_poster_P4-952.pdf [X]. FuZE measured point (Levitt et al., PRL 132, 155101 (2024)) as used by the round-3 sibling; not opened here.
[^barr83]: W. L. Barr and R. W. Moir, "Test results on plasma direct converters", Fusion Technol. 3(1), 98-111 (1983), https://wx1.ans.org/pubs/journals/fst/a_20820 [M]: 48 % net, single stage, on the TMX end.
[^ucrl73]: W. L. Barr, M. O. Calderon, Y. Haratani, J. D. Kinney, R. W. Moir and W. T. Smith, "Apparatus for testing direct energy conversion of plasma energy to electricity", UCRL-75174 (1973), https://www.osti.gov/servlets/purl/4365161 [X]: "anticipated collection efficiencies are 65 % for a 2-stage Venetian blind collector".
[^lh17]: S. J. Langendorf and S. C. Hsu, "Semi-analytic model of plasma-jet-driven magneto-inertial fusion", Phys. Plasmas 24, 032704 (2017), https://arxiv.org/abs/1612.07368 [X].
[^mm]: "MINIMARS: an attractive small tandem mirror fusion reactor", UCRL-92631 / CONF-851102-44, LLNL conference paper (1985), OSTI 6072665, https://www.osti.gov/servlets/purl/6072665 [X]: net 600 MWe, $P_\mathrm{fus}$ 1219 MW, recirculating fraction 0.187, hence $Q_\mathrm{eng}$ 5.35 at the published efficiencies. (Earlier versions of this README called it the 1986 final report; corrected after review.)
[^tmxu]: D. E. Baldwin and the TMX-U Group, "Status of tandem-mirror confinement", UCRL-89771 (preprint for the 11th European Conference on Controlled Fusion and Plasma Physics, 1983), https://www.osti.gov/servlets/purl/5689359 [X], p. 11: the thermal-barrier potential relation $\phi_c=T_e\{[(n_p/2n_c)(n_c/n_b)^{4/3}]^{2/3}-\ln(n_c/n_b)\}$ (Cohen 1983; Matsuda and Rognlien). The barrier dip $L_b=4.2$ is from MINIMARS[^mm] (126 kV at 30 keV) [X], scanned 2-6 [N].
[^ign]: Ideal ignition temperature 4.3 keV, https://arxiv.org/html/2410.18054. Bosch-Hale coefficients as in WarpX, https://warpx.readthedocs.io/en/latest/_static/doxyhtml/_bosch_hale_fusion_cross_section_8_h_source.html.
