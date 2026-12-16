# Deep simulation: high-efficiency CW klystron for LHCD (W4, r1)

**Outcome: the claim partly holds, and the result is speculative.** The test is an 8 GHz tube with a 0.8 MW beam and 0.5 MW RF, run at 1 dB output back-off.

**With a depressed collector.** The best design reaches a total tube efficiency **η_k = 0.777**: 6 cavities, perveance 0.5 µA/V^1.5, and a 4-stage depressed collector. That gives **Q_eng 2.208**, with aux 2 %, line 0.76 and PS 0.95. The bar is η_k 0.61, which gives Q_eng 1.998. All 15 chosen collector/design pairs land at 0.688-0.777 (Q_eng 2.10-2.21). The pessimistic case stays above the bar too: take 5 points off the 1-D output efficiency and recover none of the lost power, and η_k is still 0.711 (Q_eng 2.13).

**Without a depressed collector.** The interaction circuit alone gives η_out = 0.518-0.591 at 1 dB output back-off. That is under 0.61 (best Q_eng 1.97). The claim therefore stands only with a multi-stage depressed collector.

**Why "partly" and speculative.** No collector found here meets the back-streaming limit (≤ 0.5 % of the beam current at every run point). At the run point the chosen collectors send 2.1-10.4 % of the current back toward the RF circuit, and 4-24 % at saturation. The efficiency number also comes from a 1-D disk code. It was checked against analytic cases only, not against a 2-D/3-D PIC code or a built tube.

Runs, from the repo root, in order:

```
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/validate_kly.py
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/validate_collector.py
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/scan_kly.py        # 1149 s wall, 15 procs
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/collector_run.py   # 1244 s wall, 5 procs
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/q0_sens.py         # ~4 min, 15 procs
.envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/ledger_deep.py     # seconds
```

Compute and memory, measured:
- **Scan.** Optimise plus drive scan took 1149 s wall on 15 worker processes, at about 50 MB each.
- **Collector.** Search 496 s, evaluation 509 s, checks 239 s. It used 5 workers at 166 MB RSS each on the 101×501 grid, and 3 workers at 325 MB each on the 161×801 check grid.
- **Q0 rerun.** It ran at the same time as the collector. Each job stayed under 1 GB, so `heavy` was not used. The two together used about 1.6 GB (estimated from the per-process RSS).
- **Budget.** The total is over the 1 h budget, about 80 min including the validations. A first scan attempt (8 workers, 1400 evaluations per optimisation) was killed after about 34 min with no output kept. The rerun saves each design as it finishes, in `deep/parts/K*_n*.json`, which is a resume cache.
- **Design-space size.** The scan has 15 design points (5 perveances × 3 cavity counts). Each one is optimised with 1000 evaluations of the 1-D code, then scanned over 29 drive levels. The collector stage then runs 150 geometry tries, plus evaluations at 9 run points each.

## Method

### 1. Interaction circuit: `kly1d.py`, `designs.py`, `scan_kly.py`

The code is a 1-D Lagrangian large-signal disk model of the AJDISK / KlyC-1D class (Eppley 1988, SLAC-PUB-4790; Cai & Syratchev 2019, IEEE TPS 47, 1734).
- **Disks.** N charged disks per RF period, in a drift tube.
- **Gap fields.** Each gap field is the beam-averaged Fourier form E(k,r) ∝ sinc(kd/2) I0(τr)/I0(τa) (Branch 1961, IRE Trans. ED-8, 193; Caryotakis 1998, SLAC-PUB-7731).
- **Space charge.** Charged disks in a grounded tube, using a Bessel-series kernel, Lorentz contracted, nearest periodic image only.
- **Cavities.** Parallel RLC with R/Q 100 Ω [invented, typical of re-entrant 8 GHz cavities] and copper Q0 3500 [extrapolated: typical of brazed copper re-entrant cavities near X-band, not computed here]. Q0 is checked at 2500 and 5000 below.
- **Input and output.** Matched input with Qext,in 300 [invented]. Output with a free Qext and detuning.
- **Power accounting.** Output power is |V|²/2R_ext. Every cavity's copper loss is |V|²/2R_0 and counts against η.

