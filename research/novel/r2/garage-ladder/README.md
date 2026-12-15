# Garage ladder: a D-D-only demonstrator ladder ranked by information per dollar

Round 2, track `garage-ladder`. **D-D only. No tritium on any rung, ever.**

This version answers the independent review in `REVIEW.md`. The section "Response to review" near the end lists each issue and what changed. The main change is that the pulsed rungs now pay for a switch that can carry their real current, which is 115-300 kA rather than 100 kA. That roughly halves the bits per dollar of the recommended ladder, but it flips no verdict.

## Verdict

Every number in this section is written by `run.sh` into `results/`.

How to read the table:
- "Promoted" means "build this next". "Survives" means "worth doing, not first". "Killed" means "not worth the money for what it teaches".
- $Q_{eng}$ is electrical-in to electrical-out for the rung as a fusion device. Every rung sits $10^{-16}$ to $10^{-7}$ below breakeven, so $Q_{eng}$ does not separate them.
- What separates the rungs is the information they return about a round-1 reactor family, per CAD spent.
- Ranks are quoted on four cost bases. "Alone" means the rung pays for any shared pulsed hardware it needs. "Ladder" means it pays only for what earlier rungs have not bought. Each of these is computed under two switch allocations: "need" and "R4 pays". The section "Costs" defines both allocations.

| Rung | What it is | Verdict | $Q_{eng}$ (lo / nom / hi), conditions | Decisive numbers | Weakest input |
|---|---|---|---|---|---|
| **R2** | Ring-back of the 195 µF bank into a 100 nH dummy load. No gas, no neutrons. | **promoted**, as R4's commissioning step | No fusion. The figure of merit is the recovered-energy fraction $E_{ret}=k^2$: 0.50 at 5 mΩ and 0.24 at 10 mΩ, at 100 nH [N]. | Round-1 #1 needs $E_{ret}\ge0.6$, so the loop needs $R\le3.67$ mΩ. The prior spans $k$ 0.12-0.81. 50 shots give 4.69 bits, valued at commissioning weight 0.5 (scanned 0.3-1.0). At the FLASH gap's 5 kV minimum, the switch carries 115-200 kA, which needs 2-3 gaps. Cost: CAD 12.0-21.5k, carrying the whole pulsed platform. Alternatively, one gap with a ≥442 nH dummy costs CAD 9.4-14.8k and gives 4.17 bits. Score 0.15-0.18 bits/kCAD, rank 5-7. A reversal-rating gate applies before the first shot. Not a CNSC device. | Total loop resistance: spark-gap arc plus capacitor ESR, prior 3-25 mΩ [A]. Also the CFO 32349 reversal rating, which the vendor does not state. |
| **R4** | Sheared-flow-stabilised (SFS) Z-pinch at 100-150 kA pinch current on the same bank. He first, then H2, then D2. | **promoted** | $5.3\times10^{-16}$ / $4.1\times10^{-12}$ / $8.4\times10^{-11}$ at 2.4-14 kJ per shot [N]. | Yield at a 100 kA pinch is 22 to $2.8\times10^5$ n/shot, a prior 4.09 decades wide with FuZE anchored at 336 or 370 kA. That gives 3.61 yield bits plus 1 stability bit. The switch must carry 125-300 kA, so 2-4 FLASH gaps in parallel. Score by basis: ladder (need) 1.26 bits/kCAD, rank 2 behind R0's 1.29, rank 1 in 50% of 486 scan points, top 3 in all of them. Ladder (R4 pays) 0.58, rank 3, top 3 in 74%. Alone 0.23, rank 4, never rank 1. 30 shots at each of 100 and 150 kA fix the exponent to $\sigma_n=0.48$. | Whether a sheared-flow-stable column forms at 100 kA at all, and the exponent 4.1-4.9 taken from FuZE [X]. Also current sharing between parallel gaps, taken as 30% imbalance [A]. |
| **R0** | He-3 counter calibration and n/J on the lab's existing fusor. | **survives** (do first) | $2.4\times10^{-12}$ / $5.3\times10^{-11}$ / $1.2\times10^{-9}$ at $10^4$-$10^6$ n/s, 400-800 W [N]. | CAD 0.4-0.9k. 1.29 weighted bits/kCAD, rank 1 on every basis at nominal weights. Alone, it is rank 1 in 88% of scan points and top 3 in all of them. 10% statistics take 10.5 s at $10^5$ n/s and 0.5 m. | The fusor yield envelope $10^4$-$10^6$ n/s is a planning range [M/X], not yet measured. |
| **R1** | Beam-target: D+ onto a Ti or Pd foil on the fusor's HV. | **survives** | $1.3\times10^{-11}$ / $8.0\times10^{-10}$ / $1.2\times10^{-9}$ at 40 kV / 10 mA (400 W), capped at $10^6$ n/s [N]. | The prior spans 4.7 decades in total, 3.16 decades p10-p90. Against the measured HFNG output, the model is 1.3-3.8x high if the 3e8 n/s came from one 3.7 mA source, and 2.6-7.6x high if it came from both. 3.24 bits. CAD 1.2-2.3k. 0.60 bits/kCAD, rank 2-3. | Target deuterium loading and the D+ fraction of the beam. |
| **R3b** | Long-anode plasma focus (DPF) on the shared bank, 3.5 kJ. | **survives** (optional add-on) | $6.5\times10^{-11}$ / $1.9\times10^{-9}$ / $5.3\times10^{-8}$ at 3.51 kJ [N]. | $1.2\times10^6$ to $3.9\times10^8$ n/shot. The switch carries 175-274 kA, which needs 3-4 gaps. Marginal cost on the ladder is CAD 2.7-3.5k, including at most one extra gap: 0.29 bits/kCAD, rank 5. Alone it costs CAD 16.1-28.1k. In the high case it adds 150 µSv to the campaign dose at 3 m. | The yield scaling law. On PF-400J the $E^2$ law is 1.48x high and the $I^{3.3}$ law is 8.3x high. |
| **R3a** | Replica of the 315 J PF-400J. | **killed** | $1.0\times10^{-10}$ / $3.4\times10^{-10}$ / $1.0\times10^{-9}$ at 315 J [N]. | It replicates a published device, so the prior is only 0.60 decades wide and it returns 0.84 bits. Alone it costs CAD 13.8-20.4k, including a second gap for its 71-118 kA. Last in 98% of scan points on the alone basis. | Detector timing value, weight $w_{cal}$ [A]. |
| **Orbitron** | Electrostatic (IEC) orbitron variant of the fusor. | **killed** | Same as R0 [A]. | Same information as R0 at CAD 0.45-1.4k. Training weight only, because the IEC family was killed in round 1. | Relevance weight $w_{tr}$ [A]. |
| **R5** | NdFeB ring centrifugal mirror. | **killed** | 0. At 0.5 keV, $\sigma_{DD}=5.6\times10^{-42}$ cm², against $2.7\times10^{-27}$ at 20 keV. | Best $\text{gap}/\rho_i$ is 2.78 for H and 1.97 for D, against the 3-10 needed. Ions are unmagnetised in every one of the 11 null-free designs, so the rung gives no information on centrifugal confinement. | Magnetisation criterion $\text{gap}/\rho_i\ge3$-10 [A]. |

