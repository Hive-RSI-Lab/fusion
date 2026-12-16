# Long-column sheared-flow-stabilised (SFS) Z pinch, round 3

Tags: [M] measured, [X] extrapolated or modelled by a source, [N] computed here, [A] assumption. Rerun with `bash run.sh`.

## 1. Verdict

**The long column survives the brief's kill rule, but only on a compression adiabat that FuZE's 1-3 keV plasmas have not shown. It is below break-even on the state FuZE measured in 2024, and no version reaches the lab's reactor gate (nominal $Q_{eng}\ge3$, adverse $Q_{eng}>1$).**

Plant $Q_{eng}$ below is gross electric over all recirculated electric, with heater and driver wall-plug 0.5, $\eta_{th}$ 0.40 and full house loads. Nominal is $r=0.8$; adverse is $r=0.5$, yield factor 0.3 and 1 % carbon, with the house loads held at design size. "Pulse $Q$" is the round-2 reviewer's ledger, the one the kill and promote lines refer to.

| concept | verdict | plant $Q_{eng}$ nominal / adverse (net MWe) | decisive numbers | weakest input |
|---|---|---|---|---|
| Long column on the low "anchor" adiabat ($K$ = 0.20 of the FuZE floor) | **survives** | 2.18 (+100) / 0.65 (−66) at 4 m, 3 MA, flat top up to 10 µs | pulse $Q$ at $r=0.8$: 3.43 at 2 m, 3.02 at 5 m, 2.60 at 10 m | $K$ at fusion temperature, and how long a low-$K$ state holds (about 1 µs shown) |
| Long column on round 2's FuZE floor ($K$ = 1) | **survives**, not promoted | 0.87 (−251) / 0.28 (−2057) at 10 m, 4 MA, 10 µs | pulse $Q$ at $r=0.8$: 1.14 at 10 m, below 1 for $L\le5$ m; promote line is 1.5 | the floor itself: FuZE's own density and temperature give $K$ = 1.6-3.2 |
| Long column on the measured 2024 FuZE state ($K$ = 4.0) | **killed** | 0.27 (−3459) / 0.16 (−4700) at 10 m, 6 MA, 10 µs | pulse $Q$ at $r=0.8$: 0.55-0.70 at every $L$ from 1 to 10 m; at most 0.82 with the mildest end loss | 6 mm radius fit (the range 3-10 mm gives $K$ = 1.6-7.9) |
| $K$ = 1 column with end flow held at FuZE-Q's absolute 220 km/s | **survives**, not promoted | 1.64 (+100) / 0.36 (−221) at 10 m, 4 MA, 10 µs flat top, 20 µs switching | pulse $Q$ 1.55 at 4 m with switching ≤ 10 µs (1.80 at 5 m, 8 MA with 20 µs), so the 1.5 line is crossed on paper; but 220 km/s is 0.081 $v_A$ at 48 keV | whether a flow that slow can stabilise a 48 keV column |

What each rule of the brief gives:

- **Kill** ($Q<1$ on both adiabats at $r=0.8$ for every $L\le10$ m): **not met**. The anchor adiabat stays above 2.1 at every length and end loss scanned.
- **Promote** ($Q\ge1.5$ on the FuZE adiabat): not met at the velocity-scaled end loss (1.14). It is met at 1.55 if the measured speed is taken as an absolute 220 km/s, and at 1.57 if the flat top is stretched to 30 µs. I do not promote on either, because the $K=1$ floor is more compressed than the FuZE plasma it was built from, and the adverse plant $Q_{eng}$ stays at or below 0.67.
- **Is the floor right?** No, not as a FuZE floor. At FuZE's 2024 current and temperature the $K=1$ floor gives a 2.25 mm pinch where the paper fits about 6 mm, and 9.4 times the measured D-D rate. The anchor floor gives 0.68 mm and 102 times the rate.
- **The lab gate, searched directly** (`src/advbest.py`, every valid design, adverse run also held to 3 MV): at the lab's conventions no design on any adiabat reaches nominal 3. The closest is 2.89 (+100) / 1.22 (+24), anchor adiabat, absolute 220 km/s end flow, 30 µs flat top. Low-$K$ designs can be built with adverse above 1 (anchor 1.13-1.54, FuZE-3 at $5\times10^{24}$ m⁻³ 1.66-1.89), but only at nominal 1.9-2.2. Both gate numbers together appear only with a 0.9 driver and $r$ 0.9 on a low adiabat (FuZE-3 3.00 / 1.28 at 10 m, 2 MA), never on $K\ge1$ (section 5.3).
- **Garage-scale shot:** a D-D shot under 50 kJ can measure $K$, but not whether a low $K$ lasts 10 µs at megaampere current, which is what decides this (section 6).

## 2. Method

The model is the round-2 reviewer's 0-D pinch with the radius floor enforced in every phase. `src/trueclamp_r2_original.py` is an untouched copy of `r2/sfs-pinch/review/trueclamp.py`, and `src/model.py` is the extended version. No round-2 file was edited.

Bennett balance sets the temperature at fixed line density $N$:

$$\frac{\mu_0 I^2}{8\pi}=2NkT .$$

The column cannot shrink below its adiabat:

