# Blanket energy multiplication M and TBR for non-fissile blankets (round 2, track `blanket-gain`)

Rerun everything with one command from the repo root: `bash research/novel/r2/blanket-gain/run.sh`. It writes every number below to `results/` as CSV/JSON. `QUICK=1` gives a low-statistics smoke run.

**Bottom line.**
- Non-fissile blankets can reach $M_{bb}\approx1.6$ while keeping TBR ≥ 1.15 (1-D/2-D, no ports). That takes FLiBe behind a **15-20 cm beryllium** multiplier in a closed geometry (sphere or torus). The usual 5 cm of Be gives 1.25-1.31.
- Against round 1's M = 1.1, that lowers the plasma gain needed for $Q_{eng}=1$ by **19 % (electrode pinch), 27 % (torus, IFE chambers)** and only **5-11 % (open centrifugal mirror)**.
- No round-1 survivor changes class. Every one that already cleared $Q_{eng}\ge1$ clears it with more margin. The two that missed (SFS at a 1 µs burn, mirror without direct conversion) still miss, unless the electrode and shield heat is recovered at blanket grade. Counting that heat ($M_{all}$) puts them just over the line, at $Q_{eng}$ = 1.019 and 1.022.
- An independent review (`REVIEW.md`) found no verdict that changes. Its open points are answered under "Response to review" below. The points: a thick-Be benchmark, the torus inboard fit, ports, seeds and a B1 geometry bug.
- A subcritical DU/Th hybrid (side section) is the only large-M route. It is a fission product and is fenced off from the verdicts.

## Verdicts

The gain variable is $x$: $Q_d$ for SFS, $Q_p$ for the mirror, $Q$ for ARC/QI, $Q_f$ for LiquidLine, $G$ for UV-FI/SteadyMag/MagFuse. "Required" means the $x$ that gives $Q_{eng}=1$.

How M is chosen:
- Each concept's M is the best $M_{bb}$ in its own geometry among stacks with TBR ≥ 1.15 (no ports, about TBR_3D ≥ 1.05).
- The TBR ≥ 1.05 value is given where it differs.
- The r1 value is round 1's assumption[^r1], which this work reproduces (`results/plant_check.csv`).

All numbers are [N] from `results/plant.csv` and `results/m_by_geometry.csv`.

### Round-1 survivors: what the achievable M does to required gain

| Concept (r1 design point) | Geometry, stack | $M_{bb}$ (TBR) | Required $x$ for $Q_{eng}=1$: r1 → this work | Change | $Q_{eng}$ at the r1 design point: r1 → this work | Verdict |
|---|---|---|---|---|---|---|
| SFS pinch, no recovery, 3 µs ($Q_d=3.5$) | pinch_electrode, FLiBe90+Be20 | 1.408 (1.172) | $Q_d$ 1.646 → **1.341** | **−18.6 %** | 1.72 → **2.03** | survives |
| SFS pinch, r = 0.8 recovery, 3 µs | same | 1.408 | $Q_d$ 0.831 → 0.677 | −18.6 % | 3.41 → 4.14 | survives |
| SFS pinch, no recovery, 1 µs ($Q_d=1.27$) | same | 1.408 | $Q_d$ 1.646 → 1.341 | −18.6 % | 0.854 → **0.966 (still < 1)** | survives only at ≥ 3 µs |
| Centrifugal mirror, $\eta_{dc}=0.6$ ($Q_p=1.51$) | mirror_rod, HCPB60_x3_t80 | 1.173 (1.346) | $Q_p$ 0.911 → **0.870** | **−4.5 %** (−11.1 % with FLiBe90+Be15, M 1.295, TBR 1.132) | 1.25 → 1.28 (1.33) | survives |
| Centrifugal mirror, $\eta_{dc}=0$ | same | 1.173 | $Q_p$ 1.818 → 1.724 | −5.1 % (−12.6 %) | 0.888 → **0.918 (0.968), still < 1** | survives only with direct conversion |
| ARC-class tokamak ($Q=13.6$) | torus, FLiBe90+Be20 | 1.596 (1.177) | $Q$ 6.06 → **4.43** | **−26.9 %** | 2.08 → **2.80** | survives |
| QI stellarator, $\rho=2$ ($Q=9.06$) | torus, FLiBe90+Be20 | 1.596 | $Q$ 4.29 → 2.91 | −32.3 % (r1 used M = 1.0) | 1.90 → 2.72 | survives |
| LiquidLine ($Q_f=4.75$) | sphere, FLiBe90+Be20 | 1.593 (1.236) | $Q_f$ 2.29 → **1.68** | −26.7 % | 2.08 → 2.84 | survives |
| UV-FI, $\eta_d=0.07$ ($G=40$) | sphere, FLiBe90+Be20 | 1.593 | $G$ 29.4 → **21.5** | −26.7 % | 1.36 → 1.86 | survives |
| SteadyMag, $\eta_L=0.10$ ($G=30$) | sphere, FLiBe90+Be20 | 1.593 | $G$ 22.8 → 17.3 | −24.0 % (r1 used M = 1.15) | 1.32 → 1.73 | survives |
| MagFuse, L = 1 cm ($G=37$) | sphere, FLiBe90+Be20 | 1.593 | $G$ 21.8 → 15.9 | −26.7 % | 1.70 → 2.32 | survives |
| D-He3 ST (hot ion) | torus, FLiBe90+Be20 | 1.596 | n/a (5 % neutron share) | — | 1.35 → 1.39 | survives; M is irrelevant to it |

Notes on the table:
- **The downside matters as much as the upside.** If a concept is built with the weakest stack that still breeds (PbLi90, no multiplier), $M_{bb}$ falls to 1.00-1.12 in these geometries. The required gain then *rises* by 1-8 % over round 1. For SFS, required $Q_d$ goes to 1.747 (+6.1 %); for the mirror, +6.9 to +8.0 %.
- Round 1's blanket-blind "M = 1.1" was therefore neither conservative nor optimistic. It sits in the middle of a 1.0-1.6 range that the blanket choice sets.
- PolAC, DNP, the garage micro-pinch and the lock-in spectrometer have no D-T blanket, so M does not apply to them.

### Blanket options

