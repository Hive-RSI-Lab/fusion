# PJMIF round 3: do many discrete plasma jets make a liner good enough to burn?

## Verdict

| concept | verdict | Q_eng nominal (net MWe) | Q_eng adverse (net MWe) | decisive numbers | weakest input |
|---|---|---|---|---|---|
| PJMIF, LH17 case 2a point (Xe liner 27.7 MJ, 1 Hz, R_w 5 m, 150 jets at M 28.7), liner as the jets deliver it | **killed** | 0.10 (-120 MWe) | 0.07 (-187 MWe) | arriving jet-scale impulse non-uniformity $\ge$ 0.17 (17 %) for every jet count from 36 to 4800 at the nominal Mach number (0.46 at the best count on the finer grid); delivered liner 8-109 cm thick (29-49 cm at the nominal Mach 28.7) against the 1 cm the gain of 22 needs; a 1 cm liner with a 5 % areal-mass seed already loses 81 % of its yield (Q_eng 0.50); Q_eng 1 needs an arriving pattern of 0.5 % rms or less | jet3d is my own non-MHD, radiation-free Euler code. Its arrival rms is not fully grid-converged (N 150: 1.68 at nt 6-16, 1.27 at nt 24) and its stagnation rms is saturated on a coarse grid. Against published data it errs optimistic: 1-D/3-D pressure ratio 1.5-1.6 against Samulyak's 50, and PLX three-jet density jumps of 1.5-6.1 against the measured 4.2 $\pm$ 1.1 (Ar) |
| the same plant with an ideal uniform 1 cm liner (round-2 reference, no merging penalty) | fails the lab gate | 2.22 (+163 MWe) | 0.21 (-158 MWe) | the ideal liner alone misses the lab gate of Q_eng 3 nominal and Q_eng > 1 adverse. G = 30 is needed for Q_eng 3 and G = 15.6 for the adverse corner, against LH17's 22 | LH17 case 2a gain (a 1-D code result, never measured) |

Conditions:
- **Nominal:** heating wall-plug 0.5, $\eta_{th}$ 0.40, blanket $M_n$ 1.2, $G_{ref}$ 22 at $E_L$ 27.7 MJ, 1 Hz.
- **Adverse:** G $\times$ 2.4/22 (LH17 case 2d, doubled end loss), gun wall-plug 0.227 (PLX measured jet energy over bank energy, times a 0.9 charger), $M_n$ 1.1.
- **House loads:** held at the G 22 design size, 77 MWe in total: coolant pumps 7.3, tritium plant and vacuum 4.6, site fixed 31.8, site thermal 32.2, Xe recovery 1.0.

All numbers come from `results/qeng.json`.

**Kill rule** (track brief: kill if liner asymmetry > 10 % at stagnation). It is met three ways, each from code in this folder:
1. **Arrival.** The liner reaches the target already more than 10 % non-uniform at the jet scale in 34 of the 35 jet-merging cases (`results/mergeq.json`, `results/mergeq2.json`). The exception is Mach 14 with 600 jets (rms 2.8 %), and that liner is 103 cm thick, which gives a gain of about $3\times10^{-9}$.
2. **Stagnation.** The fuel boundary is 27-40 % non-uniform even when the arriving liner carries only a 0.5-50 % pattern (`results/target.json`, `results/targetlo.json`). On this coarse grid the stagnation rms is saturated and does not track the seed (see 4.2), so this leg is the weakest of the three.
3. **Yield.** At 1 Hz a delivered liner gives $G \approx 0$ through my own LH17-benchmarked burn model. A 1 cm liner carrying the measured pattern gives a yield-over-clean of $1.3\times10^{-4}$.

**Promote rule** (nominal Q_eng $\ge$ 2 with the asymmetry folded in): not met. The best measured-input case gives Q_eng 0.10. That is just the driver energy recovered as heat.