$$a(t)\ \ge\ a_{pk}\left(\frac{I_{pk}}{I(t)}\right)^{3/2},\qquad a_{pk}=\left(\frac{K N^{2/3}}{T_{pk}}\right)^{3/4}.$$

When losses exceed heating on the floor, a heater makes up the difference. That energy, $E_{make}$, is charged.

**One number places any shot on this axis.** With $N=\pi a^2 n$ the radius cancels:

$$K=\frac{T\,a^{4/3}}{N^{2/3}}=\frac{T}{(\pi n)^{2/3}} .$$

A local density and temperature are enough. All $K$ values here are relative to the round-2 FuZE floor (200 kA, 1 keV, 3 mm).

**Pulse ledger (kill and promote lines):**

$$Q=\frac{0.40\,E_{heat}+r\,E_{conv}}{\left(E_{src}+E_{form}+E_{flow}+E_{make}\right)/0.90+0.05\cdot0.40\,E_{heat}} .$$

This ledger counts recovered field energy in the numerator, so a column with no fusion at all still scores about $0.9\,r$, or 0.72 at $r=0.8$. The 2024 state's 0.70 is therefore nearly all recirculated energy.

**Plant ledger (lab gate):** recovered energy is netted off the driver instead.

- Driver and heater wall-plug 0.5. A 0.9 driver is shown as a variant.
- The repetition rate is solved for 100 MWe net, capped at 10 Hz [A].
- House loads: cryo 1 MW [A] (0-3 MW moves $Q_{eng}$ by at most 0.07), pulsed-power controls 2 MW [A], tritium plant and fuelling $\max(2,\,0.0076\,P_{fus})$ MW, site $\max(5,\,9.6(P_{th}/708)^{2/3})+0.0435\,P_{th}$ MW, coolant pumping 1 % of $P_{th}$. These follow the round-2 cost-scaling conventions.

**Physics included**

- End loss $5NkT\,v_z$ at three flows: 0.2 $v_A$ (round 2), 0.51 $v_A$, and an absolute 220 km/s.
- Alpha deposition $f_{dep}(I,T,L)$ from the round-2 orbit table (`data/stageB_fdep.json`). Extrapolating past the table's edge changes nothing.
- Bremsstrahlung, Rayleigh-Jeans-limited synchrotron, Spitzer resistance, burnup with axial refuelling.
- Graphite erosion turned into a carbon fraction that dilutes fuel and raises radiation.

**Validity cuts:** radius at least 10 µm, density at most $10^{28}$ m⁻³, radial speed at most 0.3 $v_A$, burnup at most 0.5, peak voltage at most 3 MV.

**Scan:** 144,200 runs. $L$ 1-10 m, $I$ 0.5-6 MA, flat top 1-10 µs, peak temperature 12-48 keV, switching time 1-10 µs, three adiabats, three end losses. $r$ runs from 0.5 to 0.9. Follow-up sweeps take the flat top to 100 µs, the current to 8 MA and $K$ from 0.1 to 7.9.

## 3. Benchmark

| check | published or reviewed | this model |
|---|---|---|
| Round-2 verdict point, floor enforced, heater charged, FuZE floor, switching 1/2/5/10 µs | 0.63 / 0.63 / 0.62 / 0.62 | 0.630 / 0.627 / 0.622 / 0.616 |
| Same, heater free | 1.14 / 1.15 / 1.19 / 1.26 | 1.140 / 1.153 / 1.195 / 1.263 |
| Round-2 5 m grid, FuZE floor / anchor | 0.97 / 2.03 | 0.968 / 2.034 |
| D-D rate at FuZE 2024 state (250 kA, $5\times10^{22}$ m⁻³, 1.5 keV, 6 mm, 0.3 m) | paper's thermal estimate $4\times10^7$ n/µs; measured $3\times10^7$ [M][^levitt] | $3.5\times10^7$ n/µs |

The first three rows show the copy is faithful. Only the last row tests against an experiment, and it tests the yield formula at a given radius, not the floor. No open code was needed for this track: the questions are energy bookkeeping on a 0-D model. A 2-D extended-MHD or kinetic run would add what this lacks, which is whether the flow keeps the column stable and what radius it really settles at.

### 3.1 Cross-check with the round-2 track's own floor-enforced revision

Round 2's track later enforced the floor in its own code (second revision of `r2/sfs-pinch`, `src/stage_a_edge.py`, `results/stageA_edge.json`). On the FuZE floor with $f_{end}=0.2$, ideal reactivity, $r=0.6$ and at most 3 MV, it reports pulse $Q$ 1.215 at 6 MA, 4 m, 10 µs and 1.83 at 6 MA, 7 m, 20 µs. `src/crosscheck.py` reruns both points with the round-2 code itself (verbatim snapshot) and with this track's model (`results/crosscheck.json`):

| point | round-2 reported | round-2 code rerun | this model, r2 settings | $r=0.8$ | $r=0.8$, $f_{end}=0.51$ | plant $Q_{eng}$ at $r=0.8$, $f_{end}$ 0.2 / 0.51 (net MWe) |
|---|---|---|---|---|---|---|
| 6 MA, 4 m, 10 µs flat top, 10 µs switching | 1.215 | 1.215 | 1.215 | 1.323 | 0.942 | 0.89 (−144) / 0.52 (−1531) |
| 6 MA, 7 m, 20 µs flat top, 20 µs switching | 1.83 | 1.830 | 1.830 | 1.943 | 1.329 | 1.44 (+100) / 0.78 (−1241) |