| Option | Best $M_{bb}$ under a TBR floor [N] | Verdict | Q_eng effect | Weakest input |
|---|---|---|---|---|
| **FLiBe + thick Be (15-20 cm), Li-6 7.5-90 %** | sphere 1.593-1.601 (TBR 1.19-1.24); torus 1.596 (1.177); electrode pinch 1.408 (1.172); open mirror 1.295 (Be15, 1.132) | **promoted** | Required gain −19 to −27 % vs M = 1.1 in closed or near-closed geometry | ~40 m³ / 70 t of Be in an ARC-size machine; FW heat 1.24 → 2.87 MeV/n and armour 0.50 → 1.34 MeV/n, Be5 → Be20; Be multiplication benchmarked on Be spheres up to 19.8 cm (C/E 0.97-1.04, rising with thickness); a 4 % void port costs about 6.5 % of M (an upper bound) |
| FLiBe + 5-10 cm Be (ARC-like) | torus 1.277 (5 cm) / 1.434 (10 cm, Li-6 7.5 %) | survives | −11 % / −20 % | same as above, smaller |
| HCPB: Li4SiO4 + Be pebbles (Be:ceramic 3:1, Li-6 60 %, 80 cm) | sphere 1.347 (TBR 1.567); torus 1.309 (1.490); mirror_rod 1.173 (1.346) | survives | −13 % (torus); the best option for the open mirror under TBR ≥ 1.15 | pebble-bed Be content and packing; B2 benchmark shows the 1-D TBR is 8.7 % high |
| PbLi (Li-6 30-90 %), no Be | sphere 1.16-1.19; torus 1.116; electrode pinch 1.022 | survives as a breeder; **killed as an M lever** | −6 % (sphere, best PbLi) to +6 % (electrode pinch; worse than r1's 1.1) | Pb captures and the heat in the shield (M_all − M_bb 0.18 for PbLi90 in the electrode pinch; up to 0.31 for thin low-enrichment PbLi in the sphere) |
| PbLi + 5 cm Be | sphere 1.300 (1.245); torus 1.297 (1.171) | survives | −13 % | same Be issues as above, smaller |
| Pb as multiplier in FLiBe or Li (5-10 cm) | FLiBe90+Pb10 sphere 1.147 (TBR 1.443) vs 1.122 without | **killed** as an M lever (a TBR lever only) | ≈ −3 % (M 1.147 gives −3.4 %) | Pb(n,2n) gives neutrons, not heat: each neutron gained costs ~7 MeV of threshold energy |
| Li-6 enrichment (7.5 → 90 %) | ΔM ≤ 0.02 at fixed stack (Be10: 1.406 → 1.386) | **killed** as an M lever; useful as TBR margin for thick Be (Be20: TBR 1.194 → 1.236) | none | — |
| Liquid Li (Li-6 90 %) + 5 cm Be | sphere 1.261 (1.357); 1.151 without Be | survives | −10 % | fire safety and MHD (not modelled) |
| **Side:** fresh-DU subcritical hybrid on the SFS pinch | $M_{bb}$ = 6.18 at $k_{eff}$ = 0.21, TBR 1.157 | survives *as a different product* (side section; not counted above) | SFS required $Q_d$ 1.646 → 0.346 (−79 %) | It is a plutonium producer: 0.855 Pu-239 per source neutron, about 380 kg/yr per 100 MW fusion |
| **Side:** fresh-Th hybrid | $M_{bb}$ = 1.79, TBR 0.940 | **killed** in this stack (fails TBR); without reprocessing, k ≤ 0.78 | SFS Q_d −34 %, but TBR < 1 | U-233 build-up; reprocessing limit[^llnl] |

## Results

All values in this section are [N], from OpenMC 0.16.0 with ENDF/B-VIII.0 (method and benchmark below). One standard deviation is ≤ 0.005 on TBR and ≤ 0.003 on M unless the table says otherwise. TBR is the no-ports value; multiply by about 0.92 for a 3-D estimate (B2 benchmark, 1.37/1.489). The per-stack port check (Response to review, C4) puts that 0.92 at a void port of about 4.5 % of the solid angle for HCPB and about 6.5 % for FLiBe+Be20. The same 4 % port multiplies $M_{bb}$ by 0.93-0.94, which is a pessimistic bound because a real port is not empty.

### 1. Best M per blanket family (spherical shell, 1-D)

Best $M_{bb}$ subject to a TBR floor (`results/pareto.csv`).

| Family | Floor | Best case | $M_{bb}$ | $M_{all}$ | TBR (1-D) | TBR 3-D est. |
|---|---|---|---|---|---|---|
| flibe | TBR_1D>=1.15 | `flibe7.5_bz100_Be20` | 1.601 | 1.602 | 1.194 | 1.099 |
| flibe | TBR_1D>=1.05 | `flibe7.5_bz100_Be20` | 1.601 | 1.602 | 1.194 | 1.099 |
| flibe | TBR_3Dest>=1.05 | `flibe7.5_bz100_Be20` | 1.601 | 1.602 | 1.194 | 1.099 |
| flibe | none (max M) | `flibe7.5_bz100_Be30` | 1.724 | 1.724 | 1.003 | 0.923 |
| pbli | TBR_1D>=1.15 | `pbli30_bz80_Be5` | 1.300 | 1.341 | 1.245 | 1.146 |
| pbli | TBR_1D>=1.05 | `pbli30_bz80_Be5` | 1.300 | 1.341 | 1.245 | 1.146 |
| pbli | TBR_3Dest>=1.05 | `pbli30_bz80_Be5` | 1.300 | 1.341 | 1.245 | 1.146 |
| pbli | none (max M) | `pbli30_bz80_Be5` | 1.300 | 1.341 | 1.245 | 1.146 |
| hcpb | TBR_1D>=1.15 | `hcpb60_bz80_x3` | 1.347 | 1.364 | 1.567 | 1.442 |
| hcpb | TBR_1D>=1.05 | `hcpb60_bz80_x3` | 1.347 | 1.364 | 1.567 | 1.442 |
| hcpb | TBR_3Dest>=1.05 | `hcpb60_bz80_x3` | 1.347 | 1.364 | 1.567 | 1.442 |
| hcpb | none (max M) | `hcpb60_bz80_x3` | 1.347 | 1.364 | 1.567 | 1.442 |
| li | TBR_1D>=1.15 | `li90_bz80_Be5` | 1.261 | 1.284 | 1.357 | 1.249 |
| li | TBR_1D>=1.05 | `li90_bz80_Be5` | 1.261 | 1.284 | 1.357 | 1.249 |
| li | TBR_3Dest>=1.05 | `li90_bz80_Be5` | 1.261 | 1.284 | 1.357 | 1.249 |
| li | none (max M) | `li90_bz80_Be5` | 1.261 | 1.284 | 1.357 | 1.249 |

### 2. The thick-beryllium trend (FLiBe, 100 cm breeding zone, sphere)

$M_{bb}$ / TBR versus Be thickness (`results/sphere_scan.csv`). TBR peaks near 10 cm of Be; M keeps rising because Be(n,2n) neutrons are later captured in Li-6 and F/Be with heat release, while more of them are lost to (n,γ) capture instead of breeding.

| Be (cm) | Li-6 7.5 % | Li-6 90 % |
|---|---|---|
| 0 | 1.126 / 1.150 | 1.122 / 1.127 |
| 2 | 1.186 / 1.211 | 1.175 / 1.232 |
| 5 | 1.271 / 1.273 | 1.254 / 1.329 |
| 10 | 1.406 / 1.303 | 1.386 / 1.365 |
| 15 | 1.519 / 1.271 | 1.502 / 1.316 |
| 20 | 1.601 / 1.194 | 1.593 / 1.236 |
| 30 | 1.724 / 1.003 | 1.718 / 1.024 |

### 3. Selected sphere cases: Pb multiplier, Li-6 enrichment, PbLi, HCPB, liquid Li

| Case | $M_{bb}$ | $M_{all}$ | TBR | Be (n,2n)/n (incl. Be in FLiBe) | Pb (n,2n)/n | (n,γ)/n |
|---|---|---|---|---|---|---|
| `flibe7.5_bz100` | 1.126 | 1.127 | 1.150 | 0.136 | 0.000 | 0.106 |
| `flibe90_bz100` | 1.122 | 1.122 | 1.127 | 0.131 | 0.000 | 0.017 |
| `flibe7.5_bz100_Pb5` | 1.149 | 1.150 | 1.283 | 0.095 | 0.236 | 0.145 |
| `flibe7.5_bz100_Pb10` | 1.163 | 1.163 | 1.365 | 0.064 | 0.397 | 0.183 |
| `flibe90_bz100_Pb5` | 1.138 | 1.139 | 1.321 | 0.091 | 0.235 | 0.032 |
| `flibe90_bz100_Pb10` | 1.147 | 1.147 | 1.443 | 0.062 | 0.397 | 0.049 |
| `pbli7.5_bz50` | 1.024 | 1.333 | 0.574 | 0.000 | 0.589 | 1.099 |
| `pbli7.5_bz80` | 1.150 | 1.268 | 0.847 | 0.000 | 0.594 | 0.835 |
| `pbli7.5_bz100` | 1.188 | 1.245 | 0.943 | 0.000 | 0.594 | 0.742 |
| `pbli30_bz50` | 1.047 | 1.273 | 0.978 | 0.000 | 0.588 | 0.699 |
| `pbli30_bz80` | 1.141 | 1.214 | 1.258 | 0.000 | 0.593 | 0.425 |
| `pbli30_bz100` | 1.165 | 1.197 | 1.338 | 0.000 | 0.593 | 0.346 |
| `pbli60_bz50` | 1.066 | 1.240 | 1.177 | 0.000 | 0.587 | 0.493 |
| `pbli60_bz80` | 1.145 | 1.192 | 1.422 | 0.000 | 0.591 | 0.257 |
| `pbli60_bz100` | 1.163 | 1.181 | 1.481 | 0.000 | 0.592 | 0.201 |
| `pbli90_bz50` | 1.080 | 1.222 | 1.276 | 0.000 | 0.585 | 0.386 |
| `pbli90_bz80` | 1.147 | 1.182 | 1.486 | 0.000 | 0.590 | 0.185 |
| `pbli90_bz100` | 1.159 | 1.173 | 1.527 | 0.000 | 0.590 | 0.141 |
| `pbli30_bz80_Be5` | 1.300 | 1.341 | 1.245 | 0.344 | 0.423 | 0.563 |
| `pbli90_bz80_Be5` | 1.289 | 1.310 | 1.458 | 0.344 | 0.421 | 0.344 |
| `hcpb30_bz50_x0` | 1.034 | 1.128 | 0.890 | 0.000 | 0.000 | 0.158 |
| `hcpb30_bz50_x1` | 1.188 | 1.287 | 1.221 | 0.420 | 0.000 | 0.213 |
| `hcpb30_bz50_x2` | 1.246 | 1.351 | 1.320 | 0.577 | 0.000 | 0.262 |
| `hcpb30_bz50_x3` | 1.275 | 1.382 | 1.350 | 0.657 | 0.000 | 0.304 |
| `hcpb30_bz50_x4` | 1.296 | 1.405 | 1.366 | 0.708 | 0.000 | 0.336 |
| `hcpb60_bz50_x0` | 1.050 | 1.127 | 0.904 | 0.000 | 0.000 | 0.109 |
| `hcpb60_bz50_x1` | 1.190 | 1.279 | 1.251 | 0.414 | 0.000 | 0.158 |
| `hcpb60_bz50_x2` | 1.245 | 1.340 | 1.367 | 0.573 | 0.000 | 0.195 |
| `hcpb60_bz50_x3` | 1.274 | 1.372 | 1.421 | 0.654 | 0.000 | 0.223 |
| `hcpb60_bz50_x4` | 1.288 | 1.391 | 1.437 | 0.703 | 0.000 | 0.249 |
| `hcpb90_bz50_x0` | 1.059 | 1.126 | 0.879 | 0.000 | 0.000 | 0.088 |
| `hcpb90_bz50_x1` | 1.194 | 1.275 | 1.253 | 0.410 | 0.000 | 0.130 |
| `hcpb90_bz50_x2` | 1.245 | 1.335 | 1.381 | 0.566 | 0.000 | 0.164 |
| `hcpb90_bz50_x3` | 1.270 | 1.362 | 1.434 | 0.649 | 0.000 | 0.184 |
| `hcpb90_bz50_x4` | 1.289 | 1.386 | 1.469 | 0.698 | 0.000 | 0.209 |
| `hcpb60_bz80_x2` | 1.313 | 1.331 | 1.501 | 0.608 | 0.000 | 0.094 |
| `hcpb60_bz80_x3` | 1.347 | 1.364 | 1.567 | 0.695 | 0.000 | 0.115 |
| `hcpb60_bz50_x3_rho2.2` | 1.273 | 1.377 | 1.411 | 0.663 | 0.000 | 0.239 |
| `li7.5_bz80_Pb5` | 1.095 | 1.206 | 1.338 | 0.000 | 0.232 | 0.272 |
| `li7.5_bz80_Pb10` | 1.109 | 1.209 | 1.382 | 0.000 | 0.394 | 0.284 |
| `li90_bz80_Pb5` | 1.155 | 1.179 | 1.331 | 0.000 | 0.230 | 0.040 |
| `li90_bz80_Pb10` | 1.157 | 1.174 | 1.463 | 0.000 | 0.392 | 0.042 |

### 4. The same stacks in six geometries

$M_{bb}$ / TBR (`results/geom_scan.csv`). `pinch_blanket` is a cylinder with full axial blanket; `pinch_electrode` has electrodes and no blanket on the ends; `mirror_norod` is a long open cylinder; `mirror_rod` adds the centrifugal-mirror axial rod inside the plasma.

| Stack | sphere | torus | pinch_blanket | pinch_electrode | mirror_norod | mirror_rod |
|---|---|---|---|---|---|---|
| FLiBe90+Be5_t100 | 1.254 / 1.329 | 1.277 / 1.376 | 1.261 / 1.382 | 1.155 / 1.251 | 1.226 / 1.334 | 1.129 / 1.203 |
| FLiBe90+Pb10_t100 | 1.147 / 1.443 | 1.149 / 1.478 | 1.146 / 1.480 | 1.043 / 1.313 | 1.101 / 1.404 | 1.014 / 1.248 |
| FLiBe7.5_t100 | 1.126 / 1.150 | 1.124 / 1.134 | 1.123 / 1.172 | 1.023 / 1.045 | 1.081 / 1.101 | 1.001 / 1.008 |
| PbLi90_t80 | 1.147 / 1.486 | 1.116 / 1.366 | 1.134 / 1.442 | 1.022 / 1.256 | 1.089 / 1.358 | 1.000 / 1.206 |
| HCPB60_x3_t50 | 1.274 / 1.421 | 1.226 / 1.312 | 1.264 / 1.419 | 1.148 / 1.272 | 1.219 / 1.355 | 1.124 / 1.243 |
| FLiBe7.5+Be10_t100 | 1.406 / 1.303 | 1.434 / 1.304 | 1.400 / 1.383 | 1.271 / 1.227 | 1.357 / 1.273 | 1.233 / 1.137 |
| PbLi30+Be5_t80 | 1.300 / 1.245 | 1.297 / 1.171 | 1.287 / 1.277 | 1.155 / 1.097 | 1.240 / 1.175 | 1.129 / 1.022 |
| HCPB60_x3_t80 | 1.347 / 1.567 | 1.309 / 1.490 | 1.331 / 1.560 | 1.206 / 1.394 | 1.273 / 1.470 | 1.173 / 1.346 |
| FLiBe90+Be15_t100 | 1.502 / 1.316 | 1.517 / 1.291 | 1.485 / 1.407 | 1.345 / 1.251 | 1.437 / 1.279 | 1.295 / 1.132 |
| FLiBe90+Be20_t100 | 1.593 / 1.236 | 1.596 / 1.177 | 1.561 / 1.329 | 1.408 / 1.172 | 1.510 / 1.182 | 1.354 / 1.048 |

Open machines lose energy outside the blanket. $M_{all}-M_{bb}$ (heat in the rod, end plugs or electrodes, which a plant may or may not recover at high grade) and leakage:

| Stack | Geometry | $M_{bb}$ | $M_{all}$ | $M_{all}-M_{bb}$ | leakage/n |
|---|---|---|---|---|---|
| FLiBe90+Be5_t100 | pinch_electrode | 1.155 | 1.269 | 0.114 | 0.008 |
| FLiBe90+Be5_t100 | mirror_rod | 1.129 | 1.236 | 0.108 | 0.069 |
| FLiBe90+Pb10_t100 | pinch_electrode | 1.043 | 1.167 | 0.125 | 0.008 |
| FLiBe90+Pb10_t100 | mirror_rod | 1.014 | 1.123 | 0.109 | 0.075 |
| FLiBe7.5_t100 | pinch_electrode | 1.023 | 1.144 | 0.121 | 0.008 |
| FLiBe7.5_t100 | mirror_rod | 1.001 | 1.105 | 0.105 | 0.071 |
| PbLi90_t80 | pinch_electrode | 1.022 | 1.206 | 0.184 | 0.013 |
| PbLi90_t80 | mirror_rod | 1.000 | 1.147 | 0.147 | 0.088 |
| HCPB60_x3_t50 | pinch_electrode | 1.148 | 1.359 | 0.211 | 0.023 |
| HCPB60_x3_t50 | mirror_rod | 1.124 | 1.292 | 0.167 | 0.082 |
| FLiBe7.5+Be10_t100 | pinch_electrode | 1.271 | 1.405 | 0.134 | 0.008 |
| FLiBe7.5+Be10_t100 | mirror_rod | 1.233 | 1.362 | 0.129 | 0.083 |
| PbLi30+Be5_t80 | pinch_electrode | 1.155 | 1.356 | 0.201 | 0.013 |
| PbLi30+Be5_t80 | mirror_rod | 1.129 | 1.300 | 0.172 | 0.095 |
| HCPB60_x3_t80 | pinch_electrode | 1.206 | 1.349 | 0.142 | 0.011 |
| HCPB60_x3_t80 | mirror_rod | 1.173 | 1.284 | 0.111 | 0.074 |
| FLiBe90+Be15_t100 | pinch_electrode | 1.345 | 1.479 | 0.134 | 0.008 |
| FLiBe90+Be15_t100 | mirror_rod | 1.295 | 1.429 | 0.134 | 0.084 |
| FLiBe90+Be20_t100 | pinch_electrode | 1.408 | 1.551 | 0.143 | 0.008 |
| FLiBe90+Be20_t100 | mirror_rod | 1.354 | 1.496 | 0.142 | 0.089 |

Electrode-pinch variants (stack FLiBe90+Be5_t100; the base case is length 400 cm, bore radius 25 cm, where it gives $M_{bb}$ 1.155, TBR 1.251). The electrode ends see a smaller solid angle as the pinch gets longer or its bore narrower, so $M_{bb}$ and TBR rise; a 150 cm column loses about 0.16 in $M_{bb}$.

| Variant | $M_{bb}$ | $M_{all}$ | TBR | leakage/n |
|---|---|---|---|---|
| pinch_electrode_L150 | 0.998 | 1.280 | 1.059 | 0.0185 |
| pinch_electrode_L300 | 1.123 | 1.273 | 1.210 | 0.0101 |
| pinch_electrode_L500 | 1.177 | 1.268 | 1.278 | 0.0062 |
| pinch_electrode_r15 | 1.182 | 1.264 | 1.297 | 0.0053 |
| pinch_electrode_r40 | 1.117 | 1.277 | 1.196 | 0.0114 |

### 5. M chosen for each geometry

(`results/m_by_geometry.csv`)

| Geometry | TBR ≥ 1.05: stack, $M_{bb}$ (TBR) | TBR ≥ 1.15: stack, $M_{bb}$ (TBR) | lowest-M stack (TBR ≥ 1.15) | max $M_{bb}$ any TBR |
|---|---|---|---|---|
| mirror_norod | FLiBe90+Be20_t100, 1.510 (1.182) | FLiBe90+Be20_t100, 1.510 (1.182) | PbLi90_t80, 1.089 | 1.510 |
| mirror_rod | FLiBe90+Be15_t100, 1.295 (1.132) | HCPB60_x3_t80, 1.173 (1.346) | PbLi90_t80, 1.000 | 1.354 |
| pinch_blanket | FLiBe90+Be20_t100, 1.561 (1.329) | FLiBe90+Be20_t100, 1.561 (1.329) | FLiBe7.5_t100, 1.123 | 1.561 |
| pinch_electrode | FLiBe90+Be20_t100, 1.408 (1.172) | FLiBe90+Be20_t100, 1.408 (1.172) | PbLi90_t80, 1.022 | 1.408 |
| pinch_electrode_L150 | FLiBe90+Be5_t100, 0.998 (1.059) | none meets the floor | – | 0.998 |
| pinch_electrode_L300 | FLiBe90+Be5_t100, 1.123 (1.210) | FLiBe90+Be5_t100, 1.123 (1.210) | FLiBe90+Be5_t100, 1.123 | 1.123 |
| pinch_electrode_L500 | FLiBe90+Be5_t100, 1.177 (1.278) | FLiBe90+Be5_t100, 1.177 (1.278) | FLiBe90+Be5_t100, 1.177 | 1.177 |
| pinch_electrode_r15 | FLiBe90+Be5_t100, 1.182 (1.297) | FLiBe90+Be5_t100, 1.182 (1.297) | FLiBe90+Be5_t100, 1.182 | 1.182 |
| pinch_electrode_r40 | FLiBe90+Be5_t100, 1.117 (1.196) | FLiBe90+Be5_t100, 1.117 (1.196) | FLiBe90+Be5_t100, 1.117 | 1.117 |
| sphere | FLiBe90+Be20_t100, 1.593 (1.236) | FLiBe90+Be20_t100, 1.593 (1.236) | FLiBe7.5_t100, 1.126 | 1.593 |
| torus | FLiBe90+Be20_t100, 1.596 (1.177) | FLiBe90+Be20_t100, 1.596 (1.177) | PbLi90_t80, 1.116 | 1.596 |

The `pinch_electrode_*` rows only carry the FLiBe90+Be5 stack (sensitivity runs), so their pick is that stack by construction.

### 6. Plant balance: required gain for $Q_{eng}=1$

Selected cases from `results/plant.csv` (filter below the table). Change is relative to the r1 assumption row. HYBRID rows belong to the side section and are not used in any verdict.

| Concept | Case | Stack | M | Gain var. | Design-point gain | $Q_{eng}$ there | Required gain | Change |
|---|---|---|---|---|---|---|---|---|
| SFS pinch, no recovery, 3 us | r1 assumption | – | 1.100 | Q_d | 3.5 | 1.721 | 1.646 | 0.0 % |
| SFS pinch, no recovery, 3 us | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.408 | Q_d | 3.5 | 2.031 | 1.341 | -18.6 % |
| SFS pinch, no recovery, 3 us | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.022 | Q_d | 3.5 | 1.642 | 1.747 | 6.1 % |
| SFS pinch, no recovery, 3 us | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.551 | Q_d | 3.5 | 2.175 | 1.234 | -25.0 % |
| SFS pinch, no recovery, 3 us | HYBRID DU k=0.2097 | eps=0.0 TBR=1.1568 | 6.177 | Q_d | 3.5 | 6.838 | 0.346 | -79.0 % |
| SFS pinch, no recovery, 3 us | HYBRID DU k=0.9 | eps=0.1055 TBR=7.6478 | 104.679 | Q_d | 3.5 | 106.129 | 0.021 | -98.7 % |
| SFS pinch, no recovery, 3 us | HYBRID DU k=0.95 | eps=0.1156 TBR=15.2438 | 219.623 | Q_d | 3.5 | 221.992 | 0.01 | -99.4 % |
| SFS pinch, no recovery, 3 us | HYBRID Th k=0.031 | eps=0.0 TBR=0.9398 | 1.785 | Q_d | 3.5 | 2.411 | 1.092 | -33.7 % |
| SFS pinch, no recovery, 3 us | HYBRID Th k=0.9 | eps=0.187 TBR=6.498 | 92.228 | Q_d | 3.5 | 93.578 | 0.024 | -98.5 % |
| SFS pinch, no recovery, 3 us | HYBRID Th k=0.95 | eps=0.2029 TBR=13.1364 | 198.769 | Q_d | 3.5 | 200.971 | 0.011 | -99.3 % |
| SFS pinch, r=0.8 recovery, 3 us | r1 assumption | – | 1.100 | Q_d | 3.5 | 3.414 | 0.831 | 0.0 % |
| SFS pinch, r=0.8 recovery, 3 us | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.408 | Q_d | 3.5 | 4.136 | 0.677 | -18.6 % |
| SFS pinch, r=0.8 recovery, 3 us | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.022 | Q_d | 3.5 | 3.232 | 0.882 | 6.1 % |
| SFS pinch, r=0.8 recovery, 3 us | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.551 | Q_d | 3.5 | 4.472 | 0.623 | -25.0 % |
| SFS pinch, no recovery, 1 us | r1 assumption | – | 1.100 | Q_d | 1.27 | 0.854 | 1.646 | 0.0 % |
| SFS pinch, no recovery, 1 us | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.408 | Q_d | 1.27 | 0.966 | 1.341 | -18.6 % |
| SFS pinch, no recovery, 1 us | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.022 | Q_d | 1.27 | 0.825 | 1.747 | 6.1 % |
| SFS pinch, no recovery, 1 us | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.551 | Q_d | 1.27 | 1.019 | 1.234 | -25.0 % |
| Centrifugal mirror, eta_dc=0 | r1 assumption | – | 1.100 | Q_p | 1.51 | 0.888 | 1.818 | 0.0 % |
| Centrifugal mirror, eta_dc=0 | best M_bb, TBR>=1.05 | FLiBe90+Be15_t100 | 1.295 | Q_p | 1.51 | 0.968 | 1.588 | -12.6 % |
| Centrifugal mirror, eta_dc=0 | best M_all, TBR>=1.05 | FLiBe90+Be15_t100 (incl. shield/electrode heat) | 1.429 | Q_p | 1.51 | 1.022 | 1.461 | -19.6 % |
| Centrifugal mirror, eta_dc=0 | best M_bb, TBR>=1.15 | HCPB60_x3_t80 | 1.173 | Q_p | 1.51 | 0.918 | 1.724 | -5.1 % |
| Centrifugal mirror, eta_dc=0 | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.000 | Q_p | 1.51 | 0.847 | 1.963 | 8.0 % |
| Centrifugal mirror, eta_dc=0 | best M_all, TBR>=1.15 | HCPB60_x3_t80 (incl. shield/electrode heat) | 1.284 | Q_p | 1.51 | 0.963 | 1.6 | -12.0 % |
| Centrifugal mirror, eta_dc=0.6 | r1 assumption | – | 1.100 | Q_p | 1.51 | 1.252 | 0.911 | 0.0 % |
| Centrifugal mirror, eta_dc=0.6 | best M_bb, TBR>=1.05 | FLiBe90+Be15_t100 | 1.295 | Q_p | 1.51 | 1.332 | 0.809 | -11.1 % |
| Centrifugal mirror, eta_dc=0.6 | best M_all, TBR>=1.05 | FLiBe90+Be15_t100 (incl. shield/electrode heat) | 1.429 | Q_p | 1.51 | 1.386 | 0.752 | -17.4 % |
| Centrifugal mirror, eta_dc=0.6 | best M_bb, TBR>=1.15 | HCPB60_x3_t80 | 1.173 | Q_p | 1.51 | 1.282 | 0.87 | -4.5 % |
| Centrifugal mirror, eta_dc=0.6 | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.000 | Q_p | 1.51 | 1.211 | 0.973 | 6.9 % |
| Centrifugal mirror, eta_dc=0.6 | best M_all, TBR>=1.15 | HCPB60_x3_t80 (incl. shield/electrode heat) | 1.284 | Q_p | 1.51 | 1.327 | 0.814 | -10.6 % |
| Centrifugal mirror, eta_dc=0.6, Q_p=7 | r1 assumption | – | 1.100 | Q_p | 7.0 | 3.56 | 0.911 | 0.0 % |
| Centrifugal mirror, eta_dc=0.6, Q_p=7 | best M_bb, TBR>=1.05 | FLiBe90+Be15_t100 | 1.295 | Q_p | 7.0 | 3.929 | 0.809 | -11.1 % |
| Centrifugal mirror, eta_dc=0.6, Q_p=7 | best M_all, TBR>=1.05 | FLiBe90+Be15_t100 (incl. shield/electrode heat) | 1.429 | Q_p | 7.0 | 4.182 | 0.752 | -17.4 % |
| Centrifugal mirror, eta_dc=0.6, Q_p=7 | best M_bb, TBR>=1.15 | HCPB60_x3_t80 | 1.173 | Q_p | 7.0 | 3.698 | 0.87 | -4.5 % |
| Centrifugal mirror, eta_dc=0.6, Q_p=7 | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.000 | Q_p | 7.0 | 3.371 | 0.973 | 6.9 % |
| Centrifugal mirror, eta_dc=0.6, Q_p=7 | best M_all, TBR>=1.15 | HCPB60_x3_t80 (incl. shield/electrode heat) | 1.284 | Q_p | 7.0 | 3.908 | 0.814 | -10.6 % |
| ARC-class tokamak (baseline) | r1 assumption | – | 1.100 | Q | 13.6 | 2.079 | 6.06 | 0.0 % |
| ARC-class tokamak (baseline) | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.596 | Q | 13.6 | 2.795 | 4.431 | -26.9 % |
| ARC-class tokamak (baseline) | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.116 | Q | 13.6 | 2.103 | 5.988 | -1.2 % |
| ARC-class tokamak (baseline) | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.598 | Q | 13.6 | 2.797 | 4.428 | -26.9 % |
| QI stellarator, rho=2 | r1 assumption | – | 1.000 | Q | 9.056 | 1.9 | 4.293 | 0.0 % |
| QI stellarator, rho=2 | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.596 | Q | 9.056 | 2.716 | 2.906 | -32.3 % |
| QI stellarator, rho=2 | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.116 | Q | 9.056 | 2.059 | 3.927 | -8.5 % |
| QI stellarator, rho=2 | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.598 | Q | 9.056 | 2.718 | 2.904 | -32.4 % |
| LiquidLine (1-D) | r1 assumption | – | 1.100 | Q_f | 4.75 | 2.078 | 2.286 | 0.0 % |
| LiquidLine (1-D) | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.593 | Q_f | 4.75 | 2.836 | 1.675 | -26.7 % |
| LiquidLine (1-D) | lowest M_bb, TBR>=1.15 | FLiBe7.5_t100 | 1.126 | Q_f | 4.75 | 2.118 | 2.243 | -1.9 % |
| LiquidLine (1-D) | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.593 | Q_f | 4.75 | 2.836 | 1.675 | -26.7 % |
| UV-FI, eta_d=0.07 | r1 assumption | – | 1.100 | G | 40.0 | 1.361 | 29.394 | 0.0 % |
| UV-FI, eta_d=0.07 | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.593 | G | 40.0 | 1.857 | 21.536 | -26.7 % |
| UV-FI, eta_d=0.07 | lowest M_bb, TBR>=1.15 | FLiBe7.5_t100 | 1.126 | G | 40.0 | 1.387 | 28.837 | -1.9 % |
| UV-FI, eta_d=0.07 | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.593 | G | 40.0 | 1.858 | 21.534 | -26.7 % |
| SteadyMag, eta_L=0.10 | r1 assumption | – | 1.150 | G | 30.0 | 1.315 | 22.817 | 0.0 % |
| SteadyMag, eta_L=0.10 | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.593 | G | 30.0 | 1.73 | 17.337 | -24.0 % |
| SteadyMag, eta_L=0.10 | lowest M_bb, TBR>=1.15 | FLiBe7.5_t100 | 1.126 | G | 30.0 | 1.292 | 23.214 | 1.7 % |
| SteadyMag, eta_L=0.10 | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.593 | G | 30.0 | 1.731 | 17.335 | -24.0 % |
| MagFuse, L=1 cm | r1 assumption | – | 1.100 | G | 37.0 | 1.7 | 21.765 | 0.0 % |
| MagFuse, L=1 cm | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.593 | G | 37.0 | 2.32 | 15.946 | -26.7 % |
| MagFuse, L=1 cm | lowest M_bb, TBR>=1.15 | FLiBe7.5_t100 | 1.126 | G | 37.0 | 1.733 | 21.352 | -1.9 % |
| MagFuse, L=1 cm | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.593 | G | 37.0 | 2.321 | 15.944 | -26.7 % |
| D-He3 ST (hot-ion) | r1 assumption | – | 1.000 | – | – | 1.35 | – | – |
| D-He3 ST (hot-ion) | best M_bb, TBR>=1.15 | FLiBe90+Be20_t100 | 1.596 | – | – | 1.39 | – | – |
| D-He3 ST (hot-ion) | lowest M_bb, TBR>=1.15 | PbLi90_t80 | 1.116 | – | – | 1.358 | – | – |
| D-He3 ST (hot-ion) | best M_all, TBR>=1.15 | FLiBe90+Be20_t100 (incl. shield/electrode heat) | 1.598 | – | – | 1.39 | – | – |

Rows shown: the r1 assumption, the headline TBR ≥ 1.15 picks, the mirror's TBR ≥ 1.05 pick (the only one that differs), and the side-section hybrid rows for the SFS point. TBR ≥ 1.05 rows for the other concepts are identical to the TBR ≥ 1.15 rows; all rows are in `results/plant.csv`. D-He3 has no gain variable in r1 (fixed design point), so only $Q_{eng}$ is given; its M matters only for the D-D side neutrons.

### 7. Where the extra heat goes (FLiBe90, 100 cm, sphere)

Heat per source neutron in each cell, MeV (`results/sphere_scan.json`). Adding Be moves heat out of the breeder and into the multiplier, the first wall and the armour.

| Be (cm) | armour | first wall | Be | breeder | $M_{bb}$ | TBR | (n,2n)/n | (n,γ)/n |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.37 | 1.08 | – | 14.32 | 1.122 | 1.126 | 0.247 | 0.017 |
| 5 | 0.50 | 1.24 | 2.69 | 13.19 | 1.254 | 1.328 | 0.562 | 0.114 |
| 10 | 0.79 | 1.76 | 5.16 | 11.78 | 1.386 | 1.365 | 0.834 | 0.336 |
| 20 | 1.34 | 2.87 | 9.15 | 9.02 | 1.593 | 1.236 | 1.193 | 0.806 |
| 30 | 1.70 | 3.62 | 12.00 | 6.83 | 1.718 | 1.024 | 1.367 | 1.184 |

## Method

### What M means here

Every number in this section comes from OpenMC 0.16.0 with ENDF/B-VIII.0 data[^tools], using coupled neutron-photon fixed-source transport of 14.06 MeV neutrons.

$$M_{all}=\frac{\sum_{\text{all cells}} H}{E_n},\qquad M_{bb}=\frac{\sum_{\text{armour, FW, multiplier, BZ, back plate}} H}{E_n},\qquad E_n=14.06\ \text{MeV}$$

- $H$ is the OpenMC `heating` score (KERMA, with photons transported), per source neutron.
- $M_{bb}$ is the **primary number**: heat collected by a blanket coolant at high grade.
- $M_{all}$ also counts the shield, the Cu electrodes and the end plates. That heat is real, but it arrives at low grade or in a component that is not a blanket. In thin-blanket cases $M_{all}-M_{bb}$ reaches 0.1-0.3, so treat $M_{all}$ as an upper bound.
- TBR is the total (n,Xt) rate per source neutron over every cell.

### How M enters the plant

A D-T reaction gives 14.06 MeV to the neutron and 3.52 MeV to the alpha ($f_n=14.06/17.59=0.80$), and only the neutron share is multiplied. The thermal power is therefore

$$P_{th}=P_{fus}\,F(M),\qquad F(M)=0.8\,M+0.2 .$$

`src/plant.py` re-codes the round-1 critics' ledgers (research/novel/r1), and `results/plant_check.csv` shows it reproduces their Q_eng at their own M to within 0.01. The exception is UV-FI, which comes out 1.4 % low because r1 multiplied by $M$ rather than $F(M)$. Every ledger except the mirror's has the form

$$Q_{eng}=\frac{a\,x\,F(M)+b}{c}\quad\Rightarrow\quad \frac{x_{req}(M)}{x_{req}(M_0)}=\frac{F(M_0)}{F(M)} ,$$

where $x$ is the gain variable ($Q_d$ for SFS, $Q$ for ARC/QI, $Q_f$ for LiquidLine, $G$ for UV-FI/SteadyMag/MagFuse). Each case:

- SFS: $Q_{eng}=\eta_{th}\,(Q_d F+1-r f_B)\,/\,(1/\eta_{tr}-\eta_r r f_B)$, with $f_B=0.88$, $\eta_{tr}=0.9$, $\eta_{th}=0.4$, $\eta_r=0.9$.
- Centrifugal mirror: $Q_{eng}=\big(\eta_{th}0.8MQ_p+(1+0.2Q_p)(\eta_{dc}+\eta_{th}(1-\eta_{dc}))\big)/(1/\eta_h+p_o)$, with $\eta_{th}=0.42$, $\eta_h=0.85$, $p_o=0.068$. Here only the neutron term carries $M$.
- ARC-class: $Q_{eng}=0.4\,(QF+1)/(2.5+20/38.6)$.
- QI stellarator: $Q_{eng}=0.42\,(QP_hF+P_h)/(P_h/\eta_h+P_{other})$, using the r1 `c2_stell.py` point at $\rho=2$, imported.
- LiquidLine: $Q_{eng}=0.45\cdot0.9\,Q_fF$.
- UV-FI: $Q_{eng}=0.07\cdot0.45\,G F$.
- SteadyMag: $Q_{eng}=0.45\,F\,G\,E_Lf/(E_Lf/\eta_L+P_{bop})$.
- MagFuse: $Q_{eng}=1.7\,(G/37)\,F(M)/F(1.1)$.
- D-He3: only the neutron share $f_n=0.05$ [A, 0.02-0.08] is multiplied.

So for every concept except the mirror, **the fractional cut in required plasma gain is set by $M$ alone**. Raising M from round 1's 1.1 to $M$ cuts it by $1-1.08/(0.8M+0.2)$. That is −11 % at $M=1.27$, −19 % at $M=1.41$ and −27 % at $M=1.60$.

Each concept's $M$ is taken from the geometry that fits it. `src/plant.py` picks the best $M_{bb}$ among the stacks whose **TBR in that same geometry run** clears a floor. It reports two floors, TBR ≥ 1.05 and TBR ≥ 1.15, plus the lowest $M_{bb}$ that clears each floor. The geometry runs have no ports, and the B2 benchmark shows about an 8 % loss going to 3-D. So **the TBR ≥ 1.15 column is the headline**: it is roughly TBR_3D ≥ 1.05. The two floors pick the same stack in every geometry except `mirror_rod`.

The stacks run in every geometry: FLiBe7.5_t100, FLiBe90+Be5_t100, FLiBe7.5+Be10_t100, **FLiBe90+Be15_t100**, **FLiBe90+Be20_t100**, FLiBe90+Pb10_t100, PbLi90_t80, PbLi30+Be5_t80, HCPB60_x3_t50 and HCPB60_x3_t80. The name gives Li-6 enrichment (%), multiplier and its thickness (cm), and BZ thickness (cm).

| Geometry | Concepts it serves |
|---|---|
| `pinch_electrode` | SFS pinch |
| `mirror_rod` | centrifugal mirror |
| `torus` | ARC, QI stellarator, D-He3 ST |
| `sphere` | LiquidLine, UV-FI, SteadyMag, MagFuse (IFE chambers) |

### Geometries [N, A]

All share one radial stack: W armour 0.2 cm / EUROFER FW 2 cm (75 vol% steel) / [multiplier, 90 vol%] / breeding zone (BZ) / back plate 5 cm / shield 30 cm (60 % EUROFER, 40 % water).

| Name | What it is | Source | Assumptions |
|---|---|---|---|
| `sphere` | 1-D slab-equivalent: full-coverage shells starting at R = 5 m | 14.06 MeV point | the 1-D upper bound on TBR and M |
| `pinch_electrode` | SFS pinch: bore radius 25 cm, column 4 m, ends closed by 10 cm Cu electrode (70 % Cu / 30 % water) + 30 cm shield, with no breeding at the ends | uniform line source on axis | r1 sets the column at 3-5 m [A, scanned 1.5-5 m]; bore [A, scanned 15-40 cm] |
| `pinch_blanket` | the same cylinder with the blanket wrapping the ends | | the closed-end limit |
| `mirror_rod` | centrifugal mirror: 20 m long, FW at r = 45 cm, 10 cm Cu centre rod, ends **open** (expanders/direct converters, no blanket) | annular source at 12-37 cm | MCTrans++ reactor point, [A] |
| `mirror_norod` | the same mirror without the rod | | |
| `torus` | ARC-size Miller-shaped torus | | built with reactor/neutronics/tokamak.py (imported, not edited) with the fills swapped; inboard BZ = min(0.5 t, 45 cm) [A] |

- 3-D effects (ports, divertor, gaps) are not modelled in any geometry.
- The B2 benchmark gives a 1-D → 3-D TBR factor of 1.37/1.489 = 0.92, applied as `TBR_3D_est` in `results/pareto.csv`. For scale, the published 3-D TBRs of the EU DEMO blanket options are 1.09-1.15[^fischer].

### Materials

| Material | Density and composition | Tag |
|---|---|---|
| FLiBe | Janz correlation $\rho=2.413-4.884\times10^{-4}T$ → 1.973 g/cc at 900 K (the same correlation as reactor/neutronics/tokamak.py) | [A] |
| PbLi (Pb84.3Li15.7) | $\rho=10.5818-1.229\times10^{-3}T$ g/cc → 9.72 g/cc at 700 K | Khairulin correlation as quoted in the ENEA review[^enea] |
| Li4SiO4 | 2.40 g/cc; 2.2 also run | [A, 2.2-2.4] |
| Be | 1.85 g/cc | [A] |
| Pb | 10.5 g/cc | [A] |
| Li | 0.49 g/cc | [A, 0.48-0.51] |
| EUROFER | nominal composition | [A] |

Breeding-zone mixes:

| Blanket | Mix | Tag |
|---|---|---|
| HCPB BZ | 10 % steel, 15 % He; the pebble beds split Be : ceramic = x : 1, both at 64 % packing | [A] |
| PbLi BZ | 90 % PbLi, 10 % steel | [A 8-15 %] |
| FLiBe tank | 5 % steel | [A] |
| Li BZ | 8 % steel | [A] |

### Statistics

- Scans: 20 000 particles × 5 batches; the benchmarks use more.
- The standard deviation on $M$ is 0.001-0.004 and on TBR 0.001-0.007. Both are listed in every CSV.
- Seed-to-seed check (`results/review_seeds.csv`, four new seeds at 100 000-240 000 particles per batch): the sample SD is 0.002-0.005 on TBR and 0.001-0.003 on $M_{bb}$. That is 0.6-1.5 times the tally SD, so the tally SD is the right size.
- Differences in $M$ or TBR below about 0.01 are noise.

## Benchmark (done before any scan was trusted)

`src/bench.py` → `results/bench.csv`

**B1: ARC FLiBe blanket, Bae et al. 2022**[^bae][^ornl] (a published multi-code result: Attila4MC-MCNP, OpenMC-DAGMC and Shift-DAGMC, which agree on TBR to 0.05 %[^baeosti]) [X]
- The case is rebuilt from the repo's existing case file reactor/neutronics/cases/bae2022.json through `run_case.design_from_case`. Both are imported, not edited.
- Coupled heating is compared for the six regions Bae tabulates.
- The table below is the mean ± sample SD of 4 seeds at 240 000 particles per batch (`results/review_b1_seeds.csv`, from `src/review_runs.py seeds`). `src/bench.py` runs the same case at lower statistics. Its rerun after the geometry fix gives TBR 1.049 and $M$ 1.109 (`results/bench.csv`), inside the seed spread above.
- The first version of this table read TBR 1.026 (2.6 % low). That came from a bug in the torus builder: OpenMC 0.16 `Polygon` made duplicate facets, which the geometry now merges (`merge_surfaces=True` in reactor/neutronics/tokamak.py). On the fixed geometry TBR is 0.4 % low.

| Quantity | This work | Bae 2022 | Ratio |
|---|---|---|---|
| FW heating (MW) | 7.56 ± 0.02 | 7.96 | 0.950 |
| VV inner (MW) | 34.52 ± 0.18 | 35.59 | 0.970 |
| Cooling channel (MW) | 69.39 ± 0.27 | 72.39 | 0.959 |
| Be multiplier (MW) | 20.84 ± 0.07 | 21.51 | 0.969 |
| VV outer (MW) | 75.04 ± 0.11 | 75.22 | 0.998 |
| FLiBe tank (MW) | 258.9 ± 0.2 | 252.84 | 1.024 |
| **Sum, six regions (MW)** | **466.3 ± 0.4** | **465.5** | **1.002** |
| M (six regions / neutron power) | 1.111 ± 0.001 | 1.109 | 1.002 |
| **TBR** | **1.050 ± 0.003** | **1.054** | **0.996** |

**B2: EU DEMO HCPB, Pereslavtsev et al. 2016**[^peres] [X]. The published 3-D MCNP results are M = 1.35 and TBR = 1.37.
- Our model is a 1-D full-coverage sphere with the published HCPB radial build and mixes: area-weighted inboard 45 cm and outboard 82 cm, Li-6 at 60 %, Be/Li4SiO4 pebbles.

| Quantity | This work (1-D) | Published (3-D) | Ratio |
|---|---|---|---|
| Energy multiplication M | 1.346 | 1.35 | 0.997 |
| TBR | 1.489 | 1.37 | 1.087 |

**Reading:**
- M is reproduced to within 0.2 % in B1 and 0.3 % in B2. The single regions in B1 scatter by -5 % to +2.4 %: heat lands slightly deeper in the tank than in Bae's model, and the total holds.
- TBR is 0.4 % low in B1 (same geometry).
- In B2, TBR is 8.7 % high because a 1-D full-coverage model has no ports or gaps. That gap is the expected 1-D → 3-D loss, so 1-D TBRs below are multiplied by 0.92 when a 3-D estimate is quoted (`TBR_3D_est`).
- M is far less sensitive to coverage than TBR, because neutrons lost through openings still deposit some energy in the structure.
- Thick Be is checked separately against the Kurchatov Be-sphere leakage experiment, up to 19.8 cm (Response to review, C1). C/E is 0.97-1.04 and rises with thickness.
- **Conclusion: this tool chain gives M to about ±3 % and TBR to about ±1 % (same geometry) or about ±10 % (1-D vs 3-D).**

## SIDE SECTION: subcritical fission-fusion hybrid on the SFS pinch (not a pure-fusion result)

This section is fenced off from the verdicts above on purpose. A hybrid blanket turns the fusion core into a neutron source for a subcritical fission assembly. It is a different product, with a different licence, fuel cycle and proliferation profile. The task asked for it as a side study, so it is reported here and is not counted in any pure-fusion verdict.

**Model** [N] (`src/hybrid.py`, `src/hybrid_post.py`):
- Geometry: the SFS-pinch cylinder used above (25 cm bore, 4 m column, Cu electrode + shield ends).
- Radial stack: W 0.2 cm / FW 2 cm / **fission zone 15 cm** (50 vol% DU or Th metal, 40 vol% PbLi at 90 % Li-6, 10 vol% EUROFER) / PbLi-90 breeding zone 50 cm / back plate 5 cm / shield 30 cm.
- Fuel: DU (U-238 99.8 %, U-235 0.2 %) at 19.05 g/cc [A, 18.9-19.1], or Th-232 at 11.7 g/cc [A, 11.5-11.7].
- The fissile atom fraction $\varepsilon$ of the heavy metal (Pu-239 in DU, U-233 in Th) stands in for what the blanket breeds over its life. $\varepsilon$ is scanned (DU 0-0.15, Th 0-0.30).
- Step 1: an eigenvalue run per $\varepsilon$ gives $k_{eff}(\varepsilon)$.
- Step 2: fixed-source 14.06 MeV runs at $\varepsilon=0$ (fresh fuel) and at the $\varepsilon$ where $k_{eff}=0.90$ and $0.95$ (interpolated on the step-1 curve).
- Fission energy. Coupled neutron-photon `heating` in OpenMC counts fission fragments, prompt and delayed betas (EFR+EB) and transports prompt gammas, but it leaves out the delayed-gamma energy EGD. The script adds (fission rate per nuclide) x EGD from the ENDF/B-VIII.0 MT458 data in the library (U-238 8.18 MeV, U-235 6.26 MeV, Pu-239 and U-233 values in `results/hybrid.json`). The neutron-only `heating-local` tally is a cross-check, and it agrees with the coupled value to within 2 % (worst case is Th at ε = 0: 1.955 coupled vs 1.990 local). Neutrinos are not counted.

**Results** [N] (`results/hybrid_keff.csv`, `results/hybrid_fixed.csv`, `results/hybrid_meaning.csv`):

$k_{eff}(\varepsilon)$ from the eigenvalue runs:

| Fuel | ε = 0 | 0.03 / 0.05 | 0.06 / 0.10 | 0.09 / 0.15 | 0.12 / 0.20 | 0.15 / 0.25 |
|---|---|---|---|---|---|---|
| DU (ε 0, .03, .06, .09, .12, .15) | 0.210 | 0.450 | 0.649 | 0.824 | 0.972 | 1.103 |
| Th (ε 0, .05, .10, .15, .20, .25) | 0.031 | 0.345 | 0.588 | 0.780 | 0.942 | 1.078 |

Fixed-source results per 14.06 MeV neutron, with EGD added:

| Fuel, state | ε | $k_{eff}$ | $M_{bb}$ | TBR | fissions/n | $P_{th}/P_{fus}$ | fissile inventory | SFS $Q_d$ needed for $Q_{eng}=1$ |
|---|---|---|---|---|---|---|---|---|
| DU fresh | 0 | 0.21 | **6.18** | 1.157 | 0.343 | 5.14 | 0 | **0.35** (vs 1.34-1.65 pure fusion) |
| DU, k = 0.90 | 0.1055 | 0.90 | 104.7 | 7.65 | 6.88 | 83.9 | 1315 kg Pu | 0.021 |
| DU, k = 0.95 | 0.1156 | 0.95 | 219.6 | 15.2 | 14.5 | 175.9 | 1440 kg Pu | 0.010 |
| Th fresh | 0 | 0.031 | 1.79 | **0.940 (fails TBR)** | 0.057 | 1.63 | 0 | 1.09 |
| Th, k = 0.90 | 0.187 | 0.90 | 92.2 | 6.50 | 6.35 | 74.0 | 1431 kg U-233 | 0.024 |
| Th, k = 0.95 | 0.2029 | 0.95 | 198.8 | 13.1 | 13.8 | 159.2 | 1553 kg U-233 | 0.011 |

The fission zone holds 12.46 t DU or 7.65 t Th in 1.31 m³.

**What it means**

1. **A fresh-DU hybrid is the one big M lever in this study.** M = 6.2 at $k_{eff}=0.21$ is almost entirely fast fission of U-238. That is about 4.4 times the best non-fissile blanket (1.41). It drops the SFS pinch's required $Q_d$ from about 1.6 to 0.35, and at the r1 design point $Q_d=3.5$ gives $Q_{eng}=6.8$.
   - The blanket still breeds tritium (TBR 1.16 in 1-D-cylinder terms).
   - The cost is plutonium. It breeds 0.855 Pu-239 per source neutron, about 380 kg/yr per 100 MW of fusion power. That is 47 IAEA significant quantities (8 kg Pu) per year[^sq] [N].
2. **Fresh thorium gives little.** M = 1.79 is only 0.4 above the best Be/FLiBe blanket, and TBR 0.94 fails in this stack. U-233 builds up at about 208 kg/yr per 100 MW of fusion power (26 SQ/yr).
3. **High multiplication ($k$ = 0.9-0.95, M ≈ 100-220) needs about 1.3-1.6 t of fissile in the zone.**
   - Bred in place from fresh fuel at 100 MW of fusion power, that takes at least 3.5-3.8 years for DU and 6.9-7.5 years for Th. These are lower bounds: they assume the fresh-fuel breeding rate and ignore burn-up while breeding.
   - For thorium, LLNL's LIFE study reports that "the fraction of fissile in thorium fuel with no reprocessing cannot exceed about 15 %"[^llnl] [X]. At ε = 0.15 this model gives $k_{eff}=0.78$, so **a Th blanket without reprocessing cannot reach k = 0.9**. It tops out near k ≈ 0.78. By hand scaling $M\propto1/(1-k)$ from the k = 0.9 point, that means M ≈ 40 (a check only; that point was not run). [N]
   - At k = 0.90 the DU blanket fissions 6.9 nuclei per source neutron but breeds only 4.3 Pu-239. Whether it is a net burner at fixed ε needs a depletion run, which was not done. See the open questions.
4. **What k_eff = 0.95 costs in practice.** Fusion power is then a control knob on a 1 GW_th fission plant that needs only about 6 MW of fusion. Reed (MIT 2011) argues that a "maximum prudent fission power gain" for hybrids is about 7.7[^reed] [X], well below the k = 0.9-0.95 states here.
   - At high k, the plant is licensed and safeguarded as a fission reactor: shutdown margin, decay heat (about 6-7 % of fission power right after shutdown), and an SNM inventory.
   - Kammash and Orians studied a gasdynamic-mirror-driven thorium hybrid. They argue that U-232 formed alongside the U-233 makes the product proliferation-resistant[^kammash] [X]. This model does not track U-232, so that claim is not checked here.
5. **Verdict for the side study.** A hybrid is not a way to rescue a pure-fusion Q_eng ≥ 1 concept. It is a different product whose economics, licensing and proliferation case are set by the fission side.
   - Only the fresh-DU option gives a large M without a fissile start-up inventory, and it is a dedicated plutonium producer.
   - Not carried into the pure-fusion verdicts.
## Garage note (D-D only, no tritium)

Can a garage D-D source test the blanket multiplier? **No.** [N] (`src/dd_xs.py` → `results/dd_xs.json`, ENDF/B-VIII.0)

| Nuclide | σ(n,2n) at 2.45 MeV | σ(n,2n) at 14.06 MeV | Threshold |
|---|---|---|---|
| Be-9 | 0.0205 b | 0.485 b | 1.75 MeV |
| Pb-206 / 207 / 208 | 0 | 2.20 / 2.20 / 2.22 b | 8.13 / 6.77 / 7.40 MeV |

- A 2.45 MeV D-D neutron is 24 times less likely to multiply in Be than a D-T neutron, and it cannot multiply in Pb at all.
- The only blanket test a D-D garage source supports is a transport check: Au-197 or In-115 foil activation behind a slab of Be or graphite, compared against an OpenMC model of the same slab.
- Lithium samples are excluded because Li-6 capture makes tritium.
- The (n,2n) gain and the M values in this report cannot be checked in a garage.
## What would change this verdict

1. **Thick-Be engineering.**
   - The 15-20 cm Be layers that give M ≈ 1.5-1.6 call for about 40 m³ (about 70 t) of beryllium behind the roughly 210 m² first wall of an ARC-size torus. This is a hand check: area times 0.2 m times 0.9 × 1.85 t/m³.
   - They also bring Be swelling, tritium retention, and the supply and toxicity of Be.
   - If a design study caps Be near 5 cm (as in HCPB/ARC practice), the best M falls back to 1.21 (electrode pinch) to 1.31 (torus), which is the HCPB60_x3_t80 stack, and the cut in required gain falls to 7-13 %.
   - Space is not the limit in the torus. Fitted into ARC's 82.97 cm inboard space (breeding zone cut to 25.8 cm), the Be20 stack keeps TBR 1.173 and $M_{bb}$ 1.594, against 1.177 and 1.596 unfitted. A torus with Be20 outboard and Be10 inboard gives TBR 1.269 and $M_{bb}$ 1.532 (`results/review_torus_fit.csv`).
2. **Where the extra heat lands.**
   - In thick Be, a neutron captured in the W armour or the EUROFER first wall releases about 6-7.6 MeV, against 4.78 MeV for Li-6(n,t). That is why $M$ rises while TBR falls.
   - The extra heat therefore lands in the first wall and the armour (armour heat goes from 0.5 to 1.3 MeV per source neutron between Be 5 and Be 20 cm).
   - If the first wall must run cooler than the blanket coolant, part of this heat is low grade and $M_{bb}$ overstates the useful gain. A first-wall thermal-hydraulics study would decide this.
3. **3-D ports and openings.**
   - The geometry runs have no ports. B2 shows a 1-D → 3-D TBR loss of 8 %.
   - A real port fraction of 10-20 % could push the thick-Be stacks below TBR 1.05. The TBR ≥ 1.15 (no ports) column is the guard against this.
   - The port check (`results/review_ports.csv`) cuts an empty port of solid-angle fraction f into each sphere stack. A 4 % port multiplies TBR by 0.93-0.955 and $M_{bb}$ by 0.93-0.94; 8 % multiplies them by 0.86-0.90 and 0.87-0.88.
   - In the sphere, Be20 holds TBR ≥ 1.15 up to f ≈ 0.06 and ≥ 1.05 up to f ≈ 0.115; Be15 holds ≥ 1.05 up to f ≈ 0.14; HCPB60 holds ≥ 1.15 to f = 0.16.
   - Applied to the fitted torus, Be20 falls to TBR 1.12 at a 4 % port and 1.055 at 8 %, and its required-gain cut falls from 27 % to 22 % at 4 %. The Be20-out / Be10-in torus stays near 1.20 at 4 % (estimated with the Be15 factors). An empty port is a pessimistic bound: a real port carries plugs and structure.
   - Open-ended machines (mirror, electrode pinch) already lose 7-8 % of neutrons through the ends in this model.
4. **Nuclear data.**
   - Be-9 (n,2n) and the capture cross sections of W and Fe drive the thick-Be result.
   - The two blanket benchmarks test Be only up to 5 cm and pebble-bed mixes. Thick Be is now checked against the Kurchatov Be-sphere experiment[^kurchatov], spheres of 3.2-19.8 cm around a 14 MeV source (`results/review_be_bench.csv`).
   - ENDF/B-VIII.0 gives C/E 0.97-1.04 for the total neutron leakage multiplication. 12 of the 14 points (VIII.0 and VII.1) fall within the 1σ experimental error of 2.6-3.3 %, and all fall within 1.2σ.
   - C/E rises with thickness, so thick-Be multiplication may be over-predicted by up to about 3 %. The experiment measures leakage multiplication, not heat. If the Be20 $M$ is 3 % high, its required-gain cut is 25 % instead of 27 %.
   - Swapping Be-9 to ENDF/B-VII.1 multiplies $M_{bb}$ by 0.990-0.996 and TBR by 0.992-0.995 (`results/review_be_lib.csv`).
5. **Ledger structure.**
   - If any round-1 ledger turns out to have large M-independent terms (recirculating power not scaled by thermal power), the $F(1.1)/F(M)$ rule overstates the gain cut.
   - The mirror already shows this: its $(1+0.2Q)$ direct-conversion term cuts the M benefit roughly in half.
6. **A fissile blanket.**
   - A hybrid (side section) changes everything, but it is a different product. It is not considered here.

## Response to review

An independent reviewer reran this track and checked its sources (`REVIEW.md`). No verdict changed. Each open point and what was done about it (new runs: `src/review_runs.py`, tables: `src/review_post.py`, both called from `run.sh`):

| Review point | What was done | Result [N] |
|---|---|---|
| C1. Thick Be is unbenchmarked | Kurchatov Be-sphere benchmark, 3.2-19.8 cm[^kurchatov]; Be-9 swapped to ENDF/B-VII.1 | C/E 0.97-1.04, rising with thickness. If Be20 $M$ is 3 % high, its cut is 25 % instead of 27 %. VII.1 moves $M_{bb}$ by ×0.99 |
| C3. Torus inboard fit unchecked | Inboard stack fitted into ARC's 82.97 cm | Be20: TBR 1.173, $M_{bb}$ 1.594 (1.177 and 1.596 unfitted) |
| C4. 0.92 factor, no ports | Empty ports of 0-16 % of the solid angle in four stacks | 0.92 matches a port of about 4.5 % (HCPB) to 6.5 % (Be20). Be20 torus: TBR 1.12 at 4 %, 1.055 at 8 % |
| Statistics note | 4 new seeds for B1, the Be20 sphere and the Be20 pinch | Sample SD 0.002-0.005 on TBR, 0.001-0.003 on $M_{bb}$ |
| B1 TBR 2.6 % low | Traced to duplicate facets in the torus builder, now merged | TBR 1.050 ± 0.003 against 1.054 (0.4 % low); $M$ 1.111 against 1.109 |
| C8. "Still miss" rests on $M_{bb}$ | Headline line now says so | SFS 1 µs and the mirror at η_dc = 0 reach $Q_{eng}$ 1.019 and 1.022 only if electrode and shield heat is recovered at blanket grade |
| B1 code names | Corrected | Attila4MC-MCNP, OpenMC-DAGMC, Shift-DAGMC |
| C2, C5, C6, C7 | Already disclosed (Be inventory, FW heat, F(M) form, mirror rod) | Unchanged |

Details are in the Benchmark section and in items 1, 3 and 4 of "What would change this verdict".

## Sources

Tags used in this report:
- [M] measured
- [X] extrapolated or modelled by the cited source
- [N] new, computed here
- [A] an assumption, with the range scanned

Every number marked [N] is in `results/`.

[^tools]: OpenMC 0.16.0 with the ENDF/B-VIII.0 HDF5 library, as installed in the repo environment (.envs/openmc).
    - The torus builder reactor/neutronics/tokamak.py (with its `merge_surfaces=True` fix), the case loader reactor/neutronics/run_case.py and the ARC case reactor/neutronics/cases/bae2022.json are imported unchanged.
    - The QI-stellarator ledger is imported from the round-1 file research/novel/r1 (c2_stell.py).
[^bae]: J. W. Bae, E. Peterson, J. Shimwell, "ARC reactor neutronics multi-code validation", Nucl. Fusion 62 (2022) 066016.
    - Abstract opened at https://www.ornl.gov/publication/arc-reactor-neutronics-multi-code-validation.
    - The table values used are the ones already transcribed in the repo (reactor/neutronics/compare_bae.py) [X].
[^ornl]: ORNL publication page for the reference above: https://www.ornl.gov/publication/arc-reactor-neutronics-multi-code-validation
[^peres]: P. Pereslavtsev et al., "Neutronic analyses for the optimization of the advanced HCPB breeder blanket design for DEMO", SOFT 2016 preprint, EUROfusion WPBB-CP(16) 15579. Global M = 1.35 and TBR = 1.37 (3-D MCNP) [X]: https://scipub.euro-fusion.org/wp-content/uploads/eurofusion/WPBBCP16_15579_submitted.pdf
[^fischer]: U. Fischer et al., "Neutronic performance issues of the breeding blanket options for the European DEMO" (ISFNT-12, 2015), p. 18. 3-D TBRs: HCPB 1.12-1.15, HCLL 1.09-1.11, DCLL 1.13, WCLL 1.13 [X]: https://publikationen.bibliothek.kit.edu/230102188/3816906
[^enea]: "Chemistry and relevant thermophysical properties of Pb84.3Li15.7 liquid solutions", Results in Materials 23 (2024) 100622 (PbLi density correlation) [M]: https://iris.enea.it/bitstream/20.500.12079/81528/1/Chemistry%20and%20relevant%20thermophysical%20properties%20of%20Pb84.3Li15.7%20liquid%20solutions_%20Updated%20view%20and%20identification%20of%20new%20and%20coherent%20values.pdf
[^llnl]: LLNL-TR-522137, LIFE hybrid fuel-cycle study, which states "the fraction of fissile in thorium fuel with no reprocessing cannot exceed about 15%" [X]: https://www.osti.gov/servlets/purl/1034500
[^reed]: M. Reed, MIT thesis (2011), "maximum prudent fission power gain of 7.7" for fusion-fission hybrids [X]: https://dspace.mit.edu/handle/1721.1/76535
[^kammash]: T. Kammash, M. Orians, "Power production and environmental aspects of a fusion-hybrid reactor" (gasdynamic-mirror Th hybrid) [X]: https://zenodo.org/records/1280320/files/article.pdf
[^sq]: CNS, "The IAEA's significant quantity: what it is and what it isn't" (1 SQ = 8 kg Pu or U-233): https://nonproliferation.org/the-iaeas-significant-quantity-what-it-is-and-what-it-isnt/
[^r1]: Round-1 ledgers and design points come from the repo's research/novel/r1 (SUMMARY.md and the per-concept critic folders). `results/plant_check.csv` shows they are reproduced.
[^baeosti]: Accepted manuscript of the Bae et al. reference, Table 6: TBR 1.05367 (OpenMC), 1.05382 (MCNP), 1.05334 (Shift) [X]: https://www.osti.gov/servlets/purl/1866704
[^kurchatov]: D.Yu. Chuvilin, D.V. Markovskij, V.A. Zagryadskij, S.P. Simakov, "Total neutron leakage multiplication experiments and analysis on a combined beryllium sphere with a 14-MeV source", INDC(CCP)-401, IAEA (1996). Measured leakage multiplication for Be spheres of 3.2-19.8 cm, accuracy 3-4 % [M]: https://www.osti.gov/etdeweb/servlets/purl/476012
