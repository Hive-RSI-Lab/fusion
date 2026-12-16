# Sheared-flow-stabilised Z pinch (SFS), round 2: Stage A/B/C decision

> **Second revision (2026-12-15).** Section 0 holds the current verdicts. The independent review (`REVIEW.md`) found that the first pass let the column fall below its radius floor during the current rise. With the floor enforced in every phase and formation started on the calibrated adiabat, the short column is killed and the long column is weak (1.215). Sections 1-6 are the original first pass, kept for the method and the record; section 7 is rewritten. See also `../SUMMARY.md`.

Track `sfs-pinch`. Rerun everything with `bash run.sh` from this folder. That takes about 30 min of Stage A/B compute plus 8 WarpX runs of about 9 min each, all through the shared `heavy` scheduler. All results go to `results/`. Tags used below: [M] measured, [X] extrapolated or modelled by a source, [N] new (computed here), [A] assumption (the range scanned is given).

## 0. Second revision (2026-12-15): radius floor enforced, formation fixed

This section holds the current verdicts. Sections 1-6 below are the original first-pass report, kept as written. Their numbers come from the `clamped_*` grid, which let the column collapse below its own adiabat during the current rise (see `REVIEW.md`). Section 7 has been rewritten for the new numbers. Every number here is [N] unless tagged.

**What changed in the model** (`src/stage_a_qmap.py`):
1. **The radius floor now holds in every phase.** The floor is $a \ge a_{ad}(I) = a_{pk,ad}(I_{pk}/I)^{1.5}$, and it now applies during the rise too. On the floor, if losses exceed heating, the column follows the adiabat and the missing power is booked as heater energy `E_make`. `E_make` is charged to the driver; `Q_free` leaves it uncharged and is an upper bound. The `floor_*` cases use this model and are the verdict cases. The `collapse_*` cases keep the old model for comparison.
2. **Formation now starts on the calibrated adiabat.**
   - The old code formed every column at 0.1 $I_{pk}$ and capped $a_0$ at 0.4 $b$. On the FuZE adiabat at high current and low temperature, that cap started the column below its adiabat, with less entropy than FuZE has.
   - Every FuZE-adiabat floor point above $Q_{eng}$ 1.33 came from such a start. That includes the reviewer's best of 1.99 (6 MA, 3 m, 16 keV, $a_{pk,ad}$ 2.8 mm).
   - Now the formation current is raised until $a_{ad}(I_0)$ fits inside 0.4 $b$. The ramp-down still ends at 0.1 $I_{pk}$.
3. **New edge check.** `src/stage_a_edge.py` pushes τ to 20 µs and ℓ to 10 m, where the main grid's best points sit on its edge. Output: `results/stageA_edge.json`.

**Verdicts.** All at $r$=0.6 and ≤ 3 MV, valid runs only, with `E_make` charged. The verdict case is `floor_nominal`: FuZE adiabat, $f_{end}$=0.2, Bennett-ideal reactivity ($y$=1).

| concept | first pass | second revision | verdict |
|---|---|---|---|
| Short column (≤ 1 m), FuZE adiabat | survives, 5.8 (1.5 MA, 0.75 m) | best at 0.75 m is 0.68 (free 1.53); 0.66 at 1.5 MA, 0.75 m | **killed** |
| Long column (3-5 m) with recovery, FuZE adiabat | survives, 2.1 at 5 m, τ ≤ 3 µs (2.8 at 10 µs) | 1.215 (6 MA, 4 m, 10 µs, 48 keV, 2.89 MV, free 1.56); 0.97 at 5 m, τ ≤ 3 µs | **weak, not promoted** |
| Any length, anchor adiabat (Shumlak 2020 projection [X]) | not a separate verdict | 3.52 (6 MA, 1 m, 10 µs, 0.87 MV, free 4.03) | **survives on paper only** |
| Field-energy recovery | killed as a lever (+0.2 out of 5.7) | FuZE adiabat: 0.89 at $r$=0, 1.215 at $r$=0.6 | **needed: it carries $Q$ across 1** |
| $y$ ≤ 3 % | killed (0.70) | 0.53 (FuZE), 0.62 (anchor) | **killed (holds)** |

The long column is weak, not promoted:
- Its best point drops below 1 if any one input moves:
  - τ ≤ 3 µs: 0.98;
  - no recovery: 0.89;
  - $y$=0.3: 0.71;
  - $f_{end}$=0.5: 0.93;
  - end-electrode heat not recovered at blanket grade: 0.98.
- It reaches 1.5 only past the main grid's edge: 1.83 at 7 m, τ 20 µs, $t_{sw}$ 20 µs, 2.53 MV.
- No point is consistent with the shear it needs (table below).
- The kill test is not triggered. It asks for $Q$ ≥ 1 at $r$=0.8, τ ≤ 3 µs and ≤ 5 MV, and the best such point gives 1.163 (6 MA, 5 m, 3.61 MV).

Long pulses and long columns go to round 3: `../../r3/sfs-long-column/`.

