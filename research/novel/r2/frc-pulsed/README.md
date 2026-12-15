# Pulsed FRC: formation, merging, adiabatic compression and inductive recovery (track `frc-pulsed`)

Rerun everything with one command from the repository root:

```
bash research/novel/r2/frc-pulsed/run.sh
```

This writes every number below into `results/`. `results/tables.md` holds the generated tables. Runtime is about 15–20 min on 4 cores; set `FRC_NPROC` to change the core count.

## 1. Verdicts

Definitions used throughout:
- $Q_{eng}$ is net electric gain per shot: (gross electric output) / (recirculating electric power), including the fixed plant load at the stated rep rate.
- The kill rule: a concept is killed if its best $Q_{eng}$ stays below 1 in the **optimistic_measured** corner. That corner takes every physics input at the best *measured* value found and every engineering input at the optimistic end of its range, after the tilt limit is applied.

| Concept | Verdict | Q_eng (best, with conditions) | Decisive numbers | Weakest input |
|---|---|---|---|---|
| Pulsed merged-FRC compression, **D-T** | **killed** on measured inputs | **0.26** at 1 Hz, 0.29 at 10 Hz (optimistic_measured: $T_{tot,1}$ 1.5 keV, $f_\tau$ 3, $\eta_{rec}$ 0.98, CR ≤ 7, tilt-filtered, 15 T coil cap). That best machine is all no-fusion floor (fusion-off $Q_{eng}$ 0.257 on the same machine); the machine that pushes fusion hardest gives 0.20 (fusion-off 0.13). With a 25 T coil cap: 0.31, of which ≈ 0.14 is fusion. Nominal corner 0.11. Helion-claims corner [X] 0.60. | $E_{circ}$ ≈ 250–540 MJ of field energy cycles per shot at 15 T (≈ 1020 MJ at 25 T) against $E_{fus}$ ≤ 16 MJ (≤ 50 MJ at 25 T) in the measured corners, so $E_{fus}/E_{circ}$ ≤ 0.05. On the global, tilt-filtered map (best over $n_1$, CR, $t_r$, $r_w$, dwell; §4.3), $Q_{eng}$ ≥ 1 at a 15 T cap needs $T_{tot,1}$ ≥ 5 keV (3.3× the C-2W merged >1.5 keV) with $f_\tau$ ≥ 3, or ≥ 4 keV with $f_\tau$ ≥ 10, or 12 keV at the Slough scaling ($f_\tau$ 1); this is with η_rec 0.98, η_form 0.6 and $\eta_{dc}=\sqrt{\eta_{rec}}$ (with $\eta_{dc}$ = 0: 5 keV at $f_\tau$ ≥ 10, 8 keV at 3). At a 25 T cap it needs ≈ 3 keV. At the measured 1.5 keV no cell exceeds 0.31 at either cap. At the 15 T threshold plasma, the cap gives 0.45 / 1.37 / 4.91 at 10 / 15 / 25 T (2.53 at 25 T with $\eta_{dc}$ = 0). Tilt caps CR at 3.6 (no rotation) to 5.3 (with rotation) for $t_r$ ≤ 10 μs. | The post-merge temperature ($T_{tot,1}$; ≥ 3–5 keV needed, >1.5 keV measured). Second: the coil field cap (15 T assumed; 25 T would lower the temperature need to ≈ 3 keV). Third: confinement at reactor density during compression ($f_\tau$ ≥ 3 at 5 keV; no data above $n \sim 10^{21}$ m⁻³ with >1 keV). |
| Pulsed merged-FRC compression, **D-He3** | **killed** | 0.29 at 1 Hz in optimistic_measured (same with a 25 T cap); maximum 0.28 anywhere in the fixed-size requirement map, even at $T_{tot,1}$ 20 keV with $f_\tau$ 100. All of it is the no-fusion floor (fusion-off value equal to 3 digits). | $E_{fus}/E_{circ}$ ≤ 2e-4 in every corner, and ≤ 0.007 anywhere in the requirement map (reached at $T_{tot,1}$ 20 keV, $f_\tau$ 100). $T_i$ never exceeds ~35 keV at CR_eff ≤ 3 under a 15 T coil cap. Fusion energy per shot ≤ 0.05 MJ against ~400 MJ cycled. | Coil field cap (15 T assumed): $T_i$ is set by $B_2^2/2\mu_0 = n k T$ and the field cap. At 15 T, D-He3 cannot be pushed to the 60–100 keV it needs at the density the cap allows. |
| Pulsed merged-FRC compression, **catalysed D-D** | **killed** | 0.26 at 1 Hz in optimistic_measured (same with a 25 T cap); maximum 0.28 in the fixed-size requirement map. All floor. | $E_{fus}/E_{circ}$ ≤ 0.001 (helion corner), ≤ 2e-4 in optimistic_measured (4e-4 with a 25 T cap), and ≤ 0.017 anywhere in the requirement map. The catalysed mix is evaluated at max($T_i$, 30 keV), which is generous; it does not help. | Same as D-He3; plus the T/He3 equilibrium fractions assume complete in-shot burn-up of the products, which a 10 ms pulse cannot do. |

What carries the verdict:
1. **Field energy cycled ≫ fusion energy.** The coil must fill the whole bore with $B_2$, while the plasma occupies a few % of that volume after compression ($x_s$ ≈ 0.48 and $l_s$ shrinks). So every MJ of fusion needs tens of MJ cycled at $(1-\eta_{rec})$ loss, plus L/R loss during the dwell.
2. **Tilt caps compression.** Ma et al. 2025 find heating stops at CR 3.6 even at their fastest ramp, or ≈5.3 with rotation. Since $T \propto CR^{\approx0.8}$, CR 5.3 only takes a 1.5 keV merged plasma to ≈ 5 keV.
3. **Post-merge temperature, then confinement.** Over the global, tilt-filtered map (§4.3), D-T at a 15 T cap reaches $Q_{eng}$ = 1 only from $T_{tot,1}$ ≈ 5 keV up, 3.3× the C-2W merged >1.5 keV. At 5 keV it needs $f_\tau$ ≥ 3, the top of the C-2 range (B4); at $f_\tau$ 1 it needs 12 keV. The Slough scaling gives ≈ 3–6 ms in a reactor-size shot (5.7 ms at formation, 2.9 ms at peak compression). So temperature is the binding gap and confinement is the second one.
4. **Coil field cap.** At the threshold point ($T_{tot,1}$ 5 keV, $n_1$ 1e22, $f_\tau$ 10), CR 5.3 needs $B_2$ ≈ 24 T. $Q_{eng}$ is 0.45 / 1.37 / 4.91 at a 10 / 15 / 25 T cap, and 0.43 / 1.08 / 2.53 if none of the α-driven plasma work is recovered ($\eta_{dc}$ = 0) (§4.4). Round 1 quoted 12 at 25 T; that came from a plasma that grew to 12 m inside a 4.8 m coil and gave all its α work back at $\eta_1$. Both are now fixed in the model. A 25 T cap lowers the temperature D-T needs to ≈ 3 keV (§4.3), but it means a 0.6 m-bore pulsed coil at ≈ 250 MPa magnetic pressure cycling at 1 Hz.

The **garage bench** is a D-D theta-pinch FRC with shot-by-shot ring-back measurement, 9.9–27k CAD without the optional neutron monitor (§4.7). It can measure exactly the quantity this verdict is most sensitive to among the engineering inputs: what fraction of the energy put into a formed plasma comes back into the bank ($f_{ret}$). It resolves $f_{ret}$ to about ±0.2 systematically and resolves the difference between $f_{ret}$ 0 and 0.5 in 2 shots.

## 2. Method

### 2.1 Why no open code

I checked the listed codes against the problem: MCTrans++, TORAX, cfspopcon, OpenMC, Gkeyll, WarpX and PlasmaPy.
- MCTrans++, TORAX and cfspopcon are mirror or tokamak transport codes, with no FRC geometry and no time-dependent external compression.
- OpenMC does neutronics only.
- Gkeyll and WarpX can simulate an FRC kinetically, but a single compression shot at reactor scale is beyond 4 cores and 20 GB: $10^{9}$+ particles, and $\mu$s time scales against $\omega_{pe}^{-1}$.
- PlasmaPy is not installed in the repo envs and is not needed for the formulas used here.