Other items the brief asked for:
- **Arrival uniformity for Q_eng = 1:** about 0.5 % areal-mass rms (YOC 0.44, Q_eng 1.03, +4 MWe; `results/targetlo.json`). No seed reaches Q_eng 2.
- **Jet count for < 10 % asymmetry:** none found up to 4800 jets at the nominal Mach 28.7 (minimum 0.17 at N 1200-2400 on the coarse grid). The finer grid raises N 1200 to 0.46.
- **Rep rate:** 1 Hz, the LH17 chamber sizing.
- **Gun life:** about 20 million shots[^oag], so 0.79 yr at 80 % availability. That is about 190 gun swaps a year for 150 guns.
- **Xenon:** at 18.2 g per shot the plant moves 459 t/yr of Xe, 6.5 times world production (70 t/yr[^usgs]). Recovery must exceed 99.9 %.

## 1. Question and what round 2 rested on

Round 2 (`research/novel/r2/focus-jets-ct`) gave Q_eng 3.95 optimistic and 2.11 nominal. Both numbers take LH17's gain of 22[^lh17] at face value. That gain is for a perfectly uniform, 1 cm thick Xe shell at 55 km/s; LH17 Table III shows a 2 cm shell drops the gain to 0.10. LH17 itself (Sec. III C) notes that a Mach 63, 1 eV Xe liner launched from a 5 m wall spreads to about 15 cm before it meets the target. Round 3 measures the two things a jet-formed liner has to deliver:
- the angular (jet-scale) uniformity of the ram pressure at the target;
- the radial thickness.

It then pushes both through a burn model and the plant ledger.

## 2. Method

**Codes**, all in `src/` and all rerun by `./run.sh`:

| code | what | limits |
|---|---|---|
| `jet3d.cpp` [N] | 3-D one-sector Euler code on a moving spherical grid: HLLC, MC limiter, SSP-RK2, dual-energy so that Mach 30-200 flow keeps its true temperature. `geom=cell` is one quarter of a square jet-lattice cell (half-angle $a$, $a\sin a=\pi/N$, mirror walls; jet axis at one corner, four-jet junction at the far corner). `geom=cone` is axisymmetric round one jet. Mode `jets` follows N discrete jets from $R_w$ = 500 cm to the recording sphere $r$ = 4.5 cm. Mode `target` follows an imposed liner pattern compressing a DT target sphere (RT 3.5 cm, 6e-5 g/cc) to stagnation | No MHD (target field is a fixed share of pressure), no radiation (jet cooling modelled by a temperature cap `Mcap`: the jet Mach number cannot fall below Mcap), single ideal-gas $\gamma$. Not converged at stagnation: `nt` 6-10 cells per quarter cell |
| `lh17.cpp` [N] | own 1-D Lagrangian liner-on-target burn model after LH17: DT target with frozen-in field, Bohm-like/classical transport, end loss factor `fend`, alpha heating, Xe liner from a given radial profile | One fitted factor (end loss $\times$0.5, fend = 0.0025) |
| `qeng.py` [N] | the plant ledger (below), cases, jitter, jet count, operations, verdict | |
| Athena++ rev 5756e631[^ath] (open, BSD-3) | first-attempt cone runs (`pjmif_liner.cpp`, `simA.py`), re-read by `athena_xcheck.py` | axisymmetric cone; coarse; cross-check only |

**Asymmetry measure.** At the recording sphere jet3d collects the arriving momentum per unit area, $I(\theta,\phi)$, over the whole liner passage. Then:
- `rms_q` is the rms over the four quadrants of the cell (jet-axis quadrant, two side quadrants, junction quadrant) of $I/\bar I-1$. It is the jet-scale ($\ell\sim\sqrt{N}$) ram-pressure non-uniformity. It saturates at $\sqrt3=1.73$ when one quadrant takes everything. The cell-resolved rms is not grid-converged. The quadrant rms is steady at N 150 up to nt 16, but drops at nt 24 (section 4.1).
- `f_far` is the share of impulse in the junction quadrant.