### Recommended ladder

Build in the order **R0, then R1, then R2, then R4 (He, H2, then D2)**.
- Marginal cost on top of the existing fusor and demo chamber: **CAD 15.3-32.6k** [N]. That includes 2-4 FLASH gaps in parallel, and it is the same under both switch allocations.
- That is 8.70 weighted bits, or 0.39 bits/kCAD.

**R2 + R4 together are round-1 family #1's own garage test.**
- Round 1 estimated CAD 8-14k for that test.[^r1]
- Here, with opened prices and a switch that carries the current, it costs **CAD 13.7-29.4k**.
- It answers both halves of #1's decisive question:
  - recovery fraction against loop resistance (R2);
  - column stability and yield during current ramp-down (R4).

**Two gates before the first R2 shot.**
1. **The capacitor's reversal rating.** Measure it or get it from the vendor. The vendor page states none. The ladder rings the bank to at most 7.3 kV reverse, which is 33% of the 22 kV nameplate.
2. **A hard limit on the bank charge.** The ladder uses at most 12.0 kV and 14.1 kJ, which is 30% of the 47 kJ nameplate. The limit is a hard cap on the charger's program input, plus an overvoltage comparator that trips the dump relay. It is costed in `bom/group_bank_195uF.csv`.

**Neutron dose**, recommended ladder, at the 3 m operator line, bare (no HDPE):
- 16.6 µSv for the nominal campaign;
- 111 µSv in the high-source, long-campaign case;
- 2.1% and 13.9% respectively of the lab's 800 µSv/y stop level.

**CNSC.** Every rung that makes D-D neutrons falls under the Nuclear Safety and Control Act. The Act has no de minimis yield threshold, so these rungs need the CNSC's written answer before the first D2 shot. R2, R5, and R4 shots in He are outside the Act.

## What each rung measures and why it matters

The round-1 summary names family #1, a long-column SFS Z-pinch with field recovery, as the top concept. Its decisive question, quoted from round 1:

> "Is a recovery fraction r≥0.6 reachable at 0.24-7 MV while the column stays stable during current ramp-down?"

Its garage test, also quoted from round 1:

> "5-10 kJ ring-back bank on a small gas-puff pinch, CAD 8-14k".[^r1]

R2 and R4 are that test, split so each half is measured cleanly.

**R0: fusor calibration.** Every later neutron number is $S=C/(\varepsilon t)$, with detector efficiency $\varepsilon=\kappa/4\pi d^2$.
- R0 fixes $\kappa$ (effective area, nominally 3 cm², scanned 1-10 [A]) against bubble detectors.
- It also fixes the fusor's own n/J.
- It is the absolute scale for every other rung.
- It builds on `fusor/`, which already has a He-3 counter, and adds only a fixed HDPE moderator geometry and a bubble-detector pair.

**R1: beam-target.** It tests the thick-target yield model:

$$Y_{thick}(E_0)=f_D\int_0^{E_0}\frac{\sigma_{DD}(E)}{\varepsilon(E)}\,dE,$$

with stopping $\varepsilon(E)$ from NIST PSTAR, applied to deuterons by velocity scaling. Beam-driven and hot-ion reactor families rely on this model. The prior is wide: 4.7 decades in total over loading fraction, molecular-ion fraction and voltage, or 3.16 decades p10-p90. So one measurement returns 3.2 bits.

**R2: ring-back (recovery fraction).** For a series RLC ringing through a closed switch, the voltage reversal ratio and the recovered energy fraction are

$$k=\exp\!\left(-\frac{\pi\zeta}{\sqrt{1-\zeta^2}}\right),\qquad \zeta=\frac{R}{2Z_0},\quad Z_0=\sqrt{L/C},\qquad E_{ret}=k^2 .$$

At $C$ = 195 µF and $L$ = 100 nH, $Z_0$ = 22.6 mΩ. A garage bank's recovery fraction is therefore set by about 3-25 mΩ of switch arc and ESR, not by any plasma physics.
- Inverting for round 1's $r\ge0.6$ gives $R\le3.67$ mΩ.
- Inverting for $k\ge0.8$ gives $R\le3.21$ mΩ.
- (`results/pinch.json`, key `r2.R_max_mohm_for_E_return`.)

**What R2 is worth.** R2 measures the loop resistance of *this* bank, gap and bus. A reactor-scale recovery circuit has a different switch, bus and ESR. So R2 is valued at a commissioning weight, 0.5 nominal and scanned 0.3-1.0, not at the gate weight 1 that R4's physics question gets. R2 is promoted because R4 cannot fire without it: the same bank and switch are R4's driver.

**The switch for R2.** The FLASH gap's minimum operating voltage is 5 kV. At 5 kV into 100 nH, the switch carries 115-200 kA (`results/switch.json`). That needs 2-3 FLASH gaps rated 100 kA each, including a 30% current-sharing margin [A]. Two other ways to stay on one gap:
- charge to 2.5-4.35 kV, which is below the gap's 5 kV minimum and invites prefire and jitter;
- ring a ≥442 nH dummy at 5 kV. That keeps one gap, but it measures $k$ on a different $Z_0$. The $k$ prior becomes 0.43-0.91, the bits drop to 4.17, and R4 then has to buy all the extra gaps. This is the "R4 pays" allocation.

**R4: SFS micro-pinch.** Yield is modelled as $Y=Y_0(I_p/I_0)^n$, anchored at FuZE: $Y_0=4\times10^7$ at 100% D.[^fuze] The paper's abstract gives 370 kA as the average plasma current, and its body gives 336 kA as the mean over 433 discharges [M]. Both anchors are scanned, with 336 kA nominal. The 336 kA anchor raises $Y$(100 kA) by 1.48-1.60x. The exponent $n$ is 4.1-4.9 from the round-1 critique [X]. Pure Bennett scalings of 9.4 and 11 are also scanned.
- At a 100 kA pinch this gives 22 to $2.8\times10^5$ n/shot. That prior is 4.09 decades wide, and the measurement is cheap.
- The bits are computed at fixed 100 kA. Current is read on every shot, so it adds no uncertainty. Spread over 100-150 kA the prior would be 4.81 decades, which overstates the bits.
- With a 0.5-0.8 pinch-current fraction, the bank and switch carry 125-300 kA. That takes 5.0-12.0 kV. One low-current point was floored to the gap's 5 kV minimum by adding series inductance.
- If the load shorts at the breech, the fault current reaches 424 kA. That is 1.06x the rating per gap with 4 gaps. It is reported but not costed (see open questions).
- He and H2 shots test column stability under ramp-down before any licence is needed. This is the "stays stable" half of the decisive question, valued at 1 bit [A].
- The stability shots use B-dot probes for m = 0 and m = 1 modes, and Rogowski current.
- Natural D in H2 gives at most 0.036 n/shot.