Tube and beam:
- **Beam.** P_beam is 0.8 MW, fixed. V0 and I0 follow from perveance K. For K 0.2 → 0.6 µA/V^1.5, V0 runs 110 → 71 kV and I0 7.3 → 11.3 A.
- **Geometry.** Tunnel radius a = 0.65 v0/ω (βe·a = 0.65 [extrapolated design rule 0.6-0.8]) and fill b/a 0.65 [invented]. For K 0.5 that gives a = 1.9 mm and b = 1.24 mm.
- **Gaps.** Gap transit angle 0.9 rad [invented].

Design variables:
- drive power;
- input-cavity and output-cavity detuning;
- output Qext;
- each idler frequency;
- each drift length (in reduced plasma wavelengths λq).

The scanned grid is K ∈ {0.2, 0.3, 0.4, 0.5, 0.6} µA/V^1.5 × n ∈ {6, 8, 10} cavities.

Optimisation:
- **Objective.** Maximise η_out = P_RF/P_beam at the saturating drive, using bounded Powell from 2 stagger-tuned starts and 1000 evaluations, with N = 32.
- **Penalties.** A reflected disk fails the design. So does a spent energy below 0.02 V0 [invented margin] or a peak gap field above the Kilpatrick field.
- **Kilpatrick field.** At 8 GHz it is 73.97 MV/m, solving f[MHz] = 1.64 E² e^(−8.5/E) with E in MV/m (Kilpatrick 1957, Rev. Sci. Instrum. 28, 824, in the usual Boyd form). The optimised designs reach 27-42 MV/m, i.e. 0.37-0.57 Kilpatrick, at CW [the CW margin is not separately validated].

Each design is then scanned over drive from +1 to −6 dB in 0.25 dB steps, with N = 64. The scan gives:
- **Saturation.** The point of maximum η_out.
- **Output back-off points.** 0.5 and 1.0 dB output back-off, found by linear interpolation in drive.
- **Drive back-off points.** 1, 2 and 3 dB.

**The run point is 1 dB output back-off.** The critique's "about 1 dB below saturation for feedback headroom" is read as output power. For these flat-topped designs, 2 dB of drive back-off lowers P_out by only 0.15-0.6 dB, which gives the feedback loop almost no headroom. The headline design needs 5.0 dB of drive back-off to reach 1 dB of output back-off.

### 2. Spent beam to collector: `collector2d.py`, `collector_run.py`

The 2-D (r,z) electrostatic solver for a multi-stage depressed collector works in the EGUN / DEMEOS class (method as in Kosmahl 1982, Proc. IEEE 70, 1325).
- **Field solve.** A 5-point Poisson solve with one sparse LU per geometry.
- **Ray push.** Relativistic Boris push.
- **Magnetic field.** The solenoid fringe is paraxial: B0 = 1.5 × the Brillouin field, decaying over 10 mm at the collector mouth [invented].
- **Space charge.** Self-consistent DC space charge, 8 under-relaxed passes.
- **Self magnetic field.** None [simplification; at 70-110 kV it makes the beam spread slightly more than reality].
- **Default grid.** 101×501 nodes over R 50 mm × L 250 mm.

Collector stages:
- **Geometry.** S = 2, 3 or 4 stages. Each stage is an outer-wall segment plus a plate with a hole; the last plate is the end wall.
- **Accounting.** A ray landing on stage k returns D_k V0 I_k. A ray that comes back out of the tunnel is back-streaming and earns no recovery.

Rays:
- **Count.** 64 disks × 6 equal-current radii = 384 rays, so one ray is 0.26 % of the current. The 0.5 % limit therefore means at most one ray (0.26 %); two rays are already 0.52 %.
- **Radial energy profile.** The 1-D code gives one energy per disk. The radial spread is restored with the gap-coupling profile W(r) = V0 + (W_disk − V0)·I0(τr)/⟨I0⟩ [extrapolated: laminar flow, no radial mixing]. A ±10 % inner-to-outer stress case is also run [invented].