So the model is my own 0-D shot model (numpy/scipy, in `frc/`), benchmarked in §3. A full code would add the following:
- **NIMROD** (or a 2-D Hall-MHD code) would add self-consistent tilt and rotation during compression. This model takes the tilt limit from Ma et al. 2025 as an input.
- **WarpX or a hybrid code (HYM, LamyRidge)** would add large-orbit ion confinement and fusion-product orbit losses at small $s^*$, which are only crudely modelled here.
- **A circuit code with a real coil model** would add the time-dependent coupling between plasma and coil currents. Here the ring-back is a lumped RLC model.

### 2.2 Shot model (`frc/shot.py`)

The shot runs in three steps:
1. A merged FRC (state 1) with peak ion density $n_1$, total temperature $T_{tot,1}=T_i+T_e$, $x_{s1}=r_s/r_w=0.8$ and elongation $E_1=l_s/2r_s$.
2. It is compressed by a wall field $B(t)$: a cosine rise over $t_r$ from $B_1$ to $B_2=\mathrm{CR}\,B_1$, capped at $B_{2,max}$ = 15 T.
3. The field dwells for $t_d$, then decompresses over $t_r$.

$B_1$ follows from radial pressure balance, $n_m k T_{tot}=B_1^2/2\mu_0$ (Slough eq. 1[^slough]).

State: $N$, $W_i$, $W_e$, $\psi$ and the energy and yield accumulators. Geometry and energy:

$$\langle\beta\rangle = 1-\tfrac12x_s^2,\qquad x_s = x_{s1}\left[\frac{\psi}{\psi_1}\frac{B_1}{B}\right]^{1/(3+\epsilon)}\ \text{(Spencer flux law, as in Ma 2022[^ma22])}$$

$$V=\frac{W_i+W_e}{\tfrac32\langle\beta\rangle B^2/2\mu_0},\qquad d\ln V = \tfrac35\left(\frac{Q}{W}-2\,d\ln B - d\ln\langle\beta\rangle\right),\qquad dW_s=-\tfrac23W_s\,d\ln V+Q_s .$$

Physics terms:

- **Confinement.** $\tau_N = f_\tau\times 3.2\times10^{-15}E^{0.5}x_s^{0.8}r_s^{2.1}n^{0.6}$ s (SI units; Slough eq. 3[^slough]). $\tau_\psi=\tau_E=\tau_N$, because Slough states particle loss is the only significant energy loss. Lost particles carry $\tfrac53 W/N$ each, i.e. the convective enthalpy.
- **Fusion.** Bosch-Hale reactivities[^bh], with a rigid-rotor peaking factor $g(\langle\beta\rangle)$ for $\langle n^2\rangle/\langle n\rangle^2$.
- **Charged products.** These are retained with probability $(1-\rho_{mult}\,\rho_L/r_s)\cdot\tau/(\tau+\tau_s)$ and split between ions and electrons by the Stix formula.
- **Other terms.** Spitzer $T_i$–$T_e$ equilibration and bremsstrahlung.
- **catDD composition.** For catalysed D-D, the T and He3 fractions are set to the burn equilibrium $f_T=\langle\sigma v\rangle_{DDp}/2\langle\sigma v\rangle_{DT}$ and $f_{He3}=\langle\sigma v\rangle_{DDn}/2\langle\sigma v\rangle_{DHe3}$, evaluated at $\max(T_{i,pk},30\ \mathrm{keV})$. This favours the concept.

- **Length cap (added after review).** The 0-D volume law lets a plasma heated during the dwell grow without limit, and in round 1 the threshold shots at 25 T grew to $l_s$ = 12 m inside a 4.8 m coil. Now, when $l_s$ comes within 3% of $L_c$ (`ls_cap` × $L_c$, default 1.0) and $d\ln V>0$, the expansion is switched off smoothly and the enthalpy flux $\tfrac53 W\,d\ln V$ it would have carried leaves through the ends instead (counted in $E_{trans}$, with the particles). `ls_cap=None` gives the round-1 model.

The run stops as "plasma lost" if $N<0.02N_1$ or $W<0.01W_1$. Energy closure of the ODE is checked every run (`closure_rel` in the CSV, typically ≤1e-8).

**Merging** is not integrated in time. The post-merge state is an input ($T_{tot,1}$), and §3 B3 shows the CT speed each value requires.

### 2.3 Recovery circuit and energy ledger

The compression coil has length $L_c=1.2\,l_{s1}$ (Lc_fac) and radius $r_w$. Ledger per shot, with $\eta_1=\sqrt{\eta_{rec}}$ the one-way transfer efficiency:

$$E_{circ}=\frac{B_2^2}{2\mu_0}\left(\pi r_w^2L_c-V_{pk}\right),\qquad E_{dwell}=E_{circ}\left(1-e^{-2t_d/\tau_{LR}}\right),\qquad E_{form}=W_1/\eta_{form}$$

$$\Delta E_{bank}=-\left[E_{form}+(1-\eta_{rec})E_{circ}+W_{in}/\eta_1-\eta_1W_{out}+E_{dwell}\right]$$

Here $W_{in}$ is the $p\,dV$ work done on the plasma during compression and $W_{out}$ is the work returned during decompression. Charged-product energy that heats the plasma comes back through $W_{out}$; this is the direct-conversion path.

**Direct conversion split out (added after review).** Round 1 returned all of $W_{out}$ at $\eta_1=\sqrt{\eta_{rec}}$, including the work done by α-heated plasma pushing on the field. That is a direct-conversion claim that no device has shown. The shot now carries a passive tracer $W_\alpha$: the part of the plasma energy that came from retained charged products, lost in proportion to the plasma's own losses. Its signed $p\,dV$ work is $E_{dc}$. The ledger returns $\eta_1(W_{out}-E_{dc})+\eta_{dc}E_{dc}$; the unrecovered part of $E_{dc}$ is not counted as heat (like coil Ohmic loss). Default $\eta_{dc}=\eta_1$ reproduces round 1; §4.4 shows $\eta_{dc}$ = 0, 0.9 and the default.

$$E_{heat}=M E_n+E_{ch,lost}+E_{brem}+E_{trans}+W_{end},\qquad \text{gross}=\eta_{th}E_{heat}\ (+\eta_{ch}\Delta E_{bank}\ \text{if}\ >0)$$

$$\text{recirc}=\frac{-\Delta E_{bank}}{\eta_{ch}}+f_{aux}\eta_{th}E_{heat}+\frac{P_{fixed}}{f_{rep}},\qquad Q_{eng}=\frac{\text{gross}}{\text{recirc}}.$$

**The no-fusion floor.** All plasma losses ($E_{trans}$, $W_{end}$) are counted as recovered heat at $\eta_{th}$. So even a shot with zero fusion has $Q_{eng}\approx\eta_{th}\eta_{ch}E_{form}/E_{form}$, about 0.1–0.3. To keep fusion visible, every run also reports $Q_{eng,nofus}$: the same ledger with the fusion energy removed from $E_{heat}$. It is approximate, because α heating that left through $E_{trans}$ is also removed, which drives it to 0 at high fusion. Also reported:
- $Q_{fus,circ}=E_{fus}/E_{circ}$;
- $Q_{plasma}=E_{fus}/(W_1+W_{in})$.

The dwell $t_d \in \{0, 0.1, 0.3, 1, 3, 10\}$ ms is chosen per machine to maximise $Q_{eng}$, which is generous. Ohmic coil heating during the dwell is not counted as recoverable heat.

**Circuit benchmark functions** (`frc/circuit.py`). The analytic RLC ring-back is $\eta=e^{-2\alpha\pi/\omega_d}$, i.e. $V(t_{1/2})^2/V_0^2$ after a half period. An ODE version adds a plasma sink resistor bisected to absorb a set energy.

### 2.4 Tilt under compression