**R3a, R3b: plasma focus.** A DPF calibrates pulsed neutron counting on a device class with published yields. It also feeds the separate focus-jets-ct track.
- R3a copies PF-400J, so there is almost nothing to learn from it: the prior is 0.60 decades wide. Its own small bank carries 71-118 kA, so it needs 2 gaps.
- R3b uses the 195 µF bank with a long anode, at 3.5 kJ and 131-194 kA pinch current. The switch carries 175-274 kA, so it needs 3-4 gaps. Its prior is 2.5 decades. On top of R4's gaps it costs the head plus at most one extra gap.

**Orbitron.** It measures what R0 measures, on an IEC geometry that round 1 killed.

**R5: NdFeB centrifugal mirror.**
- With bare axially magnetised rings, the bore field comes only from the ring ends and reverses beyond each ring.
- Only axial ring gaps of 4-21 mm (one ring per stack) avoid an axial null.
- The mid-plane field reaches at most 0.205 T.
- The best of the 11 valid designs (no null, mirror ratio 2-6) has a 13 mm axial ring gap and 0.087 T. At the critical-ionisation-velocity speed it reaches $\text{gap}/\rho_i$ = 2.78 for H. Here "gap" is the 17 mm radial electrode gap, not the axial ring gap.
- The rung can measure the critical-ionisation-velocity (CIV) voltage clamp (7.9-178 V), but nothing about centrifugal confinement.

## Method

The code is in `src/`. Each module writes its own results files.

| Module | Does | Output |
|---|---|---|
| `ddphys.py` | Bosch-Hale $\sigma_{DD}$, PSTAR stopping, thick-target yield, HFNG benchmark (one and two sources), R1 prediction | `ddphys.json`, `thick_target_yield.csv`, `hfng_benchmark.csv`, `r1_target_diode_prediction.csv` |
| `pinch.py` | RLC ring-back; Lee-type axial snowplow (phase 1); PF-400J benchmark; R3a, R3b, R4 yields; bank voltage with the 5 kV floor; exponent precision | `pinch.json`, `r2_ringback.csv`, `r3_*.csv`, `r4_*.csv` |
| `switch.py` | Switch current, gap count, fault current, gap wear and capacitor reversal per pulsed rung; extra-gap allocation | `switch.json`, `switch_points.csv` |
| `mirror.py` | Analytic on-axis field of axially magnetised NdFeB rings; null-free window; CIV clamp; $\text{gap}/\rho_i$ | `mirror.json`, `r5_*.csv` |
| `shield_openmc.py` | OpenMC fixed source: 2.45 MeV isotropic point, HDPE slab 0-30 cm, ICRP-116 AP neutron and photon dose at 3 m | `shield_openmc.json` |
| `rungs.py` | Source terms (lo/nom/hi) and campaign plans per rung | (in memory) |
| `counting.py` | Counts, time or shots to detection and to 10%, detector distance for pulsed rungs | `counting.json`, `counting.csv`, `isotropy_shots.csv` |
| `dose.py` | Campaign dose at 3 m, HDPE needed, neighbour distance | `dose.json`, `dose_campaigns.csv` |
| `cnsc.py` | Rung-by-rung licensing reading, with verbatim clauses | `cnsc.json`, `cnsc_by_rung.csv` |
| `bom.py` | Costs from `bom/*.csv` plus the extra gaps from `switch.json`: own, alone on the existing lab, ladder marginal, standalone, under both allocations | `bom.json`, `bom_totals.csv`, `bom_all_rows.csv` |
| `rank.py` | Information per dollar, stability scan, packages, $Q$ by rung | `rank.json`, `rank_*.csv`, `q_by_rung.csv` |
| `main.py` | Runs all of the above in order | `summary.json` |

**Information.** For each rung, the measured quantity has a model prior width $W_{prior}$: p10-p90 where a distribution exists, otherwise the full range. The width after the planned campaign is $W_{post}$, set by counting statistics, shot-to-shot scatter and systematics. Then

$$\text{bits}=\log_2\frac{W_{prior}}{W_{post}},\qquad \text{value}=\frac{w\cdot\text{bits}}{\sqrt{c_{lo}c_{hi}}/1000}\ \ [\text{bits/kCAD}].$$

The relevance weight $w$ is:
- 1 for a **gate**, a rung that bears directly on a round-1 family's decisive physics question (R4);
- $w_{com}$ = 0.5 (scanned 0.3-1.0) for **commissioning**, a rung that measures this lab's hardware on the way to a gate (R2);
- $w_{cal}$ = 0.3 (scanned 0.1-0.5) for **calibration** rungs (R0, R1, R3a, R3b);
- $w_{tr}$ = 0.1 (scanned 0.03-0.2) for **training** rungs (Orbitron, R5).

Pulsed shot scatter is $\sigma_{\ln}$ = 0.75 [A]. Ring-back has 2% per-shot scatter and 0.5-3% systematic error [A]. Neutron systematics are 15-50% [A].

**Stability.** The ranking is recomputed over 486 points: 3 neutron-systematic values × 3 ring-back-systematic values × 3 $w_{com}$ × 3 $w_{cal}$ × 3 $w_{tr}$ × 2 cost ends (lo, hi). This is done separately on each of the four cost bases.

**Costs.** Each rung is costed on three bases:
- *Alone on the existing lab*: the fusor and demo chamber are assumed to exist, and the rung pays for any shared pulsed hardware it needs, including enough gaps for its own current.
- *Ladder marginal*: in the ladder order, each rung pays only for what earlier rungs have not bought.
- *Standalone from nothing*.

**Switch allocation.** The pulsed platform carries one FLASH gap. Extra gaps cost CAD 2,671-3,321 each: the gap is CAD 2,421, and the trigger fan-out per gap is CAD 250-900 [A]. Gap counts come from `switch.py`:
- $N_{lo}$ = ceil($I$ at the favourable end of the envelope / 100 kA);
- $N_{hi}$ = ceil(1.3 × $I_{max}$ / 100 kA), where 1.3 is the current-sharing margin [A].

Two allocations are costed:
- **need**: each rung buys the gaps its own envelope needs. R2 needs 1-2 extra gaps, then R4 0-1 more on the ladder.
- **R4 pays**: R2 stays on one gap with a ≥442 nH dummy, and R4 buys all 1-3 extras.

The ladder total R0+R1+R2+R4 is the same under both allocations. Displayed intervals are sorted, while ladder sums add each rung's cost in the same scenario (`ladder_marginal_cad_by_scenario` in `bom.json`).

**$Q$.**

$$Q_{sci}=\frac{n}{J}\times 7.3\ \text{MeV}\times1.602\times10^{-13}\ \text{J/MeV},\qquad Q_{eng}=Q_{sci}\,\eta_{drv}\,\eta_{th},$$