**Yield with asymmetry.** The measured arriving pattern, scaled to a given areal-mass rms, is imposed on an ideal 1 cm liner, and jet3d `target` mode runs it to stagnation. The yield-over-clean is $\mathrm{YOC}=Y_n/Y_n^{uniform}$ and the plant gain is $G=G_{ref}\,\mathrm{YOC}$.

**Thickness.** The liner's radial profile at 4.5 cm (from 1-D jet3d shells and from the 3-D runs) goes through `lh17` to give $G(\Delta)$.

**Velocity jitter.** Shot-to-shot velocity scatter $\sigma_v/v$ spreads the arrival radius by $\sigma_r=R_w\sigma_v/v$. The effective thickness is $L_{eff}=\sqrt{L_0^2+12\sigma_r^2}$.

**Ledger** (per shot; at 1 Hz, MJ per shot = MW):
$$E_{fus}=G E_L,\quad P_{th}=M_n f_n E_{fus}+(1-f_n)E_{fus}+E_L+E_{tgt}+f_{ph}P_{pump},\quad P_{gross}=\eta_{th}P_{th}$$
$$P_{recirc}=\frac{E_L}{\eta_{wp}}+\frac{E_{tgt}}{\eta_{tgt}}+P_{pump}+P_{fuel}+P_{site}+P_{site,th}+P_{Xe},\qquad Q_{eng}=\frac{P_{gross}}{P_{recirc}}$$

House loads follow `reactor/plant.py`:
- tritium plant and vacuum 0.0076 MWe per MW of fusion;
- site load 70.6 MWe scaled by (size/8.94 m)$^2$, with size = 6 m (5 m chamber plus 1 m blanket; scanned 4-9 m);
- thermal auxiliaries 0.0435 $P_{th}$; coolant pumps 0.01 $P_{th}$;
- Xe plant 1 MWe [A, scanned 0.1-5].

Because the liner energy comes back as wall heat, $Q_{eng}\to0.103$ as $G\to0$.

Inputs and tags:
- $E_L$ 27.7 MJ, $G_{ref}$ 22, 18.19 g Xe, 55 km/s, 1 Hz [X, LH17].
- HyperJet shot-to-shot scatter 5.8 % in velocity and 12 % in mass [M][^hj].
- Gun wall-plug: 1 mg at 55 km/s from 6 kJ, times 0.9, = 0.227 [M-derived].
- Target energy 0.133 MJ [N]; target formation efficiency 0.10 [A, scanned 0.03-0.3].
- Gun life 20 M shots [X][^oag]; world Xe 12 million L/yr [M][^usgs].

## 3. Benchmarks

**3.1 Burn model against LH17 Tables II/III** (`results/bench_lh17.json`). One fitted factor; rms ln(gain) is 0.38 over eight cases.

| case | CR pub / own | gain pub / own |
|---|---|---|
| 2a nominal | 12.5 / 12.9 | 22 / 17.2 |
| 2b no alphas | 28.0 / 35.3 | 0.58 / 0.51 |
| 2c Bohm-like | 23.7 / 32.7 | 0.84 / 0.60 |
| 2d end loss x2 | 14.5 / 14.2 | 2.41 / 4.02 |
| 2e liner 2x thick | 17.9 / 21.0 | 0.10 / 0.075 |
| 2f 2x thick, half fuel | 20.7 / 25.1 | 0.28 / 0.17 |
| 2g liner 4x hotter | 12.0 / 16.4 | 0.87 / 0.65 |
| 2h argon liner | 12.3 / 12.8 | 3.33 / 1.95 |

The model reproduces the steep fall of gain with liner thickness that LH17 reports. That fall is what decides this track:

| liner thickness (cm) | 0.5 | 1 | 1.5 | 2 | 3 | 5 | 10 | 20 |
|---|---|---|---|---|---|---|---|---|
| own gain (`results/gain_thickness.json`) | 45 | 17.2 | 0.27 | 0.075 | 0.011 | 5e-4 | 1e-6 | 4e-9 |