The two codes agree to the last digit, so there is no model difference to explain. The gap between round 2's 1.83 and this track's lower numbers comes from two inputs, not from the physics:

- **End flow.** Round 2 uses $v_z=0.2\,v_A$. This track's verdict uses 0.51 $v_A$, the measured FuZE-Q flow over the Alfvén speed at 1 keV (section 5.6). That roughly triples the end loss (73 to 188 MJ at the 7 m point). The floor heater then has to supply 131 MJ instead of 28 MJ, and pulse $Q$ falls from 1.94 to 1.33.
- **Pulse length.** The 7 m point carries current for about 60 µs in total. FuZE-family pinches have been shown for 1-16 µs (section 4). This track's main grid stops at a 10 µs flat top, and section 4 caps the total current-on time.

So the round-2 revision's 1.83 holds on its own terms, but it rests on the 0.2 $v_A$ end flow and on a pulse four times longer than any measured. On the FuZE floor it reaches the 1.5 promote line only with both of those.

## 4. Is the radius floor right?

**Radius.** The same pulse (250 kA, 1.5 keV, 0.3 m, 2 µs flat top) on each floor, against FuZE's measured 3-10 mm with a Gaussian fit near 6 mm [M][^levitt]:

| floor | model flat-top radius | D-D rate over measured, at the paper's $N$ and $T$ |
|---|---|---|
| round-2 FuZE ($K$ = 1) | 2.25 mm | 9.4 |
| anchor ($K$ = 0.20) | 0.68 mm | 102 |
| 2024 measured ($K$ = 4.0) | 6.42 mm | 1.17 |

The last row agrees because it was built from that state. The first two are the test, and both floors sit inside the measured radius.

**Where measured shots sit on the axis** (`results/states.csv`):

| plasma | $n$ (m⁻³) | $T$ (keV) | $K$ |
|---|---|---|---|
| FuZE 2019, peak density [M][^zhang] | $1.1\times10^{23}$ | 1-2 | 1.58-3.17 |
| FuZE 2024 [M][^levitt] | $5\times10^{22}$ | 1.5 | 4.02 |
| FuZE 2024, peak values [M][^goyon] | $4.9\times10^{23}$ | 2.25 | 1.32 |
| FuZE-Q 2026 [M][^kube] | $8\times10^{22}$ | 0.02 | 0.04 (too cold to matter) |
| FuZE-3 2025, $T=p_e/n$ [M][^fuze3a] | $3\text{-}5\times10^{24}$ | 1.0-1.7 | 0.13-0.30 |
| Shumlak reactor point [X][^shumlak] | $4.3\times10^{26}$ | 32 | 0.20 |

Round 2 built $K=1$ from the full Bennett line density in a 3 mm column, which implies $2.2\times10^{23}$ m⁻³. The paper measured a peak of $1.1\times10^{23}$, so the floor is 1.6-3.2 times too low in $K$ for its own shot.

FuZE-3 is the good news for the concept. Its published density and electron pressure bracket the anchor adiabat, so the anchor is no longer only a projection. Three limits apply: it held for about 1 µs, it was at 1-2 keV, and it used a third electrode with a second current pulse. I found no published current or radius for it. The Goyon row comes from a search abstract, not the opened paper, and its two peaks may not coincide.

**Duration.** FuZE pinches last 1-10 µs [M][^levitt], FuZE 2019 was quiescent for about 16 µs [M][^zhang], and FuZE-Q was stable for more than 15 µs [M][^fuze3b]. The best points here carry current for 30 µs or more in total. Capping the total current-on time (velocity-scaled end loss, $r=0.8$):

| current-on cap | $K$ = 1: pulse $Q$, plant $Q_{eng}$ (net MWe) | anchor: pulse $Q$, plant $Q_{eng}$ (net MWe) |
|---|---|---|
| 15 µs | 0.90, 0.46 (−133) | 2.59, 1.88 (+100) |
| 25 µs | 1.05, 0.64 (−134) | 3.43, 2.02 (+100) |
| 35 µs | 1.20, 0.73 (−175) | 3.75, 2.23 (+100) |
| 70 µs | 1.57, 0.96 (−143) | 4.63, 2.44 (+100) |

Within the durations shown so far, the $K=1$ column does not break even even at pulse level.

## 5. Results

### 5.1 Pulse $Q$ against length

Best point at each length, $r=0.8$, flat top up to 10 µs, heater charged (`results/best_by_ell.csv`):

| $L$ (m) | $K$=1, 0.51 $v_A$ | $K$=1, 220 km/s | anchor, 0.51 $v_A$ | anchor, 220 km/s | 2024 state, 0.51 $v_A$ | 2024 state, 220 km/s |
|---|---|---|---|---|---|---|
| 1 | 0.65 | 1.06 | 2.15 | 3.49 | 0.55 | 0.69 |
| 2 | 0.71 | 1.30 | 3.43 | 3.03 | 0.62 | 0.71 |
| 3 | 0.83 | 1.45 | 3.31 | 2.82 | 0.65 | 0.74 |
| 4 | 0.94 | 1.55 | 3.31 | 2.66 | 0.67 | 0.77 |
| 5 | 1.00 | 1.48 | 3.02 | 2.48 | 0.68 | 0.79 |
| 7 | 1.09 | 1.47 | 2.85 | 2.46 | 0.69 | 0.81 |
| 10 | 1.14 | 1.39 | 2.60 | 2.24 | 0.69 | 0.82 |