Ma et al. 2025[^ma25] (NIMROD) find that compression heating stops when the tilt mode grows. The heating-stop CR is 1.6, 3.0 and 3.6 for ramps of 0.03, 0.12 and 0.24 $B_{w0}/\mu$s, with $t_A$ = 1.54 μs ($r_w$ 0.3 m, $B_w$ 0.4 T, $n_0$ 1e21; Ma 2022[^ma22]). Neither paper states the ion species in the text I read; I assume deuterium [N]. With hydrogen, $t_A$ would be 1.09 μs. A machine's ramp per $t_A$ would then map onto a Ma ramp ×1.41 faster in $B_{w0}$/μs, so every tilt CR limit at a given $t_r$ would rise (or stay on the flat end). Deuterium is therefore the stricter reading. The corner scans are rerun with the hydrogen $t_A$ as a check (§4.1); no corner $Q_{eng}$ changes. With rotation ($M_A$ 0.52), CR reaches ≈ 5.3.

I transfer this to each machine through the ramp per Alfvén time: $r = (\Delta B/B_1)/(t_r/t_{A1})$, where $t_{A1}$ is the Alfvén time of state 1. The Ma curve is interpolated in $r$ and held **flat beyond its end points**. This is optimistic for faster ramps, where the paper gives no data. The rotation case scales the curve by 5.3/3.6.

The corner scans discard runs with CR_eff above the limit:
- the nominal and optimistic corners use the rotation limit;
- pessimistic_tilt uses the no-rotation limit;
- the Helion corner has no tilt filter.

The main grid (§4.2) is not filtered; it shows the limit in a column instead.

### 2.5 Corners

The physics corners, with the source for each choice:

| corner | $T_{tot,1}$ keV | $T_i/T_e$ | $f_\tau$ | $\rho_{mult}$ | CR max | tilt | engineering |
|---|---|---|---|---|---|---|---|
| nominal | 1.0 (C-2 class[^c2]) | 4.5 (C-2: $T_t\approx5.5T_e$) | 1 | 1 | 5.3 | rotation | nominal |
| pessimistic_tilt | 1.0 | 4.5 | 1 | 1 | 3.6 | no rotation | nominal |
| optimistic_measured | 1.5 (C-2W merged >1.5 keV [M][^gota]) | 5 | 3 (C-2 lifetime vs Slough, §3 B4) | 0.5 | 7 (FRX-C/LSM era [M][^lsm][^chrien]) | rotation | optimistic, η_rec 0.98 |
| helion_claims_X | 3.0, which with CR gives $T_i$ ≈ 9 keV, matching Trenta's >8 keV $T_i$ [X][^trenta] | 10 (Trenta 8 keV/1 keV [X]) | 3 | 0.5 | 10 | none | optimistic, η_rec 0.98 (Helion ">95%" [X][^helfaq]) |
| optimistic_measured_25T (check, added after review) | 1.5 | 5 | 3 | 0.5 | 7 | rotation | optimistic, η_rec 0.98, coil cap 25 T instead of 15 T |

Engineering values. Every one is an assumption [N]; the range scanned in the tornado is in brackets.
- **nominal:**
  - η_form 0.3 [0.15–0.6]; τ_LR 20 ms [5–100];
  - η_th 0.40 [0.35–0.5]; η_ch 0.90;
  - f_aux 0.05; P_fixed 2 MW [0.5–5];
  - Lc_fac 1.2 [1–1.5]; M_blanket 1.15;
  - η_rec 0.95 (grid 0.5–0.98).
- **optimistic:**
  - η_form 0.6; τ_LR 100 ms;
  - η_th 0.45; η_ch 0.95;
  - f_aux 0.03; P_fixed 0.5 MW;
  - Lc_fac 1.0.

Machine size is scanned in every corner:
- $n_1 \in \{1,3,10,30\}\times10^{21}$ m⁻³ (30 added after review, so that the 25 T cap can bind);
- $r_w \in \{0.2,0.4,0.6\}$ m;
- $t_r \in \{5,20\}$ μs;
- CR from 1.5 to CR max;
- all six dwells.

Rep rate acts only through $P_{fixed}/f_{rep}$ (0.1, 1, 10 Hz).

## 3. Benchmarks (`scripts/benchmarks.py` → `results/benchmarks.json`)

**B1. Lossless compression vs the Spencer laws** (Ma 2022 Table/eqs.[^ma22]; $x_{s1}$ 0.8, ε 0.25). The model is run with losses off:

| CR | $T_2/T_1$ model | Spencer | $n_2/n_1$ model | Spencer | $l_2/l_1$ model | Spencer |
|---|---|---|---|---|---|---|
| 2 | 1.850 | 1.822 | 2.163 | 2.195 | 0.609 | 0.600 |
| 3 | 2.617 | 2.563 | 3.439 | 3.511 | 0.464 | 0.455 |
| 5 | 4.019 | 3.917 | 6.220 | 6.383 | 0.334 | 0.326 |
| 7 | 5.314 | 5.165 | 9.222 | 9.487 | 0.270 | 0.263 |

They agree to ≤ 3%. The residual comes from the model's $\langle\beta\rangle$-consistent volume against Spencer's fixed exponents.

Against experiment:
- FRX-C/LSM compressed 0.4 → 2 T in 55 μs, i.e. CR ≤ 5 [M][^lsm], with up to ×7 reported[^chrien].
- Its measured $T$ rise was ≈ 4× [M], against 3.62–4.04× from Spencer at CR 5 over ε 0–1. This is consistent.
- Tilt was observed in that experiment[^lsmtilt].

**B2. Slough IPA-C neutron prediction** [X][^slough]. The model is given Slough's inputs: $B$ 2 T, $T_i$ 3 keV, $E_p$ 10 kJ, $\psi$ 2 mWb, $r_c$ 0.1 m. Results:

| quantity | model |
|---|---|
| $x_s$ | 0.317 |
| $r_s$ | 0.0317 m |
| $n$ | 3.31e21 m⁻³ |
| $l_s$ | 1.99 m |
| $\tau_N$ | 41.5 μs |

| D-T neutrons | model | Slough |
|---|---|---|
| via $E_p$ eq. 7 | 1.34e12 (×1.57) | 8.5e11 |
| via eq. 6 | 7.27e11 (×0.86) | 8.5e11 |

This brackets the published prediction.

**B3. Merging temperature** (C-2 PRL 2010[^c2], C-2W Gota 2021[^gota]). Two CTs of mass $m$ at speed $v$ each convert a fraction η of their kinetic energy:
- **C-2** (250 km/s each; >60% converted [M]): $T_t$ = 0.26 keV at η 0.6 with no pre-heat; 0.46 keV with 0.2 keV pre-heat; 0.73 keV at η 1 with 0.3 keV pre-heat. Measured: $T_t$ > 0.5 keV. A modest pre-heat is needed to match.
- **C-2W** (≈1000 km/s relative): 1.04–1.54 keV at η 0.6 (pre-heat 0–0.5 keV), 1.74–2.24 keV at η 1. Measured: > 1.5 keV [M]. Consistent.

The per-CT speed needed at η 0.6:

| $T_{tot,1}$ | 1 keV | 1.5 keV | 3 keV | 5 keV |
|---|---|---|---|---|
| speed per CT | 489 km/s | 599 km/s | 848 km/s | 1094 km/s |

So the D-T threshold ($T_{tot,1}$ ≥ 5 keV) needs CTs at > 1000 km/s each, ≈ 2× the C-2W relative speed per CT.

**B4. C-2 confinement vs Slough.** C-2 parameters ($r_s$ 0.5 m, $n$ 1e20, $x_s$ 0.6–0.8, $E$ 2–5) give $\tau_N$ = 0.70–1.40 ms from Slough eq. 3. The measured FRC lifetime is ≤ 2 ms with near-classical transport [M][^c2], which implies $f_\tau$ ≈ 1–3. This is why the optimistic_measured corner uses $f_\tau$ = 3.

C-2W/Norm sustained 30–40 ms with NBI[^gota][^norm]. That is beam sustainment, not an unsustained $\tau_N$, and it is not used.

**B5. Ring-back circuit.** L 60 nH, C 10 μF, R 5 mΩ gives Q 15.5:
- η = 0.8164 both analytically and by ODE;
- $I_{pk}$ = 246 kA, $t_{1/2}$ = 2.43 μs.