**3.2 jet3d merging against Samulyak et al. 2015**[^sam] (90 Ar jets, 100 km/s, Mach 60, $R$ 137 cm; `results/bench_sam.json`, `results/bench_jet3d.json`). Samulyak's 3-D FronTier runs give a stagnation pressure about 50 times lower than the 1-D uniform liner without a target (80-84 times with one). jet3d gives:

| run | peak pressure at stagnation (Mbar) | 1-D / 3-D |
|---|---|---|
| uniform 1-D shell | 10.8 | 1 |
| 90 jets, cell, nt 10 | 6.78 | 1.6 |
| 90 jets, cone | 7.30 | 1.5 |
| 90 jets, cell, nt 20 | timed out in the shared queue | |

So jet3d degrades a jet-formed liner about 30 times less than the published 3-D result. jet3d is optimistic about merging, and every asymmetry it reports below is a lower bound. This is the direction that makes a kill safe and a promotion impossible to claim.

**3.3 Open-code cross-check: Athena++ cone runs** (`results/athena_xcheck.json`, first attempt, Mach 28.7). Arriving impulse rms:

| case | impulse rms | liner FWHM (cm) |
|---|---|---|
| N 36, jet radius 0.3 cell | 0.57 | 49 |
| N 36, PLX jet radius | 0.50 | 41 |
| N 150 | 0.45 | 62 |
| N 400 | 0.44 | 32 |

That is 44-58 % arriving non-uniformity, with liners 30-90 cm thick. An independent open code agrees with jet3d on both kill criteria.

**3.4 Internal check.** The uniform 1 cm liner on the target in the 3-D sector gives $Y_n$ = 5.36e19 at CR 9.5. The 1-D shell in the same code gives 4.70e19 at CR 9.2 (`results/target.json`, `results/target1d.json`).

**3.5 Yates et al. 2020**[^yates]: PLX three-jet merging, with max/min line-density jumps across the merged jet of 2.9-6.6 (Ar 4.2 $\pm$ 1.1, Xe 6.6 $\pm$ 3.1) [M]. The jet3d replica `runs.py bench_yates` uses Ar jets at 50 km/s, Mach 14, 23.2 degrees between guns, at nt 24, and reads the max/min areal mass across the merged region at radius 20 / 35 / 50 cm (`results/bench_yates.json`, summary in `results/bench_jet3d.json`):

| case | r 20 cm | r 35 cm | r 50 cm | published |
|---|---|---|---|---|
| Ar, $\gamma$ 1.2 | 2.9 | 4.5 | 6.1 | 4.2 $\pm$ 1.1 (max 6.4) |
| Ar, $\gamma$ 1.4 | 1.8 | 2.6 | 3.3 | |
| Ar, $\gamma$ 5/3 | 1.5 | 1.9 | 3.7 | |
| Xe, cooling cap Mach 30, $\gamma$ 1.2 | 22 | 8.9 | 20.7 | 6.6 $\pm$ 3.1 (max 13.6) |

With a radiative-like $\gamma$ of 1.2, jet3d reproduces the measured Ar merging jumps within the scatter. Six of the nine Ar runs fall within 2 sd. For Xe it gives the same or larger jumps than measured: 8.9 at mid-chord, and 21-22 at the other chords. So the code makes merging interfaces at least as strong as PLX measured, at the scale of a few jets. Unlike the 3-D pressure benchmark (3.2), this check does not make the code look optimistic. It supports the junction-channelling pattern in 4.1.

## 4. Results

### 4.1 Arriving liner: jet-count scan at the nominal point
Mach 28.7, Mcap 37, jet length 10 cm, Xe, 18.19 g, $\gamma$ 5/3. Grid nt 6, nr 80. Best jet radius per N, from 0.3, 0.6 and 1.0 of the cell. Source: `results/mergeq.json`, `results/mergeq2.json`.