- Length helps the $K=1$ column, because end loss is spread over more plasma. It hurts the anchor column, because 3 MV then limits the current.
- With the heater free (the upper bound), the best values at 0.51 $v_A$ are 1.57, 3.73 and 0.98.
- At 0.2 $v_A$ the best values are 1.36, 3.59 and 0.77.

### 5.2 Recovery fraction

At the best length, $r$ from 0.5 to 0.9 moves pulse $Q$ from 0.98 to 1.19 ($K$ = 1, 10 m), 3.33 to 3.46 (anchor, 2 m) and 0.48 to 0.78 (2024 state, 8 m). Recovery does not rescue the measured state at any value.

### 5.3 Plant level against flat-top length

Velocity-scaled end loss, 100 MWe target, best plant point per row (`results/taus.csv`):

| flat top | $K$ = 1: nominal (net MWe) / adverse (net MWe) | anchor: nominal / adverse | 2024 state: nominal / adverse |
|---|---|---|---|
| 3 µs | 0.78 (−304) / 0.24 (−1647) | 2.06 (+100) / 0.64 (−67) | 0.25 (−2523) / 0.14 (−3612) |
| 10 µs | 0.87 (−251) / 0.28 (−2057) | 2.21 (+100) / 0.67 (−55) | 0.27 (−3459) / 0.16 (−4700) |
| 30 µs | 0.96 (−143) / 0.34 (−3226) | 2.44 (+100) / 0.76 (−37) | 0.29 (−6134) / 0.19 (−7806) |
| 100 µs | 1.02 (+100) / 0.39 (−3671) | 2.62 (+100) / 0.78 (−32) | 0.31 (−15485) / 0.21 (−18665) |

The large negative numbers are machines at the 10 Hz cap that lose more as they grow. They mean "does not work", not a plant anyone would size. A 0.9 driver lifts the 10 µs nominal values to 1.10, 2.82 and 0.33.

The only adverse case above 1 at these plant-best-at-nominal points is the anchor column with a 220 km/s end flow and a 100 µs flat top: 2.97 (+100) nominal, 1.15 (+18) adverse. It is 2.97 against a gate of 3, at ten times the demonstrated duration.

**Most favourable corner** (`results/states.json`, `favourable`; 0.51 $v_A$, switching 10-20 µs). The driver is raised to 0.9 wall-plug; the heater stays at 0.5. The adverse corner always uses a 0.5 driver and $r=0.5$, at the design picked for nominal. Each cell gives nominal / adverse plant $Q_{eng}$ (net MWe):

| $K$ | flat top | driver 0.5, $r$ 0.8 | driver 0.9, $r$ 0.8 | driver 0.9, $r$ 0.9 | plant-best design at 0.9 / 0.9 |
|---|---|---|---|---|---|
| 1 (FuZE floor) | 10 µs | 0.87 (−251) / 0.28 (−2056) | 1.10 (+100) / 0.28 (−1375) | 1.16 (+100) / 0.28 (−876) | 10 m, 4 MA, switching 20 µs, 48 keV |
| 1 (FuZE floor) | 30 µs | 0.96 (−143) / 0.34 (−3226) | 1.16 (+100) / 0.34 (−696) | 1.20 (+100) / 0.34 (−588) | 10 m, 4 MA, switching 20 µs, 48 keV |
| 1 (FuZE floor) | 100 µs | 1.02 (+100) / 0.39 (−3671) | 1.22 (+100) / 0.36 (−465) | 1.24 (+100) / 0.36 (−438) | 10 m, 4 MA, switching 20 µs, 32 keV |
| 0.20 (anchor) | 10 µs | 2.21 (+100) / 0.67 (−55) | 2.84 (+100) / 0.73 (−40) | 3.01 (+100) / 0.68 (−62) | 10 m, 2 MA, switching 20 µs, 48 keV |
| 0.20 (anchor) | 30 µs | 2.44 (+100) / 0.76 (−37) | 3.07 (+100) / 0.76 (−33) | 3.15 (+100) / 0.76 (−33) | 5 m, 3 MA, switching 20 µs, 48 keV |
| 0.20 (anchor) | 100 µs | 2.62 (+100) / 0.78 (−32) | 3.24 (+100) / 0.78 (−29) | 3.26 (+100) / 0.78 (−29) | 5 m, 3 MA, switching 20 µs, 48 keV |
| 0.13 (FuZE-3 at $5\times10^{24}$ m⁻³) | 10 µs | 2.39 (+100) / 0.83 (−27) | 3.02 (+100) / 0.82 (−24) | 3.14 (+100) / 1.17 (+22) | 10 m, 2 MA, switching 10 µs, 32 keV |
| 0.13 (FuZE-3 at $5\times10^{24}$ m⁻³) | 30 µs | 2.58 (+100) / 0.82 (−26) | 3.20 (+100) / 0.81 (−24) | 3.24 (+100) / 0.81 (−24) | 3 m, 3 MA, switching 20 µs, 48 keV |
| 0.13 (FuZE-3 at $5\times10^{24}$ m⁻³) | 100 µs | 2.72 (+100) / 0.81 (−26) | 3.32 (+100) / 0.81 (−24) | 3.34 (+100) / 0.81 (−24) | 3 m, 3 MA, switching 20 µs, 48 keV |