At R 2 mΩ, η = 0.922. The Q needed for η = 0.8 / 0.9 / 0.95 / 0.98 is 14 / 30 / 61 / 156.

Helion's claimed >95% recovery [X] therefore needs a circuit Q ≈ 60 at MJ scale, i.e. total resistance $\lesssim \sqrt{L/C}/60$.

**B6. Flux** (a known mismatch, stated openly). C-2 gives $B_1$ = 0.17 T and $\tau_N$ = 1.15 ms. But Slough eq. 9 gives $\psi$ = 94 mWb against the ≈15 mWb measured (×6). The model uses ψ only as a ratio $\psi/\psi_1$, so this does not enter any verdict number. It does show that the Slough relations are fits to small, high-$x_s$ FRCs.

Not modelled:
- **PFRC** (odd-parity RMF; Cohen 2007[^pfrc], $E_e$ > 200 eV at ~1e18 m⁻³, >10³ $\tau_A$) is a steady RMF-heated device at 10⁻³ of reactor density. The Slough pulsed scaling does not apply to it, and the compression model has nothing to calibrate against it. It is cited as the third formation route only.
- **TAE Norm** (Roche 2025[^norm]) proves NBI-only FRC formation and 40 ms sustainment: $r_s$ 0.4 m, ψ ≈ 6 mWb, 9 kJ, >50,000 shots [M]. It is a steady-state beam-driven concept, not a compression concept, so it enters here only as evidence that formation need not cost $W_1/\eta_{form}$ with η_form 0.3.
- **Helion Polaris** published D-T fusion but no absolute yield[^polaris]. Kirtley & Milroy 2023[^km] model the pulsed approach [X]; only the abstract was readable.

## 4. Results

All tables are generated by `scripts/tables.py` into `results/tables.md`. Excerpts follow.

### 4.1 Corners (best $Q_{eng}$ over machine size and dwell, tilt-filtered)

| corner | fuel | Q_eng 0.1 Hz | Q_eng 1 Hz | Q_eng 10 Hz | fusion-off, same machine | fusion-best machine: Q_eng / fusion-off | CR_eff | $T_{i,pk}$ keV | $E_{fus}$ MJ | $E_{circ}$ MJ | $E_{fus}/(W_1+W_{in})$ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| nominal | DT | 0.0889 | 0.114 | 0.148 | 0.114 | 0.0664 / 0.0629 | 4.32 | 2.22 | 2.18 | 537 | 0.0295 |
| nominal | DHe3 | 0.112 | 0.126 | 0.149 | 0.126 | 0.0656 / 0.0656 | 5.3 | 2.46 | 8e-4 | 300 | 2e-5 |
| nominal | catDD | 0.1 | 0.118 | 0.148 | 0.118 | 0.0569 / 0.0569 | 5.3 | 2.78 | 0.0103 | 283 | 3e-4 |
| pessimistic_tilt | DT | 0.0889 | 0.114 | 0.148 | 0.114 | 0.0773 / 0.0765 | 3 | 1.63 | 0.297 | 246 | 0.00565 |
| pessimistic_tilt | DHe3 | 0.112 | 0.126 | 0.149 | 0.126 | 0.0967 / 0.0967 | 3 | 1.26 | 1e-4 | 269 | 2e-6 |
| pessimistic_tilt | catDD | 0.1 | 0.118 | 0.148 | 0.118 | 0.0866 / 0.0866 | 3 | 1.47 | 0.00314 | 254 | 5e-5 |
| optimistic_measured | DT | 0.227 | **0.257** | **0.29** | 0.257 | 0.197 / 0.125 | 5.3 | 4.75 | 16 | 339 | 0.342 |
| optimistic_measured | DHe3 | 0.276 | 0.288 | 0.289 | 0.288 | 0.18 / 0.18 | 5.3 | 4.07 | 0.00523 | 368 | 1e-4 |
| optimistic_measured | catDD | 0.244 | 0.259 | 0.288 | 0.259 | 0.154 / 0.154 | 5.3 | 4.49 | 0.0704 | 349 | 0.00168 |
| optimistic_measured_25T | DT | 0.297 | **0.306** | **0.316** | 0.168 | 0.305 / 0.155 | 5.3 | 4.28 | 49.5 | 1020 | 0.405 |
| optimistic_measured_25T | DHe3 | 0.276 | 0.288 | 0.289 | 0.288 | 0.219 / 0.219 | 5.3 | 3.36 | 0.016 | 1100 | 1e-4 |
| optimistic_measured_25T | catDD | 0.244 | 0.259 | 0.288 | 0.259 | 0.2 / 0.199 | 5.3 | 3.91 | 0.426 | 1050 | 0.00304 |
| helion_claims_X | DT | 0.583 | 0.601 | 0.603 | 0.102 | 0.601 / 0.102 | 4.32 | 8.89 | 142 | 440 | 2.08 |
| helion_claims_X | DHe3 | 0.274 | 0.278 | 0.301 | 0.278 | 0.131 / 0.13 | 7.71 | 14.2 | 0.0453 | 463 | 0.00124 |
| helion_claims_X | catDD | 0.238 | 0.274 | 0.301 | 0.274 | 0.126 / 0.123 | 7.82 | 15 | 0.422 | 464 | 0.012 |

Reading the table:
- In every corner except helion_claims_X D-T and optimistic_measured_25T D-T, the best-$Q_{eng}$ machine is the one that loses its formation energy most cheaply. Its $Q_{eng}$ equals its fusion-off $Q_{eng}$ to 2–3 digits.
- Pushing for fusion lowers $Q_{eng}$, because the bigger CR costs more circulating energy than it returns.
- Even taking Helion's own Trenta temperatures at face value, with no tilt limit and 98% recovery, the model gives $Q_{eng}$ = 0.60. In that case $Q_{plasma}$ = 2.1, but $E_{fus}/E_{circ}$ = 0.32 and the dwell L/R loss is ≈ 80 MJ per shot.
- **optimistic_measured_25T** (added after review) is the measured corner with a 25 T coil cap instead of 15 T. It is the only measured-input corner where fusion carries part of the best machine: $Q_{eng}$ 0.306 against a fusion-off 0.168 on the same machine, with $E_{fus}$ 49.5 MJ against $E_{circ}$ ≈ 1020 MJ. It is still ×3.3 short of 1. For D-He3 and catDD the 25 T cap changes nothing, because their best machine is a floor machine that never reaches the cap.
- Adding $n_1$ = 3e22 to the size grid after the review moved the floor values up (optimistic_measured D-T 0.255 → 0.257, D-He3 0.253 → 0.288). In each case the fusion-off value on the same machine is equal, so none of the rise is fusion.

Tilt filter with the hydrogen $t_A$ (1.09 μs) instead of deuterium (1.54 μs), from `results/corners.json` (`n_tilt_ok_H`, `Q_eng_1Hz_tilt_H`). Out of the same scan, more runs pass with hydrogen, and no corner $Q_{eng}$ changes:

| corner | runs passing, D | runs passing, H | $Q_{eng}$ 1 Hz, D and H |
|---|---|---|---|
| nominal (all fuels) | 630 | 672 | 0.114 / 0.126 / 0.118 |
| pessimistic_tilt (all fuels) | 336 | 384 | 0.114 / 0.126 / 0.118 |
| optimistic_measured D-T | 660 | 660 | 0.257 |
| optimistic_measured D-He3, catDD | 642 | 660 | 0.288, 0.259 |
| optimistic_measured_25T D-T | 624 | 624 | 0.306 |
| optimistic_measured_25T D-He3, catDD | 600 | 624 | 0.288, 0.259 |

### 4.2 Compression ratio × recovery efficiency (nominal physics, 1 Hz, D-T; no tilt filter)