| N jets | 36 | 90 | 150 | 300 | 600 | 1200 | 2400 | 4800 |
|---|---|---|---|---|---|---|---|---|
| rms_q (nt 6) | 1.66 | 1.66 | 1.66 | 1.26 | 0.73 | **0.17** | 0.17 | 0.30 |
| rms_q (nt 10) | | | 1.69 | | 1.19 | 0.46 | | |
| f_far | 0.96 | 0.97 | 0.97 | 0.79 | 0.09 | 0.28 | 0.22 | 0.37 |
| FWHM thickness (cm) | 43 | 40 | 39 | 43 | 37 | 36 | 36 | 40 |

Resolution (`results/conv.json`, N 150, jet radius 0.5 cell): nt 6 / 10 / 16 at nr 160 and nt 10 at nr 320 all give rms_q 1.683-1.685 with FWHM 40 cm. At nt 24, rms_q drops to 1.27 (f_far 0.80). So the N 150 value is not fully converged, but at the finest grid it is still 13 times the 10 % kill line. At N 600 and N 1200 the finer grid raises the asymmetry (0.73 to 1.19; 0.17 to 0.46), so the nt 6 values at large N are lower bounds.

At N $\le$ 150 (and at N 300 with thin jets), 96-98 % of the arriving impulse goes through the four-jet junction quadrant. My reading (not checked against a published 3-D figure): neighbouring jets collide on the cell walls and the oblique shocks channel the mass into the junction. That matches the density jumps PLX measured at merging interfaces[^yates].

Other cases at N 150 (and 600):

| case | rms_q | FWHM (cm) |
|---|---|---|
| Mach 14 (warm jets), N 150 / N 600 | 0.245 / **0.028** | 109 / 103 |
| Mach 63, N 150 / N 600 | 1.69 / 1.69 | 20 / 19 |
| Mach 200, N 150 / N 600 | 1.69 / 1.69 | 9.6 / 8.1 |
| jet length 3 cm / 30 cm | 1.70 / 1.69 | 50 / 40 |
| no cooling cap, $\gamma$ 1.2 | 0.21 | 74 |
| no cooling cap, $\gamma$ 5/3, N 150 / N 600 | 0.43 / 0.79 | (diagnostic failed) / 23 |

The trade is plain:
- cold, high-Mach jets stay thin but do not merge (rms saturated at 1.7);
- warm jets merge (2.8 % at Mach 14 with 600 jets) but arrive 1 m thick.

No case is both uniform and thin. The gain at the delivered thickness is $\le 5\times10^{-9}$ for every case (`merge_joint` in `results/qeng.json`). The 1-D shell runs give the same picture (`results/shell.json`). With the cooling cap on, 97 % of the mass reaches the target, and the FWHM is 24-51 cm at Mach 28.7, 9-26 cm at Mach 63, 5-22 cm at Mach 100 and 2.4-20 cm at Mach 200 across jet lengths of 1-30 cm and velocity chirps of 0-30 %. The best physical shell (Mach 200, 30 cm jets, 10 % chirp) is 2.8 cm thick at 10-90 % and gives $G$ = 0.006 through `lh17`. The only sub-cm shell, Mach 200 with a 30 % designed velocity chirp (0.13 cm, $G$ = 51), needs Xe at about 0.06 eV, which is not a plasma, so it is excluded. Without the cooling cap, the chirped shells lose 50-100 % of their mass before the target (diagnostic `mass_frac`).

### 4.2 Stagnation: an ideal 1 cm liner carrying the measured pattern
Source: `results/target.json` and `results/targetlo.json` (seeds 0.005-0.02, `runs.py targetlo`); N 150 pattern shape, nt 6, nr 160.