Two things in this table need care.

First, the adverse value in each cell is taken at the design that is best at nominal. That understates how good the adverse corner can be. For a column that heats itself (no floor heater) and sits above the floor, a yield factor of 0.3 leaves it more compressed, so its fusion energy barely falls (a direct probe gave 123 MJ nominal and 127 MJ adverse). The adverse corner is then set mainly by $r$ falling from 0.8 to 0.5. Second, the 3.14 / 1.17 cell for $K$ = 0.13 is not a valid design: its adverse run needs 3.11 MV, over the 3 MV cut that the table applies only to the nominal run.

`src/advbest.py` fixes both. It evaluates every valid design (9 lengths × 6 currents × 2 switching times × 2 peak temperatures). It asks the 3 MV cut of the adverse run too. For each adiabat it reports the nominal-best design, the adverse-best design, and how many designs pass the gate. Velocity-scaled end loss except where marked; `results/advbest.json`, `advbest.csv`:

| adiabat | flat top | lab conventions: nominal-best, nom / adv (net MWe) | lab: adverse-best, nom / adv (net MWe) | lab: designs passing the gate | driver 0.9, $r$ 0.9: designs passing / best passing nom / adv (net MWe) |
|---|---|---|---|---|---|
| $K$ = 1 | 10 µs | 0.87 (−251) / 0.28 (−2057) | same design | 0 | 0 |
| $K$ = 1 | 30 µs | 0.96 (−143) / 0.34 (−3226) | same design | 0 | 0 |
| anchor 0.20 | 10 µs | 2.21 (+100) / 0.67 (−55) | 1.88 (+100) / 1.13 (+25), 5 m, 8 MA | 0 | 0 |
| anchor 0.20 | 30 µs | 2.44 (+100) / 0.76 (−37) | 2.09 (+100) / 1.54 (+70), 10 m, 3 MA | 0 | 5 / 3.02 / 1.27 (+32), 10 m, 2 MA |
| FuZE-3, 0.30 | 10 µs | 2.04 (+100) / 0.62 (−77) | 1.72 (+100) / 0.86 (−34), 10 m, 4 MA | 0 | 0 |
| FuZE-3, 0.30 | 30 µs | 2.31 (+100) / 0.67 (−55) | 1.94 (+100) / 1.16 (+26), 10 m, 4 MA | 0 | 0 |
| FuZE-3, 0.13 | 10 µs | 2.39 (+100) / 0.83 (−27) | 1.92 (+100) / 1.66 (+111), 5 m, 8 MA | 0 | 3 / 3.00 / 1.28 (+36), 10 m, 2 MA |
| FuZE-3, 0.13 | 30 µs | 2.58 (+100) / 0.82 (−26) | 2.16 (+100) / 1.89 (+99), 6 m, 3 MA | 0 | 15 / 3.08 / 1.69 (+74), 10 m, 2 MA |
| 2024 measured, 4.0 | 10 µs | 0.27 (−3459) / 0.16 (−4700) | no better | 0 | 0 |
| 2024 measured, 4.0 | 30 µs | 0.29 (−6134) / 0.19 (−7806) | no better | 0 | 0 |
| $K$ = 1, 220 km/s | 10 µs | 1.65 (+100) / 0.38 (−197) | same | 0 | 0 |
| $K$ = 1, 220 km/s | 30 µs | 2.03 (+100) / 0.55 (−90) | same | 0 | 0 |
| anchor, 220 km/s | 10 µs | 2.76 (+100) / 0.87 (−20) | 2.28 (+100) / 1.32 (+44), 3 m, 8 MA | 0 | 36 / 3.27 / 1.31 (+34), 3 m, 8 MA |
| anchor, 220 km/s | 30 µs | 2.89 (+100) / 1.22 (+24) | 2.57 (+100) / 1.65 (+72), 5 m, 8 MA | 0 | 69 / 3.52 / 1.64 (+61), 5 m, 8 MA |

In the last column the adverse corner keeps the 0.5 driver; only the nominal design is given the 0.9 driver and $r$ = 0.9. All the passing designs use 20 µs switching.

What this says:

- **At the lab's conventions no design on any adiabat reaches nominal 3.** The best is 2.89 (+100), on the anchor adiabat with the absolute 220 km/s end flow and a 30 µs flat top. Its adverse value is 1.22 (+24), so that one design misses the gate only on the nominal side, by 0.11.
- **Adverse above 1 is easy on the low adiabats, but it costs nominal.** The adverse-best designs are large, slow machines (3-8 MA, 0.2-0.8 Hz) at nominal 1.7-2.6. No design at lab conventions has both.
- **Both gate numbers together need a 0.9 driver and $r$ 0.9 on a low adiabat.** That holds for the anchor and FuZE-3 at $5\times10^{24}$ m⁻³ (10 m, 2 MA, 20 µs switching: 3.00 / 1.28 at a 10 µs flat top, 3.08 / 1.69 at 30 µs). It never holds on the $K$ = 1 floor, the FuZE-3 $3\times10^{24}$ state or the 2024 state. A 0.9 wall-plug pulsed driver and 90 % recovery of the column's magnetic energy are both outside what the lab assumes for any concept, so I do not count these.