with $\eta_{drv}$ = 0.5-0.9 and $\eta_{th}$ = 0.33-0.45 [A]. The 7.3 MeV is the D-D energy released per neutron, averaged over both branches and including the secondary reactions of the T and He-3 products. It is an upper bound, because it assumes the products also burn.

**Counting.** Counting uses a moderated He-3 counter.
- Rate: $C=S\kappa/(4\pi d^2)$ plus background $b$ = 0.03 cps (scanned 0.01-0.1) [A].
- Time to 10%: $t=(C+2b)/(0.1\,C)^2$.
- Pulsed rungs: counts per shot are capped at 20 by moving the detector out, to limit pile-up and dead time inside the 1 ms gate [A]. The mean to 10% then needs about $1/0.1^2\times(e^{\sigma_{\ln}^2}-1)$ shots, which is 30-105 for $\sigma_{\ln}$ 0.5-0.75.

**Dose.**
- Dose per source neutron at 3 m comes from OpenMC, behind 0-30 cm of HDPE.
- Campaign dose is $N_{total}\times$ (dose per neutron).
- Campaigns are lo / nom / hi:
  - R0: 10 / 20 / 50 h;
  - R1: 5 / 10 / 30 h;
  - R3a and R3b: 100 / 300 / 1000 shots;
  - R4: 200 / 500 / 1000 shots.
- "nom-nom" means nominal source × nominal campaign. "hi-hi" means high source × long campaign.

## Benchmarks

### 1. Beam-target yield against HFNG (measured) [^hfng]

**Measured [M]:**
- HFNG: D+ on a Ti-coated target, biased to -100 to -120 kV.
- Total output about 3e8 n/s.
- The paper gives 3.7 mA as a Child-Langmuir estimate per ion source (observed limit about 3.5 mA). The generator has two sources, 7.4 mA together. The paper does not say clearly which current produced 3e8 n/s, so both cases are computed.

**Our thick-target model [N]** (`results/hfng_benchmark.csv`, `ddphys.json` key `hfng_benchmark`):

| Quantity | Measured | Model |
|---|---|---|
| Output at 3.7 mA (one source), 100-120 kV | $3\times10^8$ n/s | $4.0\times10^8$ to $1.13\times10^9$ n/s (1.3-3.8x high) |
| Output at 7.4 mA (both sources) | $3\times10^8$ n/s | $7.9\times10^8$ to $2.27\times10^9$ n/s (2.6-7.6x high) |
| Current needed for $3\times10^8$ n/s | ≤ 3.7 or 7.4 mA (extraction) | 0.98-2.80 mA |
| 19-hole / 1-hole flux ratio | 2.21 | 2.64 (linear in current) |

Reading: the model over-predicts by 1.3-7.6x. That is consistent with less than all the extracted current reaching the target as D+ at the target's deuterium loading. The model never under-predicts, because it needs at most 2.8 mA, which is below either extraction current. The error is small against R1's 3.16-decade p10-p90 prior.

PSTAR stopping also corrects round 1: round 1's crude stopping power over-predicted thick-target yield by **4.4x** at 10-30 keV (`ddphys.json`, `r1_crosscheck`).

### 2. Plasma focus circuit and yield against PF-400J (measured) [^pf400j]

| Quantity | Measured [M] | Model [N] |
|---|---|---|
| Peak current | 127 kA | 139 kA short-circuit; 100-124 kA with snowplow ($f_m$ 0.05-0.15) |
| Quarter period $T/4$ | 300 ns | 287 ns |
| Fill pressure | 9 mbar | 7.4 mbar matched to 127 kA (band 6.1-9.1) |
| Neutron yield | $1.06\times10^6$ | $E^2$ law: $1.57\times10^6$ (1.48x); $I^{3.3}$ law: $8.8\times10^6$ (8.3x) |

The $E^2$ law reproduces the measured yield within a factor of 1.5, so R3a and R3b use it for the low end. The spread between the two laws is the R3b prior.

### 3. OpenMC dose transport against the analytic unshielded result

| Quantity | Value |
|---|---|
| Fluence at 3 m, analytic $1/4\pi r^2$ | $8.8419\times10^{-7}$ cm⁻² per n |
| Fluence at 3 m, OpenMC (0 cm HDPE) | $8.8411\times10^{-7}$ cm⁻² per n |
| Ratio | 0.99991 |
| ICRP-116 AP coefficient at 2.45 MeV (ours) | 429.95 pSv cm² |
| $H^*(10)$ used in `fusor/safety.md` | 416 pSv cm² (3% lower; consistent) |

The run used $5\times10^4$ particles × 10 batches, ENDF/B-VIII.0, OpenMC 0.16.0.

## Results

### Costed parts lists (CAD)

Exchange rates: USD 1.4428, GBP 1.8554, as carried in `fusor/BOM.csv` [M via lab file].

**Status of prices.**
- "priced" rows come from pages opened on 2026-12-14. Their URLs are in `bom/*.csv` and `data/sources.csv`.
- "assumption" rows are ranges, marked [A].
- `results/bom_all_rows.csv` has every row.

Shared groups:

| Group | Items (priced) | CAD |
|---|---|---|
| `pulsed_platform` (R2, R3, R4) | UltraVolt 30C24-P125 charger USD 2,246.64; one Hofstra FLASH triggered gap (5-50 kV, 100 kA, 18 nH) USD 1,678; Rigol DHO804 USD 459; trigger, dump/crowbar, collector, Rogowski, divider, enclosure/interlock, 24 V [A] | 8.3-13.3k |
| Extra FLASH gap, per unit, bought by the rungs that need it | Hofstra FLASH USD 1,678, plus trigger fan-out CAD 250-900 [A] | 2.67-3.32k each |
| `bank_195uF` | CFO 32349 capacitor, 195 µF measured, 22 kV, 40 nH, surplus, USD 695; reversal and overcharge gate [A] | 1.05-1.30k |
| `pulsed_detectors` | EPIC 50×50 mm plastic scintillator USD 145; 4× onsemi MICROFJ-60035 SiPM USD 64.45-70.77; bias board [A] | 0.63-0.82k |
| `fusor` | Existing: `fusor/BOM.csv` | 29.2-47.1k (reuse, 0 marginal) |
| `demos_chamber` | Existing: demos #2 chamber | 0.7-1.2k (reuse, 0 marginal) |

Rung totals (`results/bom_totals.csv`, need allocation; the "R4 pays" figures are in brackets where they differ):