Stage voltages and geometry search:
- **Starting voltages.** The ideal-sorting voltages of the spent-energy distribution at the run point, scaled by a common factor f ∈ [0.80, 1.0]. The deepest stage is capped at 0.95 V0, so a drive trip still collects [margin invented; practice per Kosmahl 1982].
- **Search.** 10 random geometries per (design, S): plate positions, hole radii and f, at the run point.
- **Choice.** The kept geometry is the best one meeting back-streaming ≤ 0.5 % at every run point from +1 dB overdrive to the undriven (drive-trip) beam. When none passes, the lowest back-streaming one is kept and flagged. For all 15 pairs, none passed (below).

Total tube efficiency is η_k = P_out/(P_beam − P_rec). The collector supplies are lossless here. The 0.95 PS efficiency is applied once in the ledger to the whole HV input. Copper loss is inside P_out through Q0.

### 3. Ledger: `ledger_deep.py`

The ledger reuses `refute.q_with_aux(eta_ps, eta_k, eta_tr, f_aux)`: η_LH = η_ps·η_k·η_tr/(1+f_aux) is fed into `model.q_for_eta`. The nominal inputs are the critique's: η_ps 0.95, line η_tr 0.76, f_aux 0.02, each with the critique's tags.

## Validation (own solvers, known answers)

**`validate_kly.py`: PASS.**
- **V1, ballistic two-cavity bunching with space charge off.** Peak |I1|/I0 is 1.1646 at X 1.871, against 2J1 theory of 1.1638 at X 1.841 (Webster 1939, J. Appl. Phys. 10, 501; Gilmour 2011, Artech, ch. 4). Over the whole curve, max |sim − 2J1(X)| = 0.0067.
- **V2, small-signal space-charge wave.** At K 0.2 the simulated λq is 63.08 cm against the analytic 62.95 cm (+0.2 %). At K 0.6 it is 27.94 cm against 28.01 cm (−0.3 %). The plasma reduction factor R is 0.1981 and 0.2107, equal to the Branch-Mihran-type closed form (Branch & Mihran 1955, IRE Trans. ED-2, 3) to 4 digits.
- **V3, energy balance.** Beam power lost minus the sum of gap powers is −0.000 % with space charge off (η_e 0.3129). With it on, the residual is +0.158 %, the field energy left in the bunch. In all 435 scan points |dE| ≤ 0.2 % of P_beam.

**`validate_collector.py`: PASS (C1-C6).**
- **C1, coaxial Laplace field.** Max error 0.002 %.
- **C2, uniform space charge in a pipe.** Axis potential 2.8235 V against 2.8235 V analytic.
- **C3, Larmor orbit.** Radius 4.8154 mm against 4.8153 mm, relative energy drift 5.7e-15.
- **C4, Busch's theorem.** On leaving the solenoid, v_θ/v goes from 0.2914 to 5.0e-6.
- **C5, recovery accounting.** A beam at 0.5 V0 into a stage at D 0.45 recovers 0.9000 of the spent power, against 0.45/0.5 = 0.90 exact. At D 0.55 it recovers 0, with back-streaming 1.000.
- **C6, self-consistent space-charge spreading of a 0.25 A, 20 keV beam.** The edge radius follows the universal beam-spread curve R'' = K/R (Reiser 2008, Theory and Design of Charged Particle Beams, 2nd ed., sec. 4.2): 2.49/2.50, 3.86/3.90, 5.80/5.86 and 8.13/8.21 mm. The max error is 1.0 % on the 161×601 grid and 3.5 % on 81×301.
- **Accounting check on the real spent beams.** Two collectors were checked (K0.5 n6 S4 and K0.2 n10 S3). No ray lands on a stage deeper than its own energy allows (0 of 384 each), so P_rec carries no numerical over-credit. The stored per-ray energy residual `dW` reaches 0.5-3 at some points. It is normalised to the ray's own energy, and it is dominated by the slowest rays (W ≈ 0.02 V0) near electrode corners. It does not enter P_rec, which depends only on the stage hit.