### 5.4 Where the adiabat has to be

`results/kscan.csv`, 0.51 $v_A$, $r=0.8$, flat top up to 15 µs:

| $K$ | 0.10 | 0.20 | 0.30 | 0.50 | 0.70 | 1.0 | 1.5 | 2.0 | 4.0 |
|---|---|---|---|---|---|---|---|---|---|
| plant $Q_{eng}$, nominal | 2.52 | 2.29 | 2.15 | 1.83 | 1.44 | 0.91 | 0.58 | 0.45 | 0.28 |
| net MWe, nominal | +100 | +100 | +100 | +100 | +100 | −222 | −1056 | −1415 | −4128 |
| plant $Q_{eng}$, adverse | 0.80 | 0.75 | 0.64 | 0.54 | 0.39 | 0.30 | 0.24 | 0.20 | 0.17 |
| net MWe, adverse | −30 | −43 | −67 | −115 | −243 | −2349 | −2467 | −2493 | −5477 |

Plant break-even needs $K\le0.94$. Pulse break-even needs $K\le1.56$. FuZE's 1-2 keV plasmas sit at 1.3-4.0. Lowering $K$ further does not reach 3: the curve flattens because end loss, house loads and the driver take over.

### 5.5 If FuZE-3's adiabat is taken to 48 keV

| $K$ | flat top, switching | pulse $Q$ | plant nominal (net MWe) | adverse (net MWe) |
|---|---|---|---|---|
| 0.30 | 1 µs, 2 µs | 1.06 | 0.53 (−65) | 0.20 |
| 0.30 | 10 µs, 10 µs | 2.87 | 1.99 (+100) | 0.56 (−97) |
| 0.13 | 1 µs, 2 µs | 1.84 | 1.33 (+39) | 0.37 |
| 0.13 | 10 µs, 10 µs | 4.15 | 2.31 (+100) | 0.79 (−37) |

Held for the microsecond it was measured, FuZE-3's state sits near break-even. Held for ten it gives about 2, still short of the gate.

### 5.6 End loss and flow

500,000 mph is 224 km/s[^fuze3b]. That is 0.51 $v_A$ for deuterium at 1 keV, which is where the 0.51 comes from. FuZE-Q's published state was 20 eV[^kube], where the same flow is well above $v_A$, so 0.51 is a convention and not a measurement.

| end flow ($v_A$) | $K$ = 1: pulse $Q$, plant (net MWe) | anchor: pulse $Q$, plant (net MWe), adverse (net MWe) |
|---|---|---|
| 0.20 | 1.36, 1.04 (+14) | 3.85, 2.40 (+100), 0.73 (−41) |
| 0.51 | 1.14, 0.70 (−153) | 3.43, 2.18 (+100), 0.65 (−66) |
| 0.75 | 1.00, 0.57 (−302) | 3.15, 1.93 (+100), 0.59 (−101) |
| 1.00 | 0.87, 0.46 (−506) | 2.80, 1.73 (+100), 0.53 (−116) |

The 220 km/s case is the kindest to $K=1$ but contradicts the concept. At 48 keV $v_A$ is 2712 km/s, so 220 km/s is 0.081 $v_A$ along the axis, and the measured edge-to-centre difference (200,000 mph, 89 km/s) is 0.033 $v_A$. The linear shear criterion used in round 2 asks for at least 0.1 $v_A$ across the radius for the longest unstable wavelengths, and more for short ones [A].

Same absolute 220 km/s end flow for each measured state (`results/states.json`, `v220_by_K`; flat top 3-10 µs, switching 2-10 µs, $r=0.8$):

| $K$ | best pulse $Q$ (where) | plant nominal (net MWe) | adverse (net MWe) |
|---|---|---|---|
| 1 (FuZE floor) | 1.55 (4 m, 6 MA) | 1.31 (+100) | 0.30 (−409) |
| 1.58 (FuZE 2019, 1 keV) | 1.17 (6 m, 4 MA) | 0.85 (−70) | 0.20 (−659) |
| 2.53 (FuZE 2024, $10^{23}$) | 0.95 (8 m, 3 MA) | 0.55 (−143) | 0.13 (−478) |
| 3.17 (FuZE 2019, 2 keV) | 0.88 (8 m, 3 MA) | 0.44 (−169) | 0.11 (−467) |
| 4.02 (FuZE 2024 yield state) | 0.82 (10 m, 2 MA) | 0.35 (−189) | 0.10 (−455) |

Flow over the Bennett Alfvén speed of the D-T column (`flow_shear`):

| $T$ (keV) | $v_A$ (km/s) | 220 km/s over $v_A$ | 89 km/s edge-centre shear over $v_A$ |
|---|---|---|---|
| 1.5 | 479 | 0.459 | 0.186 |
| 12 | 1356 | 0.162 | 0.066 |
| 32 | 2215 | 0.099 | 0.040 |
| 48 | 2712 | 0.081 | 0.033 |

