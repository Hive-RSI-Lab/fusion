# centrifugal-mirror (R2): supersonically rotating D-T mirror with an end-loss direct converter

Rerun everything with one command from the repo root:

```
sh research/novel/r2/centrifugal-mirror/run.sh
```

What it does:

1. Builds MCTrans++ (about 5 min the first time; later runs skip the build).
2. Reproduces the reference point of arXiv 2304.01496.
3. Runs 64,561 converged hot-branch 0-D operating points: 21,964 baseline (main grid plus a low-density grid) and 42,597 in 13 sensitivity variants. Two review checks follow: `pickup_jump.py` (638 points, each solved from 3 start states) and `ceiling_fine.py` (2,376 runs on a finer density and width grid).
4. Sizes the end insulator and the CIV clamp.
5. Writes the Q_eng ledger and the verdict to `results/verdict.json`.

The run takes roughly 1-1.5 h at 4 cores (estimate, not timed; the review's rerun of the smaller first version took 33 min 44 s), much of it queue waits in the shared `heavy` lanes. `sh .../run.sh --no-scan` reuses the scan files and reruns only the benchmark, insulator, CIV and ledger steps (about 1 min). All outputs go to `results/` (JSON, CSV, gzipped CSV).

Tags: [M] measured, [X] extrapolated or modelled by a source, [N] new here (my model or my assumption). [A] marks an assumption, with the range scanned. Footnotes are at the end.

## 1. Verdicts

| Concept | Verdict | Q_eng (conditions) | Decisive numbers | Weakest input |
|---|---|---|---|---|
| **Centrifugal mirror (D-T, E×B rotation from a central electrode) with an end-loss direct converter** (round-1 rank 2) | **killed** (by the $Q_p<4$ at ≤ 3 MV rule; kill takes precedence over promote) | Best at $V\le3$ MV and $\eta_{dc}=0.6$, $P_{fix}=0$: **1.61 nominal**, 1.97 optimistic, 0.995 pessimistic. The point is 3 MV, $B_{max}$ 25 T, $R_m$ 8, $B_{mid}$ 3.1 T, density scale s 0.05 ($n_e=3.3\times10^{18}$), width 0.195 m, L = 20 m, no auxiliary heating. It makes only **89 kW** of fusion per 20 m. The finer check grid gives 1.65 nominal. Nominal Q_eng passes the 1.5 promote margin only in this zero-house-load sense: with a 3 MW house load a ≤ 3 MV plant needs a 1.3 km column (§1 table). | **Plasma gain:** $Q_p=P_{fus}/(P_{drive}+P_{aux})$ is at most **3.45** at ≤ 3 MV over 7,518 valid points (ledger grid, s 0.05). A finer density and width grid around that peak gives **3.54** at s 0.07 (`ceiling_fine.py`), which agrees with the review's own 3.44. It needs 4 MV to reach 4.13 and 5 MV to reach 5.33. **Mach 3-4.5** (task range) gives $Q_p\le1.93$; the hot branch picks Mach 5.1-7.7 by itself. **Direct converter:** at the optimum it sees 0.22 kW of 89 kW (0.25%); $\eta_{dc}$ 0.34 → 0.8 moves nominal Q_eng by +0.004. **Paper reference point:** Table 5 reproduced, 23 of 26 printed values within printed rounding (§3); 68/125/140 MW reconciled. **Impurity decides it:** argon at $Z_{eff}$ 3 gives $Q_p$ 5.31 and clean $Z_{eff}$ 1.5 gives 6.01 (both pass); carbon gives 2.46. With pickup heating, argon and clean pass only at s ≤ 0.1, where a Q_eng = 1 plant at 3 MW house load is 290-340 m long. | **Impurity species and $Z_{eff}$:** baseline oxygen at $Z_{eff}=3$ (fuel fraction 0.71) fails; argon at the same $Z_{eff}$ passes. **Pickup heating** of replacement ions (not in upstream MCTrans) pushes $T_i$ to 90-110 keV and onto the $\rho^*$ cut. **Drive-heat recovery:** Q_eng > 1 at $Q_p\approx3.5$ holds only because drive power returns as wall heat at $\eta_{th}$ (1.61 → 1.30 without it, §2.4). |

Minimum plant with Q_eng = 1, baseline `bh_O`, $\eta_{dc}$ 0.6 (code: `minimum_plant`, `minimum_plant_shortest`, `minimum_plant_L20` in `results/verdict.json`). MCTrans is exactly linear in column length L (§3), so each operating point fixes $P_{fus}$ per metre and the plant is sized by L. Different picks give very different machines, so three are shown:

| Pick, ledger, voltage cap | Fixed house load | $L^*$ for Q_eng = 1 | $P_{fus}$ at $L^*$ | Operating point | Q_eng as L → ∞ |
|---|---|---|---|---|---|
| smallest $P_{fus}$, nominal, ≤ 3 MV | 3 / 5 / 10 MW | 1,304 / 2,174 / 4,348 m | 13.8 / 23.1 / 46.1 MW | s 0.1, Mach 5.7 | 1.66 (1.5 needs 10.8 km at 3 MW) |
| smallest $P_{fus}$, optimistic, ≤ 3 MV | 3 / 5 / 10 MW | 811 / 1,352 / 2,704 m | 8.6 / 14.4 / 28.7 MW | s 0.1 | 2.07 |
| shortest column, nominal, ≤ 3 MV | 3 / 5 / 10 MW | 3.8 / 6.3 / 12.6 m | 16.4 / 27.4 / 54.7 MW | s 1.5, Mach 5.1 | 1.46 (never 1.5) |
| shortest column, optimistic, ≤ 3 MV | 3 / 5 / 10 MW | 1.4 / 2.4 / 4.8 m | 9.6 / 16.0 / 32.1 MW | s 1.5 | 1.77 |
| smallest $P_{fus}$, nominal, ≤ 5 MV | 3 / 5 / 10 MW | 12.2 / 20.3 / 40.6 m | 10.0 / 16.6 / 33.2 MW | s 0.5 | 2.44 |
| smallest $P_{fus}$ with L ≥ 20 m, nominal, ≤ 5 MV | 3 / 5 / 10 MW | 36.8 / 20.3 / 40.6 m | 10.0 / 16.6 / 33.2 MW | s 0.5 | 2.42-2.44 |

With L ≥ 20 m [A: the paper's length, about 11× the 1.8 m outer radius] the ≤ 3 MV picks equal the smallest-$P_{fus}$ rows. The shortest-column rows (a few metres against a 1.8 m outer radius) break the 0-D long-column assumption and are shown only to bound the answer: at ≤ 3 MV, Q_eng = 1 needs about 14-16 MW of fusion at a 3 MW house load (23-27 MW at 5 MW, 46-55 MW at 10 MW) whatever the length, and the nominal Q_eng ceiling is 1.46-1.66. That is not a power plant. The question this decision rests on is plasma purity together with pickup heating (§6), not the direct converter.

## 2. Method

### 2.1 Code: MCTrans++ (open source) [X]

MCTrans++[^1] is the 0-D model of Schwartz, Abel et al.[^2] for a centrifugally confined mirror. Its key physics:

- Ions are held by the centrifugal plus ambipolar potential at the throat. With Boltzmann electrons the ion barrier (in units of $T_i$) is

  $$\frac{\Delta\phi_i}{T_i} = \frac{W}{T_i+Z\,T_e},\qquad W=\tfrac12 m_i u^2\Big(1-\frac1{R_m}\Big),$$

  which is the task's $W\,T_i/(T_i+ZT_e)$ barrier. The electrons are held by the ambipolar potential.
- Parallel losses use the Pastukhov form. There is classical perpendicular transport, Braginskii viscous heating, bremsstrahlung, cyclotron radiation, charge-exchange drag and alpha heating with prompt orbit loss.
- **Both temperatures are solved self-consistently:** separate ion and electron energy equations with collisional exchange.
- **Mach number is an output:** the plasma picks M for a given V, B and width through $u = E/B$.

It is pinned at commit `32bcd2354f4a6592365ca37e51196d0a286bc162`.

Install steps. `code/build_mctrans.sh` runs them and skips any step already done:

```
curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C .envs/mm bin/micromamba
.envs/mm/bin/micromamba create -y -p .envs/mctrans -c conda-forge --override-channels "sundials>=6" netcdf-cxx4 boost-cpp toml11
git clone https://github.com/ianabel/MCTrans.git .envs/mctrans/MCTrans-pristine   # and again as MCTrans-r2
git -C .envs/mctrans/MCTrans-<x> checkout 32bcd2354f4a6592365ca37e51196d0a286bc162
# Makefile.local: SUNDIALS_DIR=.envs/mctrans, TOML11_DIR=BOOST_DIR=.envs/mctrans/include, NETCDF_DIR=.envs/mctrans
python3 code/patch_mctrans.py .envs/mctrans/MCTrans-r2    # r2 copy only
make -j4 MCTrans++
```

### 2.2 Patch: four switches, all off by default [N]

`code/patch_mctrans.py` adds four environment switches to the r2 copy:

- `MCT_REACTIVITY=BH`: Bosch-Hale D-T reactivity in place of the NRL fit. At the paper's $T_i$ the NRL fit is 1/0.789 = 1.27× Bosch-Hale; it is 21-27% higher over the hot range.
- `MCT_FUEL_FRACTION=f`: fuel density is $f\,n_e$ for a stated impurity. The impurity sets f through $Z_{eff}$: oxygen at $Z_{eff}$ 3 gives f 0.714, carbon 0.60, argon 0.882, and oxygen at $Z_{eff}$ 1.5 gives 0.929. Upstream MCTrans applies $Z_{eff}$ to radiation but keeps $n_D+n_T=n_e$.
- `MCT_PICKUP_HEATING=1`: each replacement ion is born at rest in the lab frame. In the rotating frame it then gyrates at u, which adds $\tfrac12 m_i u^2$ of ion heat per replacement ion. The replacement rate is parallel loss plus classical loss plus CX.
- `MCT_RECOMB_EION_KEV=E` (added after the review): impurity recombination (free-bound) radiation. Bremsstrahlung is multiplied by $1+s_{imp}E_{ion}/T_e$, where $s_{imp}=(Z_{eff}-f)/Z_{eff}$ is the impurity share of $Z_{eff}$ and $E_{ion}=13.6\,{\rm eV}\,Z^2$ is the ionisation energy of the recombined hydrogen-like state (argon 4.41 keV, oxygen 0.87 keV). This is the NRL Formulary ratio of recombination to bremsstrahlung for a hydrogenic ion [^12]. At $T_e$ 20-35 keV argon is fully stripped (its K-shell binding is about 4.4 keV), so line radiation is small and is not added. The term raises argon radiation by about +9 to +15% at $T_e$ 20-35 keV.

With all switches off, the patched binary gives byte-identical output to the pristine one (`results/benchmark_patch_identity.json`, sha256 match).

### 2.3 Scan (`code/scan.py`)

Baseline variant `bh_O` (Bosch-Hale, oxygen $Z_{eff}$ 3) on the full grid:

| Parameter | Values |
|---|---|
| $V$ (MV) | 1, 1.5, 2, 2.5, 3, 4, 5 |
| $B_{max}$ (T) | 17, 20, 25 |
| $R_m$ | 4, 5, 6, 7, 8 |
| Density | $n_e = s\cdot6\times10^{19}(B_{mid}/3\,\mathrm{T})^2$, s = 0.5, 1, 1.5 |
| Auxiliary electron heating | 0, 5, 20, 50 MW at $n_e=6\times10^{19}$ and L = 20 m, scaled with $n^2L$ |
| Plasma width w | 18 log-spaced values from 0.04 to 0.8 m |
| Fixed | inner gap 1.5 m, L 20 m |

After the review a low-density grid was added for the baseline (`bh_O_low`): V 1-3 MV, all $B_{max}$ and $R_m$, s = 0.02, 0.05, 0.1, 0.2, 0.3, auxiliary heating 0 or 5 MW, the same 18 widths.

Together this gives 21,964 converged hot-branch points. A point counts as valid if $\rho^*\le0.2$, $\beta\le60\%$, $M_A\le2$ and $T_e\ge5$ keV [A: 0-D validity window]; 9,893 are valid, 7,518 of them at ≤ 3 MV (4,462 from the main grid, 3,056 from the low grid).

The 13 sensitivity variants run on a lighter grid (all V, $B_{max}$, $R_m$ and widths; s = 1; auxiliary heating 0 or 20 MW) plus their own low-density grid (V 2.5 and 3 MV, all $B_{max}$, $R_m$ 7 and 8, s = 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1, no auxiliary heating): `paper`, `bh`, `bh_C`, `bh_Ar`, `bh_Ar_rec`, `bh_O_pickup`, `bh_O_rec`, `clean`, `clean_rec`, `clean_pickup`, `bh_Ar_pickup`, `bh_Ar_rec_pickup` (`_rec` = recombination radiation on, `_pickup` = pickup heating on), and `bh_O_Rmext` ($R_m$ 10/12/16 at 2-3 MV and s 0.5/1, outside the task range).

Mach is not an input: MCTrans fixes $M=V/(wBc_s(T_e))$ and solves $T_e$, and the hot branch picks Mach 5.1-7.7 by itself (the highest Mach at the lowest density). Lower Mach (3.5-4.5) appears where auxiliary heating raises $T_e$ or the width is larger. `ledger_by_mach.csv` bins the results in 0.5 steps.

### 2.4 Energy accounting and ledger (`code/ledger.py`) [N]

**Exhaust.** Let x = $B_{mid}/B_{exhaust}$ be the flux expansion from the plasma mid-radius to the end electrodes. The end-loss stream arrives with the rotational kinetic energy it has at the exhaust radius. Part of the parallel drive power returns to the column as the flux tube expands, because the field lines co-rotate. The terms are:

$$P_{par,mid}=\max\big(P^{\rm MCTrans}_{drive,par},\ \Gamma m_i u_{mid}^2\big),\qquad m_i=2.5\,\mathrm{amu}$$

$$P_{drive}(x)=P_{visc}+P_{par,mid}\,x+P_{cx},$$

$$P_{DEC}(x)=Q_{\parallel i}+Q_{\parallel e}+P_{\alpha,prompt}-\tfrac12P_{par,mid}(1-x).$$

Here $\Gamma$ is the ion loss rate. The $\Gamma m u^2$ floor is the task's "drive at least $\Gamma m u^2$" check. Over the 9,893 valid baseline points the code value is 0.003-1.018 of the floor (median 0.977), so the floor binds at more than half of the points, mostly by a few percent (`drive_check` in `results/verdict.json`).

The heat flux on the collectors is $q=[(1-\eta_{dc})P_{DEC}+\tfrac12P_{par,mid}x]/(2A_{mid}/x)$. The `qlim` exhaust picks the smallest $x\ge1/R_m$ with $q\le q_{max}$, up to 10× expansion. The `throat` exhaust ($x=1/R_m$, as in the paper's 20 MW figure) and the `mid` exhaust (x = 1, MCTrans default) are reported too.

**Ledger.**

$$P_{gross}=\eta_{dc}P_{DEC}+\eta_{th}\big(M_nP_n+P_{\alpha}+P_{drive}+P_{aux}-\eta_{dc}P_{DEC}+P_{CIV}+P_{ins}\big)$$

$$P_{recirc}=\frac{P_{drive}+P_{CIV}+P_{ins}}{0.9}+\frac{P_{aux}}{\eta_{aux}}+0.05\,P_{gross}+P_{fix},\qquad Q_{eng}=P_{gross}/P_{recirc}.$$

Electrode/DC-supply efficiency is 0.9 and station auxiliary load is 5% of gross (task). Every watt put into the plasma ends either in the direct converter or as heat on the walls and blanket. That heat goes through the thermal cycle at $\eta_{th}$.

**This drive-heat recovery is an assumption and it matters.** `ledger.py` now computes the case where the drive power is lost instead of recycled (`drive_heat_check` in `results/verdict.json`). The alpha heat is still recovered, because it must leave the plasma as wall or end heat somewhere (the review pointed out that dropping it too has no physical meaning). At the best 3 MV point this lowers nominal Q_eng from 1.612 to 1.302 and optimistic Q_eng from 1.970 to 1.635. Re-optimising over all valid ≤ 3 MV points without drive-heat recovery gives the same maxima, 1.302 and 1.635. The earlier "about 1.1" was a hand check that also dropped the alpha heat.

$P_{fix}=0$ in the kill test; 3/5/10 MW in the minimum-plant sizing.

Parameter sets (all [A]):

| Set | $\eta_{th}$ | Blanket $M_n$ | $q_{max}$ (MW/m²) | $\eta_{aux}$ | Insulator case | CIV case |
|---|---|---|---|---|---|---|
| pess | 0.33 | 1.08 | 5 | 0.3 | hi | lo |
| nom | 0.40 | 1.15 | 10 | 0.4 | nom | nom |
| opt | 0.45 | 1.34 | 20 | 0.6 | lo | hi |

$\eta_{dc}$ is scanned over 0.34, 0.48, 0.6, 0.7, 0.8 (task range). Measured mirror direct converters reached roughly 50% on TMX-class tests [^9]. Realta has not released an efficiency for its 2026 WHAM converter [^8].

**Decision rules (task), at η_dc = 0.6:**

- **kill** if both Q_eng < 1 (nominal and optimistic) at every point with V ≤ 3 MV and η_dc ≤ 0.6;
- **or kill** if $Q_p<4$ at V ≤ 3 MV;
- **promote** if nominal Q_eng ≥ 1.5 at V ≤ 3 MV.

### 2.5 End insulator under DC voltage and neutrons (`code/insulator.py`) [N]

- **Axial length:** $L_{ins}=V/E_{hold}$, with $E_{hold}$ 0.5-2 MV/m [A] for a graded multi-stage vacuum bushing. MITICA's 1 MV bushing uses 5 × 200 kV stages [^11].
- **Neutron flux:** on axis at distance d from the end of a uniform line source of 14 MeV neutrons.
- **Dose rate:** $\dot D=\Gamma_n k\,g/S$, with kerma 3-6e-15 Gy m² [A], gamma factor g 1-2 [A], and shield factor S 1-1000 [A].
- **Radiation-induced conductivity (RIC):** $\sigma=\sigma_0+K\dot D$, with K from 2e-12 to 1.4e-9 (S/m)/(Gy/s) [^10].
- **Leakage power:** $P=\sigma V^2A/L_{ins}$.
- **Radiation-induced electrical degradation (RIED) margin:** against about 700 V/cm [^10].
- **Arc energy:** $\tfrac12CV^2$, with C from MCTrans.

### 2.6 CIV clamp at the electrodes (`code/civ.py`) [N]

The Alfvén critical ionization velocity for D is $v_{CIV}=\sqrt{2e\cdot13.6\,{\rm eV}/m_D}=3.61\times10^4$ m/s. A neutral that is ionized inside the rotating flux tube costs $m u^2$ of drive.

- **Core limit:** $n_{crit}$ is the neutral density at which CX drag equals the rest of the drive (MCTrans drag is linear in $n_n$).
- **Recycling limit:** $f_{back}$ is the allowed fraction of end-loss flux that may return as neutrals.
- **Electrode cost:** $P_{CIV}=\xi P_{par}(R_e)$, where ξ is the capture-before-pumping fraction.
- **Inputs [A]:** neutral speed 1-3e4 m/s, $\langle\sigma v\rangle$ 3e-14 to 1e-13 m³/s, path 0.3-3 m, pumping probability 0.01-0.1, recycling 0.9-1.

## 3. Benchmark: reproduction of arXiv 2304.01496 Table 5

Inputs (Table 4[^2]): 5 MV, $B_{max}$ 18 T, $B_{mid}$ 3 T, $n_e=6\times10^{19}$, width 0.25 m, L = 20 m, $Z_{eff}$ 3. Table 4 does not give the inner gap (the radius of the inner plasma edge). I use 1.5 m [A]; it is inferred because it reproduces the Table 5 volume and powers, and it is not from upstream `examples/Reactor.conf`, which is a different design (5 T / 25 T, gap 0.25 m). The pristine binary was run with the paper's settings. Full table: `results/reference.json`. `code/benchmark.py` checks each code value against the value as the paper prints it, and reports whether the code value rounds to the printed digits.

| Quantity | Paper (as printed) | MCTrans++ here | Error | Rounds to printed? |
|---|---|---|---|---|
| $T_e$, $T_i$ (keV) | 56, 45 | 56.3, 44.7 | +0.5%, −0.7% | yes, yes |
| Mach, $M_A$ | 4.5, 1.25 | 4.54, 1.25 | +0.9%, 0.0% | yes, yes |
| β, ρ* | 0.27, 0.091 | 0.271, 0.0909 | +0.4%, −0.1% | yes, yes |
| $E_{kin}$, $E_{th}$ (MJ), C (µF) | 290, 74, 23 | 285, 74.3, 22.8 | −1.7%, +0.4%, −0.9% | **no** (one step), yes, yes |
| $P_{\alpha}$ heat, $Q_{\parallel e}$, $Q_{\parallel i}$, $Q_{\perp i}$ (MW) | 25, 19, 7.5, 2.3 | 24.9, 19.0, 7.46, 2.34 | −0.4%, 0.0%, −0.5%, +1.7% | yes ×4 |
| $P_{brems}$, $P_{cyc}$, $P_{visc}$, $P_{drive,cx}$ (MW) | 2.2, 2.6, 9.0, 2.1 | 2.21, 2.62, 8.95, 2.11 | +0.5%, +0.8%, −0.6%, +0.5% | yes, yes, **no** (8.95 → 8.9), yes |
| $Q_{cx}$ (kW), neutral density (m⁻³) | 81, 2.1e12 | 81.2, 2.11e12 | +0.2%, +0.5% | yes, yes |
| $\tau_E$ (s), $nT\tau$ | 2.2, 5.9e21 | 2.2, 5.89e21 | 0.0%, −0.2% | yes, yes |
| $P_{drive,par}$ (MW, exhaust at throat) | 8.6 | 8.57 | −0.3% | yes |
| $P_{in}$ (MW, throat) | 20 | 19.6 | −2.0% | yes |
| $Q_{sci}$ (throat) | 7.0 | 6.95 | −0.7% | yes |
| $P_{thermal}$ (MW) | 170 | 174 | +2.4% | yes |
| Neutron rate (s⁻¹) | 2.4e19 | 4.82e19 | +101% | **no** (paper slip, below) |

23 of 26 printed quantities agree within the paper's printed rounding. Two of the three that do not are one rounding step off at the boundary: $E_{kin}$ 285 vs 290 (−1.7%) and $P_{visc}$ 8.95 vs 9.0 (−0.6%). The third is the paper's factor-2 neutron-rate slip. An earlier version of this table put the code's own digits in the "Paper" column and showed 0.0% errors; the review caught that (§9, item 4).

**The 68/125/140 MW inconsistency, settled.** Fusion power at the reference point is **136.3 MW**: 27.3 MW alpha at birth plus 109.0 MW neutron.

- **"140 MW"** is $Q_{sci}\times P_{in}=6.95\times19.6=136.2$ MW, the full fusion power.
- **"125 MW"** is 5 × the *retained* alpha heating (24.9 MW). It leaves out the 2.38 MW prompt alpha loss.
- **"68 MW"** is the paper's neutron rate × 17.6 MeV. That rate is exactly half of $P_n/14.1$ MeV (ratio 0.497), so it is a factor-2 slip in the paper, not physics.
- **What the paper does not show:** with the code's default exhaust radius (the plasma mid-radius, x = 1), $P_{drive}$ is 62.5 MW and $Q_{sci}$ 2.18. The 20 MW / Q 7 figure needs the electrodes at the throat radius, with expansion x = 1/6. My ledger lets x float under a heat-flux cap.

At the reference point my floored drive gives:

| Exhaust | x | $P_{drive}$ (MW) | $P_{DEC}$ (MW) | q (MW/m²) | $Q_p$ | Q_eng nom, η 0.6 |
|---|---|---|---|---|---|---|
| throat (= qlim) | 0.167 | 19.9 | 6.74 | 8.4 | 6.85 | 2.76 |
| mid | 1 | 64.1 | 28.8 | 7.5 | 2.13 | 1.27 |

So the paper's point itself is a Q_eng 2.8 machine, but at 5 MV and with the NRL reactivity and no dilution.

**Physics checks** (`results/reference.json`):

| Check | Result |
|---|---|
| Ambipolar ion barrier: code $\chi_i$ vs $W/(T_i+ZT_e)$ formula, W = 484 keV | 4.787 vs 4.790 (6e-4) |
| Bosch-Hale ⟨σv⟩ at 10 keV vs table | 1.5e-4 |
| Patched C++ alpha power vs independent Python, same state | −0.27% |
| Linearity in L (L = 10/20/40 m) | $P_{fus}/L$ = 2.874/2.870/2.870 MW/m |
| Drive floor, $P^{\rm MCTrans}_{drive,par}/(\Gamma m u^2)$ over 9,893 valid points | min 0.003, median 0.977, max 1.018 |
| Reference point: code drive vs $\Gamma m u^2$ | 51.4 vs 53.0 MW |
| Reference point: thermal end loss $\Gamma(T_i+T_e)$ vs $Q_{\parallel i}+Q_{\parallel e}$ | 4.7 vs 26.5 MW; the end loss carries the ambipolar potential energy, which is why it can feed a direct converter |

## 4. Results (baseline `bh_O`, qlim exhaust, $P_{fix}=0$)

### 4.1 Best point per voltage (nominal ledger, $\eta_{dc}$ 0.6; `results/ledger_by_voltage.csv`)

| V (MV) | Q_eng nom | Q_eng opt | $Q_p$ | Q_eng / $Q_p$, mid exhaust | Mach | $B_{max}$ (T) | $R_m$ | s | width w (m) | $T_e$ / $T_i$ (keV) | $P_{fus}$ at L = 20 m (MW) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0.60 | 0.71 | 0.65 | 0.57 / 0.44 | 6.31 | 20 | 7 | 0.02 | 0.097 | 8.6 / 19.3 | 0.0033 |
| 1.5 | 0.88 | 1.06 | 1.39 | 0.74 / 0.96 | 5.90 | 20 | 8 | 0.05 | 0.137 | 14.3 / 29.2 | 0.027 |
| 2 | 1.13 | 1.37 | 2.07 | 0.91 / 1.40 | 6.19 | 20 | 8 | 0.05 | 0.164 | 16.3 / 34.0 | 0.037 |
| 2.5 | 1.37 | 1.68 | 2.77 | 1.09 / 1.86 | 6.25 | 25 | 8 | 0.05 | 0.164 | 15.9 / 29.3 | 0.081 |
| **3** | **1.61** | **1.97** | **3.45** | 1.28 / 2.40 | 6.33 | 25 | 8 | 0.05 | 0.195 | 15.7 / 26.4 | 0.089 |
| 4 | 1.88 | 2.28 | 4.13 | 1.06 / 1.59 | 5.12 | 25 | 8 | 0.5 | 0.233 | 30.0 / 35.0 | 13.4 |
| 5 | 2.28 | 2.76 | 5.33 | 1.18 / 1.94 | 5.11 | 25 | 8 | 0.5 | 0.278 | 33.2 / 36.1 | 16.4 |

The 4 and 5 MV rows sit at s 0.5 because the low-density grid stops at 3 MV; their values are lower bounds. Every best point from 1.5 MV up is at the largest mirror ratio (8), and all best points have no auxiliary heating. The best 3 MV point is:

- $T_e$ 15.7 keV, $T_i$ 26.4 keV, $n_e=3.3\times10^{18}$ m⁻³;
- $\rho^*$ 0.086, β 0.57%, $M_A$ 0.21;
- $P_{fus}$ 89 kW, $P_{drive}$ 25.7 kW, $P_{DEC}$ 0.22 kW (per 20 m);
- expansion x 0.125, collector heat flux 0.002 MW/m².

The best-$Q_p$ point is next to it: 3 MV, $B_{max}$ 20 T, s 0.05, w 0.233 m, $T_e$ 16.6, $T_i$ 30.1 keV, Mach 6.45, $Q_p$ 3.452, $P_{fus}$ 49 kW per 20 m.

$Q_p$ rises steadily with V (+0.7 to +1.4 per MV above 2 MV); the ≤ 3 MV cap is what kills.

**Is 3.45 the ceiling?** The ledger grid has s steps of 0.02/0.05/0.1 and width steps of 1.19×, so `code/ceiling_fine.py` reruns the baseline at 3 MV, $B_{max}$ 17/20/25, $R_m$ 7/8, s 0.02-0.12 in 0.01 steps and 36 widths (2,376 runs, 696 valid; `results/ceiling_fine.json`). Best $Q_p$ by s:

| s | 0.02 | 0.03 | 0.04 | 0.05 | 0.06 | 0.07 | 0.08 | 0.09 | 0.10 | 0.11 | 0.12 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| $Q_p$ | 3.00 | 2.97 | 3.29 | 3.48 | 3.53 | **3.54** | 3.51 | 3.48 | 3.43 | 3.39 | 3.36 |

The maximum, 3.544, is at s 0.07, $B_{max}$ 25, $R_m$ 8, w 0.187 m ($T_i$ 32.0, $T_e$ 18.9 keV, Mach 6.04, $\rho^*$ 0.099, $P_{fus}$ 0.195 MW per 20 m), with nominal Q_eng 1.65. It is interior in s and in w. $B_{max}$ 25 T is the top of the grid, so the ceiling is still an edge value in $B_{max}$ (§6).

### 4.2 Mach bins (`results/ledger_by_mach.csv`)

| Mach bin | 3 | 3.5 | 4 | 4.5 | 5 | > 5.25 |
|---|---|---|---|---|---|---|
| Q_eng nom, ≤ 3 MV | no valid point | 0.41 | 0.50 | 0.92 | 1.48 | 1.61 |
| $Q_p$, ≤ 3 MV | n/a | 0.40 | 0.96 | 1.93 | 2.98 | 3.45 |
| $Q_p$, all V | n/a | 0.40 | 0.98 | 2.91 | 5.33 | 4.93 |
| Valid points, ≤ 3 MV | 0 | 362 | 991 | 990 | 1,231 | 3,944 |

Mach ≤ 4.5 cannot reach $Q_p$ 4 at any voltage up to 5 MV. No valid hot-branch point sits at Mach 3.

### 4.3 Direct-converter efficiency (`results/ledger_eta_dc.csv`, Q_eng at ≤ 3 MV)

| $\eta_{dc}$ | 0.34 | 0.48 | 0.6 | 0.7 | 0.8 |
|---|---|---|---|---|---|
| pess | 0.974 | 0.988 | 0.995 | 1.001 | 1.007 |
| nom | 1.611 | 1.611 | 1.612 | 1.612 | 1.615 |
| opt | 1.969 | 1.969 | 1.970 | 1.970 | 1.971 |

The direct converter is irrelevant at the optimum. The best points sit at very low density (s 0.05), where the end-loss stream is 0.25% of the fusion power, and the converter only saves part of $\eta_{th}$ on that stream. The pessimistic row has its optimum at a different, higher-density point. With the mid exhaust the converter is worth more, but Q_eng is lower (1.28 at 3 MV).

### 4.4 Sensitivity variants (≤ 3 MV, $\eta_{dc}$ 0.6, qlim; `results/ledger_variants.csv`, `results/ledger_by_density.csv`)

| Variant | Physics | Valid points | Q_eng nom | Q_eng opt | $Q_p$ | s at best $Q_p$ | $P_{fus}$ at best $Q_p$ (MW per 20 m) | $Q_p\ge4$? |
|---|---|---|---|---|---|---|---|---|
| `bh_O` (baseline) | Bosch-Hale, oxygen $Z_{eff}$ 3, f 0.714 | 9,893 | 1.61 | 1.97 | **3.45** | 0.05 | 0.049 | no |
| `bh_O_rec` | baseline + recombination radiation | 1,478 | 1.61 | 1.97 | 3.45 | 0.05 | 0.089 | no |
| `bh_O_pickup` | baseline + pickup heating | 1,153 | 1.82 | 2.21 | 3.98 | 0.05 | 0.060 | no |
| `bh_C` | carbon $Z_{eff}$ 3, f 0.60 | 1,474 | 1.27 | 1.55 | 2.46 | 0.1 | 0.147 | no |
| `bh_O_Rmext` | baseline, $R_m$ 10-16 (beyond task range) | 108 | 1.66 | 2.02 | 3.50 | 0.5 | 0.75 | no |
| `bh_Ar` | argon $Z_{eff}$ 3, f 0.882 | 1,490 | 2.23 | 2.72 | **5.31** | 0.05 | 0.078 | **yes** |
| `bh_Ar_rec` | argon + recombination radiation | 1,472 | 2.23 | 2.72 | 5.30 | 0.05 | 0.078 | **yes** |
| `bh_Ar_pickup` | argon + pickup heating | 1,121 | 2.45 | 2.99 | 5.97 | 0.02 | 0.008 | **yes** (s ≤ 0.1) |
| `bh_Ar_rec_pickup` | argon + recombination + pickup | 1,121 | 2.45 | 2.99 | 5.98 | 0.02 | 0.008 | **yes** (s ≤ 0.1) |
| `clean` | oxygen $Z_{eff}$ 1.5, f 0.929 | 1,512 | 2.45 | 2.99 | **6.01** | 0.05 | 0.088 | **yes** |
| `clean_rec` | clean + recombination radiation | 1,512 | 2.45 | 2.99 | 6.01 | 0.05 | 0.088 | **yes** |
| `clean_pickup` | clean + pickup heating | 1,124 | 2.68 | 3.26 | 6.72 | 0.02 | 0.009 | **yes** (s ≤ 0.1) |
| `bh` | Bosch-Hale, no dilution | 1,494 | 2.69 | 3.28 | 6.78 | 0.05 | 0.102 | **yes** |
| `paper` | NRL fit, $Z_{eff}$ 3, no dilution | 1,503 | 3.24 | 3.93 | 8.68 | 0.05 | 0.160 | **yes** |

Best $Q_p$ at ≤ 3 MV by density scale (all at 3 MV, $R_m$ 8, no auxiliary heating):

| Variant | s 0.02 | 0.05 | 0.1 | 0.2 | 0.3 | 0.5 | 1 | 1.5 |
|---|---|---|---|---|---|---|---|---|
| `bh_O` | 2.97 | **3.45** | 3.40 | 3.10 | 2.98 | 2.90 | 2.87 | 2.87 |
| `bh_O_pickup` | 3.96 | 3.98 | 3.11 | 2.10 | 1.98 | 1.90 | 1.87 | |
| `bh_C` | 2.03 | 2.39 | 2.46 | 2.31 | 2.25 | 2.21 | 2.20 | |
| `bh_Ar` | 4.82 | **5.31** | 4.85 | 4.29 | 4.06 | 3.89 | 3.82 | |
| `bh_Ar_rec` | 4.80 | 5.30 | 4.87 | 4.30 | 4.07 | 3.91 | 3.84 | |
| `bh_Ar_pickup` | 5.97 | 5.61 | 4.26 | 2.76 | 2.62 | 2.53 | 2.47 | |
| `clean` | 5.49 | **6.01** | 5.37 | 4.73 | 4.42 | 4.17 | 4.04 | |
| `clean_pickup` | 6.72 | 6.22 | 4.70 | 3.01 | 2.84 | 2.73 | 2.60 | |
| `bh` | 6.43 | 6.78 | 5.97 | 5.21 | 4.88 | 4.59 | 4.44 | |
| `paper` | 6.55 | 8.68 | 8.53 | 6.99 | 6.25 | 5.68 | 5.31 | |

Baseline $P_{fus}$ per 20 m at the best-$Q_p$ point is 0.004 / 0.049 / 0.21 / 0.86 / 1.9 / 5.3 / 21 / 48 MW from s 0.02 to 1.5. $Q_p$ peaks at s 0.05-0.1 for every variant without pickup heating: lower density raises $T_i$ toward the D-T optimum, but below s 0.05 $T_e$ falls (11 keV at s 0.02 in the baseline) and the drive losses take over.

What the variants show:

- **The kill rests on the impurity species.** Oxygen (baseline) and carbon at $Z_{eff}$ 3 fail. Argon at the same $Z_{eff}$ passes at s ≤ 0.3 (best 5.31), because one argon ion displaces less fuel (f 0.882 vs 0.714). Clean oxygen at $Z_{eff}$ 1.5 passes at every density. The earlier sentence "only no-dilution variants or $Z_{eff}$ 1.5 without pickup heating pass" was wrong for argon (review issue b).
- **Recombination radiation changes nothing that matters.** It moves argon by at most 0.02 in $Q_p$ and oxygen and clean by ≤ 0.01. Argon is nearly fully stripped at $T_e$ 20-35 keV (its last electron is bound by 4.4 keV), so recombination stays small next to bremsstrahlung.
- **Pickup heating cuts $Q_p$ above s ≈ 0.1 and raises it below.** Replacement ions heat the ions to $T_i$ 90-125 keV at s ≥ 0.1, which drives the best points into the $\rho^*\le0.2$ cut. At s 0.02-0.05 the extra ion heat helps instead (bh_O_pickup reaches 3.98, just short of 4). With pickup on, argon and clean pass only at s ≤ 0.1.
- **The drop near s 0.1 is not a solver branch** (review issue c). `code/pickup_jump.py` resolves 638 points (bh_Ar_pickup and clean_pickup, s 0.10-0.20 in 0.01 steps, $B_{max}$ 20/25, $R_m$ 8, 3 MV) from three start states: the default, Mach 2, and $T_i$ = $T_e$ = 100 keV. 0 of 638 points differ in $T_i$ by more than 2% between starts (largest spread 0.99%). The drop is the $\rho^*\le0.2$ cut: as $T_i$ rises with s, the best width becomes invalid and the next one is much worse. Example: clean_pickup at $B_{max}$ 25, w 0.164 m has $\rho^*$ 0.197 at s 0.11 ($Q_p$ 4.47) and 0.202 at s 0.12 (excluded), and the best falls to 3.50. bh_Ar_pickup goes 4.26 / 4.07 / 3.89 / 2.87 at s 0.10 / 0.11 / 0.12 / 0.13 (`results/pickup_jump.csv`, `.json`).

Plants for the variants that pass (`results/ledger_qp4_plants.csv`; among their $Q_p\ge4$ points at ≤ 3 MV, the point with the shortest column for Q_eng 1.5; house load 3 MW, $\eta_{dc}$ 0.6):

| Variant | Operating point | $L^*$ for Q_eng = 1, nom / opt | $P_{fus}$ at $L^*$ (nom) | Q_eng as L → ∞, nom | L for Q_eng 1.5, nom |
|---|---|---|---|---|---|
| `paper` | s 1, $R_m$ 7, $Q_p$ 4.80 | 2.2 / 1.0 m | 10.3 MW | 2.26 | 5.9 m |
| `bh` | s 1, $Q_p$ 4.44 | 2.6 / 1.3 m | 10.9 MW | 2.10 | 8.0 m |
| `clean`, `clean_rec` | s 1, $Q_p$ 4.01 | 3.2 / 2.2 m | 11.5 MW | 1.94 | 11.8 m |
| `bh_Ar`, `bh_Ar_rec` | s 0.3, $Q_p$ 4.06 | 39.6 / 26.4 m | 11.6 MW | 1.95 | 142 m |
| `clean_pickup` | s 0.1, $Q_p$ 4.70, $T_i$ 92 keV | 291 / 202 m | 10.5 MW | 2.21 | 808 m |
| `bh_Ar_pickup` | s 0.1, $Q_p$ 4.26, $T_i$ 89 keV | 339 / 230 m | 11.1 MW | 2.04 | 1,085 m |

So a passing variant with pickup heating means a column of a few hundred metres for about 11 MW of fusion. Without pickup heating, argon gives a 40 m column, and clean or no-dilution plasmas give columns of a few metres, below the 0-D long-column limit.

### 4.5 End insulator (`results/insulator.json`, `results/insulator_table.csv`)

These numbers are for the reference column (P_n 109 MW over 20 m) at 3 MV, per end:

| Case | $L_{ins}$ (m) | Dose rate (Gy/s) | σ (S/m) | Leakage per end | $E/E_{RIED}$ |
|---|---|---|---|---|---|
| lo | 1.5 | 0.038 | 7.8e-14 | 0.15 W | 28.6 |
| nom | 3 | 33 | 4.7e-9 | 8.9 kW | 14.3 |
| hi | 6 | 1430 | 2.1e-6 | **6.0 MW** | 7.1 |

At 5 MV the leakage is 0.25 W, 15 kW and 10 MW for the three cases. Leakage is a small ledger term unless the insulator sees the unshielded flux at high temperature (hi case).

The possible problem is the RIED margin. To keep the field below about 700 V/cm the insulator would need to be **43 m long at 3 MV** (71 m at 5 MV). Every practical length runs 7-29× above that field, so it must be shielded to low dose or kept cold. Two caveats. The 700 V/cm threshold and the RIC numbers come from an abstract and search text only (the publisher page returned 403, [^10]). And RIED itself is contested: Kesternich argued that the reported RIED effects are an experimental artifact [^13]. If he is right, the insulator is limited only by leakage and flashover, which are small here. Either way the insulator does not enter the $Q_p$ kill.

A flashover dumps $\tfrac12CV^2$ = 103 MJ at 3 MV (285 MJ at 5 MV). 3 MV is 43× the 70 kV that CMFX has held [^4].

### 4.6 CIV clamp (`results/civ.json`)

At the reference point, $u/v_{CIV}$ = 185 in the core and 75 at a throat-radius exhaust. MCX ran only about 2× above $v_{CIV}$ [^6].

| Exhaust | Case | $P_{CIV}$ | Capture fraction ξ | Allowed back-flow $f_{back}$ | Core $n_{crit}$ |
|---|---|---|---|---|---|
| throat | lo / nom / hi | 1.32 / 0.15 / 0.013 MW | 0.154 / 0.018 / 0.0015 | 0.10 / 0.057 / 0.033 | 1.75e13 m⁻³ (7e-8 Pa) |
| mid | lo / nom / hi | 1.52 / 0.15 / 0.013 MW | 0.030 / 0.003 / 0.0002 | 0.34 / 0.20 / 0.11 | 6.0e13 m⁻³ (2.5e-7 Pa) |

The electrode CIV power is small in the nominal case (0.15 MW, under 1% of the 20-64 MW reference drive) and reaches 1.3-1.5 MW (2-7% of drive) in the lo case. The binding constraint is fuelling. Gas puffing at the replacement rate gives an edge neutral density of 1.8-5.3e14 m⁻³, which is above $n_{crit}$. So a reactor must fuel with pellets or energetic beams, and its end walls must recycle less than 3-34%. Neither has been shown in a rotating mirror.

### 4.7 Measured state of the art (context, not used in the ledger)

| Device | Result | Tag |
|---|---|---|
| CMFX, neutron yield | 8.4e6 ± 7e5 n/s in D [^3]; later fuelling runs reached 1.5e7 n/s [^4] | [M] |
| CMFX, triple product | 1.9e17 m⁻³ keV s, inferred from 0-D modelling [^3] | [X] |
| CMFX, voltage | up to 70 kV [^4] | [M] |
| CMFX, inferred $T_i$ | about 950 eV, inferred with MCTrans++ itself [^4] | [X] |
| WHAM (Wisconsin/Realta), magnets | 17 T, 55 mm bore HTS mirror coils [^7] | [M] |
| WHAM, ion energy | more than 2 keV, DOE-certified (Dec 2026) [^7] | [M] |
| WHAM/Realta, direct conversion | electricity drawn at "hundreds of watts" within two weeks of the 19 Jun 2026 install (reported 6 Jul 2026); no efficiency released [^8] | [M] |
| Kolmes et al. (theory) | steady-state voltage drops in rotating plasmas "far larger than what might be tolerated in material media" (abstract; it gives no MV figure) [^5] | [X] |

WHAM is not a rotating mirror: it is heated by neutral beams and ECH. Nothing measured is within two orders of magnitude of the 3 MV, Mach 5, 30 keV state the ledger needs.

## 5. Answers to the questions as posed

- **MCTrans++ built and the reference point reproduced:** yes, 23 of 26 Table 5 values within the paper's printed rounding; the three others are two one-step rounding misses ($E_{kin}$ −1.7%, $P_{visc}$ −0.6%) and the paper's factor-2 neutron-rate slip (§3).
- **68/125/140:** 136 MW of fusion; 125 = 5 × retained alpha; 68 = a factor-2 slip in the neutron rate (§3).
- **Ambipolar barrier, self-consistent $T_e$, drive ≥ $\Gamma m u^2$:** all present. The code's barrier matches the formula to 6e-4. The drive is floored at $\Gamma m u^2$; the code value is 0.003-1.018 of that floor (median 0.977), so the floor binds at more than half of the points.
- **V/B/$R_m$/Mach scan:** §4.1-4.2. $B_{max}$ 20-25 T, $R_m$ = 8 is best from 1.5 MV up. Very low density (s 0.05-0.07) maximises $Q_p$ at ≤ 3 MV.
- **End insulator:** §4.5. It holds on leakage, fails on RIED unless shielded or cold, and carries a 0.1-0.3 GJ arc risk.
- **CIV clamp:** §4.6. Electrode cost is small; fuelling must avoid gas.
- **Minimum plant for Q_eng > 1:** at ≤ 3 MV it needs 14-16 MW of fusion at a 3 MW house load (23-27 MW at 5 MW, 46-55 MW at 10 MW). The smallest-fusion-power plant is 1.3-4.3 km long; the shortest is 3.8-12.6 m, below the 0-D long-column limit. At 5 MV, L = 12-41 m (37 m at 3 MW with L ≥ 20 m). §1.

## 6. What would change this verdict

1. **Impurity species and purity.** Argon at $Z_{eff}$ 3 gives $Q_p$ 5.31 and clean oxygen at $Z_{eff}\le1.5$ gives 6.01, both at s 0.05; both pass. Oxygen and carbon at $Z_{eff}$ 3 fail. A measured $Z_{eff}$ and impurity species in CMFX at high voltage would decide this branch.
2. **Pickup heating physics.** With pickup heating, argon and clean pass only at s ≤ 0.1, at 290-340 m for a Q_eng = 1 plant. If replacement ions do not thermalise their $\tfrac12mu^2$ into the ion bath (e.g. they are fuelled as co-rotating beams), the non-pickup numbers stand.
3. **Voltage above 3.5-4 MV.** Baseline $Q_p$ is 3.45 at 3 MV and 4.13 at 4 MV (the 4 MV value is a lower bound, since its grid stops at s 0.5). Linear interpolation puts the crossing of 4 near 3.8 MV. The insulator then needs about 55 m to hold the field below RIED (§4.5).
4. **Mirror ratio well above 8, or $B_{max}$ above 25 T, at 3 MV.** $R_m$ 10-16 (outside the task range) gave at most $Q_p$ 3.5. The fine-grid ceiling (3.54) sits at the 25 T top of the grid; I have not scanned higher fields.
5. **Drive-heat recovery.** If the drive power is lost rather than recycled through the thermal cycle, nominal Q_eng drops from 1.61 to 1.30 at 3 MV (optimistic 1.97 to 1.64; code, §2.4). It does not touch the $Q_p$ kill.
6. **A 0-D → 1-D/kinetic correction to parallel confinement.** Pastukhov at Mach 5 with $\chi_i\approx5$ is a large extrapolation. Better ion confinement than the 0-D estimate would raise $Q_p$; I have not quantified how much would be needed.

## 7. Garage test (D-D only — no tritium; in fact no fusion fuel needed)

The cheapest decisive measurement is the **CIV clamp versus neutral pressure** in a small rotating plasma:

- **Field:** a permanent-magnet mirror, NdFeB rings at about 0.3 T, mirror ratio 3-4.
- **Plasma:** a glass or steel tube with a central rod electrode biased to 1-3 kV DC through a current-limiting resistor, in hydrogen or helium.
- **Rotation:** measured by Doppler shift of a visible line (cheap spectrometer) or a Mach probe pair.
- **Scan:** fill pressure 1e-3 to 1 Pa, then plot u against $v_{CIV}$. If u clamps at $v_{CIV}$ at the higher pressures, that reproduces the MCX limit. The slope of the clamp sets $f_{back}$ for the reactor model.

Rough cost is about CAD 10k for vacuum, power supply, magnets and spectrometer [A, UNVERIFIED]. The kV supply is a lethal shock hazard and needs interlocks and a grounding stick. No neutrons are produced.

## 8. Files

- `run.sh`: one-command rerun.
- `code/build_mctrans.sh`: install.
- `code/patch_mctrans.py`: the four switches.
- `code/mct.py`: runner and parser.
- `code/benchmark.py`: §3.
- `code/scan.py`: §2.3.
- `code/insulator.py`, `code/civ.py`, `code/ledger.py`.
- `code/ceiling_fine.py` → `results/ceiling_fine.json`: finer density and width grid around the baseline $Q_p$ peak (§4.1).
- `code/pickup_jump.py` → `results/pickup_jump.csv`, `results/pickup_jump.json`: start-state test of the pickup-heating drop (§4.4).
- `results/ledger_by_density.csv`, `results/ledger_qp4_plants.csv`, `results/ledger_variants.csv`, `results/ledger_by_voltage.csv`, `results/ledger_by_mach.csv`, `results/ledger_eta_dc.csv`, `results/ledger_points_bh_O.csv.gz` (every valid baseline point with its ledger).
- `results/verdict.json`: verdict, rules, every test, best points, drive and drive-heat checks, and the minimum plant (`minimum_plant`, `minimum_plant_shortest`, `minimum_plant_L20`).

## 9. Response to review

The verifier's REVIEW.md is kept unchanged. Each issue and what was done:

1. **Baseline $Q_p$ 2.90 was a grid-edge value (review bottom line, §4 Part A-C).** Agreed. A low-density grid (s 0.02-0.3, 1-3 MV, all $B_{max}$ and $R_m$) was added to the baseline and every variant got its own low grid. The ledger ceiling is now **3.45** at s 0.05, and `ceiling_fine.py` (s 0.02-0.12 in 0.01 steps, 36 widths) gives **3.54** at s 0.07, interior in s and w. This matches the review's 3.44 (its Part C used 16 widths and $B_{max}$ 20/25 only). The kill stands with 11% margin. Q_eng moved from 1.46/1.77 to 1.61/1.97 (nominal/optimistic); the pessimistic 0.995 is unchanged. §1, §4.1-4.3.
2. **Argon at $Z_{eff}$ 3 passes $Q_p\ge4$ (review §4).** Confirmed: argon gives 5.31 at s 0.05 and passes at s ≤ 0.3. The review's point that argon recombination radiation was missing was handled with a fourth patch switch, `MCT_RECOMB_EION_KEV` (§2.2), and three `_rec` variants. Recombination changes argon $Q_p$ by ≤ 0.02, so argon still passes. The wrong §4.4 sentence is replaced, and §1 and §6 now say that the kill rests on oxygen-like dilution and on pickup heating.
3. **Sharp pickup-heating drop between s 0.1 and 0.2 "looks like a branch change" (review §4).** Checked in code (`pickup_jump.py`, 638 points × 3 start states): 0 points differ in $T_i$ by > 2% between starts, so there is no second branch. The drop is the $\rho^*\le0.2$ validity cut as $T_i$ rises to 90-110 keV (example in §4.4). With pickup heating on, argon and clean pass only at s ≤ 0.1, where a Q_eng = 1 plant at 3 MW house load is 290-340 m long.
4. **§3 "Paper" column carried code digits; "0.0%" errors (review §2 item 1).** Fixed. The column shows the values as printed, with a "rounds to printed?" column: 23 of 26 agree within printed rounding; $E_{kin}$ (−1.7%) and $P_{visc}$ (−0.6%) are one rounding step off; the neutron rate is the paper's factor-2 slip.
5. **Inner gap 1.5 m credited to Table 4 (review §2 item 2).** Fixed. §3 marks it as inferred [A] (it reproduces the Table 5 volume and powers) and notes that `examples/Reactor.conf` is a different design.
6. **"6,837 valid points at ≤ 3 MV" was the all-voltage count (review §4 minor).** Fixed. The counts are now stated by voltage cap and grid: 9,893 valid in total, 7,518 at ≤ 3 MV (4,462 main grid, as the review found, plus 3,056 low grid).
7. **"Q_eng ≈ 1.1 without drive/alpha heat recovery" was a hand estimate that also dropped alpha heat (review §4 minor).** Fixed. `ledger.py` computes `drive_heat_check`, which drops only the drive-heat recovery and keeps the alpha heat: 1.612 → 1.302 nominal, 1.970 → 1.635 optimistic, the same maxima when re-optimised (§2.4).
8. **Citations (review §5).** CMFX triple product re-tagged [X] (model-inferred). Realta electricity date given as within two weeks of the 19 Jun 2026 install (reported 6 Jul). Kolmes reworded to the abstract's qualitative claim with no MV figure. [^10] kept as snippet level and unverified, and Kesternich's RIED-artifact paper added as [^13]. The snippet-level footnotes are listed under Sources.
9. **Minimum plant (consequence of 1, review §6 last bullet).** The review noted that low density raises $Q_p$ but lengthens the plant. With the low grid the smallest-$P_{fus}$ plant at ≤ 3 MV moved from 60 m to 1.3 km (s 0.1, 13.8 MW at 3 MW house load). `ledger.py` now also reports the shortest column (3.8 m, s 1.5, outside the 0-D long-column limit) and the L ≥ 20 m pick. The fusion power needed at Q_eng = 1 is 14-16 MW in every pick (§1).

Code changed in this round: `code/scan.py` (low grids, five new variants), `code/patch_mctrans.py` (recombination switch), `code/ledger.py` (counts by grid, by-density table, drive-heat check, qp4 plants, two new minimum-plant picks), `code/benchmark.py` (printed values and rounding test), new `code/ceiling_fine.py` and `code/pickup_jump.py`, and `run.sh`.

## Sources

[^1]: MCTrans++ source, https://github.com/ianabel/MCTrans (cloned and built at commit 32bcd23). [X]
[^2]: N. R. Schwartz, I. G. Abel et al., arXiv 2304.01496, https://arxiv.org/html/2304.01496v3. Tables 4 and 5 (opened). [X]
[^3]: Ball et al., CMFX fusion yield, arXiv 2505.23047 (2025), https://arxiv.org/abs/2505.23047. [M]
[^4]: Mackie et al., interpretive MCTrans++ modelling of CMFX fuelling, arXiv 2603.10134 (Mar 2026), https://arxiv.org/abs/2603.10134. 70 kV and 1.5e7 n/s measured; $T_i$ is MCTrans-inferred. [M/X]
[^5]: E. J. Kolmes, I. E. Ochs, J.-M. Rax, N. J. Fisch, Nat. Commun. 15, 4302 (2024), https://arxiv.org/abs/2310.18489. [X]
[^6]: MCX CIV abstracts, APS DPP 2005 and 2008: https://meetings-archive.aps.org/dpp/2005/rp1/39/ and https://meetings-archive.aps.org/dpp/2008/cp6/94/ (opened, truncated). The "HR mode above 2× $v_{CIV}$" figure is from search-result text only (the Princeton record returned 403). [M, snippet level]
[^7]: WHAM: APS DPP 2024 ZI03.1, https://meetings-archive.aps.org/dpp/2024/zi03/1/ (17 T, 55 mm bore HTS). ANS Nuclear News, 11 Dec 2026, https://www.ans.org/news/2026-12-11/article-8656/wham-reaches-ion-energies-greater-than-2-kev/ (> 2 keV average ion energy, DOE-certified). [M]
[^8]: ANS Nuclear News, "Realta Fusion makes electricity, but not through heat conversion" (6 Jul 2026), https://www.ans.org/news/article-8179/realta-fusion-makes-electricity-but-not-through-heat-conversion/. DEC installed on WHAM 19 Jun 2026, "hundreds of watts", efficiency not released, more than 90% expected for a plant. [M; plant figure X]
[^9]: Venetian-blind direct converter tests on the LLNL mirror programme (UCRL-84235, https://core.ac.uk/download/216650232.pdf). The figure of about 50% comes from search-result text; the PDF returned 403. Used only to bracket the task's 0.34-0.8 range. [M, snippet level]
[^10]: E. R. Hodgson, A. Moroño, "An initial model for the RIED effect", J. Nucl. Mater. (2000), https://www.sciencedirect.com/science/article/abs/pii/S0022311500003809. The publisher page returned 403; the RIC of 1e-7 to 1e-6 S/m at 700 Gy/s and the RIED threshold of about 700 V/cm at 300-550 °C are from search text only, so the numbers are UNVERIFIED. The original Zinkle (ORNL 1992) and Shikama (1998) PDFs returned 404. [M, snippet level, unverified]
[^11]: MITICA 1 MV neutral-beam test facility, https://www.iter.org/node/15997 (search result only, not opened). Multi-stage 1 MV bushing. [M, snippet level]
[^12]: NRL Plasma Formulary, radiation section (recombination vs bremsstrahlung for hydrogenic ions), https://www.math.ualberta.ca/~bowman/m655/NRL_Formulary.pdf (opened). [X]
[^13]: G. Kesternich, J. Mater. Res. 15(11), 2280-2283 (2000), https://doi.org/10.1557/JMR.2000.0326. Argues that radiation-induced electrical degradation (RIED) is an artifact of the experiments. Cited through the review's reading of the abstract (REVIEW.md §5). [M, second-hand]

Footnotes [^6], [^9], [^10] and [^11] are snippet level: the figures come from search-result text or an abstract, not the full source. None of them feeds the $Q_p$ kill; [^9] only brackets the scanned $\eta_{dc}$ range, which moves Q_eng by 0.03.