| arriving areal-mass rms | 0 (uniform) | 0.005 | 0.01 | 0.02 | 0.05 | 0.10 | 0.20 | 0.50 | 5.75 (as delivered) |
|---|---|---|---|---|---|---|---|---|---|
| $Y_n$ | 5.36e19 | 2.35e19 | 1.93e19 | 1.55e19 | 1.00e19 | 6.34e18 | 4.35e18 | 2.27e18 | 7.2e15 |
| YOC | 1 | 0.44 | 0.36 | 0.29 | 0.19 | 0.12 | 0.081 | 0.042 | 1.3e-4 |
| fuel rms at stagnation | 0 | 0.35 | 0.34 | 0.35 | 0.36 | 0.31 | 0.29 | 0.27 | 0.40 |
| Q_eng nominal ($G=22\,$YOC) | 2.22 | 1.03 | 0.87 | 0.72 | 0.50 | 0.35 | 0.28 | 0.19 | 0.10 |
| net MWe | +163 | +4 | -18 | -38 | -67 | -87 | -97 | -108 | -120 |

Q_eng = 1 needs $G \ge 9.3$, that is YOC $\ge$ 0.42. Only an arriving pattern of 0.5 % rms reaches it (YOC 0.44, Q_eng 1.03, +4 MWe). That pattern is 34 times tighter than the best simulated arrival (0.17 at N 1200-2400), and Q_eng 1.03 is still far below the promote line of 2 and the lab gate of 3. Even a 1 % seed gives Q_eng 0.87.

Caveat (this is the weak part): the fuel rms at stagnation does not grow with the seed. At nt 6 any seed grows into a saturated grid-scale Rayleigh-Taylor/mixing pattern, and the seeded runs report a spike CR of 30-44 with a mean fuel temperature of 46-100 eV (the cell-mixed temperature). The stagnation rms is therefore a coarse-grid estimate. Even the 0.5 % seed ends at 0.35, so the saturation is at least partly numerical. The yield loss is the more useful number. It falls steadily with the seed (YOC 0.44 at 0.5 %, 0.19 at 5 %), but on this grid it may also be too pessimistic. The stagnation rms is consistent with the kill line (above 10 % in every seeded run), but the kill does not need it: the arrival numbers of 4.1 already fail.

### 4.3 Plant cases
Source: `results/qeng.json`.

| case | G | Q_eng nom (net MWe) | Q_eng adv (net MWe) |
|---|---|---|---|
| C ideal 1 cm liner (LH17 2a) | 22 | 2.22 (+163) | 0.21 (-158) |
| B 1 cm liner with the delivered jet pattern | 0.0029 | 0.10 (-120) | 0.07 (-187) |
| A liner thickness as delivered (47 cm 10-90 %) | 0 | 0.10 (-120) | 0.07 (-187) |
| J 1 cm liner with the measured 5.8 % velocity scatter ($\sigma_r$ 29 cm) | 3e-9 | 0.10 (-120) | 0.07 (-187) |

The adverse corner, one piece at a time from case C: gun efficiency alone gives 1.48, end loss alone 0.33, blanket alone 2.07.

Sensitivity of C: plant size 4/9 m gives 2.55/1.71; target efficiency 0.03/0.3 gives 2.17/2.23; Xe plant 0.1/5 MWe gives 2.23/2.15.

Jitter: Q_eng = 1 needs $\sigma_v/v \le 2.7\times10^{-4}$ (arrival timing $\le$ 24 ns), and Q_eng = 2 needs $9.4\times10^{-5}$. HyperJet measured 0.058, 200 times too large.

### 4.4 Rep rate, guns, xenon
- 1 Hz [X, LH17], giving 2.5e7 shots/yr at 80 % availability.
- Gun and first-wall life about 20 million shots (about 7 months) [X][^oag], so 0.79 yr.
- 150 guns gives 189 gun replacements a year. The 600 guns the PJMIF reactor vision names[^oag] gives about 760, and the 1200-4800 guns needed for near-10 % uniformity give 1500-6000.
- Xe circulated: 459 t/yr against 70 t/yr world production[^usgs].
- First-wall heat flux: 2.0 MW/m$^2$.