| Rung | Gaps needed | Own parts | Alone on the existing lab | Ladder marginal | Standalone from nothing |
|---|---|---|---|---|---|
| R0 | — | 400-900 | 400-900 | 400-900 | 29.6-48.0k |
| R1 | — | 1,160-2,252 (Ti foil GBP 118-146, Pd foil GBP 281) | 1,160-2,252 | 1,160-2,252 | 30.3-49.4k |
| R2 | 2-3 (1 on a ≥442 nH dummy) | 50-200 | 12.0-21.5k (9.4-14.8k) | 12.0-21.5k (9.4-14.8k) | 12.0-21.5k |
| R4 | 2-4 | 1,050-3,800 | 13.7-29.2k | 1.7-7.9k (4.4-14.6k) | 13.7-29.2k |
| R3a | 2 | 2,250-2,970 (CFO 31161 0.7 µF 50 kV, USD 1,400) | 13.8-20.4k | 2.2-3.0k | 13.8-20.4k |
| R3b | 3-4 | 830-2,650 | 16.1-28.1k | 2.7-3.5k | 16.1-28.1k |
| R5 | — | 1,100-3,070 (2× NR023 N42 rings, USD 111 each) | 1.1-3.1k | 1.1-3.1k | 1.8-4.3k |
| Orbitron | — | 450-1,400 | 450-1,400 | 450-1,400 | 29.6-48.5k |
| **Ladder R0+R1+R2+R4** | 2-4 | | | **15.3-32.6k** (both allocations) | |
| Ladder + R3a | | | | 17.5-35.5k | |

Gap wear (`switch.json`), at about 1,500 C per gap between services [M]: an R4 campaign of 200-1000 shots needs 0.05-3.2 gap services, and R2 needs 0.01-0.63.

### Counting statistics

From `results/counting.json`: $\kappa$ = 3 cm², background 0.03 cps.

| Rung | Case | Rate or counts | Distance | To detect | To 10% |
|---|---|---|---|---|---|
| R0 | $10^4$ / $10^5$ / $10^6$ n/s | 0.95 / 9.5 / 95 cps | 0.5 m | 10.5 / 1.0 / 0.1 s | 111 / 10.5 / 1.0 s |
| R1 | p10 $2.8\times10^4$ n/s | 2.7 cps | 0.5 m | 3.7 s | 38 s |
| R3a | all | 20 counts/shot | 0.45-0.89 m | 1 shot | 5 shots (30-105 for the mean with scatter) |
| R3b | lo / nom / hi | 20 counts/shot | 1.2 / 5.1 / 21.6 m | 1 shot | 5 shots (30-105 for the mean) |
| R4 | lo (22 n/shot at 100 kA) | 0.013 counts/shot | 0.2 m | 745 shots | 7,486 shots |
| R4 | nom / hi | 20 counts/shot | 0.35 / 1.32 m | 1 shot | 30-105 shots for the mean |

If R4 sits at its low end, the D2 exponent scan stalls on counting: the mean to 10% then needs up to 23,000 shots (`counting.json`). A null result is still informative. $Y<$ a few n/shot at 100 kA is below even the $n$ = 11 Bennett law, which would mean no hot pinch formed. H2 shots with natural D (≤ 0.036 n/shot) are not detectable at any distance.

Exponent precision from a two-current scan (`r4_exponent_precision.csv`):

$$\sigma_n=\frac{\sqrt{2}\,\sigma_{\ln}/\sqrt{N}}{\ln(I_2/I_1)} .$$

| Scan | $\sigma_n$ |
|---|---|
| 100 vs 150 kA, 30 shots each, $\sigma_{\ln}$ = 0.75 | 0.48 |
| 100 vs 370 kA (needs a bigger bank and switch) | 0.15 |

Ring-back needs no particle counting. With a divider and Rogowski, 50 shots narrow $k$ from the 0.12-0.81 prior (width 0.69) to a width of about 0.027. That is 4.69 bits, or 4.17 bits on the one-gap 442 nH dummy.

### Shielding and dose at the operator line (3 m)

OpenMC dose per source neutron at 3 m (`results/shield_openmc.json`):

| HDPE (cm) | 0 | 5 | 10 | 20 | 30 |
|---|---|---|---|---|---|
| pSv per n (n + γ) | $3.84\times10^{-4}$ | $1.97\times10^{-4}$ | $7.97\times10^{-5}$ | $1.26\times10^{-5}$ | $3.74\times10^{-6}$ |

At 30 cm, 76% of the dose is capture gammas from H(n,γ).

Dose rates for a $10^6$ n/s steady source:
- 1.38 µSv/h at 3 m;
- 138 µSv/h at 30 cm.

The lab's neighbour rule of 0.5 µSv/h is met beyond 4.99 m.

Campaign doses, bare (`results/dose.json`):

| Campaign | nom-nom (µSv) | hi-hi (µSv) | HDPE needed for 800 µSv |
|---|---|---|---|
| R0 | 2.8 | 69 | 0 |
| R1 | 13.8 | 41 | 0 |
| R3b | 2.5 | 150 | 0 |
| R4 | 0.020 | 0.56 | 0 |
| **Recommended ladder R0+R1+R2+R4** | **16.6 (2.1%)** | **111 (13.9%)** | **0** |
| + R3b | 19.1 | 261 (32.6%) | 0 |
| Everything with neutrons | 21.9 | 330 (41.3%) | 0 |

Per shot at 3 m, high case: R3b 0.15 µSv, R4 0.00056 µSv.

None of the rungs needs HDPE to stay under the 800 µSv/y stop level in `fusor/safety.md`. HDPE is still worth having to meet the neighbour rule at steady $10^6$ n/s, and for ALARA.

**Not modelled:** hard X-rays from the pinch and focus rungs (see open questions).

### CNSC licensing threshold (regulator's own text, opened 2026-12-14)

The test in the Act is whether a device is "capable of producing nuclear energy". The Act has no numeric yield or energy threshold.

- **NSCA s.2:**
  > "nuclear energy means any form of energy released in the course of nuclear fission or nuclear fusion or of any other nuclear transmutation"[^nsca]
- **Class II Nuclear Facilities and Prescribed Equipment Regulations, s.1, Class II prescribed equipment (d):**
  > "a particle accelerator that is capable of producing nuclear energy and has a beam energy of less than 50 MeV for beams of particles with a mass equal to or less than 4 atomic mass units"[^sor205]
- **Same regulations, s.10:**
  > "No person shall use Class II prescribed equipment unless (a) it is a certified model; or (b) it is used in accordance with a licence that authorizes its use for development purposes or for scientific research that is not conducted on humans"
- **Class I regulations, Class IA (a):**
  > "nuclear fission or fusion reactor or subcritical nuclear assembly"[^sor204]
- **CNSC consultation DIS-22-01** reads the accelerator clause as:
  > "capable of producing nuclear energy, with no explicit upper or lower limit on beam energy"[^dis2201]
- **Nuclear Substances and Radiation Devices Regulations, s.5(1)(d)** exempts deuterium in quantities "less than 10 kg in any calendar year". Buying D2 gas is therefore not the licensing problem; running a fusion device is.[^sor207]