| CR | $T_{i,pk}$ keV | $E_{fus}$ MJ | tilt CR limit (rot., $t_r$ 20 μs) | η 0.5 | 0.7 | 0.8 | 0.9 | 0.95 | 0.98 |
|---|---|---|---|---|---|---|---|---|---|
| 1.5 | 0.94 | 4e-5 | 2.36 | 0.083 | 0.090 | 0.094 | 0.098 | 0.100 | 0.101 |
| 3 | 1.72 | 0.002 | 3.82 | 0.067 | 0.081 | 0.090 | 0.101 | 0.107 | 0.112 |
| 5.3 | 2.78 | 0.047 | 5.02 | 0.051 | 0.064 | 0.074 | 0.088 | 0.096 | 0.102 |
| 7 | 3.50 | 0.171 | 5.3 | 0.040 | 0.052 | 0.061 | 0.073 | 0.081 | 0.087 |
| 10 | 4.70 | 0.549 | 5.3 | 0.030 | 0.039 | 0.047 | 0.057 | 0.065 | 0.075 |

- $Q_{eng}$ falls with CR at every η.
- η_rec from 0.5 to 0.98 moves $Q_{eng}$ only from 0.05 to 0.10.
- The tilt limit, with the $t_r$-dependent ramp at 20 μs, already excludes CR ≥ 7 here.
- D-He3 and catDD give the same table to within ±0.005, with $E_{fus}$ 2–4 orders of magnitude smaller. See `results/tables.md`.

**Rep rate** (η_rec 0.95, D-T): at CR 5.3, $Q_{eng}$ = 0.056 / 0.096 / 0.103 at 0.1 / 1 / 10 Hz. Rep rate only amortises $P_{fixed}$; above ~1 Hz it stops mattering.

### 4.3 Requirement map: what D-T needs for $Q_{eng}$ = 1

All maps use optimistic engineering (`OPT_ENG`), η_rec 0.98 and 1 Hz. All values are [N].

**Global map (round 2, after review).** This is the map that carries the verdict. Each cell is the best $Q_{eng}$ over $n_1$ ∈ {5e21, 1e22, 3e22} m⁻³, CR ∈ {3.6, 5.3}, $t_r$ ∈ {5, 20} μs, $r_w$ ∈ {0.4, 0.6} m and dwell. The Ma 2025 tilt limit (rotation) is applied, and the length cap is 1.0. The best $n_1$ for each cell is listed in `results/tables.md`. Source file: `results/requirement_map_global.csv`.

15 T coil cap, $\eta_{dc}=\sqrt{\eta_{rec}}$:

| $T_{tot,1}$ keV \ $f_\tau$ | 1 | 3 | 10 | 30 | 100 |
|---|---|---|---|---|---|
| 1 | 0.27 | 0.22 | 0.22 | 0.22 | 0.22 |
| 1.5 (measured, Tt1 corner) | 0.28 | 0.23 | 0.22 | 0.22 | 0.22 |
| 2 | 0.31 | 0.33 | 0.34 | 0.35 | 0.35 |
| 3 | 0.43 | 0.59 | 0.68 | 0.71 | 0.72 |
| 4 | 0.56 | 0.87 | **1.07** | 1.20 | 1.25 |
| 5 | 0.67 | **1.11** | 1.37 | 1.47 | 1.51 |
| 8 | 0.93 | 1.53 | 1.89 | 2.01 | 2.06 |
| 12 | **1.15** | 1.68 | 1.99 | 2.09 | 2.12 |
| 20 | 1.07 | 1.56 | 1.75 | 1.80 | 1.81 |

15 T coil cap, $\eta_{dc}$ = 0 (all of the decompression return goes through $\eta_1$; this is the conservative reading):

| $T_{tot,1}$ keV \ $f_\tau$ | 1 | 3 | 10 | 30 | 100 |
|---|---|---|---|---|---|
| 1.5 | 0.28 | 0.23 | 0.22 | 0.22 | 0.22 |
| 3 | 0.43 | 0.55 | 0.60 | 0.61 | 0.62 |
| 4 | 0.56 | 0.77 | 0.86 | 0.91 | 0.93 |
| 5 | 0.67 | 0.96 | **1.08** | 1.12 | 1.13 |
| 8 | 0.89 | **1.29** | 1.45 | 1.50 | 1.52 |
| 12 | **1.14** | 1.45 | 1.61 | 1.65 | 1.67 |

25 T coil cap (magnetic pressure ≈ 250 MPa; see §4.4 and §6):

| $T_{tot,1}$ keV \ $f_\tau$ | 1 | 3 | 10 | 30 | 100 |
|---|---|---|---|---|---|
| 1.5, $\eta_{dc}=\sqrt{\eta_{rec}}$ | 0.31 | 0.31 | 0.30 | 0.30 | 0.30 |
| 2, $\eta_{dc}=\sqrt{\eta_{rec}}$ | 0.53 | 0.60 | 0.63 | 0.64 | 0.64 |
| 3, $\eta_{dc}=\sqrt{\eta_{rec}}$ | **1.89** | 2.96 | 3.49 | 3.66 | 3.72 |
| 4, $\eta_{dc}=\sqrt{\eta_{rec}}$ | 3.27 | 5.19 | 6.01 | 6.26 | 6.35 |
| 1.5, $\eta_{dc}$ = 0 | 0.31 | 0.30 | 0.29 | 0.29 | 0.29 |
| 3, $\eta_{dc}$ = 0 | **1.53** | 1.89 | 2.03 | 2.07 | 2.09 |
| 4, $\eta_{dc}$ = 0 | 2.43 | 3.05 | 3.28 | 3.34 | 3.36 |

Lowest $T_{tot,1}$ on the grid with $Q_{eng}$ ≥ 1 (best $n_1$):

| coil cap | $\eta_{dc}$ | $f_\tau$ = 1 | 3 | ≥ 10 |
|---|---|---|---|---|
| 15 T | $\sqrt{\eta_{rec}}$ | 12 keV | 5 keV | 4 keV |
| 15 T | 0 | 12 keV | 8 keV | 5 keV |
| 25 T | either | 3 keV | 3 keV | 3 keV |

- At the measured post-merge temperature (1.5 keV), no cell reaches more than 0.31, at either coil cap, at any $f_\tau$, with or without direct conversion. This is the kill.
- At 15 T the threshold is set by temperature first: 4–5 keV with $f_\tau$ ≥ 3–10, or 12 keV at the Slough scaling ($f_\tau$ = 1). Above $f_\tau$ ≈ 10, more confinement barely helps (at 5 keV, $f_\tau$ 10 → 100 moves $Q_{eng}$ only from 1.37 to 1.51).
- At 25 T the threshold falls to 3 keV even at $f_\tau$ = 1. At 25 T the best $n_1$ is nearly always 3e22, the edge of the grid, so the 25 T numbers are a lower bound on what a denser machine could do. They are not a design point (coil stress, §6).
- At $T_{tot,1}$ ≤ 1.5 keV, raising $f_\tau$ *lowers* $Q_{eng}$: better confinement keeps the energy in the plasma, where it is lost through $(1-\eta_1)$ on decompression instead of being counted as recovered heat. This is another sign that the low-T region is all floor.

**Fixed-size map (round 1, rerun).** $n_1$ fixed at 5e21, CR 5.3, $t_r$ 20 μs, no tilt filter, best over $r_w$ ∈ {0.4, 0.6} and dwell; 15 T cap, $\eta_{dc}=\sqrt{\eta_{rec}}$. Source file: `results/requirement_map.csv`. It is kept because round 1 quoted it. It understates the global map at low temperature because $n_1$ is not optimised.

| $T_{tot,1}$ keV \ $f_\tau$ | 1 | 3 | 10 | 30 | 100 |
|---|---|---|---|---|---|
| 1 | 0.23 | 0.19 | 0.16 | 0.16 | 0.16 |
| 2 | 0.26 | 0.24 | 0.22 | 0.21 | 0.21 |
| 3 | 0.33 | 0.45 | 0.55 | 0.58 | 0.60 |
| 5 | 0.51 | 0.91 | **1.32** | 1.50 | 1.58 |
| 8 | 0.58 | **1.14** | 1.70 | 1.95 | 2.06 |
| 12 | 0.64 | 1.22 | 1.79 | 2.05 | **2.15** |
| 20 | 0.65 | 1.14 | 1.56 | 1.74 | 1.81 |