## 5. What would change this verdict
- A 3-D MHD plus radiation code (FronTier-MHD, or Gkeyll/Athena++ MHD at nt $\ge$ 20) that shows jets at Mach $\ge$ 30 merging to < 10 % within a few cm of the target. Samulyak 2015 and the PLX data point the other way, and jet3d is already optimistic against Samulyak.
- A liner-formation scheme that is both thin and uniform, for example a designed per-jet velocity chirp that keeps a warm, merged liner at about 1 cm, with Xe staying a plasma, gun timing at $\le$ 24 ns and velocity scatter at $\le 3\times10^{-4}$.
- A published 3-D burn calculation showing that a 1 cm Xe liner tolerates a 10-20 % jet-scale ($\ell\approx 10-20$) pattern with YOC > 0.4. My coarse target runs need the arriving pattern at 0.5 % or less for YOC 0.44, and a finer grid could relax that.
- Even then, the ideal case gives Q_eng 2.22 nominal and 0.21 adverse. Passing the lab gate also needs G $\ge$ 30 at the LH17 point.

## 6. Reproduce
- `./run.sh` reruns everything (jet3d stages take hours on 4 cores under `heavy`; finished cases are cached per case in `results/*.json`).
- `./run.sh quick` rebuilds and reruns only the 1-D model, benchmarks, cross-check and ledger from the cached runs.
- Scratch: `$PJMIF_SCRATCH`, default `$TMPDIR/a8917-r3-pjmif`.
- Builds: `g++ -O3 -march=native -fopenmp src/jet3d.cpp` and `g++ -O3 -march=native src/lh17.cpp`.
- Athena++: `src/build_athena.sh`, which runs `git clone https://github.com/PrincetonUniversity/athena .envs/athena`, checks out 5756e631, copies `src/pjmif_liner.cpp` into `src/pgen`, then `configure.py --prob pjmif_liner --coord spherical_polar --eos adiabatic --flux hllc --nscalars 2 -omp; make -j4`.
- Python: numpy only.

Files kept from earlier attempts:
- `src/sim.py`, `src/calib.py`: first-attempt 0-D/1-D model.
- `results/calibration.json`: its failed $\tau_0$ calibration, superseded by `lh17.cpp`. Not used.
- `src/simA.py`, `src/pjmif_liner.cpp`, `src/build_athena.sh`: the Athena++ path, used only by the cross-check.

## Sources
[^lh17]: S. J. Langendorf and S. C. Hsu, "Semi-analytic model of plasma-jet-driven magneto-inertial fusion", Phys. Plasmas 24, 032704 (2017), https://arxiv.org/abs/1612.07368 (Tables II-III, Sec. III C, eq. 49). Numbers [X].
[^sam]: R. Samulyak et al., FronTier 3-D simulation of a liner formed by 90 merging Ar jets, https://arxiv.org/abs/1512.01518. Numbers [X].
[^yates]: K. C. Yates et al., PLX three-jet merging measurements, https://arxiv.org/abs/2002.03006, Table I. Numbers [M].
[^hj]: HyperJet Fusion Corp., ARPA-E ALPHA final report, OSTI 1808879, https://www.osti.gov/biblio/1808879 (shot-to-shot velocity 5.8 %, mass 12 %). Numbers [M].
[^oag]: S. C. Hsu, "Physics of plasma-jet-driven magneto-inertial fusion", Open Access Government, https://www.openaccessgovernment.org/physics-plasma-jet-driven-magneto-inertial-fusion-pjmif/47442/ ("guns and the first wall to be replaced ... after approximately every 20 million shots (~7 months)"; 1 Hz; "up to perhaps 600" jets). Numbers [X]. An APS DPP 2017 abstract quoting 19-24 M pulses was seen only as a search snippet and is not used.
[^usgs]: USGS Mineral Commodity Summaries 2026, Helium and rare gases, https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-helium.pdf (world xenon production 12 million L in 2024 and 2025) [M]. Times 5.894 g/L gives 70 t/yr [N].
[^ath]: Athena++, https://github.com/PrincetonUniversity/athena, commit 5756e631.

Also read: https://arxiv.org/abs/1710.00149 (Samulyak group, 3-D liner simulations with jet variations); https://arxiv.org/abs/2401.11066 (PLX 2024 multi-jet liner experiment, uniformity reported qualitatively only).