| Rung | Crosses the threshold? | Reading |
|---|---|---|
| R0, Orbitron | yes | Class II (d) on the plain words. Already a build gate in `fusor/safety.md` s.8. |
| R1 | yes | A beam-target neutron generator: the clearest Class II (d) case. Describe the target mode in the enquiry. |
| R2 | no | No nuclear substance, no fusion. Electrical safety only. |
| R3a, R3b | yes | Either Class II (d) or arguably Class IA "fusion reactor". Needs a written CNSC answer before any D2 shot. |
| R4 | He: no. H2: technically yes. D2: yes. | Natural D/H gives ≤ 0.036 n/shot in H2. Flag this in the enquiry. D2 is read the same way as R3. |
| R5 | no | No meaningful fusion below 0.2 keV. Keep D2 out of it. |

The full clause list for each rung is in `results/cnsc_by_rung.csv`.

The high-end steady source ($10^6$ n/s) gives 138 µSv/h at 30 cm. That is under the 200 µSv/h at 30 cm figure in s.15(14)(a) of the Class II regulations. This is a reference figure, not an exemption.

### Ranking by information per dollar

Nominal weights (`results/rank_nominal.csv`), weighted bits/kCAD:

| Rank | Alone | | Ladder (need) | | Ladder (R4 pays) | |
|---|---|---|---|---|---|---|
| 1 | R0 | 1.29 | R0 | 1.29 | R0 | 1.29 |
| 2 | R1 | 0.60 | **R4** | **1.26** | R1 | 0.60 |
| 3 | Orbitron | 0.33 | R1 | 0.60 | **R4** | **0.58** |
| 4 | **R4** | **0.23** | Orbitron | 0.33 | Orbitron | 0.33 |
| 5 | R5 | 0.17 | R3b | 0.29 | R3b | 0.29 |
| 6 | **R2** | **0.15** | R5 | 0.17 | **R2** | **0.18** |
| 7 | R3b | 0.041 | **R2** | **0.15** | R5 | 0.17 |
| 8 | R3a | 0.015 | R3a | 0.097 | R3a | 0.097 |

On the alone basis with "R4 pays", R2 moves to rank 5 (0.18) and the rest of the order is unchanged.

For reference, if R2 kept the gate weight 1, its alone score would be 0.29 against R4's 0.23 (`rank.json`, `gate_only_alone`). That is why the review's issue B matters.

R4's ladder score depends on how many extra gaps it buys (`rank.json`, `R4_ladder_score_by_extra_gaps`):

| Extra gaps bought by R4 | R4 marginal CAD | bits/kCAD |
|---|---|---|
| 0 | 1.7-4.6k | 1.65 |
| 1 | 4.4-7.9k | 0.78 |
| 2 | 7.0-11.3k | 0.52 |
| 3 | 9.7-14.6k | 0.39 |

Stability over 486 scan points per basis (`results/rank_stability.csv`):

| Rung | Alone: nominal rank, share at it, top 3 | Ladder (need): rank, top 3 | Ladder (R4 pays): rank, top 3 | Rank-1 share, ladder need / R4 pays |
|---|---|---|---|---|
| R0 | 1, 88%, 100% | 1 (50% at rank 1), 98% | 1 (70% at rank 1), 98% | 50% / 70% |
| R4 | 4, 31%, 40% (best 2, worst 6) | 2, **100%** (best 1, worst 3) | 3, 74% (best 1, worst 6) | **50% / 21%** |
| R1 | 2, 61%, 74% | 3, 69% | 2, 68% | 0 |
| Orbitron | 3, 36%, 61% | 4, 26% | 4, 33% | 0 / 7% |
| R2 | 6, 45%, 15% | 7, 5% | 6, 9% | 0 / 2% |
| R3b | 7, 85%, 0% | 5, 0% | 5, 16% | 0 |
| R5 | 5, 22%, 10% | 6, 2% | 7, 2% | 0 |
| R3a | 8 (98% last), 0% | 8, 0% | 8, 0% | 0 |

On the alone basis R4 is rank 1 in no scan point, under either allocation. R4's promotion therefore rests on the ladder basis, or on its being the only rung that tests a round-1 family's physics. On bits per dollar alone, the cheap calibration rungs R0 and R1 beat it, and the recommended order builds them first anyway.

Packages (`results/rank_packages.csv`):