**Grid check of the collector.** On the 161×801 grid the out1.0 η_k values are 0.773, 0.758 and 0.756, against 0.777, 0.759 and 0.756 on 101×501 (top 3 pairs). Back-streaming on the finer grid is 7.0 %, 10.7 % and 5.2 %, against 4.2 %, 6.8 % and 3.4 %. Back-streaming is therefore resolution-sensitive at the factor-of-2 level, while η_k is not (< 0.5 point).

**Disk-number check.** At the optimiser's drive, the optimiser's N = 32 value and the N = 64 scan differ by up to 2 points (K0.5 n6: 0.762 against 0.744 at saturation). The tables use N = 64.

## Results

### Interaction circuit (1-D, Q0 3500, N = 64)

| K (µA/V^1.5) | n | η_out sat | η_out at 1 dB OBO | η_out at 2 dB drive back-off |
|---|---|---|---|---|
| 0.2 | 6 | 0.689 | 0.547 | 0.598 |
| 0.2 | 8 | 0.725 | (no point in range) | – |
| 0.2 | 10 | 0.719 | 0.571 | 0.643 |
| 0.3 | 6 | 0.700 | 0.556 | 0.675 |
| 0.3 | 8 | 0.721 | 0.573 | 0.666 |
| 0.3 | 10 | 0.643 | 0.511 | 0.625 |
| 0.4 | 6 | 0.696 | 0.553 | 0.624 |
| 0.4 | 8 | 0.709 | 0.563 | 0.629 |
| 0.4 | 10 | 0.729 | 0.579 | 0.705 |
| 0.5 | 6 | **0.744** | **0.591** | 0.718 |
| 0.5 | 8 | 0.698 | 0.554 | 0.643 |
| 0.5 | 10 | 0.712 | (no point in range) | – |
| 0.6 | 6 | 0.745 | (no point in range) | 0.722 |
| 0.6 | 8 | 0.416 | 0.331 | 0.213 |
| 0.6 | 10 | 0.652 | 0.518 | 0.620 |

At 1 dB output back-off, η_out is exactly 0.794 × the saturated value by definition.

The optimiser is budget-limited, at 1000 evaluations, and has not converged. K0.6 n8 at 0.42 is an optimiser failure, not physics. The values are therefore lower bounds on what the 1-D model allows.

For comparison, a widely quoted empirical line for simulated high-efficiency designs is η ≈ 0.90 − 0.20·K(µA/V^1.5). We recall it as from the COM/BAC literature (Baikov, Marrelli & Syratchev 2015, IEEE TED 62, 3406; Guzilov 2014, IVESC) [not opened this round, unverified]. It gives 0.80 at K 0.5, so the 0.74 found here is not above the published 1-D/2-D state of the art.

Headline design, K0.5 n6:
- **Beam.** V0 76.1 kV, I0 10.5 A. Drive 6.9 W at saturation, gain 49 dB.
- **Length.** The interaction length is 0.36 m.
- **Output cavity.** Gap voltage 1.17 V0, gap field 33.6 MV/m. The slowest spent disk keeps 0.019 V0.
- **Copper loss.** 13.2 kW total at saturation, of which 11.3 kW is in the output cavity.

### Copper-loss sensitivity: `q0_sens.py`, designs not re-optimised

Moving Q0 from 2500 to 5000 changes η_out at 1 dB output back-off by −0.3 to +1.6 points. The exception is the failed K0.6 n8 design, at +5.6.
- **K0.5 n6.** 0.585 / 0.591 / 0.595 at Q0 2500 / 3500 / 5000. Wall loss at 1 dB output back-off is 13.6 / 9.8 / 6.9 kW.
- **K0.2 n10.** 0.572 / 0.571 / 0.588.

Copper loss at 8 GHz costs about 1-2 points of η and does not decide the result.

### Total tube efficiency with the 2-D collector (101×501 grid, nominal radial profile)

Values are η_k (2-D trajectories), with the ideal-sorting bound in brackets, then back-streaming as a fraction of I0.

