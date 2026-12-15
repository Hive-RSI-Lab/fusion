# Independent review of track `frc-pulsed` (round 2)

Reviewer scripts are in `review/`: `recompute.py` is my own 0-D shot model and does not import `frc/`; `bench_check.py` checks the benchmarks by hand. Run them with the repo `sys` env, e.g. `python -B research/novel/r2/frc-pulsed/review/recompute.py`. They take seconds. Tags: [M] measured, [X] extrapolated or company claim, [N] new (this review).

## Bottom line

| Verdict in README §1 | Holds? | Why |
|---|---|---|
| D-T pulsed merged-FRC compression: **killed** on measured inputs | **Yes** | My independent model gives $Q_{eng}$ 0.19 (fusion-best machine) and 0.23 (best-$Q_{eng}$ machine) in the optimistic_measured corner [N]. The track gives 0.197 and 0.255. Every bracket I tried stays at 0.15–0.34 (§4). $E_{fus}/E_{circ}$ = 0.047 in both models. |
| D-He3: **killed** | **Yes** | It hits the same field-energy floor. At $T_i$ ≲ 35 keV, D-He3 reactivity is far below D-T, so $E_{fus}/E_{circ}$ ≤ 2e-4 in every corner (README) is the expected order. The code path and ledger are the same as for D-T, which I checked, so the kill follows from the D-T result. |
| Catalysed D-D: **killed** | **Yes** | Same reasoning as D-He3. The track's max($T_i$, 30 keV) evaluation is generous to the concept. |

None of the issues below changes a verdict. Two of them are wording or threshold problems in the "what would it take" text (§5, issues 1–2).

## 1. Rerun

**Reran: yes, reproduced exactly.**
- I copied the track folder to scratch and ran `bash run.sh` with 4 cores under `heavy`. It ran `benchmarks.py`, `scan_reactor.py`, `garage_bench.py` and `tables.py`. It finished with exit 0, about 4 min of compute after the queue wait, with no errors or failed runs in the log.
- All eleven output files are **byte-identical** to the track's committed `results/`: `benchmarks.json`, `corners.json`, `garage.json`, `nominal_DT.json`, `nominal_history.csv`, `requirement_map.csv` (630 rows), `scan_grid.csv`, `tables.md`, `tilt.json`, `tornado.json` and `tornado_threshold.json`.
- The log printed threshold tornado base 1.462. For the garage it printed $I_{pk}$ 277 kA, $B$ 1.01 T and $t_{1/2}$ 3.40 μs, 2 shots for 3σ between $f_{ret}$ 0 and 0.5, and CAD 10,850–30,100.
- I checked the README numbers I used (§1, §3, §4.1, §4.3, §4.4, §4.7) against these files and they match, including optimistic_measured D-T 0.193 / 0.255 / 0.290 at 0.1 / 1 / 10 Hz and the garage cost of 9,850–27,100 without the neutron monitor.

## 2. Code read (physics and units)

I read `frc/constants.py`, `physics.py`, `reactivity.py`, `circuit.py`, `shot.py` and the four scripts. Findings:

- **Pressure balance and profile.** $B_1=\sqrt{2\mu_0 n_1 k(T_i+\bar Z T_e)}$ uses the peak density. The rigid-rotor $\langle\beta\rangle=1-x_s^2/2$ is correct. The volume law $V\propto(\langle\beta\rangle B^2)^{-3/5}$ (written as the ODE $d\ln V=0.6(Q/W-2\,d\ln B-d\ln\beta)$) is the adiabatic $\gamma=5/3$ result. $x_s\propto(\psi B_1/B)^{1/(3+\epsilon)}$ follows Spencer/Ma 2022. Benchmark B1 reproduces the Spencer ratios to 1–3 % (`results/benchmarks.json`). There are no factor-of-2 or 4π errors. Units are SI with keV converted once in `constants.py`.
- **Slough eq. 3** is coded in SI as $3.2\times10^{-15}\sqrt{E}\,x_s^{0.8}r_s^{2.1}n^{0.6}$. My `tau_slough` uses the same form, and I checked it against the paper (§3).
- **Bremsstrahlung** ($5.35\times10^{-37}n_e^2\sqrt{T_e}$ W m⁻³, keV) and Wesson/NRL i–e equilibration are standard. **Fusion**: the Bosch–Hale D-T rate agrees with my own Bosch–Hale implementation.
- **Ledger** (`shot.py: ledger`):
  - $E_{circ}=B_2^2/2\mu_0(\pi r_w^2L_c-V_p)$ with $L_c$ equal to the initial FRC length.
  - Dwell loss is $E_{circ}(1-e^{-2t_d/\tau_{LR}})$.
  - Formation draws $W_1/\eta_{form}$. Compression draws $W_{in}/\sqrt{\eta_{rec}}$ and returns $\sqrt{\eta_{rec}}W_{out}$.
  - Heat is $M E_n+E_{ch,lost}+E_{brem}+E_{trans}+W_{end}$.
  - Recirculation is $draw/\eta_{ch}+f_{aux}\eta_{th}E_{heat}+P_{fixed}/f_{rep}$.
  - I found no double counting. The energy closure residual is ≈0 in every corner (`closure_rel` in `results/corners.json`).
  - Formation loss is not recycled as heat and coil Ohmic loss is not recovered. Both choices are conservative, but small next to $E_{circ}$.
- **No parameter tuned to close the ledger.** The engineering inputs are at the optimistic end (η_form 0.6, τ_LR 0.1 s, η_th 0.45, η_ch 0.95, P_fixed 0.5 MW, η_rec 0.98). Changing them within their ranges does not bring $Q_{eng}$ near 1 with measured physics (§4c).
- **Missing loss channels.** No synchrotron (small at these $T_e$). No impurity line radiation. No neutral or wall recycling. No energy cost of the tritium or blanket plant beyond $P_{fixed}$. Every one of these would lower $Q_{eng}$, so leaving them out favours the concept and the kill only gets stronger.
- **Tilt mapping.** The track maps its ramp to Ma 2025 units through $t_A$ = 0.3 m / $v_A$(0.4 T, 1e21 m⁻³, deuterium) = 1.54 μs. Ma 2022 does not state the species. With hydrogen, $t_A$ ≈ 1.09 μs, which shifts the mapped ramp by about 1.4×. The limit is flat beyond 0.24 $B_{w0}$/μs (CR 3.6, or 5.3 with rotation), so the corners are unaffected.

## 3. Benchmarks and citations (opened by me)

| Source | README claim | What the source says | Result |
|---|---|---|---|
| Binderbauer et al., PRL 105 045003 (2010), C-2 | 250 km/s CTs, >60 % kinetic conversion, $T_t$ > 0.5 keV, lifetime ≤ 2 ms | Text has 250 km/s, >60 % of kinetic energy converted, $T_t$ > 0.5 keV with $T_t$ ≈ 5.5 $T_e$, lifetimes up to 2 ms, ψ ≈ 15 mWb, ⟨β⟩ > 0.7, $n_e$ ~1e20 | Pass |
| Gota et al., Nucl. Fusion 61 106039 (2021), C-2W | merged $T_{tot}$ > 1.5 keV at ~1000 km/s relative | "up to ~1000 km s⁻¹ … total temperature exceeding 1.5 keV" | Pass |
| Helion Trenta announcement | >8 keV $T_i$, ~1 keV $T_e$, D only, no yields | Says ">8 keV ion temperature and 1 keV electron temperatures", deuterium. No density, field or yield given | Pass (treated as [X], correctly) |
| Ma et al. 2025 (tilt in compression) | heating stops at CR 3.6; ≈5.3 with rotation | CR 1.6 / 3 / 3.6 by ramp, 5.3 with rotation | Pass |
| Slough (OSTI 1038663) | eq. 3 τ_N scaling; IPA-C D-T prediction 8.5e11; merged $x_s$ 0.8 | All three present as stated | Pass |
| Ma et al. 2022 (Spencer laws, NIMROD) | Spencer scaling laws; NIMROD agreement to CR ~8 | As stated. Species not given (see §2 tilt mapping) | Pass with a minor caveat |