With an absolute 220 km/s, the FuZE 2019 state at 1 keV ($K$ = 1.58) reaches pulse $Q$ 1.17. No measured state reaches plant break-even (best 0.85, −70 MWe). The measured 89 km/s shear falls below the 0.1 $v_A$ criterion above about 5 keV, since $v_A\propto\sqrt{T}$ and $0.1\,v_A=89$ km/s at $T\approx1.5\,(890/479)^2\approx5$ keV [N]. Holding the flow absolute while the column heats 30-fold is therefore the optimistic reading, not the conservative one.

### 5.7 Alpha deposition

At the $K=1$ optimum (10 m, 2 MA) only 20 % of alpha energy stays in the column, because the plasma is thin. Round 2's 72 % at 5 m was for the anchor density. The anchor optimum (2 m, 6 MA) keeps 72 %.

### 5.8 Electrode erosion

Measured graphite erosion is 0.01-0.1 mg per coulomb[^zaphd]. At the two best points:

| | $K$ = 1 (10 m, 2 MA) | anchor (2 m, 6 MA) |
|---|---|---|
| charge per pulse | 39 C | 117 C |
| carbon lost per pulse | 0.39-3.9 mg | 1.2-11.7 mg |
| carbon atoms per fuel ion if all of it enters | 0.15-1.5 | 0.25-2.5 |
| pulse $Q$ at carbon fraction 0 / 0.01 / 0.1 / 0.3 | 1.14 / 1.10 / 0.88 / 0.68 | 3.43 / 3.42 / 1.84 / 0.89 |

So the column can tolerate about 1 % of fuel ions as carbon. At the high erosion figure, that means keeping more than 99 % of the eroded carbon out of the plasma. The measurement was at far lower charge per pulse than this, and melting is not included. At the anchor plant's rates the electrode loses roughly 50-540 kg of carbon a year at full availability (1.2-11.7 mg at 0.54 Hz gives 20-200 kg; the faster 1.4 Hz plant point scales up from there).

### 5.9 Yield and blanket

- Yield at 30 % of the Bennett-ideal rate: pulse $Q$ 0.75 ($K$ = 1) and 1.90 (anchor). At 10 %: 0.69 and 0.94.
- Blanket energy multiplier 1.0 / 1.15 / 1.41: plant $Q_{eng}$ 0.64 / 0.70 / 0.79 ($K$ = 1) and 2.04 / 2.18 / 2.38 (anchor). The anchor's adverse value stays at or below 0.72. No verdict moves.

## 6. Does a garage-scale D-D shot decide this?

**It can measure $K$. It cannot settle the question.**

- **What works:** $K=T/(\pi n)^{2/3}$ needs only local density and temperature. Interferometry plus Thomson scattering or spectroscopy gives it, with no radius needed. The error is $\delta K/K\approx\delta T/T+\tfrac23\,\delta n/n$, so 20 % on each gives about 33 % at worst. That is enough to tell 0.2 from 1 from 4.
- **What does not work:** neutron yield alone. At fixed current and temperature it goes as $K^{-3/2}$ but as about $T^{7.7}$ at 0.5 keV, so a small temperature error hides a large change in $K$.
- **Scale:** FuZE drove 200 kA from a 180 kJ bank[^fuze370]. Scaled with the square root of energy, 50 kJ gives about 105 kA and 10 kJ about 47 kA [N].

For a 30 cm column at 105 kA and 0.5 keV (`results/states.json`):

| adiabat | radius | density | D-D neutrons |
|---|---|---|---|
| $K$ = 1 | 3.8 mm | $7.8\times10^{22}$ m⁻³ | $4.7\times10^4$ per µs |
| anchor | 1.1 mm | $8.4\times10^{23}$ m⁻³ | $5.1\times10^5$ per µs |
| 2024 state | 10.7 mm | $9.6\times10^{21}$ m⁻³ | $5.9\times10^3$ per µs |

At 0.2 keV the yield drops to about 1-120 neutrons per µs, too few to use.

What decides the verdict is whether $K$ stays below about 0.9 for 10 µs or more, at megaampere current and tens of keV. FuZE-3 has already shown low $K$ for a microsecond. A small shot could usefully test whether $K$ drifts upward during a 10 µs flat top, but a good result at 100 kA would not prove it at 3 MA.

## 7. Limits of the model

- **0-D:** one temperature, uniform column, fixed line density. There is no stability calculation. The verdict assumes the flow works.
- **The floor is an input.** Nothing here predicts $K$; the model only says what each value is worth.
- **The heater is free of engineering.** The $K=1$ point needs 12 MJ per pulse delivered into a 0.24 mm column, and no device does that. Charging it at wall-plug 0.5 is generous.
- **Flat tops past 15 µs and currents past 0.5 MA are extrapolation** for this device family.
- **Not in the ledger:** electrode melting, liquid-metal pumping, bank lifetime (round-2 cost-scaling put that at about $10^9$ shots).
- **Grid edges:** the best points sit at the 48 keV and long-pulse edges. `src/edge.py` pushes to 96 keV, 30 µs, 8 MA and 12 m: 1.58 ($K$ = 1), 4.64 (anchor), 0.67 (2024 state). No verdict moves at fixed flat top.