| Package | CAD | weighted bits | bits/kCAD |
|---|---|---|---|
| R0+R1 (fusor add-ons) | 1.6-3.2k | 1.75 | 0.79 |
| **R0+R1+R2+R4 (recommended)** | 15.3-32.6k | 8.70 | 0.39 |
| R2+R4 (round-1 #1 bench test) | 13.7-29.4k | 6.95 | 0.35 |
| R2+R4+R3b | 17.2-32.1k | 7.82 | 0.33 |

How to read the ranking:
- R0 is the cheapest information per dollar on every basis.
- R2 and R4 together are the most information that matters to a reactor family.
- R2 ranks low because it carries the shared bank, the platform and 2-3 gaps, while its information is now valued as commissioning (weight 0.5).

### $Q$ by rung (`results/q_by_rung.csv`)

| Rung | n/J (lo / nom / hi) | $Q_{sci}$ nom | $Q_{eng}$ (lo / nom / hi) |
|---|---|---|---|
| R0, Orbitron | 12.5 / 167 / 2500 | $1.9\times10^{-10}$ | $2.4\times10^{-12}$ / $5.3\times10^{-11}$ / $1.2\times10^{-9}$ |
| R1 | 70 / 2500 / 2500 | $2.9\times10^{-9}$ | $1.3\times10^{-11}$ / $8.0\times10^{-10}$ / $1.2\times10^{-9}$ |
| R3a | 530 / 1063 / 2129 | $1.2\times10^{-9}$ | $1.0\times10^{-10}$ / $3.4\times10^{-10}$ / $1.0\times10^{-9}$ |
| R3b | 335 / 6098 / $1.1\times10^5$ | $7.1\times10^{-9}$ | $6.5\times10^{-11}$ / $1.9\times10^{-9}$ / $5.3\times10^{-8}$ |
| R4 | 0.0027 / 12.8 / 178 | $1.5\times10^{-11}$ | $5.3\times10^{-16}$ / $4.1\times10^{-12}$ / $8.4\times10^{-11}$ |

R1's nominal and high values are capped at $10^6$ n/s, the lab's design case. Uncapped at 40 kV / 10 mA, the range is $3.5\times10^3$ to $1.9\times10^8$ n/s.

## What would change this verdict

- **R2 demoted.** The bank's measured loop resistance falls below about 3 mΩ with a cheap gap. Then $E_{ret}$ is already above 0.6 and the bench question is trivially answered.
- **R2 strengthened.** $R$ comes out at 10-25 mΩ. A garage-scale bank cannot then show $r\ge0.6$, and the round-1 #1 bench test needs a low-inductance, low-resistance switch, such as a solid-state or rail gap.
- **R2 and R4 blocked.** The CFO 32349 reversal rating turns out to be under about 35% (7.3 kV) of nameplate. The bank then has to be replaced or crowbarred before the first zero crossing, which ends ring-back on this bank.
- **R4 killed.** Sheared flow does not form at 100-150 kA in He or H2. B-dot shows an m = 0 or m = 1 disruption within a few Alfvén times at every puff timing. The rung then only re-measures DPF-like beam-target yield.
- **R4 strengthened.** Over 100-150 kA, $n$ comes out at 4.1-4.9 and the column survives ramp-down.
- **R4 falls down the ranking.** Parallel FLASH gaps fail to share current within 30%, so R4 needs a single rated switch: a rail gap, an ignitron or a solid-state stack. Every extra CAD 2.7-3.3k of switch on R4 lowers its ladder score from 1.65 (0 extra gaps) to 0.78, 0.52 and 0.39 (1-3 extra). At 3 extra it ranks 4th on the ladder. It stays promoted on the decisive-question argument, but it is no longer the best value per dollar.
- **R3b promoted.** The CNSC classes DPFs and SFS pinches the same way, and R4's low-end yield (22 n/shot) makes its D2 counting impractical. Then R3b becomes the cheaper neutron-calibrated pulsed rung. On the ladder it costs 2.7-3.5k against R4's 1.7-7.9k.
- **R1 promoted.** A Pd or Ti loading measurement (for example from TDS) narrows the loading prior. Then R1 becomes a real test of the beam-target model rather than a calibration.
- **Any D2 rung blocked.** The CNSC answers that a licence is required and is out of reach for an individual. The ladder then shrinks to R2 plus R4 in He and H2, with no neutrons. That keeps the decisive circuit and stability halves, at CAD 13.7-29.4k.
- **Weights.** $w_{cal}>0.5$ or $w_{tr}>0.2$ reorder the calibration and training rungs. Only Orbitron moves near the top; it reaches the alone-basis top 3 in 61% of scan points. No point in the scan lifts R3a into any top 3. R5 makes the alone-basis top 3 in 10% of points and the ladder top 3 in 2%.

## Open questions

1. The CNSC's written classification of a DPF or SFS pinch run in D2: Class II (d) or Class IA. Also the status of H2 shots with natural D.
2. Ontario rules for X-ray-producing equipment (the pinch and focus hard X-rays), and the hard-X-ray dose at 3 m. Not modelled here.
3. **Now a gate before R2:** the CFO 32349 voltage reversal rating. The surplus page does not state one. The ladder reverses the bank to at most 7.3 kV, which is 33% of the 22 kV nameplate.
4. Whether a sheared-flow-stable column forms at 100 kA, and the yield exponent there. FuZE is the only anchor, at 336-370 kA, with an earlier 200 kA point.
5. The absolute calibration of the He-3 counter's $\kappa$, cross-checked with bubble detectors in R0.
6. Whether 2-4 FLASH gaps in parallel share current within the assumed 30%. Also how the gaps survive a breech-short fault: up to 424 kA, which is 1.06x the per-gap rating at 4 gaps. A single rated switch (rail gap, ignitron, solid-state) was not priced; no surplus gap above 50 kA was found on the pages opened.
7. OpenMC rerun at the time of writing. `run.sh` queues the transport job behind the shared `heavy` queue, and it was still queued when this README was updated. `results/shield_openmc.json` was produced earlier today by the same script and inputs ($5\times10^4$ × 10 batches). None of the review fixes touch the transport.

## Response to review

`REVIEW.md` and `review/check.py` are kept unchanged. Every number below comes from the rerun (`python3 src/main.py`, through `heavy --quick`), and `bash run.sh` reproduces them.

**A. The FLASH gap is over its 100 kA rating at R2, R3b and R4. Accepted and fixed.**
- A new module, `src/switch.py`, computes the current through the switch for each pulsed rung (`switch.json`, `switch_points.csv`):

  | Rung | Switch current | Gaps needed |
  |---|---|---|
  | R2 | 115-200 kA (5 kV, 100 nH, 3-25 mΩ) | 2-3 |
  | R4 | 125-300 kA | 2-4 |
  | R3b | 175-274 kA | 3-4 |
  | R3a | 71-118 kA | 2 |

  These agree with the review's 115-221 kA (R2) and 125-300 kA (R4). Our R2 upper end is lower because we hold L at 100 nH rather than scanning down to 80 nH. Our R3b range is lower than the review's 192-300 kA short-circuit figure because it includes the PF-400J loading factor (the plasma load lowers the peak current). Both ranges need 3-4 gaps.
- R4's bank voltage now has the gap's 5 kV floor. The new range is 5.0-12.0 kV, against 3.84-12.0 before. One low point is reached with added series inductance.
- Extra gaps are costed at CAD 2,671-3,321 each, including a per-gap trigger fan-out of CAD 250-900 [A], under two allocations ("need" and "R4 pays").
- The FLASH note in `bom/group_pulsed_platform.csv` and the R4 row now say that the switch must carry 125-300 kA.
- The new costs, with the old ones in brackets:

  | Item | Cost (CAD) |
  |---|---|
  | Ladder | 15.3-32.6k (12.6-22.3k) |
  | R2+R4 | 13.7-29.4k (11.0-19.1k) |
  | R2 alone | 12.0-21.5k (9.3-14.5k) |
  | R4 alone | 13.7-29.2k |

- The rank sensitivity reproduces the review's table, a little lower because we cost the trigger fan-out. With R4 paying 1 extra gap, its score is 0.78 against the review's 0.89. With 3 extra gaps it is 0.39 against the review's 0.46, which puts R4 4th on the ladder in both versions.
- The fault case (424 kA breech short) is reported as open question 6.
- No verdict flips.

**B. R2's gate weight 1 is generous. Accepted.**
- R2 is moved to a new commissioning tier with $w_{com}$ = 0.5, scanned over 0.3, 0.5 and 1.0. The scan grows from 162 to 486 points.
- R2's verdict now reads "promoted, as R4's commissioning step".
- At weight 1, R2 alone would score 0.29 against R4's 0.23. At 0.5 it scores 0.15, rank 6.

**C. The R4 prior mixes two currents. Accepted.**
- The R4 bits now use the yield prior at fixed 100 kA pinch current. The 100-150 kA spread is dropped, because current is measured on the shot.
- The width is 4.09 decades rather than the review's 3.92, because issue D adds the FuZE anchor uncertainty.
- Against the old 4.65-decade prior, that is $\log_2(4.09/4.65)$ = -0.19 bits.
- R4 now has 3.61 yield bits plus 1 stability bit, 4.61 in total.

**D. The FuZE anchor was not opened. Fixed.**
- I opened arXiv:2408.05171 (Ryan et al.). The abstract gives 370 kA average current and $4\times10^7$ n at 100% D. The body gives 433 discharges at a mean of 336 kA.
- Both anchors are now scanned, with 336 kA nominal. The 336 kA anchor raises $Y$(100 kA) by 1.48x at $n$ = 4.1 and by 1.60x at $n$ = 4.9, matching the review.
- The footnote and `data/sources.csv` now cite the paper as opened, tag [M].
- H2 natural-D yield rises from 0.024 to 0.036 n/shot, which is still undetectable.

**E. Bank energy and reversal. Accepted as a gate before R2.**
- `switch.json` (`bank_reversal`) reports the bank's worst case. It runs to at most 12.0 kV (55% of nameplate) and 14.1 kJ (30% of 47 kJ), and reverses to at most 7.3 kV (33%).
- A costed gate row (CAD 50-300 [A]) adds a hard limit on the charger program input and an overvoltage comparator that trips the dump relay.
- The gate appears in the Verdict section, in open question 3, and in "What would change".

**F. R4's promotion depends on the cost basis. Accepted.**
- The verdict row and the ranking now quote all four bases:

  | Basis | R4 score (bits/kCAD) | R4 rank | Rank 1 in |
  |---|---|---|---|
  | Ladder (need) | 1.26 | 2 | 50% |
  | Ladder (R4 pays) | 0.58 | 3 | 21% |
  | Alone | 0.23 | 4 | 0% |

- The README no longer says "rank 1". R4 stays promoted on the decisive-question argument, and the text says so.

**G. HFNG citation. Partly accepted; one point rebutted with numbers.**
- *Author.* Fixed. The first author is Ayllon, and Waltz is a co-author. Fixed in the footnote and in `data/sources.csv`.
- *Which current.* Accepted. The model is now computed at both 3.7 mA and 7.4 mA (`ddphys.json`, `hfng_benchmark`).
- *Direction.* Rebutted. The review says that if both sources ran, the model is 0.65-1.9x high. That has the direction backwards.
  - The measured output is fixed at 3e8 n/s. More beam current raises the model's prediction, so the ratio grows. At 7.4 mA the model gives $7.9\times10^8$ to $2.27\times10^9$ n/s, which is 2.6-7.6x high.
  - The review's 0.66-1.89x is the model at 1.85 mA, which is 3.7 mA split across two sources. The code writes that figure under the key `model_over_measured_at_1.85mA_review_G_figure`, so the comparison can be checked.
  - The honest bracket is 1.3-7.6x high. The model needs only 0.98-2.80 mA to make 3e8 n/s, which is below either extraction current, so it never under-predicts.
  - R1's verdict is unchanged. A factor of 7.6 is 0.88 decades, against a 3.16-decade p10-p90 prior.
- *UltraVolt price URL.* Fixed. The charger row now points to the 30C24-P125 part page, and the price was re-read there: Arrow USD 2,246.64, DigiKey 2,774.29, Mouser 2,877.07.

**Also fixed while rerunning.** Before this fix, the R3b ladder interval displayed inverted (3,501 > 2,650). This happened because lo and hi are scenario ends, and R3b's extra gap falls in the low-current scenario. Displayed intervals are now sorted. Sums use the per-scenario values, so the ladder totals are unchanged by the sorting. The two allocations give the same ladder total, 15.3-32.6k, which serves as a consistency check.

## Reproduce

```bash
bash research/novel/r2/garage-ladder/run.sh
```

`run.sh` does two things:
1. It runs the OpenMC shielding job through `heavy timeout 900` with 4 threads. Scratch goes to `$TMPDIR/a8917-r2-garage-ladder/`.
2. It runs `src/main.py`, which reruns every other model in about a minute with system `python3` and numpy.

If the OpenMC env is missing, it reuses `results/shield_openmc.json` and says so.

### Install (OpenMC)

From the repo root:

```bash
# micromamba is under .envs/mm; env created 2026-12-14
.envs/mm/bin/micromamba create -y -p .envs/openmc -c conda-forge \
    python=3.12 "openmc=*=dagmc*nompi*" matplotlib pandas scipy
```

This gives OpenMC 0.16.0 on Python 3.12.

Nuclear data:
- The ENDF/B-VIII.0 HDF5 library from the OpenMC official data libraries (openmc.org), unpacked to `.envs/nucdata/endfb-viii.0-hdf5/`.
- `run.sh` sets `OPENMC_CROSS_SECTIONS` to its `cross_sections.xml`.

## Sources

All sources are listed in `data/sources.csv`, with the date opened and what was taken from each. Prices are in `bom/*.csv`, with URLs.

[^r1]: `research/novel/r1/SUMMARY.md` row 1 and `research/novel/r1/small-scale.md`, `small-scale.critique.md` (lab files). [X]
[^fuze]: Ryan et al., FuZE-Q, https://arxiv.org/pdf/2408.05171 (opened 2026-12-14). The abstract gives "average plasma currents of 370 kA and D-D fusion neutron yields of 4×10^7"; the body gives 433 discharges at a mean of 336 kA. [M]
[^hfng]: Ayllon et al. (Waltz a co-author), High Flux Neutron Generator, https://arxiv.org/pdf/1803.03723 (opened 2026-12-14). About 3e8 n/s total; 3.7 mA Child-Langmuir estimate per ion source, two sources. [M]
[^pf400j]: Silva et al., Appl. Phys. Lett. 83, 3269 (2003), https://plasmafocus.net/IPFS/associates/Isotopapers/APL%202003%20PF-400J%20neutron%20P%20Silva%20et%20al.pdf (opened 2026-12-14). [M]
[^nsca]: Nuclear Safety and Control Act, S.C. 1997 c.9, s.2, official XML https://raw.githubusercontent.com/justicecanada/laws-lois-xml/main/eng/acts/N-28.3.xml (opened 2026-12-14).
[^sor205]: SOR/2000-205, https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-205/page-1.html (opened 2026-12-14).
[^sor204]: SOR/2000-204, https://raw.githubusercontent.com/justicecanada/laws-lois-xml/main/eng/regulations/SOR-2000-204.xml (opened 2026-12-14).
[^sor207]: SOR/2000-207, https://raw.githubusercontent.com/justicecanada/laws-lois-xml/main/eng/regulations/SOR-2000-207.xml (opened 2026-12-14).
[^dis2201]: CNSC DIS-22-01, https://www.cnsc-ccsn.gc.ca/eng/acts-and-regulations/consultation/history/proposal-to-amend-class2-nuclear-facilities-prescribed-equipment-regulations-dis-22-01/ (opened 2026-12-14). Also https://cnsc-ccsn.gc.ca/eng/nuclear-substances/particle-accelerator-facilities (accelerators "can be categorized as either Class IB or Class II facilities").

Hofstra FLASH and FLARE triggered gaps: https://www.hofstragroup.com/triggered-spark-gaps.html (opened 2026-12-14): 5-50 kV, 100 kA, 18 nH, about 1,500 C between services, USD 1,678. [M]

Stopping powers: NIST PSTAR, https://physics.nist.gov/cgi-bin/Star/ap_table.pl (opened 2026-12-14). The tables are saved as `data/pstar_*.txt`.

Tags: [M] measured, [X] extrapolated or modelled by a source, [N] new here, [A] assumption with the range scanned.