Benchmark numbers I recomputed by hand (`review/bench_check.py`):
- **B3** (merging): C-2 at 250 km/s gives 0.261 keV at η 0.6 and 0.435 keV at η 1. C-2W at 500 km/s per CT gives 1.04 / 1.74 keV. The speed per CT for 1 / 1.5 / 3 / 5 keV is 489 / 599 / 848 / 1094 km/s. All match the README.
- **B4** (Slough τ for C-2): 0.70–1.40 ms. Matches.
- **B5** (ring-back): Q 15.5, η 0.8164 and $t_{1/2}$ 2.43 μs at 5 mΩ; η 0.922 at 2 mΩ. The Q needed for η 0.8 / 0.9 / 0.95 / 0.98 is 14 / 30 / 61 / 156. Matches.
- **Garage design numbers** (`results/garage.json`): $E_0$ 2.25 kJ, $I_{pk}$ = $V_0\sqrt{C/L}$ = 277 kA and $t_{1/2}$ = 3.40 μs check by hand. The fill is D₂ only, with no tritium.
- Not re-derived: B2 (IPA-C 1.34e12 / 7.27e11 against 8.5e11 [X]) and B6. Not opened: Helion FAQ, the FRX-C/LSM OSTI pages, the C-2W/Norm sustainment paper, PFRC and Kirtley. These do not carry the kill.

## 4. Independent recompute (`review/recompute.py`) [N]

My model shares the track's physics assumptions but none of its code:
- closed-form adiabatic rise;
- explicit-Euler dwell with $x_s$ frozen;
- fixed α retention 0.9 with 15 % to ions;
- closed-form fall;
- the same ledger definitions.

**(a) The decisive number.** This is the fusion-best D-T machine in the optimistic_measured corner: $n_1$ 1e22, $r_w$ 0.6 m, $t_d$ 10 ms, CR 5.3, $T_{tot,1}$ 1.5 keV, $f_\tau$ 3.

| quantity | track | mine |
|---|---|---|
| $B_1$ / $B_2$ (T) | 2.458 / 13.03 | 2.458 / 13.03 |
| $W_1$ (MJ) | 8.52 | 8.52 |
| $x_s$, $r_s$, $l_s$ at peak | 0.479, 0.287 m, 1.545 m | same |
| $T_{i,pk}$ (keV) | 4.75 | 5.27 (I do not exchange i–e during the 5 μs rise) |
| $E_{fus}$ (MJ) | 15.97 | 16.1 |
| $E_{circ}$ (MJ) | 339.4 | 339.4 |
| dwell loss (MJ) | 61.5 | 61.5 |
| $W_{in}$ (MJ) | 38.2 | 36.8 |
| recirculating (MJ) | 112.5 | 109.9 |
| **$Q_{eng}$** | **0.197** | **0.192** |
| fusion-off $Q_{eng}$ | 0.125 | 0.130 |

**(b) Best-$Q_{eng}$ machine** ($r_w$ 0.2, $t_d$ 3 ms): mine 0.227 against the track's 0.255; fusion-off 0.244 against 0.237.

**(c) Brackets on (a).** None reaches 1:

| change to (a) | my $Q_{eng}$ |
|---|---|
| α retention 0 to 1 | ≈0.19 |
| $f_\tau$ 10 or 30 | ≈0.18 |
| dwell 3 ms / 30 ms | 0.20 / 0.15 |
| η_rec 0.995 with τ_LR 0.3 s | 0.34 |

**(d) Beyond the scan ceiling.** The track's density scan stops at $n_1$ = 1e22. Going above it does not help:

| case | my $Q_{eng}$ |
|---|---|
| $n_1$ 3e22, 15 T cap | 0.22 |
| $n_1$ 3e22, 25 T cap | 0.27 |
| $n_1$ 1e23 | 0.25–0.28 |

**(e) Helion-claims corner [X].** CR_eff 4.32, $T_i$ 9.7 keV, $E_{fus}$ 140 MJ, $E_{circ}$ 440 MJ, $Q_{eng}$ 0.597. The track gives 0.601.

**(g) Requirement map** at $n_1$ 5e21, CR 5.3, 15 T. Each cell is mine [track]:

| $T_{tot,1}$ | $f_\tau$ 3 | $f_\tau$ 10 | $f_\tau$ 30 |
|---|---|---|---|
| 2 keV | 0.24 [0.24] | 0.22 [0.22] | 0.21 [0.21] |
| 3 keV | 0.46 [0.45] | 0.54 [0.55] | 0.56 [0.58] |
| 5 keV | 0.93 [0.91] | 1.17 [1.35] | 1.25 [1.56] |
| 8 keV | 1.14 [1.14] | 1.44 [1.76] | 1.55 [2.10] |

The $Q_{eng}$ = 1 boundary sits in the same place in both models: $T_{tot,1}$ ≈ 5 keV. That is 3.3× the best measured merged temperature.

**(f, h) Threshold tornado point** ($T_{tot,1}$ 5, $f_\tau$ 10, $n_1$ 1e22, best dwell ≤ 10 ms):

| coil cap | mine | track |
|---|---|---|
| 10 T | 0.46 | 0.45 |
| 15 T | 1.26 | 1.46 |
| 25 T | 3.6 | 12.2 |

I also ran the track's own `frc.shot.run` from a scratch copy at this point, per dwell. Its 12.2 comes from $t_d$ 10 ms, where $W_{out}$ = 330 MJ ≫ $W_{in}$ = 91 MJ. In the track's volume ODE, alpha heating at fixed $B$ makes the plasma expand and push work back into the coil. That work is returned to the bank at $\sqrt{\eta_{rec}}$, which drives the recirculating energy down to 67 MJ. My model freezes $x_s$ during the dwell and has no such path.

## 5. Issues found (none changes a verdict)

1. **The "12 at 25 T" figure is model-dependent.** It is in README §1 and §4.4 (tornado `B2max` hi). It depends on alpha-driven plasma expansion during the dwell being turned back into stored bank energy at ~99 % efficiency, which is a direct-conversion path. My model without that path gives 3.6. Both are above 1, so the qualitative statement ("needs ≥ 20 T") stands. But the number should carry that caveat. It has no effect on the measured corner, where $E_{fus}$ is small.
2. **The threshold statement in §1 is stricter than the track's own tornado.** §1 says reaching $Q_{eng}$ ≥ 1 needs $T_{tot,1}$ ≥ 5 keV **and** $f_\tau$ ≥ 10. That comes from the requirement map at $n_1$ 5e21. At $n_1$ 1e22 the track's own `tornado_threshold.json` gives $Q_{eng}$ 1.13 at $f_\tau$ 3, and I get ≈1.1 there too. So at the higher density, $f_\tau$ ≈ 3 (the C-2-supported value) is enough once $T_{tot,1}$ ≈ 5 keV. Either way, the binding gap is the post-merge temperature (1.5 keV measured against ≈5 keV needed). The kill stands, and the "weakest input" ranking in §1 arguably should put temperature first, not confinement.
3. **The requirement map holds $n_1$ at 5e21 and CR at 5.3 and has no tilt filter.** The README says so, but readers may take the map as the global boundary. Points 1–2 show that the boundary moves somewhat with $n_1$ and the coil cap.
4. **The headline $Q_{eng}$ 0.26 is mostly the no-fusion floor** (fusion-off 0.24). The README says this openly. It is a feature of the metric, not an error.
5. **The species behind $t_A$ in the tilt mapping is unstated** (§2). It has no effect on the corners.
6. **Model differences of 10–30 % at fixed inputs.** These come from i–e exchange during the rise and the dwell treatment, with best-$Q_{eng}$ 0.255 against my 0.227. They are far from the factor ≈4 needed to flip the D-T verdict.

## 6. What I did not check

- Benchmark B2/B6 arithmetic.
- The garage item prices and the per-shot ring-back scatter (σ_η 0.006). Both are assumed inputs. The ±0.2 $f_{ret}$ figure follows from the assumed 20 % excluded-flux error on $W_p$.
- The D-He3 and catalysed D-D branches, beyond reading the shared code path.
- The 10 Hz figure (0.29) in my own model. It was reproduced by the rerun, and rep rate only enters through $P_{fixed}/f_{rep}$.