## 8. What would change this verdict

1. **Towards killed:** a published FuZE-3 current, radius and time history showing $K$ climbing above about 0.9 within a few microseconds, or above 1.6 at any time when hot.
2. **Towards promoted:** $K\le0.3$ held for 10 µs or more at 1 MA or more. Even then nominal $Q_{eng}$ is about 2-2.9 at the lab's conventions, so reaching the gate also needs a driver near 0.9 wall-plug and $r$ near 0.9 (or a hot-plasma end flow no faster than about 220 km/s on the anchor adiabat, which comes within 0.11 of nominal 3).
3. **Either way:** the axial flow speed measured in a hot (above 1 keV) pinch, since 0.2-1.0 $v_A$ moves the anchor plant from 2.40 to 1.73.
4. **Next calculation:** a 2-D extended-MHD run of one FuZE-3-like pulse with the measured flow, to see whether the adiabat holds as current rises from 0.3 to 3 MA.

## 9. Files and rerun

`bash run.sh` runs every step and writes `results/`. It needs Python 3 with numpy and scipy, nothing else. It uses `.envs/sys/bin/python` from the repo root if present; set `PY=` for another interpreter. To build one:

```
python3 -m venv sfs && sfs/bin/pip install numpy scipy
PY="$PWD/sfs/bin/python" bash run.sh
```

| script | writes |
|---|---|
| `src/bench.py` | `bench.json`, `traj_fuze_like.csv` |
| `src/scan.py`, `src/analyze.py` | `scan_summary.json`, `best_by_ell.csv` (the 20 MB per-run table stays in scratch) |
| `src/layers.py` | `layers.json`, `plant.csv` (erosion, yield, plant ledger at the pulse-best points) |
| `src/edge.py` | `edge_probe.json` |
| `src/kscan.py`, `src/taus.py`, `src/durations.py` | `kscan.*`, `taus.*`, `durations.*` |
| `src/states.py` | `states.json`, `states.csv` (measured shots, flow, blanket, FuZE-3, garage shot, favourable corner) |
| `src/advbest.py` | `advbest.json`, `advbest.csv` (nominal-best and adverse-best designs, gate count, per adiabat) |
| `src/crosscheck.py` | `crosscheck.json` (round-2 second-revision points 1.215 and 1.83) |

`plant.csv` gives lower plant values than section 5.3 because it takes the pulse-best point, not the plant-best one: 0.70 (−153), 1.97 (+100) and 0.04 (−17).

[^levitt]: B. Levitt et al., Phys. Rev. Lett. 132, 155101 (2024), accepted manuscript, https://link.aps.org/accepted/10.1103/PhysRevLett.132.155101. 250 kA, 1.5 keV, $5\times10^{16}$ cm⁻³, radii 3-10 mm with a fit near 6 mm, pinch life 1-10 µs, measured about $3\times10^7$ n/µs.
[^zhang]: Y. Zhang et al., "Sustained neutron production from a sheared-flow stabilized Z pinch", PRL 122, 135001 (2019), https://arxiv.org/pdf/1806.05894. Radius about 0.3 cm (half width at half maximum), peak density about $1.1\times10^{17}$ cm⁻³, 1-2 keV ions, about 16 µs quiescent, 5 µs of neutrons.
[^goyon]: C. Goyon et al. (2024), OSTI 2337575, https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch. Read as a search abstract only, so its numbers are unconfirmed here.
[^kube]: FuZE-Q flow measurement abstract, DOI 10.1063/5.0352311, https://www.citedrive.com/en/discovery/measurement-of-sheared-flow-coincident-with-a-stable-long-lived-plasma-in-the-fuze-q-z-pinch-device/. 50 km/s on axis to nearly 200 km/s at 1 cm, $8\times10^{22}$ m⁻³, 20 eV.
[^fuze3a]: Zap Energy release, https://www.eurekalert.org/news-releases/1106155. Electron pressure up to 830 MPa, density $3\text{-}5\times10^{24}$ m⁻³, electron temperature above 1 keV, about one microsecond. A later 2.4 GPa peak: https://www.ans.org/news/article-8636/zap-reaches-doe-milestones-for-plasma-pressure-and-stability/.
[^fuze3b]: Zap Energy release, https://www.eurekalert.org/news-releases/1154124. Flow approaching 500,000 mph, edge more than 200,000 mph faster than the centre, stable more than 15 µs; FuZE-3 density about 20 times the earlier FuZE record.
[^fuze370]: arXiv:2408.05171, https://arxiv.org/abs/2408.05171. 200 kA from a 180 kJ bank.
[^zaphd]: ZaP-HD plasma-electrode study, arXiv:2511.00354, https://arxiv.org/abs/2511.00354. Graphite erosion 0.01-0.1 mg/C.
[^shumlak]: U. Shumlak et al., IAEA FEC 2020 poster P4-952, https://conferences.iaea.org/event/214/contributions/17405/attachments/10483/15006/iaea2020_shumlak_poster_P4-952.pdf. Read in round 2, not reopened here. 2 MA, 32 keV, 120 µm.