The anchor adiabat survives on paper only, because it needs:
- a 218 µm column at 12 TPa, which is 5,000× FuZE-3's measured 2.4 GPa [M];
- about 124,000 Alfvén times of quiescence (FuZE's reference is 1,430);
- a shear that no point has (below).

Whether real columns follow the anchor or the FuZE adiabat is the factor of 3 in $Q$. It is an open measurement, not a modelling choice.

**Best $Q_{eng}$ per case** (`results/stageA_summary.json`; 246,400 runs, 113,668 valid, max |closure| 0.0045 on valid runs). Columns are $r$=0.6 and ≤ 3 MV unless stated.

| case | best (free) | $r$=0 | τ ≤ 3 µs | ℓ=0.75 m | 1.5 MA, 0.75 m | ℓ=5 m, τ ≤ 3 µs | $r$=0.8, τ ≤ 3 µs, ≤ 5 MV | points ≥ 1.5 |
|---|---|---|---|---|---|---|---|---|
| `floor_nominal` (FuZE, $f_{end}$ 0.2) | 1.215 (1.56) | 0.888 | 0.981 | 0.682 | 0.663 | 0.968 | 1.163 | 0 |
| `floor_low_flow` (FuZE, $f_{end}$ 0.1) | 1.387 (1.54) | 0.971 | 1.065 | 0.871 | 0.811 | 1.030 | 1.256 | 0 |
| `floor_measured_flow` (FuZE, $f_{end}$ 0.5) | 0.933 (1.46) | 0.713 | 0.816 | 0.513 | 0.502 | 0.816 | 0.944 | 0 |
| `floor_y0.3` (FuZE, $y$ 0.3) | 0.714 (0.96) | 0.395 | 0.646 | 0.522 | 0.515 | 0.646 | 0.795 | 0 |
| `floor_y0.15` | 0.593 (0.81) | 0.332 | 0.570 | 0.510 | 0.499 | 0.570 | 0.712 | 0 |
| `floor_y0.03` | 0.531 (0.55) | 0.294 | 0.531 | 0.501 | 0.486 | 0.531 | 0.701 | 0 |
| `floor_anchor` (anchor, $f_{end}$ 0.2) | 3.521 (4.03) | 3.302 | 2.765 | 2.997 | 1.883 | 2.034 | 2.866 | 1,071 |
| `floor_optimistic` (anchor, $f_{end}$ 0.1) | 3.563 (3.64) | 3.241 | 2.671 | 3.420 | 2.167 | 1.865 | 2.786 | 1,102 |
| `floor_anchor_y0.3` | 2.019 (2.27) | 1.671 | 1.551 | 1.200 | 0.946 | 1.454 | 1.696 | 47 |
| `floor_anchor_y0.15` | 1.339 (1.46) | 0.962 | 1.054 | 0.803 | 0.692 | 1.002 | 1.271 | 0 |
| `floor_anchor_y0.03` | 0.622 (0.88) | 0.367 | 0.586 | 0.517 | 0.510 | 0.586 | 0.732 | 0 |

Only `floor_anchor`, `floor_optimistic` and `floor_anchor_y0.3` have any point with $Q_{eng}$ ≥ 1.5. No FuZE-adiabat case has one.

**Edge check** (`results/stageA_edge.json`). Axes: I 4-10 MA, ℓ 3-10 m, τ and $t_{sw}$ 3/10/20 µs, $T_{pk}$ 32/48/70 keV; $r$=0.6, ≤ 3 MV. The left value in each cell is the best inside the main grid's limits (I ≤ 6 MA, ℓ ≤ 5 m, τ and $t_{sw}$ ≤ 10 µs, $T_{pk}$ ≤ 48 keV); the right value is the best on the whole edge grid. The edge grid leaves out ℓ < 3 m, so its anchor values are not comparable with the main grid's 1 m best.

| adiabat, $f_{end}$ | $y$=1: inside main limits → extended | $y$=0.3 | $y$=0.15 |
|---|---|---|---|
| FuZE, 0.2 | 1.215 → 1.83 (6 MA, 7 m, 20 µs, 2.53 MV) | 0.714 → 0.924 | 0.593 → 0.699 |
| FuZE, 0.5 | 0.933 → 1.409 (4 MA, 10 m, 20 µs) | 0.58 → 0.732 | 0.505 → 0.574 |
| anchor, 0.2 | 2.833 → 4.047 (4 MA, 3 m, 20 µs, 0.86 MV) | 2.019 → 2.983 | 1.339 → 1.989 |
| anchor, 0.5 | 3.22 → 4.228 (4 MA, 3 m, 20 µs) | 1.799 → 2.548 | 1.058 → 1.619 |

Every extended best sits at τ = $t_{sw}$ = 20 µs, the new edge. Longer pulses help, but on the FuZE adiabat they still need $y$ near 1: at $y$=0.3 no FuZE point reaches 1, even at 10 m and 20 µs (114,000 Alfvén times). The anchor extended bests need 93,000-377,000 Alfvén times.

**Reactivity needed** (`results/stageA_yfac_threshold.json`; 73,920 runs, 51,809 valid):
- **FuZE adiabat:** $Q_{eng}$=1 needs $y$ ≥ 0.46 / 0.60 / never at $f_{end}$ 0.1 / 0.2 / 0.5. $Q_{eng}$=1.5 is not reached at any $y$ on that grid.
- **Anchor adiabat:** $Q_{eng}$=1 needs $y$ ≥ 0.082 / 0.095 / 0.135, and $Q_{eng}$=1.5 needs 0.16 / 0.18 / 0.23.
- **FuZE's measured $y$** is 0.003-0.15 at 200 kA and below 0.001 at 370 kA (section 3). Even the top of that range is below every FuZE-adiabat threshold.

**Shear consistency** (`results/stageC_summary.json`, linear criterion at the best points):

| case | $a/\rho_i$ | Alfvén times, flat-top | $\Delta v/v_A$ needed at $S_c$ 0.1 / 0.2 / 0.4 | one-way $f_{end}$ that implies ($S_c$ 0.1) | Stage A used |
|---|---|---|---|---|---|
| `floor_nominal` (6 MA, 4 m) | 17.0 | 38,030 | 1.70 / 3.39 / 6.78 | ≥ 0.85 | 0.2 |
| `floor_anchor` (6 MA, 1 m) | 17.0 | 124,319 | 1.70 / 3.39 / 6.78 | ≥ 0.85 | 0.2 |
| `floor_measured_flow` (4 MA, 5 m) | 11.3 | 57,049 | 1.13 at $S_c$ 0.1 | ≥ 0.57 | 0.5 |
| `floor_anchor_y0.15` (4 MA, 5 m) | 13.8 | 92,450 | 1.38 at $S_c$ 0.1 | ≥ 0.69 | 0.2 |

No floor point is self-consistent: the shear each one needs implies more end loss than it was run with. FuZE-Q's measured shear is $\Delta v/v_A$ = 0.20 [M] (section 3), 6-8× below what these points need at $S_c$ = 0.1.

**Peak pressure** (`results/stageA_pressure.json`, $2n_{max}kT_{max}$):

| case | $a_{min}$ | $n_{max}$ (m⁻³) | pressure | × FuZE-3 (2.4 GPa [M]) |
|---|---|---|---|---|
| `floor_nominal` | 713 µm | 7.3e25 | 1.13 TPa | 469× |
| `floor_anchor` | 218 µm | 7.8e26 | 12.0 TPa | 5,016× |

All 1,071 `floor_anchor` points with $Q_{eng}$ ≥ 1.5 have $a_{min}$ between 30 and 696 µm. The FuZE-adiabat verdict point now needs 1.1 TPa, compared with the first pass's 33 TPa.

**Engineering at 100 MWe net** (`results/engineering.json`, best points):

| | `floor_nominal` | `floor_anchor` |
|---|---|---|
| fusion / driver energy per shot | 230.5 / 116.2 MJ | 407.5 / 43.5 MJ |
| heater energy `E_make` | 27.1 MJ | 6.6 MJ |
| net electric per shot, rate | 29.0 MJe at 3.45 Hz | 146 MJe at 0.69 Hz |
| heat into the end electrode per shot | 81.9 MJ (end flow 36.7, escaped alphas 30.6, ohmic 14.7) | 87.1 MJ |
| $Q_{eng}$ if that heat is not recovered | 0.98 | 3.01 |
| electrode radius to stay under tungsten melt | 11.2 m | 11.6 m |
| electrode life at 5 cm, ZaP-HD erosion 0.01-0.1 mg/C [M] | 1.0-10.5 h | 5.2-51.6 h |
| first-wall neutron load, 1 m cylinder | 25.3 MW/m² | 35.5 MW/m² |
| SiC devices for recovery (0.3-3 kA each) | 2.6-26 M | 0.79-7.9 M |

The end electrode remains an engineering kill for every point here, whatever the physics verdict.

**Checks run for this revision:**
- Bennett-adiabat ODE check at 200 kA: slope −1.490, where −1.5 is expected (`results/stageA_benchmark.json`).
- The anchor benchmark still reproduces the Shumlak point: $P_f$ 3.117 TW against 3.1 TW [X].
- Ten grid points rerun one at a time through `simulate` and `ledger` matched the grid values.
- A stand-alone estimate at the verdict point matched.
- The reviewer's floor model (`review/trueclamp.py`, `floorC`, in `review/trueclamp_grid.json`) agrees with this one wherever the formation fix does not bind. Anchor adiabat at $f_{end}$ 0.2: 3.521, 1.339 and 0.622 at $y$ = 1, 0.15 and 0.03 in both. Anchor at $f_{end}$ 0.5, $y$=0.15: 1.058 in both. FuZE, $y$=0.03: 0.531 in both. Where it binds (FuZE adiabat, high current, low temperature), the reviewer's grid still starts columns below their adiabat, which is where its 1.99 comes from.

**Reproduce:** `bash run.sh`. The per-run table `results/stageA_runs.csv` (about 120 MB) is not in git; `run.sh` regenerates it.

## 1. Verdicts (first pass, superseded by section 0)

| concept | verdict | $Q_{eng}$ (best defensible, with conditions) | decisive numbers | weakest input |
|---|---|---|---|---|
| **Round-1 rank-1: long-column (3-5 m) SFS D-T pinch with field-energy recovery** | **survives** (not promoted; dominated by the short column) | 2.1 at $\ell$=5 m, $\tau$≤3 µs (2.8 at $\tau$=10 µs), $r$=0.6, ≤3 MV, at Bennett-ideal reactivity; 0.87 ($\tau$≤3 µs) to 1.2 ($\tau$=10 µs) at 15 % of that reactivity; < 1 below 5.6 % of it [N] | $f_{dep}$(5 m) = 0.72 (Stage B kill line 0.5, passes); $f_{dep}$(3 m) = 0.57 (promote line 0.8, fails); the best $Q$ over current falls with $\ell$ (0.75 m: 4.8, 1.5 m: 3.2, 3 m: 2.5, 5 m: 2.1 at $\tau$≤3 µs) | D-T reactivity of a Bennett column at reactor scale (FuZE measures 0.003-0.15 of the Bennett-ideal D-D yield at 200 kA, < 0.001 at 370 kA) |
| **Short-column SFS D-T (0.75 m, 1.5 MA, 10 µs flat-top, recovery optional)**, the Stage A optimum | **survives** (meets the Stage A promote line on paper; not promoted, because the Stage B promote test fails, Stage C cannot test it and the end electrode fails by ~5000×) | 5.8 at $r$=0.6, 0.19 MV, Bennett-ideal reactivity [N]; 4.5 at 15 % reactivity (needs 6 MA, 1.3 MV); < 1 below 4.2 % reactivity [N] | needs compression to $a$=33 µm, $n$=3.2×10²⁷ m⁻³, 33 TPa (1.4×10⁴ × FuZE-3's 2.4 GPa [M]), burn-up 0.24; must stay quiescent for 8×10⁵ Alfvén times (570 × FuZE's 1430); shear $\Delta v/v_A$ ≥ 0.52-2.1 by the linear criterion; end-electrode heat-flux factor 2.4×10⁵ MJ m⁻² s⁻½ = 4900 × tungsten melt at 5 cm | the same reactivity factor, then the assumption that a FuZE-like column can be driven 90× smaller in radius along its formation adiabat (3 mm → 33 µm) and stay quiescent |
| **Field-energy recovery as the enabling lever** of the round-1 concept | **killed** (as a lever; the concept does not need it) | changes $Q_{eng}$ by +0.2 out of 5.7 (r = 0 → 0.9) [N] | best point $Q$=5.67 / 5.82 / 5.90 at $r$=0 / 0.6 / 0.9; $V_{rec}$ only 0.19 MV; but the ramp-down is where shear fails: if the gun flow decays with the transit time, the linear model gives 7.8×10⁴ m=0 e-folds during the 6.9 µs ramp | flow sustainment during ramp-down (no measurement exists) |
| **SFS D-T if the FuZE yield shortfall carries to reactor scale** (reactivity ≤ 3 % of Bennett-ideal) | **killed** | best 0.70 at $r$=0.6, ≤3 MV; 0.73 at $r$=0.8, $\tau$≤3 µs, ≤5 MV (the brief's kill test) [N] | kill thresholds from the yfac scan: $Q$=1 needs ≥ 4.2 % (f_end 0.2) or ≥ 6.0 % (f_end 0.5) of Bennett-ideal reactivity; promote needs ≥ 5.8-8.1 % | which part of the FuZE shortfall is profile/time-average (does not scale away) and which is temperature/stability (might) |

**What the brief's tests give, case by case** (all from `results/stageA_summary.json` and `results/stageA_yfac_threshold.json`):
- Stage A kill (Q_eng < 1 for every $\ell$ ≤ 5 m at $r$ ≤ 0.8 and pulse ≤ 3 µs, or every $Q$ ≥ 1 point above 5 MV):
  - not triggered in 11 of 12 physics cases;
  - triggered in `clamped_yield0.03`, and in any case with reactivity below 4.2-6.0 % of Bennett-ideal.
- Stage A promote ($Q_{eng}$ ≥ 1.5 at $r$=0.6 and ≤ 3 MV): met in the same 11 cases. The best points are all at $\ell$=0.75 m, the shortest column scanned.
- Stage B (alpha deposition, at the published 2 MA / 32 keV reactor point):
  - $f_{dep}$(5 m) = 0.72, so the kill line (0.5) is not reached;
  - $f_{dep}$(3 m) = 0.57, so the promote line (0.8) is missed.
- Stage C: the WarpX hybrid-PIC runs of a scaled FuZE-like column ($a/\rho_i$ = 2.9 and 9.3) show no resolved $m=0$ growth in 15 Alfvén times even without shear ($\gamma t_A$ ≤ 0.18, poor fits), so the shear lever cannot be measured on them (one sheared pair at $a/\rho_i$ = 9.3 keeps the ripple flat where the unsheared run drifts up, which points the right way but is not a measurement) and Stage C falls back to the linear criterion (section 4.3). By the stated linear criterion, the 1.5 MA best points need $\Delta v/v_A$ = 0.52-2.1 at $S_c$ = 0.1-0.4 (up to 12 at the yield-scaled points), against FuZE-Q's measured 0.20 [M]. Even at $S_c$=0.1 a one-way flow carrying that shear implies an end-loss fraction of at least 0.26, above the 0.2 used at the verdict point; the $f_{end}$=0.5 case is consistent at $S_c$=0.1 and gives $Q_{eng}$ = 6.08, so the mismatch costs no $Q$ here.

**Bottom line.** The SFS family is not killed by this model. Its high Q comes from adiabatic compression of a FuZE-like column to 33 µm and 33 TPa, which nothing has yet demonstrated (letting losses shrink the column further changes the best Q by less than 5 %), and it falls below Q=1 if the low end of the measured FuZE yield shortfall (reactivity below about 4 % of Bennett-ideal) persists to reactor scale. The round-1 framing (long column, energy recovery) is the wrong corner of the family. Longer columns trade alpha capture for more inventory to heat and lose Q. Recovery adds 3-4 %, and it puts the riskiest phase (falling current, decaying flow) inside the pulse.

**Weakest input across the family:** the reactivity multiplier $y$ on the Bennett-ideal D-T rate. Everything is above Q=1 at $y$ ≥ 0.06 and below it at $y$ ≤ 0.04 (section 4.1, yfac table). FuZE's own D-D yield sits at $y$ ≈ 0.003-0.15 at 200 kA and below 0.001 at 370 kA, against this same model.


## 2. Method

Everything below is rerun by `bash run.sh` from this folder. Each step writes to `results/`. The heavy steps go through the shared `heavy` scheduler with at most 4 cores.

| step | code | output | what it computes |
|---|---|---|---|
| B | `src/stage_b_alpha.py` | `stageB_fdep.json`, `stageB_fdep_anchor.csv` | Boris alpha tracer in a Bennett field with Stix drag and pitch-angle scattering; $f_{dep}(I,T,X)$ |
| A | `src/stage_a_qmap.py` | `stageA_runs.csv` | 0-D circuit + Bennett + power-balance ODE over the full grid, with an energy ledger per run |
| A | `src/stage_a_bench.py` | `stageA_benchmark.json` | benchmark against FuZE, FuZE-Q, FuZE-3 and the published 2 MA reactor point |
| A | `src/stage_a_analysis.py` | `stageA_summary.json`, `stageA_qmap.csv`, `stageA_sensitivity.csv` | kill/promote tests per physics case, the $Q_{eng}(I,\ell,\tau,r)$ map and one-at-a-time sensitivities |
| A | `src/stage_a_yfac.py` | `stageA_yfac_scan.csv`, `stageA_yfac_threshold.json` | the kill and promote tests on a reduced grid against the reactivity multiplier $y$ = 0.001-1, with the threshold $y$ for each test |
| A | `src/stage_a_pressure.py` | `stageA_pressure.json` | peak pressure $2n_{max}kT_{max}$ and minimum radius over the $Q_{eng}$ ≥ 1.5 points, against FuZE-3 |
| C | `src/stage_c_warpx.py` via `src/run_stage_c.sh`, `src/run_stage_c_hi.sh` | `stageC_fB*_Vs*.json` | WarpX hybrid-PIC RZ ($m=0$) runs of a scaled column with and without shear, at equilibrium and after a 30 % current drop, plus a 10× density pair |
| C | `src/stage_c_linear.py` | `stageC_summary.json` | growth-rate fits of the WarpX runs, calibration of the linear model, and the shear needed at the reactor points |
| E | `src/engineering.py` | `engineering.json`, `engineering.csv` | electrode erosion and lifetime, end-electrode heat load, first-wall load, recovery voltage and switch count, rep rate |

### 2.1 Stage A model (0-D, current and radius both free)

The model tracks three state variables:
- the current $I(t)$;
- the radius $a(t)$;
- the fuel fraction.

The ion line density $N$ is fixed at the Bennett value for the peak current and temperature, on the assumption that the gun flow replaces what leaves the ends. $T_e=T_i=T$ and $Z=1$. In a pinch at fixed $N$, the temperature follows from the current alone:

$$\frac{\mu_0 I^2}{8\pi}=2NkT,\qquad U=3NkT\ell,\qquad \Lambda=\frac{\mu_0\ell}{2\pi},\qquad L=L_{ext}+L_{int}+\Lambda\ln\frac{b}{a}.$$

Energy conservation in the column and the circuit equation give a 2×2 system for $\dot I$ and $g=\dot a/a$ (with $W=NkT\ell$):

$$4Wg+6W\frac{\dot I}{I}=P_{net},\qquad L\dot I-\Lambda I g = V-RI,$$
$$P_{net}=I^2R_p+f_{dep}P_\alpha-P_{br}-P_{sync}-P_{end},\qquad P_{end}=5NkT\,f_{end}\,v_A,\quad v_A=\sqrt{4kT/m_i}.$$

Each term:
- **Reactivity** $\langle\sigma v\rangle_{DT}$ uses the Bosch-Hale parameterisation[^formulas].
- **Bremsstrahlung** includes the relativistic correction.
- **Synchrotron** is bounded by Rayleigh-Jeans surface emission up to the 10th harmonic (case `rj`), or by the optically thin formula (case `thin`, pessimistic).
- **Resistance** is Spitzer.
- **Alpha deposition** $f_{dep}$ is read from the Stage B table at each instant's $(I,T,X=\ell/v_\alpha\tau_s)$.

The driver programme has three phases:
1. a rise at constant voltage $V_r$ to $I_{pk}$;
2. a flux-hold flat-top of length $\tau$;
3. a ramp-down at constant $-V_{rec}$ into a converter until $I=0.1I_{pk}$.

The energy pushed back out is $E_{conv}$, and a fraction $r$ of it is recovered.

**Radius closure.** This is the main physics fork, and both branches are run:
- `free`: the radius follows the energy balance, so a column that loses energy contracts (loss-driven compression).
- `clamped`: the radius may not go below the formation adiabat $a\propto I^{-3/2}$, which is calibrated either on FuZE (200 kA, 1 keV, 3 mm [M]) (`fuze`) or on the published 2 MA reactor point (`anchor`) [X].

**Energy ledger** (same constants as round 1):

$$Q_{eng}=\frac{\eta_{th}E_{heat}+rE_{conv}}{E_{drv}/\eta_{ch}+f_{aux}\eta_{th}E_{heat}},\qquad E_{heat}=M E_n+E_{\alpha,esc}+E_{br}+E_{sync}+E_{end}+E_{R,end}+U_{end}.$$

The constants are $\eta_{th}=0.40$, $M=1.15$, $\eta_{ch}=0.90$ and $f_{aux}=0.05$, all [A]. $E_{drv}$ is the source energy plus formation plus flow-drive energy. Driver-internal $I^2R$ losses are not recovered.

A run is **invalid** (excluded from every verdict number) if any of the following holds:
- it fails to reach $I_{pk}$;
- the radius collapses;
- $a_{min}<10\,\mu$m;
- $n>10^{28}$ m$^{-3}$;
- the radial speed $|\dot a|>0.3\,v_A$, where the quasi-static Bennett model breaks;
- burn-up $>0.5$.

The energy-closure error is reported for every run.

**Scan grid** (`stageA_runs.csv`):

| axis | values scanned |
|---|---|
| $I_{pk}$ (MA) | 0.5, 0.75, 1, 1.5, 2, 3, 4, 6 |
| $\ell$ (m) | 0.75, 1, 1.5, 2, 3, 4, 5 |
| $\tau$ (µs) | 1, 2, 3, 5, 10 |
| $T_{pk}$ (keV) | 12, 16, 24, 32, 48 |
| $f_{end}$ | 0.05, 0.1, 0.2, 0.3, 0.5 |
| $t_{sw}$ (µs, rise time) | 1, 2, 5, 10 |
| adiabat | `fuze`, `anchor` |
| synchrotron | `rj`, `thin` |

The second (`clamped`) grid uses $f_{end}\in\{0.2,0.5\}$, `rj` synchrotron, and a reactivity multiplier $y\in\{1,0.15,0.03\}$. The values 0.15 and 0.03 come from the FuZE yield benchmark (section 3). The recovery fraction is $r\in\{0,0.3,0.5,0.6,0.7,0.8,0.9\}$.

**Assumed circuit values [A]:**

| parameter | baseline | sensitivity |
|---|---|---|
| driver inductance $L_{ext}$ | 20 nH | 10-50 nH |
| driver resistance $R_{ext}$ | 0.2 mΩ | 1 mΩ |
| return-current radius $b$ | 5 cm | 2-10 cm |

### 2.2 Stage B: alpha tracer

The tracer pushes alphas with a Boris pusher in the $B_\theta$ of a Bennett current profile, $n(r)=n_0/(1+r^2/a_B^2)^2$. Alphas are born with weight $n^2$. Each alpha also has Stix slowing-down drag and Lorentz pitch-angle scattering.

Because the problem is translation-invariant in $z$, one run gives the axial excursion history of every alpha. $f_{dep}(\ell)$ is the energy each alpha deposits before it first crosses $|z|=\ell/2$, from a birth point uniform in $z$.

The single length parameter is $X=\ell/(v_\alpha\tau_s)$. The table covers:
- $I$ = 0.5-6 MA;
- $T$ = 12 and 32 keV;
- $X$ = 0.003-5.

Convergence checks at 2 MA and 32 keV:
- halving or doubling the drag-adiabaticity parameter $D=v_\alpha\tau_s/a_B$ changes $f_{dep}$ by less than 0.01;
- switching off scattering changes it by less than 0.02.

### 2.3 Stage C: WarpX hybrid-PIC, RZ, $m=0$

**Code.** WarpX 26.12 (conda-forge) in hybrid-PIC mode, with kinetic ions, massless fluid electrons and a generalised Ohm's law. RZ geometry, azimuthal mode $m=0$ only; this is the sausage mode, the one the brief asks about.

**Scaled column (FuZE-like, deuterium):**
- density: Bennett profile with $n_0=10^{23}$ m$^{-3}$ and $a=3$ mm, plus a 10 % background;
- temperature: $T_e=T_i=1$ keV;
- current: $I_B=134.6$ kA, giving $B(a)=4.49$ T;
- Alfvén speed: local $v_A=3.70\times10^5$ m/s, so $t_A=a/v_A=8.1$ ns;
- ion-skin scaling: $a/d_i=2.95$.

**Domain and run settings:**
- periodic in $z$, with $L_z=8a$, so the modes have $ka=0.785m$;
- seeded with a 1 % density ripple in $m=1..6$;
- 64 particles per cell;
- run length 15 $t_A$.

**Shear.** The flow is $v_z=V_s v_A\min(r/a,2)$, so the per-mode shear ratio is $S=V_s/(ka)$.

**Cases** ($f_B$ × $V_s$ = 2 × 3 runs):
- $f_B=1$ is equilibrium; $f_B=0.7$ is a sudden 30 % current drop, standing in for the energy-recovery ramp-down.
- $V_s=0$, 0.2 and 0.4.

**Extra pair** (`src/run_stage_c_hi.sh`): the same column at $n_0=10^{24}$ m⁻³, $f_B=1$, $V_s$ = 0 and 0.4. $B$ is 3.2× higher and $v_A$ and $t_A$ are unchanged, so $a/\rho_i$ = 9.3 and $a/d_i$ = 9.3. This pair was added after the first run showed no growth at $a/\rho_i\approx3$; the reactor points sit at $a/\rho_i$ = 5-30.

**Diagnostics.** Every 10 steps ($5\times10^{-10}$ s, about $t_A/16$) the code records the $z$-Fourier amplitudes (modes 1-8) of the effective radius $a_{eff}(z)$ (density-weighted) and of $B_\theta(r=a)$. Growth rates are log-linear fits from $t=1\,t_A$ to saturation (amplitude 0.25) or the end. A fit is counted as growth only if $R^2>0.8$ and the amplitude grows by at least 3×.

### 2.4 Stage C fallback: linear criterion model (stated plainly)

This is a **criterion model, not an eigenvalue solve**:

$$\gamma(k)=C_0\frac{v_A}{a}\frac{ka}{\sqrt{1+(ka)^2}}\max\!\left(0,1-\frac{S}{S_c}\right),\qquad S=\frac{dv_z/dr}{k v_A},\qquad ka\le a/\rho_i .$$

The model's assumptions:
- Modes with $k\rho_i>1$ are taken as stabilised by finite Larmor radius, so the hardest mode to stabilise has $ka=a/\rho_i$.
- The velocity difference needed across the column is $\Delta v/v_A=S_c\,a/\rho_i$.
- $S_c=0.1$ is the brief's value [A] (usually attributed to Shumlak & Hartman 1995 for $m=1$; that paper was not opened here). $S_c=0.2$ and 0.4 are scanned because $m=0$ is known to need more.
- $C_0$ is calibrated on an unsheared equilibrium WarpX run when one shows clean growth; otherwise $C_0=1$ [A] (growth at the ideal-MHD rate $v_A/a$ for $ka\gg1$).

**Ramp-down along the adiabat** (fixed $N$):
- $a/\rho_i$ stays constant;
- $v_A/a\propto I^{5/2}$.

Three flow scenarios cover the ramp-down:
- frozen $\Delta v$;
- gun-sustained $\Delta v\propto v_A$;
- decaying, with $e$-time $\tau_d=\ell/v_{flow}$, where $v_{flow}=2f_{end}v_A$ (end loss and flow are the same particles).

### 2.5 Engineering

All engineering inputs are taken at the best point of each Stage A case at $r=0.6$ and $\le$3 MV.

**Charge per shot.** $Q_c=I_{pk}(t_{rise}/2+\tau+0.55t_{ramp})$.

**Erosion.** Rates are per coulomb of charge:

| rate (mg/C) | source | tag |
|---|---|---|
| 0.01-0.1 | ZaP-HD graphite | [M] |
| 0.25 | carbon arc furnace | [X], cited in the same paper |
| 8 | tungsten high-pressure discharge | [X], cited in the same paper |

Electrode lifetime assumes a graphite face of radius 5 cm that may recede by 1 cm [A].

**End-electrode load.** The energy reaching the end electrode is $E_{el}=E_{end}+E_{\alpha,esc}+E_{R,end}$: the flow enthalpy plus escaped alphas plus electrode ohmic heating. This energy is compared with:
- the heat-flux factor $F=E/(A\sqrt{t})$, against about 50 MJ m$^{-2}$s$^{-1/2}$ for tungsten melting [A];
- the energy needed to sublime graphite (59.7 MJ/kg) or to heat and vaporise bismuth (0.92 MJ/kg) [A].

**Rep rate.** The rate for 100 MWe net is $f=100\text{ MW}/E_{net}$, where $E_{net}=\eta_{th}E_{heat}(1-f_{aux})+rE_{conv}-E_{drv}/\eta_{ch}$.

**Neutron wall load.** Computed on a cylinder of length $\ell$ and on a sphere, each at $R_w$ = 0.5-2 m.

**Recovery switches.** Series count = $V_{rec}$/2.2 kV per SiC device. Parallel count = $I_{pk}$ divided by 0.3-3 kA per string. Both are [A].

## 3. Benchmark

All numbers below come from `src/stage_a_bench.py` and are written to `results/stageA_benchmark.json`.

| check | model [N] | published | verdict on the model |
|---|---|---|---|
| Reactor anchor: 2 MA, 32 keV, $a$=120 µm, $\ell$=0.75 m, Bennett-ideal D-T fusion power | $P_f$ = 3.117 TW ($N$=1.95×10¹⁹ m⁻¹, $n$=4.31×10²⁶ m⁻³, $p$=4.4 TPa) | 3.1 TW [X][^shumlak2020] | ratio 1.005: the reactivity, Bennett and geometry chain reproduces the published reactor point |
| FuZE 200 kA, Bennett temperature from the measured line density ($a$=3 mm, $n$=10²³ m⁻³) | $T_B$ = 2.21 keV | 1-2 keV [M][^zhang2019][^thomson] | agrees to within the top of the measured range |
| FuZE 200 kA D-D yield, Bennett-ideal, $T$ = 1-2 keV, $\ell$ = 0.3-0.5 m, 5 µs | 8.4×10⁵ to 4.4×10⁷ | (1.25±0.45)×10⁵ [M][^zhang2019] | **over-predicts by 7-350×**. Implied reactivity multiplier $y$ = 0.003-0.15 |
| FuZE 370 kA D-D yield, adiabatic compression from 200 kA (fixed $N$: 7.6 keV, $a$=1.2 mm; or $N\propto I$: 4.1 keV) | 4.7×10¹⁰ to 6.7×10¹¹ | 4×10⁷ [M][^fuze370] | **over-predicts by 1200-17000×**. Implied $y$ < 0.001 |
| FuZE-3, 2.4 GPa peak pressure | Bennett current 194-777 kA for $a$ = 0.5-2 mm | 2.4 GPa [M][^zap2026] | consistent. The reactor anchor needs 1842× this pressure |
| FuZE-Q flow and shear (0.51 and 0.20 of $v_A$ at 1 keV, $n=10^{23}$) | $v_{flow}/v_A$ = 0.51, $\Delta v/v_A$ = 0.20 | ~500,000 mph flow, edge 200,000 mph faster, stable >15 µs [M][^zap2026] | used as the measured shear level in Stage C |
| ODE self-check: slow current rise at fixed $N$ should follow the adiabat $a\propto I^{-3/2}$ | $d\ln a/d\ln I$ = −1.465, energy closure −0.25 % | −1.5 (analytic) | passes. Ohmic heating makes it slightly shallower |

**What the benchmark says.** The model reproduces the published reactor design point and the measured FuZE temperature. It does **not** reproduce the measured FuZE neutron yields: Bennett-ideal reactivity is too high by one to four orders of magnitude, and the gap widens with current. That is why every Stage A case is run with a reactivity multiplier $y$ ("yfac"), and why $y$ is the weakest input in every verdict. The cause of the gap (profile and time averaging, column length, non-thermal or instability-limited phases) is not resolved by any data opened here.

## 4. Results

### 4.1 Stage A: $Q_{eng}$ map

The scan has 179,200 runs, of which 87,368 are valid; invalid runs are excluded from every number below. The largest energy-closure error among valid runs is 1.35 %. The full map is `results/stageA_qmap.csv`: $Q_{eng}$ against ($I_{pk}$, $\ell$, $\tau$, $r$), the best over $T$, $f_{end}$ and switch time, for each physics case and for drive-voltage caps of 3 and 5 MV. The per-run table is `results/stageA_runs.csv` and the case summary is `results/stageA_summary.json`.

$$Q_{eng}=\frac{\eta_{th}E_{heat}+r\,E_{conv}}{E_{drv}/\eta_{ch}+f_{aux}\,\eta_{th}E_{heat}},\qquad E_{heat}=M\,E_{n}+E_{\alpha}+E_{rad}+E_{end}+\dots$$

**$Q_{eng}$ against current and column length** ($r$=0.6, drive ≤ 3 MV, best over $\tau$ ≤ 3 µs) [N]. "-" means no valid run.

*clamped_nominal* (Bennett-ideal reactivity, $f_{end}$=0.2, FuZE-calibrated adiabat):

| $I_{pk}$ \ $\ell$ | 0.75m | 1m | 1.5m | 2m | 3m | 4m | 5m |
|---|---|---|---|---|---|---|---|
| 500kA | 2.18 | 1.78 | 1.49 | 1.63 | 1.57 | 1.21 | 1.06 |
| 750kA | 2.91 | 2.36 | 2.66 | 2.08 | 2.21 | 1.58 | 1.32 |
| 1000kA | 4.22 | 3.56 | 2.74 | 2.99 | 2.14 | 1.65 | 1.41 |
| 1500kA | 4.81 | 3.99 | 3.06 | 2.65 | 1.87 | 1.53 | 2.08 |
| 2000kA | 4.19 | 3.54 | 2.74 | 2.27 | 2.47 | 2.00 | 1.74 |
| 3000kA | 3.70 | 3.12 | 3.20 | 2.63 | 2.03 | 1.71 | 1.52 |
| 4000kA | 4.29 | 3.60 | 2.80 | 2.35 | 1.84 | 1.57 | 1.41 |
| 6000kA | 3.77 | 3.21 | 2.53 | 2.15 | 1.72 | 1.47 | - |

*clamped_yield0.15* (reactivity 15 % of Bennett-ideal, the top of the FuZE 200 kA range):

| $I_{pk}$ \ $\ell$ | 0.75m | 1m | 1.5m | 2m | 3m | 4m | 5m |
|---|---|---|---|---|---|---|---|
| 500kA | 0.64 | 0.76 | 0.67 | 0.59 | 0.65 | 0.62 | 0.60 |
| 750kA | 1.04 | 1.40 | 0.76 | 0.64 | 0.65 | 0.70 | 0.66 |
| 1000kA | 1.36 | 1.54 | 0.93 | 0.67 | 0.69 | 0.86 | 0.69 |
| 1500kA | 2.27 | 1.77 | 1.08 | 1.31 | 0.72 | 0.82 | 0.71 |
| 2000kA | 2.55 | 2.81 | 1.71 | 1.18 | 1.11 | 0.80 | 0.71 |
| 3000kA | 3.10 | 2.40 | 1.80 | 1.64 | 1.00 | 0.79 | 0.71 |
| 4000kA | 3.00 | 2.34 | 2.07 | 1.75 | 1.12 | 0.95 | 0.87 |
| 6000kA | 3.45 | 2.71 | 1.97 | 1.72 | 1.32 | 1.16 | - |

*clamped_yield0.03* (3 % of Bennett-ideal):

| $I_{pk}$ \ $\ell$ | 0.75m | 1m | 1.5m | 2m | 3m | 4m | 5m |
|---|---|---|---|---|---|---|---|
| 500kA | 0.50 | 0.51 | 0.52 | 0.52 | 0.53 | 0.53 | 0.53 |
| 750kA | 0.50 | 0.51 | 0.53 | 0.52 | 0.53 | 0.53 | 0.53 |
| 1000kA | 0.50 | 0.51 | 0.52 | 0.52 | 0.53 | 0.53 | 0.53 |
| 1500kA | 0.49 | 0.51 | 0.51 | 0.52 | 0.53 | 0.52 | 0.53 |
| 2000kA | 0.49 | 0.52 | 0.51 | 0.52 | 0.53 | 0.56 | 0.53 |
| 3000kA | 0.50 | 0.50 | 0.56 | 0.52 | 0.65 | 0.56 | 0.54 |
| 4000kA | 0.51 | 0.51 | 0.50 | 0.55 | 0.54 | 0.64 | 0.60 |
| 6000kA | 0.58 | 0.55 | - | - | - | - | - |

At $y$=0.03 the map is flat near 0.5. This is the no-fusion floor of the ledger: with no fusion, the thermal cycle still recovers $\eta_{th}$ of the driver energy that ends up as heat, so $Q_{eng}\approx0.5$.

**$Q_{eng}$ against recovery fraction $r$** (≤ 3 MV, best over $\tau$ ≤ 3 µs, $I$, $\ell$) [N]. Recovery adds 3-7 % at Bennett-ideal reactivity:

| case | r=0 | r=0.3 | r=0.5 | r=0.6 | r=0.7 | r=0.8 | r=0.9 |
|---|---|---|---|---|---|---|---|
| free_optimistic | 3.43 | 3.56 | 3.65 | 3.69 | 3.74 | 3.78 | 3.83 |
| free_nominal | 4.64 | 4.74 | 4.80 | 4.84 | 4.87 | 4.90 | 4.93 |
| free_nominal_anchor | 4.47 | 4.59 | 4.66 | 4.70 | 4.74 | 4.77 | 4.81 |
| free_measured_flow | 5.42 | 5.47 | 5.50 | 5.52 | 5.54 | 5.56 | 5.57 |
| free_pessimistic | 5.73 | 5.79 | 5.83 | 5.85 | 5.87 | 5.89 | 5.91 |
| clamped_nominal | 4.60 | 4.70 | 4.77 | 4.81 | 4.84 | 4.88 | 4.91 |
| clamped_anchor | 4.44 | 4.55 | 4.63 | 4.67 | 4.71 | 4.75 | 4.78 |
| clamped_measured_flow | 5.42 | 5.47 | 5.50 | 5.52 | 5.54 | 5.56 | 5.57 |
| clamped_yield0.15 | 3.20 | 3.33 | 3.41 | 3.45 | 3.50 | 3.54 | 3.58 |
| clamped_yield0.03 | 0.56 | 0.58 | 0.63 | 0.65 | 0.69 | 0.73 | 0.80 |
| clamped_anchor_yield0.15 | 3.00 | 3.14 | 3.23 | 3.28 | 3.33 | 3.37 | 3.42 |
| clamped_measured_flow_yield0.15 | 3.37 | 3.48 | 3.55 | 3.59 | 3.62 | 3.66 | 3.70 |


**$Q_{eng}$ against flat-top length $\tau$** ($r$=0.6, ≤ 3 MV) [N]. Longer is always better in this model, because the flat-top is where the burn happens:

| case | τ=1us | τ=2us | τ=3us | τ=5us | τ=10us |
|---|---|---|---|---|---|
| free_optimistic | 3.38 | 3.69 | 3.55 | 4.13 | 4.85 |
| free_nominal | 4.30 | 4.59 | 4.84 | 4.75 | 5.60 |
| free_nominal_anchor | 4.10 | 4.42 | 4.70 | 5.13 | 5.58 |
| free_measured_flow | 5.26 | 5.40 | 5.52 | 5.73 | 6.09 |
| free_pessimistic | 5.52 | 5.85 | 5.63 | 5.91 | 6.39 |
| clamped_nominal | 4.34 | 4.59 | 4.81 | 5.17 | 5.82 |
| clamped_anchor | 4.14 | 4.43 | 4.67 | 5.07 | 5.78 |
| clamped_measured_flow | 5.27 | 5.40 | 5.52 | 5.72 | 6.08 |
| clamped_yield0.15 | 2.97 | 3.23 | 3.45 | 3.81 | 4.49 |
| clamped_yield0.03 | 0.61 | 0.63 | 0.65 | 0.67 | 0.70 |
| clamped_anchor_yield0.15 | 2.78 | 3.05 | 3.28 | 3.66 | 4.55 |
| clamped_measured_flow_yield0.15 | 3.19 | 3.41 | 3.59 | 3.89 | 4.45 |


**The brief's Stage A tests, per physics case** (`results/stageA_summary.json`). "Kill A" is $Q_{eng}$ < 1 for every $\ell$ ≤ 5 m at $r$ ≤ 0.8 and $\tau$ ≤ 3 µs. "Kill B" is that every $Q$ ≥ 1 point needs more than 5 MV. "Promote" is $Q_{eng}$ ≥ 1.5 at $r$=0.6 and ≤ 3 MV. The best-point columns give the best point at $r$=0.6 and ≤ 3 MV over all $\tau$:

| case | kill A triggered | kill B triggered | promote met | best Q (r=0.6, ≤3 MV) | $I_{pk}$ (MA) | $\ell$ (m) | τ (µs) | $T$ (keV) | $f_{end}$ | $V_{pk}$ (MV) | $a_{min}$ (µm) | $n_{max}$ (m⁻³) | burn-up | $f_{dep}$ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| free_optimistic | no | no | yes | 4.85 | 2 | 0.75 | 10 | 32 | 0.1 | 0.25 | 60 | 1.7e+27 | 0.22 | 0.45 |
| free_nominal | no | no | yes | 5.60 | 4 | 0.75 | 10 | 48 | 0.2 | 0.49 | 73 | 3.1e+27 | 0.23 | 0.68 |
| free_nominal_anchor | no | no | yes | 5.58 | 4 | 0.75 | 10 | 48 | 0.2 | 0.49 | 76 | 2.8e+27 | 0.22 | 0.67 |
| free_measured_flow | no | no | yes | 6.09 | 1.5 | 0.75 | 10 | 32 | 0.5 | 0.21 | 33 | 3.2e+27 | 0.21 | 0.52 |
| free_pessimistic | no | no | yes | 6.39 | 1.5 | 0.75 | 10 | 24 | 0.5 | 0.20 | 39 | 3.1e+27 | 0.18 | 0.61 |
| clamped_nominal | no | no | yes | 5.82 | 1.5 | 0.75 | 10 | 32 | 0.2 | 0.19 | 33 | 3.2e+27 | 0.24 | 0.50 |
| clamped_anchor | no | no | yes | 5.78 | 1.5 | 0.75 | 10 | 32 | 0.2 | 0.19 | 36 | 2.6e+27 | 0.21 | 0.47 |
| clamped_measured_flow | no | no | yes | 6.08 | 1.5 | 0.75 | 10 | 32 | 0.5 | 0.21 | 34 | 3.1e+27 | 0.21 | 0.52 |
| clamped_yield0.15 | no | no | yes | 4.49 | 6 | 0.75 | 10 | 32 | 0.2 | 1.26 | 110 | 4.6e+27 | 0.11 | 0.93 |
| clamped_yield0.03 | YES | YES | no | 0.70 | 4 | 4 | 10 | 24 | 0.2 | 2.90 | 199 | 8.3e+26 | 0.01 | 0.90 |
| clamped_anchor_yield0.15 | no | no | yes | 4.55 | 6 | 0.75 | 10 | 16 | 0.2 | 1.56 | 203 | 2.7e+27 | 0.04 | 0.94 |
| clamped_measured_flow_yield0.15 | no | no | yes | 4.45 | 3 | 0.75 | 10 | 24 | 0.5 | 1.44 | 44 | 9.6e+27 | 0.11 | 0.94 |


**Reactivity threshold** (`src/stage_a_yfac.py` → `results/stageA_yfac_threshold.json`, `results/stageA_yfac_scan.csv`). This is the clamped grid with $y$ scanned over 0.001-1 (24,640 runs, 10,256 valid) [N]. The thresholds are interpolated at the first crossing:

| $f_{end}$ | $y$ | best Q (r=0.6, ≤3 MV) | best Q (r=0.8, τ≤3 µs, ≤5 MV) | best Q at ℓ=5 m (r=0.6, ≤3 MV) |
|---|---|---|---|---|
| 0.2 | 0.001 | 0.52 | 0.68 | 0.52 |
| 0.2 | 0.003 | 0.52 | 0.68 | 0.52 |
| 0.2 | 0.01 | 0.52 | 0.68 | 0.52 |
| 0.2 | 0.02 | 0.55 | 0.69 | 0.55 |
| 0.2 | 0.03 | 0.70 | 0.73 | 0.64 |
| 0.2 | 0.05 | 1.17 | 1.14 | 0.80 |
| 0.2 | 0.07 | 1.92 | 1.96 | 1.41 |
| 0.2 | 0.1 | 3.84 | 3.52 | 1.21 |
| 0.2 | 0.15 | 4.49 | 3.54 | 1.21 |
| 0.2 | 0.3 | 4.29 | 3.34 | 1.74 |
| 0.2 | 1.0 | 5.82 | 4.88 | 2.85 |
| 0.5 | 0.001 | 0.49 | 0.63 | 0.49 |
| 0.5 | 0.003 | 0.49 | 0.63 | 0.49 |
| 0.5 | 0.01 | 0.49 | 0.63 | 0.49 |
| 0.5 | 0.02 | 0.49 | 0.63 | 0.49 |
| 0.5 | 0.03 | 0.50 | 0.64 | 0.50 |
| 0.5 | 0.05 | 0.68 | 0.77 | 0.68 |
| 0.5 | 0.07 | 0.90 | 1.19 | 0.71 |
| 0.5 | 0.1 | 2.42 | 2.12 | 2.42 |
| 0.5 | 0.15 | 4.45 | 3.66 | 2.28 |
| 0.5 | 0.3 | 4.79 | 4.26 | 2.54 |
| 0.5 | 1.0 | 6.08 | 5.56 | 3.19 |


| threshold on $y$ | $f_{end}$=0.2 | $f_{end}$=0.5 |
|---|---|---|
| brief's kill test passes ($Q$ ≥ 1 at $r$ ≤ 0.8, $\tau$ ≤ 3 µs, ≤ 5 MV) | 0.042 | 0.060 |
| $Q$ ≥ 1 at $r$=0.6, ≤ 3 MV | 0.042 | 0.072 |
| promote ($Q$ ≥ 1.5 at $r$=0.6, ≤ 3 MV) | 0.058 | 0.081 |
| $Q$ ≥ 1 at $\ell$=5 m | 0.056 | 0.074 |

The column at fixed $\ell$=5 m is not monotonic in $y$, because the validity cuts remove different best points at different $y$. The thresholds use the first crossing.

**Sensitivity at the `clamped_nominal` best point** (1.5 MA, 0.75 m, 10 µs, 32 keV; `results/stageA_sensitivity.csv`) [N]. "fail code" is the integrator flag: 0 = ok, 1 = the current never rose, 2 = the column collapsed below the validity floor. Rows with a non-zero code are shown for completeness, but no verdict uses them:

| variation | $V_{pk}$ (MV) | $a_{min}$ (µm) | $E_{fus}$ (MJ) | $f_{dep}$ | fail code | Q r=0 | Q r=0.6 | Q r=0.8 |
|---|---|---|---|---|---|---|---|---|
| baseline | 0.1941 | 33.08 | 52.18 | 0.5027 | 0 | 5.672 | 5.821 | 5.871 |
| L_ext=10nH | 0.1928 | 32.91 | 52.49 | 0.5046 | 0 | 5.694 | 5.841 | 5.89 |
| L_ext=50nH | 0.1979 | 33.52 | 51.37 | 0.4978 | 0 | 5.611 | 5.764 | 5.815 |
| b=2cm | 0.1234 | 5.031 | 31.1 | 0.5402 | 2 | 4.39 | 4.39 | 4.39 |
| b=10cm | 0.2074 | 34.39 | 49.78 | 0.4886 | 0 | 5.466 | 5.629 | 5.683 |
| R_ext=1mOhm | 0.1943 | 32.84 | 52.61 | 0.5053 | 0 | 5.64 | 5.786 | 5.835 |
| eta_th=0.33 | 0.1941 | 33.08 | 52.18 | 0.5027 | 0 | 4.924 | 5.081 | 5.133 |
| eta_th=0.45 | 0.1941 | 33.08 | 52.18 | 0.5027 | 0 | 6.163 | 6.307 | 6.354 |
| eta_ch=0.8 | 0.1941 | 33.08 | 52.18 | 0.5027 | 0 | 5.206 | 5.343 | 5.388 |
| f_aux=0.10 | 0.1941 | 33.08 | 52.18 | 0.5027 | 0 | 4.419 | 4.535 | 4.574 |
| I0=0.05Ipk | 0.1928 | 34.37 | 49.68 | 0.4895 | 0 | 5.64 | 5.795 | 5.846 |
| I0=0.2Ipk | 0.1262 | 5.034 | 31.59 | 0.5317 | 2 | 4.185 | 4.185 | 4.185 |
| f_dep=0 (all alphas escape) | 0.142 | 16.65 | 53.65 | 0 | 1 | 3.483 | 3.483 | 3.483 |
| f_dep=1 (all deposited) | 0.1748 | 124.8 | 10.58 | 1.001 | 0 | 2.139 | 2.393 | 2.478 |
| f_dep=0.5 | 0.1767 | 68.22 | 24.06 | 0.5003 | 0 | 4.021 | 4.23 | 4.3 |
| yield x0.15 (FuZE calibration) | 0.142 | 17.21 | 52.06 | 0.8098 | 1 | 2.778 | 2.778 | 2.778 |
| yield x0.03 (FuZE calibration) | 0.142 | 18.79 | 4.414 | 0.7358 | 1 | 0.6197 | 0.6197 | 0.6197 |


Three effects in this table matter:
- The circuit details ($L_{ext}$, $R_{ext}$, return radius $b$) matter little.
- The plant constants ($\eta_{th}$, $\eta_{ch}$, $f_{aux}$) move $Q$ by ±20 %.
- Forcing $f_{dep}$=1 *lowers* $Q$ from 5.8 to 2.4. With all alpha energy kept, the model column heats and expands along its Bennett relation ($a_{min}$ 33 → 125 µm, $n_{max}$ 3.2×10²⁷ → 2.2×10²⁶ m⁻³), and fusion energy falls from 52 to 11 MJ. So in this model alpha *escape* helps $Q$, because the circuit does not raise the current fast enough to hold the radius against the extra heating. This is consistent with $Q$ falling as $\ell$ (and with it $f_{dep}$) rises. It is a property of the 0-D model, not a demonstrated mechanism, and a driver designed to hold radius would change it.

### 4.2 Stage B: alpha deposition $f_{dep}(\ell)$

These are Boris orbits of 3.5 MeV alphas in the Bennett field, with Stix slowing-down drag and pitch-angle scattering, 2500 particles per point (`src/stage_b_alpha.py` → `results/stageB_fdep.json`, `results/stageB_fdep_anchor.csv`) [N]. The anchor is the published reactor point: 2 MA, 32 keV, $a$=120 µm, $n$=4.31×10²⁶ m⁻³, $\tau_s$=0.78 µs.

| $\ell$ (m) | 0.25 | 0.5 | 0.75 | 1 | 1.5 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|---|---|
| $X=\ell/(v_\alpha\tau_s)$ | 0.024 | 0.049 | 0.073 | 0.098 | 0.147 | 0.196 | 0.294 | 0.392 | 0.489 |
| $f_{dep}$ | 0.052 | 0.098 | 0.159 | 0.203 | 0.328 | 0.419 | **0.570** | 0.656 | **0.721** |

**Brief's tests:**
- $f_{dep}$(5 m) = 0.72 ≥ 0.5, so the kill line is not reached.
- $f_{dep}$(3 m) = 0.57 < 0.8, so the promote line is missed.
- $f_{dep}$ reaches 0.8 only at about $X$ ≈ 0.75, i.e. $\ell$ ≈ 7.7 m at the anchor density. At the `clamped_nominal` best point ($n$ 7× higher, so $\tau_s$ shorter) the same 0.75 m column gives $f_{dep}$ = 0.50.

**Convergence** at 2 MA, 32 keV, $X$=1:

| run | $f_{dep}$ |
|---|---|
| $D/2$ | 0.850 |
| $D$ (used) | 0.854 |
| $2D$ | 0.857 |
| no scattering | 0.859 |

**Validity limit.** At 0.5 MA the alpha Larmor radius is 2.7× the column radius ($\kappa$=2.70), and orbits reach 400 $a_B$. The table there is a loose-confinement estimate; none of the best points is at 0.5 MA.


### 4.3 Stage C: $m=0$ stability under shear

**What was run.** WarpX 26.12 hybrid-PIC in RZ ($m=0$ only) on a scaled FuZE-like Bennett column: $a$=3 mm, $T$=1 keV, $n_0=10^{23}$ m⁻³ (and $10^{24}$ m⁻³ for the extra pair), with a 1 % seeded density ripple, run for 15 Alfvén times (`src/stage_c_warpx.py` → `results/stageC_*.json`, [N]). A reactor column ($a$=33 µm, 4500 T) cannot be resolved at this cost, so these runs test the mechanism at $a/\rho_i$ = 3-9, not the reactor itself. The planned set was 8 runs. The table lists the 7 that finished. The eighth ($f_B$ = 0.7, $V_s$ = 0.4) was still waiting in the shared scheduler when this README was written; `bash run.sh` produces it.

| run | $f_B$ | $V_s/v_A$ | $n_0$ (m⁻³) | $a/\rho_i$ | $a/d_i$ | $t_{end}/t_A$ | wall (s) | best mode $ka$ | $\gamma t_A$ | fit $r^2$ | max amplitude (any mode) | $\gamma/\gamma_0$ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `stageC_fB0.7_Vs0.0` | 0.7 | 0.0 | 1e+23 | 2.9 | 2.9 | 15.0 | 704 | 3.14 | 0.035 | 0.04 | 0.010 | 1.00 |
| `stageC_fB0.7_Vs0.2` | 0.7 | 0.2 | 1e+23 | 2.9 | 2.9 | 15.0 | 848 | 3.14 | 0.042 | 0.08 | 0.007 | 1.19 |
| `stageC_fB1.0_Vs0.0` | 1.0 | 0.0 | 1e+23 | 2.9 | 2.9 | 15.0 | 530 | 0.79 | 0.037 | 0.06 | 0.011 | 1.00 |
| `stageC_fB1.0_Vs0.0_n1e24` | 1.0 | 0.0 | 1e+24 | 9.3 | 9.3 | 15.0 | 541 | 3.14 | 0.184 | 0.59 | 0.022 | 1.00 |
| `stageC_fB1.0_Vs0.2` | 1.0 | 0.2 | 1e+23 | 2.9 | 2.9 | 15.0 | 551 | 3.14 | 0.018 | 0.02 | 0.008 | - |
| `stageC_fB1.0_Vs0.4` | 1.0 | 0.4 | 1e+23 | 2.9 | 2.9 | 15.0 | 509 | 4.71 | 0.024 | 0.02 | 0.010 | - |
| `stageC_fB1.0_Vs0.4_n1e24` | 1.0 | 0.4 | 1e+24 | 9.3 | 9.3 | 15.0 | 626 | 3.93 | 0.061 | 0.16 | 0.009 | 0.73 |


**What the runs show.**
- No run passes the growth test ($R^2>0.8$ and at least 3× growth). The radius ripple stays at 0.2-1 % (the particle-noise level) for 15 Alfvén times in the $n_0=10^{23}$ m⁻³ run ($a/\rho_i$ = 2.9), with or without shear. With $C_0=1$ the linear model would give $\gamma t_A$ = 0.62-0.92 for the modes allowed at this $a/\rho_i$ ($ka$ = 0.79-2.4), so the hybrid-PIC column grows at least 15× slower than that.
- At $n_0=10^{24}$ m⁻³ ($a/\rho_i$ = 9.3, $a/d_i$ = 9.3) the unsheared column shows a slow, broad-band rise of every mode to 1-2 % by 15 $t_A$. The best fit is $\gamma t_A$ = 0.18 at $ka$ = 3.1 with $R^2$ = 0.59. This is either weak $m=0$ growth or slow growth of particle noise; it is not a resolved instability. Read as an upper bound, it puts $C_0$ at or below about 0.19 for this column ($0.184/0.95$ at $ka$ = 3.1), so $C_0=1$ is pessimistic here by about 5×.
- The sheared pair at the same density ($V_s$ = 0.4, so $S$ = 0.13-0.26 for $ka$ = 1.6-3.1) behaves differently. The RMS ripple of modes 1-6 averaged over 0-3, 6-9 and 12-15 $t_A$ is 0.0038, 0.0050 and 0.0091 without shear, and 0.0039, 0.0035 and 0.0043 with shear. The mean radius grows from 3.83 to 4.05 mm without shear and to only 3.85 mm with it. With shear the best fit is $\gamma t_A$ = 0.06 at $R^2$ = 0.16, and modes 2-4 fit slightly negative. At $a/\rho_i$ = 2.9 the runs with $V_s$ = 0, 0.2 and 0.4 all sit at the noise level (largest ripple 0.8-1.1 %).
- This is the direction SFS predicts. At face value it puts $S_c$ at or below about 0.13 for the $ka$ = 3.1 mode, inside the 0.1-0.4 range scanned below. It is one pair of runs, and the unsheared rise does not pass the growth test, so it is suggestive only. It is not used to calibrate anything.
- After the sudden 30 % current drop ($f_B$ = 0.7, the ramp-down stand-in, $a/\rho_i$ = 2.9) the column expands from 3.84 to 4.60 mm in 15 $t_A$ without shear and to 4.62 mm with $V_s$ = 0.2. In both runs the RMS ripple of modes 1-6 stays flat at 0.26-0.30 % over 0-3, 6-9 and 12-15 $t_A$ and no mode fits growth ($\gamma t_A$ ≤ 0.042, $R^2$ ≤ 0.10). At this $a/\rho_i$ a current drop makes the column swell, not neck. This says nothing about $a/\rho_i$ ≥ 5, where the reactor sits.
- Because nothing grows cleanly, the shear lever cannot be measured here: there is no unsheared growth rate for shear to reduce. $C_0$ stays uncalibrated and the linear model uses $C_0=1$ [A].
- **This is a plain fallback.** Stage C did not test $m=0$ stability under shear in 2-D. The stability verdicts below rest on the linear criterion of section 2.4, with $S_c$ scanned over 0.1-0.4.

**Linear criterion at the Stage A best points** (`src/stage_c_linear.py` → `results/stageC_summary.json`, [N]). The FuZE reference is a 3 mm, 1.5 keV column quiescent for about 8 µs, which is 1430 Alfvén times; the measured quiescent life is 1-10 µs [M][^review].

| point | $I$ (MA) | $T$ (keV) | $a$ (µm) | $a/\rho_i$ | Alfvén times (flat + ramp) | × FuZE | $f_{end}$ (Stage A) | $\Delta v/v_A$ at $S_c$=0.1 / 0.2 / 0.4 | consistent with $f_{end}$ at $S_c$=0.1 | ramp-down e-folds, flow decays on transit time | same, 0.3 transit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `free_optimistic` | 2 | 32 | 60 | 6.9 | 4.5e+05 | 318 | 0.1 | 0.69 / 1.38 / 2.77 | no | 2.4e+04 | 6.1e+04 |
| `free_nominal` | 4 | 48 | 73 | 11.3 | 4.5e+05 | 317 | 0.2 | 1.13 / 2.26 / 4.52 | no | 5.2e+04 | 7.2e+04 |
| `free_nominal_anchor` | 4 | 48 | 76 | 11.3 | 4.3e+05 | 304 | 0.2 | 1.13 / 2.26 / 4.52 | no | 5e+04 | 6.9e+04 |
| `free_measured_flow` | 1.5 | 32 | 33 | 5.2 | 8.1e+05 | 563 | 0.5 | 0.52 / 1.04 / 2.08 | yes | 1e+05 | 1.2e+05 |
| `free_pessimistic` | 1.5 | 24 | 39 | 6.0 | 5.9e+05 | 416 | 0.5 | 0.60 / 1.20 / 2.40 | yes | 7.2e+04 | 8.9e+04 |
| `clamped_nominal` | 1.5 | 32 | 33 | 5.2 | 8.2e+05 | 570 | 0.2 | 0.52 / 1.04 / 2.08 | no | 7.8e+04 | 1.2e+05 |
| `clamped_anchor` | 1.5 | 32 | 36 | 5.2 | 7.4e+05 | 520 | 0.2 | 0.52 / 1.04 / 2.08 | no | 7.1e+04 | 1.1e+05 |
| `clamped_measured_flow` | 1.5 | 32 | 34 | 5.2 | 7.9e+05 | 554 | 0.5 | 0.52 / 1.04 / 2.08 | yes | 1e+05 | 1.2e+05 |
| `clamped_yield0.15` | 6 | 32 | 110 | 20.8 | 2.4e+05 | 166 | 0.2 | 2.08 / 4.15 / 8.30 | no | 1.7e+04 | 2.9e+04 |
| `clamped_yield0.03` | 4 | 24 | 199 | 16.0 | 1.1e+05 | 78 | 0.2 | 1.60 / 3.20 / 6.39 | no | 0 | 2e+03 |
| `clamped_anchor_yield0.15` | 6 | 16 | 203 | 29.4 | 8.1e+04 | 56 | 0.2 | 2.94 / 5.87 / 11.75 | no | 0 | 9.6e+02 |
| `clamped_measured_flow_yield0.15` | 3 | 24 | 44 | 12.0 | 4.8e+05 | 333 | 0.5 | 1.20 / 2.40 / 4.79 | no | 2.1e+04 | 3.3e+04 |
| `poster_anchor` | 2 | 32 | 120 | 6.9 | 6.4e+04 | 45 | 0.2 | 0.69 / 1.38 / 2.77 | no | 0 | 3.7e+03 |

**What the linear criterion says.**
- **Shear needed.** At the verdict point (`clamped_nominal`, 1.5 MA, 0.75 m) $a/\rho_i$ = 5.2, so the linear criterion asks for $\Delta v/v_A$ = 0.52, 1.04 or 2.08 at $S_c$ = 0.1, 0.2 or 0.4. FuZE-Q's measured shear is 0.20 [M][^zap2026], so even the mildest criterion needs 2.6× the measured level.
- **Consistency with end loss.** A one-way flow that carries $\Delta v/v_A$ = 0.52 implies an end-loss fraction of at least 0.26, above the 0.2 used at the verdict point. The $f_{end}$=0.5 case (`clamped_measured_flow`) is consistent at $S_c$=0.1 and gives $Q_{eng}$ = 6.08 at the same 1.5 MA, 0.75 m point. So in this model the inconsistency costs no $Q$. At $S_c$ ≥ 0.2 no case is consistent.
- **Quiescent time.** The verdict point must stay quiescent for 8.2×10⁵ Alfvén times (flat-top plus ramp), which is 570× the FuZE reference. The yield-scaled cases need 56-333×.
- **Ramp-down for energy recovery.** Along the adiabat $a/\rho_i$ is fixed and $v_A/a\propto I^{5/2}$. If the gun flow is held up during the ramp ("frozen" or "sustained"), the shear ratio does not fall and the ramp is no worse than the flat-top. If the flow decays on the column transit time (0.85 µs here), the shear ratio drops to 0.3 % of its start value and the criterion gives 7.8×10⁴ $e$-folds in the ramp (1.2×10⁵ for a decay at 0.3 of the transit time). Recovery then destroys the column before it returns its energy. Dividing by 5 for the $C_0$ bound above still leaves about 1.6×10⁴. Three larger-radius points (`clamped_yield0.03`, `clamped_anchor_yield0.15`, `poster_anchor`) keep enough shear through a transit-time decay to give zero $e$-folds, and 960-3700 at 0.3 of the transit time.
- **Brief's Stage C test.** The 2-D test of $m=0$ under shear during ramp-down could not be completed with a measurable result. The two ramp-down stand-in runs that finished (30 % current drop, $V_s$ = 0 and 0.2, $a/\rho_i$ = 2.9) swell without $m=0$ growth, but that column is too thick in ion gyroradii to stand for the reactor. On the linear fallback, recovery is safe only if the flow is sustained through the ramp, which no source here has measured.

### 4.4 Engineering at the best points

These numbers come from `src/engineering.py` → `results/engineering.json` and `results/engineering.csv` [N]. Each best point is run at the repetition rate that gives 100 MWe net [A], with $r$=0.6. Erosion rates are graphite per coulomb as measured on ZaP-HD, 0.01-0.1 mg/C [M][^zaphd]. Allowed electrode recession is 1 cm [A, 0.3-3 cm]. The electrode-energy column $E_{el}$ adds end-flow loss, escaping alpha energy and electrode ohmic heating. The heat-flux factor $F=E_{el}/(\pi R^2\sqrt{t_{dep}})$ puts both ends' energy on one face of radius $R$, which is conservative by up to 2×. It is compared with about 50 MJ m⁻² s⁻½ for tungsten melt and 70 for graphite sublimation onset [A].

| case | $I$ (MA) | $Q_{eng}$ | $E_{net}$ (MJe/shot) | rep for 100 MWe (Hz) | charge (C/shot) | graphite erosion (mg/shot) | erosion (kg/fpy, high) | electrode life at R=5 cm (h) | $E_{el}$ (MJ/shot) | $F$ at R=5 cm (MJ m⁻² s⁻½) | $R_{el}$ for W melt (m) | $P_n$ cyl. R=1 m (MW/m²) | $V_{rec}$ (MV) | SiC devices |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clamped_nominal | 1.5 | 5.82 | 20.4 | 4.90 | 31.5 | 0.32-3.2 | 487 | 2.5-25 | 7.9 | 0.24×10⁶ | 3.5 | 43.4 | 0.19 | 44500-445000 |
| free_nominal | 4 | 5.60 | 113.1 | 0.88 | 81.5 | 0.82-8.2 | 228 | 5.4-54 | 42.8 | 1.3×10⁶ | 8.1 | 43.5 | 0.49 | 297482-2973482 |
| free_optimistic | 2 | 4.85 | 17.3 | 5.77 | 37.8 | 0.38-3.8 | 689 | 1.8-18 | 7.2 | 0.22×10⁶ | 3.3 | 44.1 | 0.25 | 75371-753371 |
| clamped_anchor | 1.5 | 5.78 | 18.0 | 5.55 | 29.4 | 0.29-2.9 | 516 | 2.4-24 | 7.3 | 0.23×10⁶ | 3.4 | 43.4 | 0.19 | 43500-435000 |
| clamped_yield0.15 | 6 | 4.49 | 143.8 | 0.70 | 122.5 | 1.23-12.2 | 269 | 4.6-46 | 44.7 | 1.4×10⁶ | 8.5 | 45.0 | 0.66 | 598000-5980000 |
| clamped_anchor_yield0.15 | 6 | 4.55 | 50.4 | 1.99 | 81.8 | 0.82-8.2 | 513 | 2.4-24 | 21.3 | 0.8×10⁶ | 6.3 | 45.6 | 0.31 | 286000-2860000 |
| clamped_measured_flow | 1.5 | 6.08 | 42.8 | 2.33 | 36.1 | 0.36-3.6 | 266 | 4.7-47 | 19.6 | 0.62×10⁶ | 5.6 | 43.5 | 0.21 | 47000-470000 |


**Verdict point (`clamped_nominal`, 1.5 MA, 0.75 m, 10 µs, 32 keV), in detail:**

| quantity | value |
|---|---|
| fusion / heat / drive energy per shot | 52.2 / 60.1 / 2.73 MJ |
| net electric per shot; rep for 100 MWe | 20.4 MJe; 4.9 Hz (24× Zap's Century 0.2 Hz platform [M][^century]; current 3× its 0.5 MA) |
| charge per shot | 31.5 C |
| graphite erosion per shot | 0.32 mg (0.01 mg/C) to 3.2 mg (0.1 mg/C); 7.9 mg at the 0.25 mg/C carbon-arc rate; 252 mg at the tungsten high-pressure-discharge rate [X] |
| erosion per full-power year | 49-487 kg graphite (1.2 t at the carbon-arc rate) |
| electrode life at $R$=5 cm, 1 cm recession | 25 h (0.01 mg/C) to 2.5 h (0.1 mg/C); 4.5×10⁴-4.5×10⁵ shots |
| energy to the end electrodes per shot | 7.9 MJ (end flow 1.9, escaping alphas 5.2, ohmic 0.8) |
| mean power to the end electrodes | 38.6 MW |
| heat-flux factor at $R$ = 1 / 3 / 5 / 10 cm | 6.1×10⁶ / 6.8×10⁵ / 2.4×10⁵ / 6.1×10⁴ MJ m⁻² s⁻½ = 1.2×10⁵ / 1.4×10⁴ / 4.9×10³ / 1.2×10³ × W melt |
| electrode radius at which the pulse stays below W melt | 3.5 m (2.5 m if the energy is split evenly between two ends) |
| mass ablated if all electrode energy sublimates graphite; if it heats and vaporises Bi | 0.13 kg/shot; 8.6 kg/shot |
| neutron power | 204 MW |
| first-wall neutron load, cylinder of radius 0.5 / 1 / 2 m around the 0.75 m column | 87 / 43 / 22 MW/m² |
| same, spherical chamber of radius 0.5 / 1 / 2 m | 65 / 16 / 4.1 MW/m² |
| radiation load on the 1 m cylinder | 4.4 MW/m² |
| recovery-circuit voltage | 0.19 MV |
| solid-state switches (2.2 kV per device [A]) | 89 in series; × 500 (3 kA devices) to 5000 (0.3 kA devices) in parallel = 4.45×10⁴-4.45×10⁵ devices |
| switch cycles per full-power year; device life | 1.55×10⁸; 0.65 fpy (10⁸-cycle part) to 65 fpy (10¹⁰-cycle part) [A] |

**What the engineering says.**
- **End electrode.** This is the decisive engineering problem. A short column puts 7.9 MJ into the electrode region in about 17 µs, 4900× tungsten melt at 5 cm. No solid face of any practical radius survives; the pulse would need a 3.5 m face. That leaves a liquid-metal or vapour-shielded electrode (Zap's Century platform uses liquid bismuth [M][^century]; liquid-metal electrodes have been tested at 50-200 kA [M][^lm]), or a column with most of its end energy carried off by something other than the face. At 8.6 kg Bi vaporised per shot and 4.9 Hz, the Bi handling rate would be 42 kg/s.
- **Erosion.** At the measured graphite rates, erosion alone gives an electrode life of 2.5-25 h at 4.9 Hz.
- **First wall.** The column is short, so a cylinder wall hugging it sees 43 MW/m² at 1 m. A 2 m spherical chamber brings this to 4.1 MW/m². The 0-D model has nothing to say about which wall concept survives either load. A thick liquid wall, or a chamber of 2 m or more, is the likely requirement.
- **Recovery circuit.** This is easy. At 0.19 MV it needs 89 series SiC stages, and device life depends only on the cycle rating chosen.

## 5. Install and rebuild

Paths are relative to the repository root. The `.envs/` folder is gitignored.

**Python environment for Stages A, B and C analysis and the engineering step.** This is a uv venv: CPython 3.12, numpy 2.5.5, scipy 1.18.1, pandas 3.1.2.

```
uv venv --python 3.12 .envs/sys
uv pip install --python .envs/sys/bin/python numpy scipy pandas
```

**WarpX for Stage C.** WarpX 26.12 comes from conda-forge[^warpx], with the RZ geometry and the `pywarpx` PICMI interface. It installs with the micromamba already in `.envs/mm`:

```
.envs/mm/bin/micromamba create -y -p .envs/warpx -c conda-forge python=3.11 warpx=26.12 numpy
```

The input deck is built in Python (`src/stage_c_warpx.py`) through `pywarpx.picmi` and has no separate inputs file. Two details depart from the obvious setup:
- Radial walls use the `dirichlet` field boundary, because `pec` is rejected in RZ hybrid mode.
- The Bennett $B_\theta$ is loaded with `LoadInitialFieldFromPython`.

Each case runs on 4 OpenMP threads. The finished cases took 509-848 s of wall time each (see the table in section 4.3).

**Running.** `bash run.sh` from this folder reruns everything into `results/`. It needs `TMPDIR` set, and uses it for scratch at `$TMPDIR/a8917-r2-sfs-pinch/`. Each heavy step goes through `heavy`, this lab's shared-machine scheduler, which only queues the command. Elsewhere, run `heavy() { [ "$1" = timeout ] && shift 2; "$@"; }; export -f heavy` in the shell first. Existing WarpX results are reused unless `FORCE=1`.

| step | script | compute |
|---|---|---|
| Stage B tracer | `src/stage_b_alpha.py` | minutes, 1 core |
| Stage A scan | `src/stage_a_qmap.py` | 22 min (1317 s for 179,200 runs), 4 cores |
| benchmark | `src/stage_a_bench.py` | seconds |
| analysis, yfac scan, pressure | `src/stage_a_analysis.py`, `src/stage_a_yfac.py`, `src/stage_a_pressure.py` | minutes |
| WarpX cases | `src/run_stage_c.sh`, `src/run_stage_c_hi.sh` | 8 × about 9 min |
| linear model, fits | `src/stage_c_linear.py` | seconds |
| engineering | `src/engineering.py` | seconds |

Shared formulas (reactivities, radiation, Bennett relations, Spitzer slowing-down) are in `src/phys.py`.


## 6. Sources

Every URL below was opened during this work. Tags in the text: [M] measured, [X] extrapolated or modelled by a source, [N] new (computed here), [A] assumption with the scanned range given.

[^shumlak2020]: U. Shumlak et al., "Sheared-Flow-Stabilized Z Pinch as a Compact Fusion Device", IAEA FEC 2020 poster IAC/P4-952, https://conferences.iaea.org/event/214/contributions/17405/attachments/10483/15006/iaea2020_shumlak_poster_P4-952.pdf (the PDF was downloaded and read as text). It gives the reactor anchor $I_p$ = 2 MA, $T$ = 32 keV, $L$ = 75 cm, $a$ = 120 µm, $Q$ = 29, $P_f$ = 3.1 TW [X]. It also gives FuZE $a\approx3$ mm, $n_e\approx10^{17}$ cm⁻³, $B_\theta\approx10$ T and $T_e\approx T_i\approx1$ keV [M], and says flow shear is observed to stabilise $m=0$ as well.
[^zhang2019]: Y. Zhang et al., "Sustained neutron production from a sheared-flow stabilized Z pinch", arXiv:1806.05894v4 (PRL 122, 135001, 2019), https://arxiv.org/abs/1806.05894v4. It reports about 200 kA, $(1.25\pm0.45)\times10^5$ neutrons per pulse over about 5 µs, a 20 % D mix, $a\approx0.3$ cm, $n\approx10^{17}$ cm⁻³ and $T$ 1-2 keV [M].
[^fuze370]: arXiv:2408.05171, https://arxiv.org/abs/2408.05171. It reports FuZE at −25 kV bank charge, about 370 kA average pinch current and about $4\times10^7$ D-D neutrons per discharge, mostly thermonuclear [M].
[^zaphd]: "Experimental investigation of plasma-electrode interactions on the ZaP-HD sheared-flow-stabilized Z-pinch device", arXiv:2511.00354, https://arxiv.org/abs/2511.00354 and https://arxiv.org/pdf/2511.00354. It measures graphite electrode erosion of 0.01-0.1 mg/C, with sputtering dominating net erosion [M]. It also quotes 0.25 mg/C for an 80 kA carbon arc and 8 mg/C for tungsten in a 120 kA high-pressure discharge [X].
[^lm]: arXiv:2505.09956, https://arxiv.org/abs/2505.09956. It covers liquid-metal electrode tests at 50-200 kA [M].
[^zap2026]: Zap Energy, "Zap Energy clears two milestones for fusion plasma performance" (December 2026), https://www.zapenergy.com/updates/2026/12/zap-energy-clears-two-milestones-for-fusion-plasma-performance, and the EurekAlert release https://www.eurekalert.org/news-releases/1154124. Both report the following [M]:
    - FuZE-Q flows approaching 500,000 mph, with the edge more than 200,000 mph faster than the centre;
    - FuZE-Q stable for more than 15 µs with $T_e$ above 1 keV;
    - FuZE-3 peak pressure 2.4 GPa against a 1.5 GPa milestone, at about 20× the earlier FuZE density.

    The paper is Phys. Plasmas 33, 102507, doi:10.1063/5.0352311 (not opened).
[^century]: Zap Energy, "Lightning strikes 12 times per minute on Zap Energy's Century platform", https://www.zapenergy.com/updates/2025/09/lightning-strikes-12-times-per-minute-on-zap-energys-century-platform. It reports 0.2 Hz, up to 500 kA, 1100 kg of liquid bismuth and more than 1000 consecutive shots [M].
[^thomson]: "Elevated electron temperature coincident with observed fusion reactions in a sheared-flow-stabilized Z pinch", OSTI 2337575, https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch. It reports $T_e$ 1-3 keV on axis by Thomson scattering [M]. AIP Scilight on the same measurement: https://www.aip.org/scilights/first-optical-thomson-scattering-measurements-made-in-z-pinch-fusion-devices.
[^review]: U. Shumlak, SFS Z-pinch overview slides, https://www.p3ucsd.com/_files/ugd/94847e_49114259a4954a6393701e07ff3d4796.pdf. It reports $T_e, T_i$ 1-3 keV, $n\approx10^{23}$ m⁻³, a radius of 3-10 mm, and a quiescent life of 1-10 µs, which is 1000-10000 growth times and is limited by the plasma supply [M].
[^warpx]: WarpX hybrid-PIC (kinetic ions, fluid electrons, generalised Ohm's law), installed from conda-forge as package `warpx` 26.12. Its documentation was not opened for this study; the input names were checked against the installed `pywarpx.picmi` module.
[^formulas]: Textbook formulas, not tagged:
    - Bosch & Hale (1992) D-T reactivity fit;
    - NRL Plasma Formulary bremsstrahlung, Spitzer resistivity and the Stix slowing-down time;
    - the Bennett relation $\mu_0I^2/8\pi=2NkT$.

## 7. What would change this verdict

Rewritten for the second revision. Each item names the measurement or calculation, the threshold that moves a verdict, and which way. All numbers are from the `floor_*` cases (section 0) [N].

1. **The reactivity multiplier $y$ at reactor-relevant current.** This is still the largest lever.
   - On the FuZE adiabat, $Q_{eng}$=1 needs $y$ ≥ 0.60 at $f_{end}$ 0.2 (0.46 at 0.1; never at 0.5), and 1.5 is not reached at any $y$.
   - On the anchor adiabat, $Q_{eng}$=1 needs $y$ ≥ 0.095, and 1.5 needs $y$ ≥ 0.18 (both at $f_{end}$ 0.2).
   - FuZE today spans 0.003-0.15 at 200 kA and is below 0.001 at 370 kA (section 3).
   - A D-D yield measurement at ≥ 0.5 MA, compared with this model's Bennett-ideal prediction, would settle it:
     - $y$ ≥ 0.18 with the anchor adiabat confirmed (item 2) would make the anchor case a design candidate;
     - $y$ ≤ 0.08 kills the family on both adiabats.
2. **Which adiabat a real column follows.** This is the factor of 3 in $Q$ (1.215 against 3.52 at $y$=1).
   - The FuZE adiabat comes from a 200 kA, 1 keV, 3 mm column [M]. The anchor is the Shumlak 2020 projection to 2 MA, 32 keV, 120 µm [X].
   - Measuring $a(I)$ and $T(I)$ along a current ramp at ≥ 0.5 MA would decide between them:
     - entropy held near the anchor line keeps the anchor case alive;
     - entropy on or above the FuZE line leaves only the weak long column.
3. **$m=0$ growth against shear at $a/\rho_i$ = 11-17.** The criterion is $\Delta v/v_A = S_c\,a/\rho_i$, and a one-way flow carrying that shear implies $f_{end}$ ≥ $\Delta v/2v_A$ (`src/stage_c_linear.py`).
   - At $a/\rho_i$ = 17, the verdict point is consistent with its $f_{end}$=0.2 only if $S_c$ ≤ 0.024. It is consistent with FuZE-Q's measured shear of 0.20 only if $S_c$ ≤ 0.012.
   - If a resolved simulation or experiment shows $S_c$ ≥ 0.1 at that $a/\rho_i$, the best points need $f_{end}$ ≥ 0.57-0.85. On the FuZE adiabat, $f_{end}$=0.5 already gives $Q$ < 1 (`floor_measured_flow`, 0.93), so the long column would be killed on stability.
   - The WarpX runs in section 4.3 could not measure $S_c$.
4. **Flow during the current ramp-down.** Recovery now carries the FuZE-adiabat column across 1: 0.89 at $r$=0, 1.215 at $r$=0.6.
   - The first pass estimated about 10⁴-10⁵ $m=0$ e-folds in the ramp if the gun flow decays on the transit time. That estimate was not redone with the floor.
   - If the flow cannot be held through the ramp-down, recovery is lost and the long column falls below 1.
   - A measurement of $v_z(r,t)$ through a controlled ramp-down on FuZE-class hardware would decide this.
5. **Compression beyond FuZE-3.** The FuZE-adiabat verdict point needs 1.13 TPa (469× FuZE-3's 2.4 GPa [M]) at $a$ = 713 µm. The anchor point needs 12 TPa (5,016×) at 218 µm.
   - A demonstrated path to ≥ 100 GPa with the column still quiescent would make the first of these a modest extrapolation.
   - The anchor case has no such path in sight.
6. **An end-electrode solution.** The verdict point puts 82 MJ per shot (282 MW mean) into the end electrode. A tungsten end would need an 11 m radius to stay under melt.
   - The FuZE-adiabat $Q_{eng}$ also depends on recovering that heat at blanket grade: 0.98 without it.
   - A liquid-metal or vapour-shielded end that survives this, with its heat recovered, would remove the engineering kill. Without one, no point here has an electrode.
7. **A different alpha-heating response.** In the 0-D model of the first pass, keeping more alpha energy expanded the column and lowered $Q$ (section 4.1). This was not rechecked with the floor.
   - A driver that holds the radius against alpha heating could raise the long column's $Q$.
   - Round 3 (`../../r3/sfs-long-column/`) is the place to test it, together with pulses longer than 20 µs.