- 41 of 105 optimistic D-T points reach $Q_{eng}$ ≥ 1. None do with nominal engineering, where the maximum is 0.42.
- D-He3 and catDD reach no point ≥ 1. Their maximum is 0.28, at $T_{tot,1}$ 20 keV, which is all floor.

### 4.4 Tornado at the D-T threshold point, and the coil field cap

Base: D-T, $n_1$ 1e22, $T_{tot,1}$ 5 keV, $T_i/T_e$ 5, $r_w$ 0.6 m, CR 5.3, $t_r$ 5 μs, $f_\tau$ 10, optimistic engineering with η_rec 0.98, 1 Hz, length cap on, $\eta_{dc}=\eta_1$. Base $Q_{eng}$ = **1.375** (round 1, without the length cap: 1.46). The dwell is re-optimised for every point (`results/tornado_threshold.json`).

| input | low | high | Q_eng at low | Q_eng at high |
|---|---|---|---|---|
| **B2max (coil field cap, T)** | 10 | 25 | 0.454 | **4.91** |
| tau_LR (s) | 0.02 | 0.3 | 0.528 | 2.35 |
| Tt1 (keV) | 3 | 8 | 0.682 | 1.89 |
| n1 (m⁻³) | 1e21 | 1e22 | 0.32 | 1.37 |
| x_s1 | 0.6 | 0.9 | 0.866 | 1.62 |
| r_w (m) | 0.2 | 0.6 | 0.619 | 1.37 |
| eta_form | 0.3 | 0.8 | 0.983 | 1.53 |
| eta_th | 0.35 | 0.5 | 1.08 | 1.52 |
| eta_rec | 0.9 | 0.995 | 1.03 | 1.46 |
| Lc_fac | 1 | 1.5 | 1.37 | 1.01 |
| f_tau | 3 | 30 | 1.11 | 1.47 |
| eta_dc (direct conversion of α work) | 0 | 0.99 | 1.08 | 1.37 |
| M_blanket | 1 | 1.3 | 1.24 | 1.51 |
| ls_cap (× L_c) | 1 | 1.5 | 1.37 | 1.46 |
| CR (3.6–7) | 3.6 | 7 | 1.37 | 1.37 |

(The remaining inputs move $Q_{eng}$ by less than ±0.06; see `results/tables.md`.)

**Coil field cap × length cap × direct conversion** (`results/field_cap_dc.json`; same threshold plasma, best dwell, which is 10 ms everywhere):

| B2max T | l_s cap | $\eta_{dc}$ = $\eta_1$ | 0.9 | 0 | $E_{fus}$ MJ | $E_{circ}$ MJ | $W_{out}$ MJ | $E_{dc}$ MJ | end loss MJ |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 1 × L_c | 0.454 | 0.452 | 0.432 | 53.9 | 168 | 28.2 | 4.4 | 7.8 |
| 15 | 1 × L_c | **1.37** | 1.34 | 1.08 | 333 | 422 | 73.3 | 32.9 | 32.9 |
| 15 | none (round 1) | 1.46 | 1.42 | 1.09 | 333 | 422 | 83.3 | 37.8 | 13.3 |
| 20 | 1 × L_c | 3.37 | 3.17 | 1.99 | 1050 | 785 | 156 | 99.4 | 101 |
| 20 | none | 4.95 | 4.37 | 2.02 | 1050 | 785 | 205 | 136 | 24.4 |
| 25 | 1 × L_c | **4.91** | 4.53 | 2.53 | 1820 | 1130 | 227 | 160 | 182 |
| 25 | none (round 1) | 12.2 | 9.08 | 2.55 | 1820 | 1130 | 331 | 245 | 36.4 |
| 30 | either | same as 25 T | | | | | | | |

Reading this:
- Here $B_1=\sqrt{2\mu_0 n k T}\approx4.5$ T, so CR 5.3 wants 24 T. The 15 T cap holds CR_eff to ≈ 3.3, which is why the CR row is flat, and a 30 T cap changes nothing.
- Round 1's "12 at 25 T" was mostly two model artefacts: the plasma grew past the coil (the length cap takes it to 4.91), and its α-driven $p\,dV$ work came back at $\eta_1$ (with $\eta_{dc}$ = 0 it is 2.53). At 15 T the same two choices move $Q_{eng}$ only between 1.08 and 1.46, so the 15 T threshold is robust to them; the 25 T number is not, and the defensible range there is 2.5–4.9.
- A 24–25 T single-turn pulsed coil of 0.6 m bore carries a magnetic pressure $B^2/2\mu_0$ ≈ 230–250 MPa (hand check). That is at the yield strength of hard copper, and it would cycle at 1 Hz for 3×10⁷ shots per year.

The next levers are the dwell L/R time and the post-merge temperature. Recovery efficiency matters only at the ±0.4 level once it is ≥ 0.9.

The nominal-point tornado (`results/tornado.json`, base 0.096, unchanged from round 1) is dominated by the no-fusion floor and is not informative about fusion: τ_LR swings 0.054–0.151, and $f_\tau$ runs backwards (0.111 → 0.058).

### 4.5 Tilt limit vs rise time (nominal machine, $t_{A1}$ = 1.44 μs)

| $t_r$ μs | ramp ($B_{w0}$ per $t_A$) | CR limit, no rotation | CR limit, rotation | no rotation, H $t_A$ | rotation, H $t_A$ |
|---|---|---|---|---|---|
| 2–10 | 3.1–0.62 | 3.6 (flat extrapolation) | 5.3 | 3.6 | 5.3 |
| 20 | 0.31 | 3.41 | 5.02 | 3.6 | 5.3 |
| 50 | 0.12 | 2.39 | 3.52 | 2.91 | 4.28 |
| 100 | 0.062 | 1.76 | 2.59 | 2.02 | 2.98 |

The two right-hand columns use the hydrogen $t_A$ (1.09 μs) for the Ma set-up instead of deuterium (1.54 μs), §2.4. They are equal or higher, so deuterium is the stricter reading.

A reactor coil with stored energy in the hundreds of MJ and a rise under 10 μs needs a high terminal voltage per turn. A hand check gives $\pi r_w^2\Delta B/t_r$ ≈ 0.15 MV at 20 μs and 0.6 MV at 5 μs for the nominal machine. So the fast-ramp end that tilt asks for collides with the switching and insulation the circuit can stand. This model does not cost that collision; it is a further strike against the concept.

### 4.6 Confinement scaling and its uncertainty

- Slough eq. 3 is fitted to small, high-$x_s$ FRCs: $r_s$ of a few cm to 0.2 m, at $10^{21}$ m⁻³. Benchmarks B2, B4 and B6 show it is good to a factor 1–3 for lifetimes (C-2) but off by ×6 for flux.
- The reactor shots sit at $r_s$ 0.2–0.3 m and $n$ 3e22 m⁻³ at peak ($\tau_N$ ≈ 3 ms in the nominal D-T shot, `results/nominal_DT.json`). That is outside every data set.
- I carry $f_\tau \in [0.5, 100]$ as the uncertainty. On the global map at a 15 T cap (§4.3), $Q_{eng}$ ≥ 1 needs $f_\tau$ ≥ 3 at $T_{tot,1}$ = 5 keV ($f_\tau$ ≥ 10 if $\eta_{dc}$ = 0), $f_\tau$ ≥ 10 at 4 keV, or $f_\tau$ ≥ 1 at 12 keV. Above $f_\tau$ ≈ 10 the gain flattens: at 5 keV, $f_\tau$ 10 → 100 moves $Q_{eng}$ only from 1.37 to 1.51. Confinement is therefore a factor-of-3 question at the edge of C-2 data, while temperature is a factor-of-3 question beyond any merged-FRC data.

### 4.7 Garage bench: D-D theta-pinch FRC with shot-by-shot recovery (`scripts/garage_bench.py` → `results/garage.json`)

**Purpose.** Measure, shot by shot, the fraction of bank energy that returns to the capacitor after a theta-pinch forms (and loses) an FRC, against a vacuum shot. That fraction is $\eta_{rec}$ with a plasma load. The bench gives an independent number for the "plasma loaded ring-back" that Helion claims at >95% [X]. The fuel is deuterium gas only (D-D; no tritium ever).