| design | S | sat | 1 dB OBO (run point) | 2 dB drive back-off |
|---|---|---|---|---|
| K0.2 n10 | 2 | 0.832 (0.848) / 11.5 % | 0.715 (0.743) / 2.1 % | 0.777 (0.798) / 8.3 % |
| K0.2 n10 | 3 | 0.836 (0.868) / 11.2 % | 0.729 (0.779) / 2.1 % | 0.786 (0.828) / 8.3 % |
| K0.2 n10 | 4 | 0.808 (0.888) / 14.1 % | 0.746 (0.813) / 3.1 % | 0.792 (0.849) / 9.9 % |
| K0.3 n8 | 2 | 0.823 (0.855) / 12.0 % | 0.724 (0.749) / 8.1 % | 0.790 (0.812) / 8.6 % |
| K0.3 n8 | 3 | 0.815 (0.878) / 13.0 % | 0.714 (0.791) / 6.8 % | 0.786 (0.843) / 10.2 % |
| K0.3 n8 | 4 | 0.830 (0.898) / 12.2 % | 0.753 (0.818) / 7.0 % | 0.803 (0.862) / 10.2 % |
| K0.4 n10 | 2 | 0.809 (0.859) / 13.0 % | 0.733 (0.761) / 7.0 % | 0.798 (0.850) / 14.3 % |
| K0.4 n10 | 3 | 0.802 (0.886) / 13.3 % | 0.759 (0.797) / 6.8 % | 0.798 (0.872) / 9.4 % |
| K0.4 n10 | 4 | 0.852 (0.905) / 4.7 % | 0.756 (0.829) / 3.4 % | 0.832 (0.891) / 5.7 % |
| K0.5 n6 | 2 | 0.812 (0.867) / 21.9 % | 0.753 (0.774) / 10.4 % | 0.808 (0.863) / 24.0 % |
| K0.5 n6 | 3 | 0.843 (0.889) / 8.9 % | 0.715 (0.811) / 5.7 % | 0.825 (0.886) / 8.9 % |
| K0.5 n6 | 4 | 0.860 (0.909) / 8.9 % | **0.777 (0.847) / 4.2 %** | 0.859 (0.903) / 8.3 % |
| K0.6 n10 | 2 | 0.768 (0.807) / 12.2 % | 0.688 (0.726) / 7.0 % | 0.757 (0.786) / 12.2 % |
| K0.6 n10 | 3 | 0.804 (0.846) / 9.1 % | 0.712 (0.777) / 7.3 % | 0.794 (0.830) / 9.6 % |
| K0.6 n10 | 4 | 0.819 (0.871) / 10.9 % | 0.754 (0.805) / 7.0 % | 0.805 (0.854) / 8.3 % |

Headline pair, K0.5 n6 S4, at the run point:
- **Stage depressions.** D = 0.120, 0.227, 0.558, 0.950 V0.
- **Recovery.** P_out 472.5 kW and P_rec 192 kW, which is 60 % of the spent power.
- **Collector heat.** About 126 kW CW. At a drive trip (undriven beam) the collector takes 301 kW with 499 kW recovered, and there is no back-streaming at that point.

Lowest back-streaming pair, K0.2 n10 S3:
- **Run point.** η_k 0.729, back-streaming 2.1 %.
- **Other points.** Back-streaming is 11.2 % at saturation. At a drive trip, 760 kW is recovered and the collector takes 40 kW.

**Who back-streams.** The back-streaming rays are the slowest electrons, W < D1·V0 (W/V0 = 0.02-0.13). The geometries found do not steer them onto the body (D = 0). They already earn zero recovery in P_rec, so curing the back-streaming would not lower η_k by itself. A cure could cost recovery, though, for example a shallower first stage or a body pocket.

**Radial-profile stress, ±10 %, at the run point.** η_k moves by −0.011 to +0.002 (K0.5 n6 S4: 0.776). Back-streaming rises to 5-15 % (K0.5 n6 S4: 7.6 %).

### Ledger (`ledger_deep.json`)

