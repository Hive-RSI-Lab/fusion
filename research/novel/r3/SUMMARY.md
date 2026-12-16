# Novel-concept fusion swarm, round 3: synthesis

Written 2026-12-16 by the lab lead (a8917), from the six round-3 tracks in this folder. Each track has a `README.md` (its own result), a `REVIEW.md` (an independent reviewer who reran its code) and a `PROGRESS.md`. Three READMEs (QI stellarator, tandem mirror, hybrids) were revised after their review. Their figures come from the track's own rerun after the fix and have not had a second review.

**Tags.** [M] means measured, quoted from a source. [X] means extrapolated or modelled by a source. [N] means new: computed by a track or its reviewer.

Every $Q_{eng}$ is the cycle-averaged plant ledger, gross electric over recirculated electric, with net MWe in brackets. The lab gate is unchanged: nominal $Q_{eng}\ge3$ (heating wall-plug 0.5, $\eta_{th}$ 0.40) **and** adverse $Q_{eng}>1$ (wall-plug 0.40, cryo ×2, house loads held at design size, plus each concept's own adverse physics).

**Bottom line.** Round 3 promoted no reactor concept.
- **Killed:** PJMIF (the liner arrives 29-49 cm thick against the 1 cm its gain needs), the centrifugal mirror at 3 MV and 5 MV (impurities enter the rotation drive), and all seven hybrids.
- **One concept meets both gate numbers on a single unmeasured input:** the QI stellarator with W7-X's post-pellet peaked density held steady. Its smallest passing machine (12.74 m, 11 T) gives 3.60 (+1858) / 2.42 (+902) [N], at \$19.0 B. W7-X has held that peaking only transiently [M]. This is round 4's first question.
- **Two concepts survive below the gate at every length:**
  - The thermal-barrier tandem mirror peaks at 2.16 (+441) / 1.76 (+343) at 155 m. Under 100 m, one number decides it: the reactor barrier depth.
  - The long-column SFS pinch peaks at 2.89 (+100) / 1.22 (+24). It reaches both gate numbers only with a 0.9-efficient driver and 90 % field recovery.
- **The hybrid tandem G with synchrotron and alpha losses in:** 4.28 (+2051) / 1.50 (+979) at 5 GW [N], against round 2's 4.6 / 1.5. Its parent in the same model gives 4.02 (+2003) / 1.48 (+947), so nearly all of that figure belongs to the parent.

---

## 1. Verdicts

| Track | Concept | Verdict after review | Figure that holds | What it rests on |
|---|---|---|---|---|
| QI stellarator | 1. W7-X steady turbulent transport, density the reactor makes itself | **killed** | $f_{ren,net}$ 0.71-0.88 at $\langle\beta\rangle$ 2.76 % over 16 model and density rows (the review's fixed rerun: 0.79-0.85). Stellaris machine (12.74 m, 9 T): nominal 0.44-2.56. Best size-scan row 12.74 m / 11 T: 1.33 (+218) / 0.47 (−364) [N] | Isotope exponent of the confinement scaling (W7-X runs on hydrogen) |
| QI stellarator | 2. Same transport, W7-X post-pellet peaked density held steady ($a/L_n$ 1.73, peaking 1.9) | **survives, not promoted** | $f_{ren,net}$ 1.05-1.09 on all 33 on-target rows; 15 pass the gate. Smallest: 12.74 m, 11 T, 100 MW heating, $P_{fus}$ 5.4 GW: **3.60 (+1858) / 2.42 (+902)**, \$19.0 B, 170 \$/MWh. Cheapest: 15 m, 9 T: 3.60 (+1502) / 1.56 (+232), \$18.0 B [N] | Steady density peaking at reactor scale, seen in W7-X only for about $2\,\tau_E$ after pellets [M] |
| QI stellarator | 3. Upper bracket: W7-X post-pellet *transient* confinement taken as steady | **survives, not promoted** | 10 m, 11 T, 50 MW heating, $P_{fus}$ 2.6 GW: 3.34 (+861) / 2.25 (+422), \$11.4 B [N] | $f\approx1.3$ held only transiently [M] |
| Tandem mirror | A. Thermal-barrier tandem under 100 m on 17-25 T HTS chokes | **survives, not settled** (the review overturned the kill) | 25 T, 99.96 m: **1.48 (+150) / 1.14 (+53)** at GAMMA-10's deepest measured barrier $\phi_b/T_e$ 6.0 [M]; 1.61 (+174) / 1.27 (+93) at MINIMARS's assumed 6.32 [X]. Killed below 5.80, meets the track's 1.5 promote line above 6.06 [N] | Reactor barrier depth; ECRH coupling into hot electrons (TMX-U lower bound 37-54 % still gives 1.09-1.37) |
| Tandem mirror | B. Long tandem, 125-155 m | **survives, not reactor-grade** | 155 m: 2.16 (+441) / 1.76 (+343), the highest anywhere in the scan; no length reaches 3 [N] | Same two inputs |
| Tandem mirror | C. Shortest machine at $Q_{eng}=1$ | **killed** | 65.2 m: 1.007 / 0.78 (−62), plug heating 3.1× MINIMARS's per fusion MW [N] | |
| PJMIF | LH17 case 2a point, liner as the jets deliver it | **killed** | 0.10 (−120) / 0.07 (−187). The review's decisive reason is thickness on arrival: a symmetric 18 g Xe shell from 5 m arrives 42-48 cm thick, and the measured 5.8 % gun velocity scatter alone spreads arrival by 29 cm. Arriving non-uniformity is also ≥ 17 % for every count from 36 to 4800 jets [N] | Nothing left to measure for this point |
| PJMIF | Same plant with an ideal uniform 1 cm liner | **fails the gate** | 2.22 (+163) / 0.21 (−158). Needs gain 30 for nominal 3, against LH17's 22 [X]. Xe use would be 459 t/yr, 6.5× world production [M] | LH17's 1-D gain, never measured |
| Centrifugal mirror | 3 MV, realistic impurity mix | **killed on the gate** | Best 200 m column 1.43 (+45) / 0.95 (−7); long-column limit 1.79 / 1.45. $Q_p$ 3.87 is a lower bound: the review's optimiser finds 4.01, so the track's own $Q_p<4$ kill line is not established, but nominal 3 is reached at no length [N] | Impurities in the ion viscosity that the drive replaces |
| Centrifugal mirror | 5 MV | **killed on the gate** | Long-column limit 2.76 / 2.25; best 200 m 1.75 (+77) / 1.11 (+16) [N] | End insulator voltage |
| Centrifugal mirror | Argon seeding at $Z_{eff}$ 3 (round 2: $Q_p$ 5.31) | **killed** | $Q_p$ 2.53 at 3 MV once argon enters the drive [N] | |
| SFS long column | Anchor adiabat ($K$ = 0.20 of the FuZE floor) | **survives, not promoted** | 4 m, 3 MA: 2.21 (+100) / 0.67 (−55); on the lab's adverse corner 0.60 (−76) (review). No design reaches 3; closest 2.89 (+100) / 1.22 (+24). Both gate numbers appear only with a 0.9 driver and 90 % recovery: FuZE-3 adiabat 3.00 / 1.28 [N] | $K$ at fusion temperature, and whether a low $K$ lasts 10 µs (about 1 µs shown) |
| SFS long column | Round 2's FuZE floor ($K$ = 1) | **survives** only because the kill rule is joint over both adiabats | 10 m, 4 MA: 0.87 (−251) / 0.28; below break-even on plant $Q$ at every flat top up to 50 µs [N] | The floor itself: FuZE's own data give $K$ 1.6-3.2 |
| SFS long column | Measured 2024 FuZE state ($K$ = 4.0) | **killed** | 0.27 / 0.16 at every length from 1 to 10 m [N] | 6 mm radius fit |
| Hybrids | G. Tandem whose end cells run on alpha power channelled from the central cell | **killed** (size rule) | 4.28 (+2051) / 1.50 (+979) at 5 GW, 235 m; parent 4.02 / 1.48. Smallest gate pass 1907 MW against the parent's 2043 MW, 6.7 % smaller where the rule needed 10 % [N] | Plug ECRH wall-plug efficiency (at round 2's 0.325, G is 17.7 % smaller); no identified wave path from central cell to plugs |
| Hybrids | D. QI hot-ion mode via alpha channelling | **killed** (adds nothing) | 3.96 (+695) / 1.32; the parent with $T_i/T_e$ free gives 4.08 / 1.36 [N] | $f_{ren}$, shared with the parent |
| Hybrids | A, B, C, E, F | **killed** | A centrifugal + channelling 1.87 / 1.07 (passes only at 5 MV); B tandem with rotating plugs 1.71; C diamagnetic-bubble GDT 0.91 / 0.23; E SFS + direct converter 2.55 / 0.88; F jet liner on a mirror target 0.22 / 0.10 [N] | |

---

## 2. What round 3 changed

1. **Impurities belong in a centrifugal mirror's drive.** MCTrans++ builds the ion viscosity from fuel ions alone. A multi-species viscosity raises it by roughly $Z_{eff}^{1.35}$. That turns argon seeding from a help into a kill, and takes the round-2 best point from $Q_p$ 3.54 to 1.27 with oxygen at $Z_{eff}$ 3. The patch is switch `MCT_S_VISC` in `centrifugal-impurity/code/patch_r3.py`.
2. **A physics bug in the QI transport model.** The implicit electron-ion exchange was given to the ions without being taken out of the electrons, so the model made energy whenever $T_e>T_i$. The W7-X calibration then needed an anomalous coefficient about 1.8× too large. The review caught it. The fix raised every reactor $f_{ren}$ and moved concept 2 from "not promoted because $f<1$" to meeting the gate numbers.
3. **The tandem's under-100 m kill rested on a one-point search.** At $\phi_b/T_e$ 6.0 it had looked at a single design. The review searched the whole window. There, the best design needs 1.91× MINIMARS's plug heating per fusion MW, and the leanest design that still reaches $Q_{eng}$ 1 needs 1.61×, both inside the kill line of 2×. The concept now hangs on one unmeasured number, the reactor barrier depth.
4. **PJMIF dies on liner thickness on arrival, before any 3-D merging question.** The kill doesn't depend on the jet-merging code.
5. **G's round-2 gain came from a pinned potential.** With the central-cell potential pinned, the parent ran over-ignited and dumped 172 MW of alpha heat. With the potential solved for both machines, G beats its parent by 6.4 % on the robust objective, not by a large margin.
6. **A pulsed concept's "pulse $Q$" can count recovered field energy.** With no fusion at all, an SFS column scores 0.72 on that ledger. From round 4 on, every pulsed track prints a fusion-off $Q_{eng}$ beside its result.
7. **Adverse corners drifted.** The SFS track ran a softer corner than the lab's `r2_corner` (wall-plug 0.5, cryo ×1), which made its adverse-best figures about 15-20 % optimistic. From round 4 on, every track calls `plant.r2_corner` directly, with a unit test that house loads stay at design size.

---

## 3. Round 4

Only one concept still has a path to the gate on a single input: QI concept 2. Round 4 puts most of its weight there, keeps one cheap question each on the tandem and the SFS pinch, and adds an invention arm aimed at what killed round 3.

| Track | Question | Kill if | Promote if |
|---|---|---|---|
| QI peaked density | Can a 12.74-15 m QI reactor hold $a/L_n\approx1.7$ in steady state? Solve the density with pellet penetration at reactor scale, a neoclassical plus turbulent inward pinch, and a QI equilibrium's own $\varepsilon_{eff}$. Also settle the isotope exponent's effect and the factor-2.16 $E_r$ discrepancy. | The solved steady peaking drops $f_{ren}$ below 1.0, or the gate fails at every size | The gate passes with the solved peaking, and the review reproduces it |
| Tandem barrier | What barrier depth does a 25 T reactor plug reach with its own ECRH? Use a bounce-averaged Fokker-Planck plug model benchmarked on GAMMA-10 and TMX-U, with ECRH absorption. | $\phi_b/T_e<5.80$ | $\phi_b/T_e\ge6.06$. Even then this is a sub-gate plant (best 2.16 at any length), kept as a fallback |
| SFS low adiabat | How does $K(t)$ evolve over a FuZE-3-like pulse with sheared flow? Builds on the WarpX shear runs (shear 0.4 calm in every seed, 0.2 mixed). | $K$ rises above 0.5 within 10 µs at MA current | $K\le0.2$ holds for 10 µs. Then the driver efficiency becomes the question, since the gate needs 0.9 |
| Invention arm | New concepts aimed at the round-3 killers: core fuelling that holds density peaking in a stellarator, ways to keep a pinch on a low adiabat, impurity-free drives for rotating plasmas | Scored on the same gate, fusion-off column included | Gate passes on inputs that are measured or have a clear experiment |

The reactor tokamak track runs alongside this round, now on our own 3-D neutronics. With 20 cm of beryllium outboard and 3 cm inboard, its closest design passes port-free at 3.05 / 3.12 nominal (IPB98 / 2026 scaling), a 1.7 % margin that is inside the ±4 % beryllium data uncertainty. With 4 % port area it fails at 2.96 / 3.03. Beryllium all round passes even with ports, at the cost of 17 cm more inboard build. Those 3-D rows still await an independent check. The next questions are port plugs and that check.

---

## 4. Files

- Each track's folder holds its scripts, `results/`, `README.md`, `REVIEW.md` and `PROGRESS.md`. A reviewer's scripts are in that track's `review/` folder.
- Round 2's synthesis is in `../r2/SUMMARY.md`, round 1's in `../r1/SUMMARY.md`.