**Design** (all [N]):
- **Coil:** single-turn Cu, r 5 cm, l 30 cm. $L_{coil}$ = 28.6 nH (Nagaoka) + 30 nH external = 58.6 nH.
- **Bank:** 20 μF at 15 kV, i.e. 2.25 kJ, switched by a triggered spark gap.
- **Ideal peak values:** $I_{pk}$ 277 kA, $B_{pk}$ 1.0 T, $t_{1/2}$ 3.4 μs.
- **Fill:** 20 mTorr D₂ in a 90 mm quartz tube, with bias field and pre-ionisation.

**Ring-back.** η = $V_C(t_{1/2})^2/V_0^2$, read from the HV probe on the bank. Vacuum shots against plasma shots give the plasma's energy sink.

| R mΩ | Q | η vacuum (analytic = ODE) |
|---|---|---|
| 3 | 18.0 | 0.840 |
| 5 | 10.8 | 0.748 |
| 8 | 6.8 | 0.628 |

Mid-case plasma (trapped fraction 0.5, $x_s$ 0.5):

| quantity | value |
|---|---|
| $n$ | 5.3e21 m⁻³ |
| $T_{tot}$ | 0.41 keV |
| $W_p$ | 125 J |
| sink (with ionisation) | 138 J, 6.1% of the bank |
| $\tau_N$ | 15 μs |
| D-D neutrons per shot | ≈ 170 (6 to 2×10⁴ across the 9 trapped-fraction / $x_s$ cases), negligible |

Loaded ring-back at R 5 mΩ, sink applied in the first quarter period, with $f_{ret}$ = fraction of plasma energy returned:

| $f_{ret}$ | η | drop vs vacuum |
|---|---|---|
| 0 | 0.697 | 0.051 |
| 0.5 | 0.720 | 0.028 |
| 0.9 | 0.739 | 0.009 |

**Resolution.**
- With a 0.3% (1σ) readout of $V_C(t_{1/2})$ [N], σ(η) = 2 × 0.003 = 0.006 per shot. Two shots separate $f_{ret}$ 0 from 0.5 at 3σ.
- The systematic is the plasma energy from excluded-flux probes (≈ 20%), which limits $f_{ret}$ to about ±0.2.
- A Rogowski gives I(t) and a flux-loop array gives $\Delta\phi$, $x_s$ and $W_p$ per shot.

**Cost (CAD, used or surplus where possible): 10,850–30,100 total; 9,850–27,100 without the optional neutron monitor.**

| item | CAD low | CAD high |
|---|---|---|
| energy-storage capacitors, 20 μF at ≥15 kV (surplus, low-inductance) | 1000 | 3200 |
| HV charger 15–20 kV, ~1 kJ/s, with dump relay and bleeder | 1500 | 4000 |
| triggered spark gap + trigger generator (no mercury ignitrons) | 500 | 1500 |
| single-turn coil (Cu sheet) + parallel-plate collector | 200 | 600 |
| quartz tube 90 mm ID × 0.5 m, flanges, O-rings | 300 | 900 |
| vacuum: rotary + small used turbo, valves, KF fittings | 2000 | 5000 |
| gauges (Pirani + capacitance manometer) | 300 | 800 |
| D₂ lecture bottle + regulator + needle valve | 400 | 900 |
| bias bank (~100 J, 5 kV) + pre-ionisation | 800 | 2500 |
| HV probes (2), Rogowski, integrators | 400 | 1200 |
| DIY flux loops / B-dot probes, excluded-flux array | 150 | 500 |
| 4-channel 12-bit scope ≥200 MHz | 1500 | 4000 |
| optional: used He-3/BF₃ neutron monitor | 1000 | 3000 |
| safety: interlocked enclosure, dump stick, grounding, D₂ detector, PPE | 800 | 2000 |

**Hazards:**
- 15–20 kV at kJ is lethal. The bench needs interlocked doors, a dump relay with bleeders, a grounding stick, and one-hand rules.
- D₂ is flammable; use a lecture bottle and a detector.
- The quartz tube can implode under vacuum, so it needs a shield.
- Neutron output (~10² per shot) is far below any dose concern. There are no tritium, beryllium or mercury switches.

## 5. Sources

[^slough]: J. Slough et al., MSNW, "Final report: ... fusion-based ... FRC", DOE OSTI 1038663, https://www.osti.gov/servlets/purl/1038663. Eqs. 1–9, the IPA-C prediction of 8.5e11 D-T neutrons [X], and IPA merged $x_s$ ≈ 0.8 and $T_i$ 400–500 eV [M].
[^ma22]: Y. Ma et al., "Magnetic compression of FRC ...", arXiv 2209.08280, https://arxiv.org/pdf/2209.08280. Spencer scaling with $a=3+\epsilon$, NIMROD agreement to CR ≈ 8, and parameters giving $t_A$ = 1.54 μs.
[^ma25]: Y. Ma, P. Zhu, B. Rao et al., "MHD simulation of tilt instability during the dynamic FRC magnetic compression process", arXiv 2506.20443, https://arxiv.org/html/2506.20443. Heating stops at CR 1.6 / 3.0 / 3.6 for ramps of 0.03 / 0.12 / 0.24 $B_{w0}$/μs; CR ≈ 5.3 with rotation; experiments reached CR 6–7.
[^lsm]: FRX-C/LSM compression experiment, OSTI 5424187, https://www.osti.gov/biblio/5424187. Field 0.4 → 2 T in 55 μs [M].
[^chrien]: R. E. Chrien et al., FRX-C/LSM compression, OSTI 6357581, https://www.osti.gov/servlets/purl/6357581. CR up to ≈ 7 [M].
[^lsmtilt]: FRX-C/LSM tilt observation, OSTI 5604834, https://www.osti.gov/biblio/5604834.
[^c2]: M. Binderbauer et al., "Dynamic formation of a hot field reversed configuration with improved confinement by supersonic merging of two colliding high-β compact toroids", PRL 105, 045003 (2010), https://escholarship.org/content/qt4xw0b7pc/qt4xw0b7pc.pdf. CTs at 250 km/s with >60% conversion, $T_t$ > 0.5 keV, ≈ 5.5 $T_e$, lifetime ≤ 2 ms, ψ ≈ 15 mWb, ⟨β⟩ > 0.7 [M].
[^gota]: H. Gota et al., "Overview of C-2W: high temperature, steady-state beam-driven field-reversed configuration plasmas", Nucl. Fusion 61, 106039 (2021), https://sun.ps.uci.edu/zlin/bib/gota21.pdf. Merged $T_t$ > 1.5 keV at ≈ 1000 km/s relative [M]; sustained 30 ms with NBI.
[^norm]: T. Roche et al., "Production of field-reversed configurations using neutral beam injection only", Nat. Commun. 16, 3487 (2025), https://pmc.ncbi.nlm.nih.gov/articles/PMC11993635. Norm: $r_s$ 0.4 m, ψ ≈ 6 mWb, 9 kJ, 40 ms, >50,000 shots [M].
[^pfrc]: S. A. Cohen et al., "Formation of collisionless high-β plasmas by odd-parity rotating magnetic fields", PRL 98, 145002 (2007), https://w3.pppl.gov/ppst/docs/cohen2007prl.pdf [M].
[^trenta]: Helion, "Ending Trenta operations", https://www.helionenergy.com/blog/ending-trenta-operations. ">8 keV ion and 1 keV electron temperatures", 9 keV total. No density, field, confinement, yield or recovery data [X].
[^polaris]: Helion, "How we conducted and measured D-T fusion", https://www.helionenergy.com/blog/how-we-conducted-and-measured-d-t-fusion. Polaris D-T; no absolute yield given [X].
[^helfaq]: Helion FAQ, https://helionenergy.com/faq. Energy recovery ">95%" [X].
[^km]: D. Kirtley, R. Milroy et al., J. Fusion Energy (2023), https://link.springer.com/article/10.1007/s10894-023-00367-7. Only the abstract or snippet was accessible [X].
[^bh]: H.-S. Bosch and G. M. Hale, Nucl. Fusion 32, 611 (1992). Standard reactivity fit coefficients, coded in `frc/reactivity.py`; not re-opened for this track.