| case | η_k | Q_eng |
|---|---|---|
| bar (critique) | 0.610 | 1.998 |
| **headline: best at 1 dB OBO, K0.5 n6 S4** | **0.777** | **2.208** |
| lowest back-streaming at 1 dB OBO, K0.2 n10 S3 | 0.729 | 2.154 |
| worst chosen pair at 1 dB OBO, K0.6 n10 S2 | 0.688 | 2.104 |
| headline with η_out −0.03, no extra recovery | 0.738 | 2.163 |
| headline with η_out −0.05, no extra recovery | 0.711 | 2.132 |
| no depressed collector (η_k = η_out), best design | 0.591 | 1.969 |
| saturation, no headroom, best | 0.860 | 2.293 |

Sensitivities on the headline:
- **Aux.** At 1 % / 3 % aux, Q_eng is 2.216 / 2.200.
- **Line.** At line efficiency 0.70 / 0.83, Q_eng is 2.138 / 2.282.
- **Own aux estimate** [invented inputs] gives f_aux 1.38 % and Q_eng 2.213. It covers:
  - a solenoid at 1.5 B_Brillouin = 221 mT, 5.6 kW from the long-solenoid formula;
  - heater 1 kW;
  - pumps 0.5 kW;
  - cooling at 1 % of the rejected heat.

## What the result leans on (and why it is speculative)

1. **The 1-D interaction model [extrapolated].** Disk codes have no radial bunch structure, so they usually read a few points above 2-D/3-D PIC for the same tube. Our recollection is about 2-5 points (Cai & Syratchev 2019, KlyC 1-D against 2-D) [unverified]. The −0.05 case covers this with no help from the collector and still clears 0.61. A larger 1-D error would need a real 2.5-D/PIC run.
2. **Reflected electrons in the output gap.** The output-gap voltage is about 1.17 V0, and the slowest disks keep about 2 % of V0. In 2-D, outer electrons decelerate harder (I0(τr) coupling), so some may reflect, which 1-D cannot show. The restored radial profile [extrapolated] does not capture this.
3. **Back-streaming is not solved.** It is 2-10 % at the run point and up to 24 % at saturation. It is also grid-sensitive by a factor of 2. The geometry search was 10 random tries, so this is a search-depth limit and not a proof of impossibility. It is still an unvalidated assumption that a geometry exists that keeps η_k while bringing back-streaming under 0.5 %. CW tubes cannot tolerate several % of returning beam, because it causes heating, oscillation and noise.
4. **Collector simplifications.** The spent beam is treated as DC (bunch-averaged). There is no self magnetic field, no secondary electrons, and no elastic reflection from the stage surfaces. Secondary emission in a real MSDC typically costs several points of recovery [extrapolated from Kosmahl 1982]. The ideal-sorting column is the upper bound.
5. **CW engineering at 8 GHz, not modelled.**
   - The output cavity dissipates 11.3 kW at saturation in a cavity with a 1.9 mm tunnel radius.
   - The beam is 10.5 A in a 1.24 mm radius, about 220 A/cm², which needs a highly convergent gun.
   - Collector heat is 126 kW at the run point and 301 kW at a drive trip.
6. **Unconverged optimiser.** Better designs very likely exist in the 1-D model. This works for the claim.
7. **Unverified citations.** All literature citations above were given from memory and were not opened this round.

## Verdict

- **The decisive number:** total tube efficiency at the 1 dB output back-off run point is η_k = 0.78 in this model. The 15 design/collector pairs give 0.69-0.78. That is above the 0.61 bar and gives Q_eng 2.21 (range 2.10-2.21; 2.13 with a 5-point 1-D penalty).
- **Without a depressed collector** the backed-off interaction efficiency alone is 0.52-0.59, below the bar (Q_eng ≤ 1.97).
- **The claim therefore partly holds.** It needs a 3-4 stage depressed collector.
- **It is speculative** because no collector here meets the back-streaming limit, and the interaction efficiency comes from an analytically validated 1-D code that has not been checked against PIC or hardware.
- **Next check.** Before anyone counts on Q_eng 2.2, run a 2.5-D/PIC check of the K0.5 n6 interaction circuit and a collector search under a back-streaming constraint, with secondaries switched on.