## 6. What would change this verdict

- **A merged $T_{tot}$ ≥ 5 keV** (CTs at ≳ 1000 km/s each, §3 B3) **together with measured unsustained confinement ≥ 3× Slough eq. 3** at $n \gtrsim 10^{22}$ m⁻³ during compression. With the optimistic engineering this moves D-T to survives at a 15 T cap (§4.3). A Helion or TAE publication of Polaris/Trenta density, field, $\tau_N$ and absolute yield would settle it.
- **A ≥ 20–25 T pulsed compression coil at 0.6 m bore and ≥ 1 Hz, with ~10⁷-shot fatigue life.** At the threshold plasma this is the single biggest lever (§4.4), and at 25 T the temperature D-T needs falls to ≈ 3 keV (§4.3). The measured 1.5 keV is still not enough at 25 T: the measured corner rises only to 0.31 (§4.1).
- **Direct conversion of the α-driven plasma work at η ≥ 0.9.** This matters only at ≥ 20 T, where it moves the threshold-point $Q_{eng}$ from 2.5 to 4.5–4.9 (§4.4).
- **A plasma-loaded ring-back η ≥ 0.98 measured at MJ scale** with a dwell L/R ≥ 0.1 s. Without these, even the Helion-claims corner stays at 0.60.
- **Tilt.** Experimental or 3-D MHD evidence that CR ≫ 5.3 is stable at reactor ramp rates. The FRX-C/LSM experiment reached 5–7 with tilt observed. Or a coil design that compresses only the plasma volume, so that $E_{circ}$ falls by ×10 (e.g. a conforming flux conserver at $x_s$ → 1).
- **For D-He3 and catDD:** a coil cap above 15 T, so that $T_i$ ≳ 60 keV can be reached at the required density, *and* $f_\tau$ ≳ 100. Nothing in the scanned space comes close.
- **Model limits that could cut either way:**
  - 0-D geometry, with no axial dynamics or shock heating during the rise;
  - the tilt limit transferred through $t_A$ and held flat beyond the data;
  - Slough scaling used far outside its data;
  - a lumped ring-back;
  - all loss heat counted as recoverable at η_th, which is generous;
  - ohmic coil loss not recovered as heat, which is conservative.
  - model form: an independent 0-D implementation (`REVIEW.md`) differs from this one by 10–30% at the same inputs, mostly through i–e exchange during the rise and the dwell treatment.

## 7. Response to review

The independent review is in `REVIEW.md` (verdict holds; rerun byte-identical). It raised six issues. Each is listed below with what I did and the numbers from the rerun. Every number here comes from `run.sh` and is in `results/`.

**1. "12 at 25 T" is model-dependent. Fixed in the code.**
The reviewer's frozen-$x_s$ model gives 0.46 / 1.26 / 3.6 at 10 / 15 / 25 T, against round 1's 0.45 / 1.46 / 12.2. I traced the gap at 25 T to two parts of my model, and both are now explicit inputs:
- The dwell let the α-heated plasma grow to $l_s$ ≈ 12 m inside a 4.8 m coil. A length cap (`ls_cap`, §2.2) now stops the growth at the coil length; the enthalpy it would have carried leaves through the ends as heat.
- All of the plasma's $p\,dV$ work came back at $\eta_1$, including the part driven by α heating. That part is now tracked ($E_{dc}$) and returned at a separate $\eta_{dc}$ (§2.3), scanned from 0 to 0.99.

Rerun at the threshold plasma (§4.4): 0.45 / 1.37 / 4.91 at 10 / 15 / 25 T with the length cap, or 0.43 / 1.08 / 2.53 with $\eta_{dc}$ = 0. The reviewer's 1.26 at 15 T sits inside my 1.08–1.37 bracket, and the reviewer's 3.6 at 25 T sits inside 2.53–4.91. The README no longer quotes 12.

**2. The §1 threshold was stricter than the track's own tornado; temperature is the binding gap. Agreed; fixed.**
At $n_1$ 1e22 and 5 keV, $f_\tau$ 3 gives 1.11 in the rerun (the reviewer found 1.13 in round 1). The threshold in §1 is now read off the global map (issue 3): at 15 T, $Q_{eng}$ ≥ 1 needs $T_{tot,1}$ ≥ 5 keV with $f_\tau$ ≥ 3 (4 keV with $f_\tau$ ≥ 10), or 12 keV at $f_\tau$ 1. The weakest input for D-T now lists the post-merge temperature first, then the coil cap, then confinement.

**3. The requirement map was fixed at $n_1$ 5e21 and CR 5.3, with no tilt filter. Fixed in the code.**
`results/requirement_map_global.csv` (§4.3) takes the best $Q_{eng}$ over $n_1$ ∈ {5e21, 1e22, 3e22}, CR ∈ {3.6, 5.3}, $t_r$ ∈ {5, 20} μs, $r_w$ ∈ {0.4, 0.6} m and four dwells. It keeps only runs that pass the Ma 2025 rotation tilt limit, and it is run at B2max 15 and 25 T and at $\eta_{dc}$ = $\eta_1$ and 0. The 15 T boundary moves from ($T_{tot,1}$ 5 keV, $f_\tau$ 10) to (5 keV, $f_\tau$ 3), mostly at $n_1$ 1e22. At 25 T it moves to ≈ 3 keV. The best 25 T points sit at the top of the $n_1$ grid (3e22), so the 25 T map may be slightly pessimistic. The fixed-$n_1$ map is kept and labelled as such. The corner scans now also include $n_1$ = 3e22, and a new corner, optimistic_measured_25T, reruns the measured corner at a 25 T cap (0.306; §4.1). At the measured temperature (1.5 keV) the global map stays below 1 at both caps: at most 0.28 at 15 T and 0.31 at 25 T, at any $f_\tau$ from 1 to 100.

**4. The headline 0.26 is mostly the no-fusion floor. No change to the result; the point is already in the tables.**
This is a property of the metric, and the reviewer agrees it does not change the verdict. The README reports the fusion-off value with every corner (§4.1), and §1 now says it in the verdict line. After the size grid was widened ($n_1$ up to 3e22, issue 3), the best optimistic_measured D-T machine gives 0.257 with a fusion-off value of 0.257 on the same machine: it is all floor. The machine that maximises fusion gives 0.197 against a fusion-off 0.125. With a 25 T cap (new corner optimistic_measured_25T) fusion does carry part of the best machine, 0.306 against a fusion-off 0.168, and it is still ×3.3 short of 1. The kill does not depend on how the floor is counted: removing the floor lowers every number, and counting it still leaves every measured-input value below 1.

**5. The ion species behind $t_A$ was not stated. Fixed: stated, and checked in the code.**
§2.4 now states that I assume deuterium ($t_A$ 1.54 μs). With hydrogen ($t_A$ 1.09 μs), a given machine ramp maps onto a faster Ma ramp, so each tilt limit is equal or higher (§4.5: at $t_r$ 50 μs, 2.39 → 2.91 without rotation). The corner scans rerun with the hydrogen $t_A$ let more runs through the filter (runs passing: nominal 630 → 672; pessimistic_tilt 336 → 384; optimistic_measured D-He3 and catDD 642 → 660; optimistic_measured_25T D-He3 and catDD 600 → 624; §4.1). No corner $Q_{eng}$ changes in any digit shown (`results/corners.json`, `Q_eng_1Hz_tilt_H`). Deuterium is the stricter choice.

**6. Model-form differences of 10–30% between the two implementations. Acknowledged; partly addressed.**
At the measured corner the reviewer's implementation gives 0.227 against my 0.255 (round 1; 0.257 now), and 0.192 against my 0.197 for the fusion-best machine. Part of the gap comes from i–e exchange during the rise (the reviewer has none, which keeps $T_i$ higher), and part from how the dwell is treated, which the new `ls_cap` and $\eta_{dc}$ inputs now bracket. A 10–30% spread does not touch the verdict: the measured corner must rise ×3.9 (from 0.257 to 1) to survive, or ×3.3 with a 25 T cap. I did not try to remove the remaining spread; it is listed under model limits in §6.
