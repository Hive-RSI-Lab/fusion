# hot-ion-dhe3 (R2): electron-cool D-He3 ST with synchrotron current drive, and the advanced fuels

Rerun everything with one command from the repo root:

```
bash research/novel/r2/hot-ion-dhe3/run.sh
```

It takes about 30-45 s on 1 core. It writes `results/*.json` and `results/*.csv`. No install was needed: the code is plain numpy, run on the repo's existing `.envs/sys` Python 3.12. TORAX 2.0.0 was examined first, but it is D-T only, so I used it only to cross-check the Albajar synchrotron and Stott bremsstrahlung forms.

Tags: [M] measured, [X] extrapolated or modelled by a source, [N] new here (my model or my assumption). Q_eng is defined in the method section. It is net of recirculating current-drive and heating power and a fixed 12 MW house load.

## 1. Verdicts

| Concept | Verdict | Q_eng (conditions) | Decisive numbers | Weakest input |
|---|---|---|---|---|
| **Electron-cool D-He3 spherical tokamak with SyCD** (round-1 rank 3) | **killed** | 0.57 at most, at $H_{98}\le1.5$ on the base closure. Best point: Ti0 60 keV, Te/Ti 0.9, $\beta_t$ 0.4, He3:D 0.6, R_w 0.85, f_ch 0.93. Reproduced independently by the reviewer (0.5735). | **Electron cooling:** with $T_e/T_i\le0.8$ the ions need more than 100% of the 14.7 MeV proton power at H 1.5 (f_ch > 1), so cooled-electron states cannot be held. Even at Te/Ti 0.85 the minimum f_ch is already 0.97. **SyCD:** it is anti-correlated with electron cooling. At Te/Ti 0.4, SyCD drives 0.16-0.70 MA of the 11.36 MA needed; at Te = Ti it can drive all of it, but then Q_eng is 0.30. Turning SyCD on raises the best Q_eng by at most 0.05 (0.549 to 0.573, or 0.595 on optimistic SyCD). **Robustness [N]:** synchrotron ×2 gives 0.566 (0.548 if the extra synchrotron is not allowed to drive current); ash tied to ash confinement with $\rho^*=\tau_p^*/\tau_E\ge2$ gives at most 0.79, and ≥ 4 gives 0.57. Q_eng ≥ 1 needs $H_{98}\ge1.7$ with f_ch 0.8. | $H_{98}$: the result goes from 0.57 to 1.0 between H 1.5 and 1.7. Ash pumping: $\rho^*$ 2 lifts the best to 0.79. |
| **D-He3 ST with Te ≈ Ti and external CD, He-3 bought in** (one plant) | **survives** (conditional, demonstration scale only) | 0.455 at H 1.5 (Te = Ti, f_ch 0.17). Q_eng ≥ 1 needs: **H 1.95 at strict Te = Ti** (f_ch 0); 1.85 at Te/Ti ≥ 0.95 (f_ch 0.05); 1.78 only with proton channelling f_ch 0.32 (Te/Ti 0.9). Q_eng 1.5 needs H 2.10 at Te = Ti, Q_eng 2 needs 2.22. Strict Te = Ti gives 0.79 at H 1.8 and 1.19 at H 2.0. | P_fus 600-700 MW, neutron energy 2.3%. **Synchrotron ×2 (loss only):** strict Te = Ti needs H 2.12. **Ash:** with $\rho^*\ge3$ strict Te = Ti needs H 2.02, $\rho^*\ge4$ needs 2.11, and with $\rho^*\ge5$ strict Te = Ti never reaches Q_eng 1 on the grid (H ≤ 2.5). **He-3:** one plant at its threshold burns 31-35 kg/yr (26.6-30 kg/yr net of D-D tritium decay credit). Current supply is 2.8 kg/yr, i.e. **about 0.1 plant**; with gas separation (potential) 6.3 kg/yr, 0.2 plant. The 700 kg reserve feeds one plant for about 25 yr. | $H_{98}\approx2$ in a $\beta_N\approx5.7$ ST (IPB98 extrapolated). Ash pumping $\rho^*\le3$. Bootstrap fraction 0.8-0.9. He-3 bought from a reserve that only covers one plant. |
| **Self-bred D-He3 ST fleet** (D-He3 plant + D-D breeder plants that make its He-3; new this revision) | **killed** (same standard as catalysed D-D) | Combined plant gain $Q_c\ge1$ needs H 2.40 (strict Te = Ti, route A: store the bred T, let it decay), 2.25 (with f_ch ≤ 0.35 or any f_ch, route A), and 2.45 (route B: burn the T at once, every set). At H 2.0, $Q_c$ is 0.64-0.76 (route A) and 0.62-0.69 (route B). | The D-D breeders run at Q_eng 0.23-0.31 (route A) or 0.37-0.68 (route B) and drag the pair down. At the route-A threshold the D-He3 plant alone has Q_eng 4.5 (strict) to 25, but the breeder has 0.27-0.28. Route A holds 219-288 kg of T in decay storage; route B makes 47% of the fusion power D-D + D-T. This needs the same H as catalysed D-D (2.3), which is killed below. | $H_{98}$ ≥ 2.25 for both machines. The breeder is allowed ion heating (NBI/ICRH-like), which the D-He3 plant is not. |
| **Catalysed D-D** (same ST, same closure) | **killed** | 0.43 at H 1.5, 0.71 at H 2.0. Q_eng ≥ 1 needs H ≥ 2.3 (Ti0 80 keV, Te/Ti 0.9, f_ch 0.56). | Minimum H with no extra heating: 1.25. Neutron energy fraction 0.36-0.37. Equilibrium He3/D is 0.27 at 30 keV and 0.09 at 80 keV. | $H_{98}$. The ash and recirculation closure is the same as for D-He3. |
| **He-3 supply from Earth or Moon** (feeds the D-He3 rows) | **killed** beyond about 0.05 GW_fusion now (0.12 GW potential) | n/a | A D-He3 plant burns 53.8 kg of He-3 per GW_fusion-yr. At the H 2.0 reference point (157 MW net electric) that is 229 kg per GWe-yr. **Current** terrestrial supply (US tritium decay 1.08 kg/yr + OPG 1.75 kg/yr averaged) is 2.8 kg/yr, enough for **0.05 GW_fusion**. Adding the **potential** separation of He-3 from US natural-gas helium (3.5 kg/yr, not done today) gives 6.3 kg/yr and 0.12 GW. The 700 kg world reserve equals 13 GW_fusion-yr. Feeding 1 GW from tritium decay needs 956 kg of stored T. One GW needs 1.6 NASA M-3 lunar miners. Self-breeding: see the fleet row. | Lunar regolith He-3 grade and miner throughput (paper studies). |
| **Laser-driven p-11B, including the 2023-2025 "avalanche" claims** | **killed** | Best verified shot: Q_eng about 3e-5. | Q_eng = 1 needs $2.4\times10^{13}$ α/J of laser energy ($\eta_L$ 0.2, $\eta_{th}$ 0.45), or $1.8\times10^{13}$ in the most lenient case. Best verified result: Wei 2023 at $7.5\times10^{8}$ α/J (confirmed by the reviewer from the paper), a gap of $3.2\times10^4$. Others fall short by $1.1\times10^5$ to $7\times10^6$. The thick-target ceiling is $4.1\times10^9$ α/J of proton energy (pure 11B), an energy gain of 0.0019. The multiplier needed over thick-target yield is $1.75\times10^4$ to $3.5\times10^5$ ($k\to0.99994$); the published avalanche estimate is 1.01. | 4π isotropy used to convert per-sr counts. The unverified Peking U claim of 1e10 α/J would still be 2400 times short. |
| **Electrostatic p-11B micro-fusion** (Orbitron, IEC) | **killed** | At most 0.34. | Coulomb scattering caps fusion energy per ion energy at G = 0.20-0.82 (lnΛ 20 to 5) at E_cm 2.5 MeV, so the ion recirculation efficiency must be 0.63-0.91. The space-charge limit gives P_fus of 2e-6 to 2e-2 W (1-1000 kV, 0.1-10 cm). A neutralised beam-target gives G ≤ 0.25 and Q_eng ≤ 0.34. The best measured IEC has Q 2.2e-8. | Collisional recirculation efficiency (no measurement exists). |
| **Thermal (magnetic, hot-ion) p-11B** | **killed** in this model | Below 0 (bremsstrahlung alone exceeds fusion power). | Peak $P_{fus}/P_{brem}$ is 0.85 (Rider) and 0.95 (Stott) at Ti 345-365 keV, Te 160-174 keV. It is 0.42 if Te = Ti. It passes 1 only if ion-electron exchange is cut to ≤ 0.58× the NRL rate. Even with exchange cut to 0.1-0.3× (window open), steady state with only bremsstrahlung as a radiation loss needs $n_e\tau_E$ = 0.6-1.5 × $10^{22}$ m⁻³ s at $n_e=10^{20}$ (τE 58-148 s); at 0.58× it needs $1.1\times10^{24}$. Synchrotron and CD are not even included. | Ion-electron exchange: same reactivity, composition, Rider bremsstrahlung and balance as arXiv 2601.00241, so the window gap is the paper's unstated exchange rate. No single multiplier on NRL reproduces the paper's 170-380 keV window. |

Answers to the questions as posed:

- **Minimum f_ch for $\tau_E\le1.5\,\tau_{98}$.** It is 0 if Te = Ti is allowed: the Te = Ti state at Ti0 30 keV holds H 1.5 with no channelling, but at Q_eng 0.25. No f_ch value gives Q_eng ≥ 1 at H 1.5 on the base closure. Per Te/Ti, the minimum f_ch at H 1.5 is:

  | Te/Ti | 0.85 | 0.90 | 0.95 | 1.00 | ≤ 0.80 |
  |---|---|---|---|---|---|
  | Minimum f_ch | 0.97 | 0.76 | 0.50 | 0 | infeasible (> 1) |

- **Can electron cooling and SyCD coexist?** No. SyCD current scales with $P_{syn}\propto T_e^{\,2.5\text{-}3}$, and the wall bound sets $\eta_A\le1$. So cooling the electrons removes the power SyCD needs, and SyCD can carry the current only when $T_e\approx T_i$. The cooled states are not reachable at H ≤ 1.5 in any case.

## 2. Method

### 2.1 Plasma and profiles (`plasma.py`) [N]

The 1.5-D model uses prescribed profiles $n(\rho)=n_0(1-\rho^2)^{\alpha_n}$ and $T_{i,e}(\rho)=T_{0}(1-\rho^2)^{\alpha_T}$, with $\alpha_n=0.5$ and $\alpha_T=1$. $T_e/T_i$ is constant in radius. Volume is $V=2\pi^2Ra^2\kappa$.

The density is fixed by the volume-averaged toroidal beta. Ion fractions per electron are D, He3 (with $x=n_{He3}/n_D$), α, p, Be ash and T. Every local power density is integrated over $\rho$:

- **Fusion.** Bosch-Hale $\langle\sigma v\rangle$ for D-He3, both D-D branches and D-T.
- **Bremsstrahlung.** Rider (the default; it includes relativistic e-e and e-i terms) or Stott:
  $P_{br}=5.35\times10^{-37}Z_{\rm eff}n_e^2\sqrt{T_e}\,(1+1.78(T_e/511)^{1.34})$ W/m³.
- **Synchrotron.** Albajar's global formula, with wall reflectivity $R_w$ scanned from 0.80 to 0.99.
- **Ion-electron exchange.** NRL $p_{ie}$, summed over all ion species.
- **Slowing down of fusion products.** Stix split between ions and electrons with critical energy $E_c(T_e)$. The 14.7 MeV D-He3 proton is tracked separately: its collisional ion share $f_{coll,p}$ is 4-8%.

### 2.2 Global closure (`scan.py::post`) [N]

**Current drive.** The bootstrap fraction is $f_{bs}=0.8$. SyCD supplies

$$I_{sy}=\min\!\Big(\gamma_{sy}\,\frac{\eta_A P_{syn}[\mathrm{MW}]}{n_{20}R},\;(1-f_{bs})I_p\Big).$$

External ECCD-like drive supplies the rest:

$$P_{CD}=\frac{(I_{need}-I_{sy})\,n_{20}R}{\gamma_{ext}}.$$

**Passivity bound.** A passive wall that absorbs a fraction $1-R_w$ of the incident synchrotron power can absorb the co- and counter-going halves differently by at most $A\le2(1-R_w)$. The momentum-carrying asymmetric power is therefore at most $(1-R_w)P_{inc}=P_{syn}$, the net loss, which means $\eta_A\le1$. The base case takes the maximum allowed, $\eta_A=1$; 0.5 was also scanned. $\gamma_{sy}$ is scanned from 0 to 1 (base 0.45, in $10^{20}$ A W⁻¹ m⁻²). $\gamma_{ext}$ is 0.2-0.5 (base 0.3).

**Confinement.** $H=\tau_E/\tau_{98}$ with $\tau_E=(W_i+W_e)/P_{net}$, where $P_{net}=P_{ch}+P_{CD}+P_x-P_{br}-P_{syn}$. If the CD power alone leaves $H>H_{max}$, the least extra electron heating $P_x$ that brings $H$ down to $H_{max}$ is added. Wall-plug efficiency is $\eta_{CD}=0.4$.

**Ion balance and required channelling.** Ions must receive

$$P_{i,req}=P_{ie}+\frac{W_i}{g\,\tau_{Ee}},\qquad g=\tau_{Ei}/\tau_{Ee}\in\{0.5,1,2\}.$$

They get the collisional ion share of the other fusion products, $P_{other,ion}$. From the 14.7 MeV protons they get a fraction $b=f_{NES}+(1-f_{NES})f_{coll,p}$, where $f_{NES}$ (0-0.5) is the non-electron share from nuclear elastic scattering. The rest must come from alpha-channelling-like transfer:

$$f_{ch}=\frac{P_{i,req}-P_{other,ion}-b\,P_p}{(1-b)P_p}.$$

A state is feasible if $P_{net}>0$ and $f_{ch}\le1$.

**Plant gain.**

$$Q_{eng}=\frac{\eta_{th}\,(P_{fus}+P_{CD}+P_x)}{(P_{CD}+P_x)/\eta_{CD}+P_{aux0}},$$

with $\eta_{th}=0.45$ (scanned 0.4-0.6) and $P_{aux0}=12$ MW (scanned to 30).

**Geometry** [N, round-1 concept 3]. $R=3$ m, $a=1.875$ m, $\kappa=2.5$, $\delta=0.4$, $B_0=4.3$ T, $q_{95}=4$. That gives $I_p=56.8$ MA, so $I_{need}=11.36$ MA.

### 2.3 Scan ranges (all [N] assumptions)

| Quantity | Range | Base |
|---|---|---|
| Ti0 | 30-150 keV, step 10 | |
| Te/Ti | 0.40-1.00, step 0.05 | |
| $\beta_t$ | 0.2, 0.3, 0.4 | |
| He3:D | 0.4, 0.6, 1.0, 1.4 | |
| Ash $(f_\alpha,f_p,f_{Be})$ | low (0.01, 0.01, 0) to high (0.057, 0.057, 0.02) | (0.03, 0.03, 0.005) |
| $R_w$ | 0.80-0.99 | |
| $f_{NES}$ | 0, 0.25, 0.5 | 0.25 |
| g | 0.5, 1, 2 | 1 |
| $f_{bs}$ | 0.6-0.9 | 0.8 |
| $\gamma_{sy}$ | 0-1 | 0.45 |
| $\eta_A$ | 0.5, 1 | 1 |
| $\gamma_{ext}$ | 0.2-0.5 | 0.3 |
| $\eta_{th}$ | 0.4-0.6 | 0.45 |
| $P_{aux0}$ | 12, 30 MW | 12 MW |
| $H_{max}$ | 1.0-2.5 | 1.5 |

### 2.4 Catalysed D-D (`fuels.py`) [N]

Same machine and closure. At each Ti, He3/D and T/D are set to their burn equilibria: production by D-D equals burn-up by D-He3 or D-T. The scan covers Ti0 30-200 keV and Te/Ti 0.5-1.0.

### 2.5 p-11B (`pb11.py`) [N unless tagged]

- **Reactivity.** $S(E)$ and $\sigma(E)$ come from the parametrisation in arXiv 2601.00241 [X]⁽¹⁶⁾; $\langle\sigma v\rangle$ is integrated numerically.
- **α per joule.** For each laser shot, α/J = (alphas in 4π) / (laser J on target). Where only per-sr counts are reported, alphas in 4π = 4π × per-sr [N isotropy]. Then $Q_{sci}=(N_\alpha/3)\,8.68\,\mathrm{MeV}/E_L$ (three alphas per reaction). Q_eng = 1 needs $N_\alpha/E_L=2.157\times10^{12}/(\eta_L\eta_{th})$, scanned over $\eta_L$ 0.1-0.2 and $\eta_{th}$ 0.4-0.6.
- **Thick-target ceiling.** NIST PSTAR stopping in carbon [M]⁽¹⁷⁾ is scaled by Z/A to natural B, BN and pure 11B. The fusion probability over the full stopping range is $P(E)=\int n_{11}\sigma\,dE/S(E)$. The output is α per J of proton energy, $3P/E$, for E from 0.05 to 10 MeV. A fraction F (0.05 or 1) of laser energy is assumed to go into protons.
- **Avalanche.** The multiplier needed over the thick-target ceiling is $M=1/(1-k)$. It is compared with Belloni et al.'s $k_\infty\approx10^{-2}$ [X]⁽¹⁰⁾.
- **Thermal window.** Fixed $n_e=10^{20}$, $Z_{\rm eff}=3$, and ion fractions $n_p/n_e=0.5$, $n_B/n_e=0.1$ (the paper's case, which is the Nevins reference composition). $T_e$ is solved from $p_{ie}(T_i,T_e)\times$ multiplier $=P_{brem}(T_e)$, i.e. electrons are heated only by ions. This is the paper's balance (its Eq. 12, $P_{trans}=P_{brem}$). The exchange multiplier is scanned 0.1-3 in steps of 0.02 below 1. For each multiplier with a window, the confinement needed is $\tau_E$ from $P_{fus}-P_{brem}\ge W/\tau_E$ with $W=\tfrac32 n(T_i\sum n_i/n_e+T_e)$, best over the window [N].
- **IEC.**
  - The Coulomb cap uses $\sigma_{90}=8\pi b_0^2\ln\Lambda$ against $\sigma_{pB}$ for ions recirculating in a well: $G=\sigma_f E_f/(\sigma_{90}E)$.
  - The space-charge density cap is $n\le6\varepsilon_0\phi/(e r^2)$.
  - The neutralised beam-target case uses Stix slowing down of a 0.675 MeV proton in a B-rich plasma, with $T_e$ 1-200 keV.

## 3. Benchmarks (`benchmarks.py`, `results/benchmarks.json`)

| Benchmark | Quantity | Published | This model | Ratio |
|---|---|---|---|---|
| Snyder 1994⁽¹⁾ D-He3 [X], case 1 (Te 54.2, T_D = T_He3 54.9 keV) | fusion power density (MW/m³) | 2.21 | 2.26 | 1.02 |
| Snyder 1994⁽¹⁾ D-He3 [X], case 3 hot-ion (Te 46.6, T_D 72.7, T_He3 75.2 keV) | fusion power density (MW/m³) | 4.24 | 4.34 (at $T_{eff}$ 73.7 keV, reduced-mass weighted) | 1.02 (1.00 if both ions at T_D) |
| Bosch-Hale table | D-T $\langle\sigma v\rangle$ at 10 keV (m³/s) | 1.136e-22 | 1.136e-22 | 1.00 |
| Mitarai 2005⁽²⁾ HAT D-He3 [X] | P_fus, total (MW) | 3000 | 2832 | 0.94 |
| | P_brem, Rider (MW) | 958 | 984 | 1.03 |
| | P_syn (MW) | 347 (one term) | 387 | 1.12 (R_w 0.96 matches) |
| | $\tau_E$ (s) | 7.2 | 7.29 | 1.01 |
| | HH | 2.0 | 2.006 | 1.00 |
| | P_neutron (MW) | 75 | 25 | 0.34 |
| Mitarai, "proper" case | P_fus, **charged** (MW) | 2170 | 2240 | 1.03 |
| | P_brem | 792 | 796 | 1.01 |
| | P_syn, first term / **sum of both terms** | 148.3 / **313.3** (148.3 + 165) | 156 | 1.05 / **0.50** (R_w 0.96 matches the sum) |
| | P_ie | 1798 | 1893 | 1.05 |
| | P_neutron | 60 | 20 | 0.34 |
| Mitarai, "improper" case | P_fus, **charged** (2323 − 60 n) | 2263 | 2421 | 1.07 |
| | P_brem | 952 | 987 | 1.04 |
| | P_syn, first term / **sum of both terms** | 325 / **437** (325 + 112) | 336 | 1.03 / **0.77** (R_w 0.83 matches the sum) |
| | P_ie | 2800 | 2802 | 1.00 |
| | P_neutron | 60 | 23 | 0.38 |
| Mitarai, density-limit case | P_fus, total | 660 | 802 | 1.22 |
| | P_brem | 245 | 255 | 1.04 |
| | P_syn | 215 | 195 | 0.91 |
| | P_neutron | 47 | 13 | 0.27 |
| Round-1 critic (same ST) [N, earlier round] | P_fus | 369 | 349 | 0.95 |
| | P_brem, Rider | 107 | 95 | 0.89 |
| | P_syn at R_w 0.8 / 0.9 / 0.95 / 0.99 | 207 / 155 / 115 / 55 | 168 / 119 / 84 / 38 | 0.69-0.81 |
| | I_p (MA) | 57 | 56.8 | 1.00 |
| Giuffrida 2020⁽⁴⁾ thick-target BN [X] | fusion probability per 1 MeV proton | $10^{-5}$ to $10^{-4}$ | $2.78\times10^{-5}$ | inside band |
| Fancher IEC⁽¹³⁾ [M] | 3.8e8 n/s at 200 kV, 100 mA | | Q = 2.2e-8 | (record anchor) |
| **arXiv 2601.00241⁽¹⁶⁾ thermal p-11B window [X]** | window, peak $P_{fus}/P_{br}$ | 170-380 keV, peak > 1 near 250 keV | no window; peak 0.85 (Rider), 0.95 (Stott) | **not reproduced** |

The D-He3 power-balance terms agree to within 0-12%, and to within 22% in the density-limit case, with three caveats:

- **Synchrotron.** Mitarai writes synchrotron as two terms in the proper and improper cases. Against their sum this model gives 0.50 and 0.77, and it is 0.69-0.81 of the round-1 critic's values. So the model may underestimate synchrotron loss by up to 2×. Every D-He3 threshold is therefore also given with synchrotron ×1.5 and ×2 (section 4.1b).
- **Fusion power kind.** In the proper and improper cases Mitarai's P_f is the charged power, and it is now compared with this model's charged power (it was compared with total power in the first version).
- **Neutrons.** This model's neutron power is 0.27-0.38 of Mitarai's. The model burns only the D-He3 and D-D reactions at the given composition, with no D-T from bred tritium unless T is in the mix; Mitarai includes tritium burn-up. That leaves the neutron wall load low by about 3×, but changes P_fus by only about 2-3%, so it does not move Q_eng.

The thermal p-B window is **not** reproduced, and I report that as a failed benchmark. I checked every other input against the paper:
- The $S(E)$ fit in `physics.py` is the paper's Table 1 fit (the reviewer confirms the coefficients match).
- The composition (p 0.5, B 0.1 per electron) is the paper's.
- The bremsstrahlung is the paper's Eq. 10 (Rider).
- The balance is the paper's Eq. 12, $P_{trans}=P_{brem}$.

The only remaining difference is the ion-electron transfer rate, which the paper takes from its ref. [45] (Eq. 2.17) without stating it. A plain multiplier on NRL cannot reproduce the window: 0.58× opens 345-420 keV (peak 1.003 at 380 keV), while a lower edge at 170 keV needs 0.14×, and then the upper edge runs past 800 keV (`results/pb11.json` → `thermal_pB_reproduction.fine_xmult_scan`). So the paper's rate must have a different $T_e$ dependence from NRL, not only a different prefactor. The p-B thermal "killed" verdict rests on this coefficient. The confinement it would then need is in section 4.8.

## 4. Results

### 4.1 D-He3 ST: best Q_eng vs confinement (`results/dhe3_summary.json` → `by_H_max`)

| $H_{max}$ | f_ch ≤ 0 | f_ch ≤ 0.35 | f_ch ≤ 0.6 | any f_ch | strict Te = Ti | Te/Ti ≥ 0.95 | Minimum f_ch for Q_eng ≥ 1 |
|---|---|---|---|---|---|---|---|
| 1.0 | infeasible | infeasible | infeasible | infeasible | infeasible | infeasible | none |
| 1.25 | n/a | n/a | 0.29 | 0.31 | 0.31 | 0.31 | none |
| **1.5** | 0.32 | **0.455** | 0.52 | **0.573** (Te/Ti 0.9, f_ch 0.93) | **0.455** (f_ch 0.17) | 0.52 | **none** |
| 1.6 | 0.49 | 0.62 | 0.70 | 0.745 | 0.54 | 0.62 | none |
| 1.7 | 0.66 | 0.75 | 0.80 | 1.01 | 0.66 | 0.75 | 0.80 |
| 1.75 | 0.72 | 0.79 | 0.95 | 1.22 | 0.72 | 0.79 | 0.75 |
| 1.8 | 0.79 | 1.05 (Te/Ti 0.9, f_ch 0.32) | 1.11 | 1.53 | **0.79** | 0.88 | 0.32 |
| 1.9 | 0.94 | 1.19 (Te/Ti 0.95, f_ch 0.003) | 1.68 | 1.90 | 0.94 | 1.19 | 0.003 |
| 2.0 | 1.37 | 1.91 | 2.09 | 3.03 | **1.195** | 1.37 | 0 |
| 2.25 | 6.3 | 24.6 | 25.6 | 25.7 | 2.69 | 3.55 | |
| 2.5 | 23.9 | 24.6 | 25.6 | 25.7 | 22.3 | 22.5 | |

The f_ch ≤ 0.35 column at H 1.8 is a Te/Ti 0.9 state that still needs 32% of the proton power channelled to ions. The strict Te = Ti column is the one that needs no channelling.

### 4.1b H_98 needed for a target Q_eng (`H_for_Qeng_target`, bisection on a 0.01 grid)

| Constraint set | Q_eng 1 | Q_eng 1.5 | Q_eng 2 | Q_eng 1, syn ×1.5 / ×2 (also drives SyCD) | Q_eng 1, syn ×1.5 / ×2 (loss only) | P_fus at Q_eng 1 (MW) | He-3 burn (net of DDn T credit), kg/yr |
|---|---|---|---|---|---|---|---|
| strict Te = Ti | **1.95** | 2.10 | 2.22 | 1.91 / 1.92 | 2.02 / **2.12** | 615 | 31.3 (26.6) |
| Te/Ti ≥ 0.95 | 1.85 (f_ch 0.05) | 2.05 | 2.12 | 1.83 / 1.85 | 1.91 / 1.98 | 652 | 33.2 (28.2) |
| f_ch ≤ 0 (any Te/Ti) | 1.93 | 2.05 | 2.12 | 1.91 / 1.92 | 1.91 / 1.98 | 612 | 31.8 (28.9) |
| f_ch ≤ 0.35 | 1.78 (f_ch 0.32) | 1.95 | 2.01 | 1.78 / 1.78 | 1.83 / 1.89 | 694 | 35.3 (30.0) |
| f_ch ≤ 0.6 | 1.77 | 1.88 | 1.92 | 1.74 / 1.74 | 1.81 / 1.84 | 714 | 36.5 (31.2) |
| any f_ch ≤ 1 | 1.70 (f_ch 0.80) | 1.79 | 1.92 | 1.63 / 1.64 | 1.74 / 1.77 | 762 | 38.9 (33.3) |

Two synchrotron tests are shown. In the first, the multiplier scales both the loss and the passive-wall SyCD drive (which is bounded by the net synchrotron loss), so extra synchrotron also drives more current and the threshold barely moves or even drops. In the second, loss-only test, the extra synchrotron drives no current; that is the conservative case, and it raises the strict Te = Ti threshold from 1.95 to 2.12. At H 1.5 the best Q_eng moves 0.573 → 0.566 (×2, both) or 0.548 (×2, loss only), and the Te = Ti best moves 0.455 → 0.446.

### 4.1c Ash tied to ash confinement (`ash_selfconsistent`)

Fixed ash fractions are replaced by a family $f_\alpha=f_p=s$ (0.005-0.08), $f_{Be}=0.005$. For every state and closure, the $\rho^*=\tau_p^*/\tau_E$ implied by $s$, the ash source rate and $\tau_E$ is computed. States that would need faster ash removal than $\rho^*_{min}$ are excluded. Mitarai's design uses $\rho^*=2$ ("2 ~ 4") [X]⁽²⁾; 5 and 10 are my pessimistic scan [N].

| $\rho^*_{min}$ | H for Q_eng 1, strict Te = Ti | H, f_ch ≤ 0.35 | H, any f_ch | Best Q_eng at H 1.5 (any f_ch) |
|---|---|---|---|---|
| no constraint (any ash level) | 1.77 | | 1.51 | |
| 2 | 1.86 | 1.71 | 1.64 | 0.79 (s 0.015, f_ch 0.91) |
| 3 | 2.02 | 1.78 | 1.70 | 0.74 |
| 4 | 2.11 | 1.98 | 1.76 | 0.57 |
| 5 | none (H ≤ 2.5) | 2.15 | 1.83 | 0.57 |
| 10 | none | none | none | 0.44 |

The electron-cool kill holds at every $\rho^*$: the best Q_eng at H 1.5 is 0.79 even with Mitarai's optimistic $\rho^*=2$. The Te = Ti survival needs $\rho^*\lesssim4$.

### 4.2 Electron cooling vs SyCD (Ti0 90 keV, $\beta_t$ 0.4, He3:D 0.6; `coexistence.trade_Ti90_beta0.4_x0.6`)

| Te/Ti | H needed (no extra heat) | f_ch needed | I_sy (MA of 11.36) | Q_eng |
|---|---|---|---|---|
| 0.4 | 1.15 | 6.6 (impossible) | 0.16-0.70 | 0.91-0.94 |
| 0.9 | | 0.89 | 1.9-8.3 | 0.36-0.38 |
| 1.0 (R_w 0.8) | | 0 | 11.36 (all; P_syn 153 MW) | 0.30 |

With SyCD switched off ($\gamma_{sy}=0$), the best Q_eng at H 1.5 is:

| f_ch limit | SyCD off | SyCD base | SyCD optimistic |
|---|---|---|---|
| ≤ 0.35 | 0.455 | 0.455 | 0.455 |
| any | 0.549 | 0.573 | 0.595 |

### 4.3 Sensitivities (best Q_eng, any f_ch, H 1.5; one at a time from the base)

| Change | Best Q_eng |
|---|---|
| base | 0.573 |
| ash low / high | 0.98 / 0.34 |
| $\eta_{th}$ 0.6 | 0.77 |
| g = 2 / 0.5 | 0.67 / 0.52 |
| $f_{bs}$ 0.9 / 0.6 | 0.61 / 0.48 |
| $\gamma_{ext}$ 0.5 | 0.61 |
| $f_{NES}$ 0 / 0.5 | 0.57 / 0.57 (min f_ch 0.25 / 0) |
| synchrotron ×2 (with SyCD / loss only) | 0.566 / 0.548 |
| Stott vs Rider (subset) | 0.48 vs 0.47 |
| all favourable together | 3.67 (f_ch 0.92, Te/Ti 0.75); 1.43 at f_ch ≤ 0.35 |

### 4.4 Catalysed D-D (`results/fuels.json` → `catalysed_DD`, `results/catdd_scan.csv`)

| $H_{max}$ | Best Q_eng (f_ch ≤ 0.35) | Best Q_eng (any f_ch) | Neutron energy fraction |
|---|---|---|---|
| 1.0 | infeasible | infeasible | |
| 1.5 | 0.34 | 0.43 (Ti0 40, P_CD 450 MW) | 0.37 |
| 2.0 | 0.66 | 0.71 | 0.36 |
| 2.5 | 1.22 | 1.43 | 0.36 |
| 3.0 | 2.75 | 3.38 | 0.36 |
| 4.0 | | 20.3 | |

Q_eng ≥ 1 first appears at H 2.3 (Ti0 80 keV, Te/Ti 0.9, f_ch 0.56). The minimum H with no extra heating is 1.25. Equilibrium compositions:

| Ti0 (keV) | He3/D | T/D |
|---|---|---|
| 30 | 0.273 | 0.0030 |
| 80 | 0.091 | 0.0067 |
| 150 | 0.083 | 0.0137 |

### 4.5 He-3 supply (`results/fuels.json` → `He3`; 1 L STP = 0.1346 g)

| Item | Value | Tag and source |
|---|---|---|
| He-3 burned per GW_fusion-yr | 53.8 kg | [N] |
| Per GWe-yr net (H 2.0 reference point, 157 MW net) | 229 kg | [N] |
| US output from tritium decay | about 8000 L/yr = 1.08 kg/yr | [M]⁽¹⁸⁾ (CRS R41419) |
| OPG Canada stored tritium | 130,000 L over 10 yr = 17.5 kg (1.75 kg/yr) | [X]⁽¹⁸⁾ |
| Extra TPBAR tritium production | 25,000 L/yr = 3.4 kg/yr | [X]⁽¹⁸⁾, potential, not counted |
| Separation from all US natural-gas helium | 26,000 L/yr = 3.5 kg/yr | [X]⁽¹⁸⁾, **potential** (not done today) |
| Interlune contract with Bluefors | up to 10,000 L/yr = 1.3 kg/yr, 2028-2037 | [X]⁽²¹⁾, future, not counted |
| Total non-lunar reserve (Wittenberg, cited in CRS) | 700 kg | [X]⁽¹⁸⁾ |
| **Terrestrial annual supply now** (decay + OPG average) | **2.8 kg/yr**, enough for **0.053 GW_fusion** | [N] |
| Potential annual supply (adding gas separation) | 6.3 kg/yr, enough for 0.12 GW_fusion | [N] |
| 700 kg reserve | 13 GW_fusion-yr | [N] |
| T stock needed to feed 1 GW_fusion by decay | 956 kg | [N] |
| NASA M-3 lunar miner (33 kg/yr) | 1.6 miners per GW_fusion | [X]⁽²⁰⁾ |
| Self-breeding route A (store the D-D T, let it decay) | D-D power 16.6%, neutron energy 5.6%, 399 kg T stored per GW | [N] |
| Self-breeding route B (burn the T at once) | D-D + D-T power 57.6%, neutron energy 38% | [N] |

Plants supported, one plant at its Q_eng = 1 threshold (`per_plant_at_Qeng1_threshold`, net of the D-D tritium-decay He-3 credit):

| Constraint set | H | P_fus (MW) | He-3 burn / net (kg/yr) | Plants supported now (2.8 kg/yr) | Plants supported, potential (6.3 kg/yr) |
|---|---|---|---|---|---|
| strict Te = Ti | 1.95 | 615 | 31.3 / 26.6 | 0.11 | 0.24 |
| Te/Ti ≥ 0.95 | 1.85 | 652 | 33.2 / 28.2 | 0.10 | 0.22 |
| f_ch ≤ 0 | 1.93 | 612 | 31.8 / 28.9 | 0.10 | 0.22 |
| f_ch ≤ 0.35 | 1.78 | 694 | 35.3 / 30.0 | 0.094 | 0.21 |
| f_ch ≤ 0.6 | 1.77 | 714 | 36.5 / 31.2 | 0.090 | 0.20 |
| any f_ch | 1.70 | 762 | 38.9 / 33.3 | 0.085 | 0.19 |

### 4.5b Self-breeding fleet: combined Q_eng (`He3.self_breeding_combined`) [N]

A D-He3 plant is paired with as many D-D breeder plants (same ST, same closure and same H_max, f_ch = 0, ion heating allowed) as it takes to make its net He-3. The breeder is the Pareto-best over its scan. The combined gain is

$$Q_c=\frac{A_1+D_1a_2}{B_1+D_1b_2},$$

where $A_1$ and $B_1$ are the D-He3 plant's gross electric and recirculating power, $D_1$ its net He-3 demand, and $a_2$, $b_2$ the breeder's gross and recirculating power per bred He-3 atom per second. Route A stores the D-D tritium so it decays to He-3. Route B burns the bred tritium in the breeder at once, so only the He-3 from the D(d,n)He-3 branch counts, and the breeder makes more fusion power (and more neutrons) per bred He-3 atom.

| Route | Set | $Q_c$ at H 1.5 | H 2.0 | H 2.5 | H 3.0 | H for $Q_c\ge1$ |
|---|---|---|---|---|---|---|
| A (store T) | strict Te = Ti | 0.38 | 0.64 | 1.20 | 1.47 | **2.40** |
| A | f_ch ≤ 0.35 | 0.38 | 0.70 | 1.20 | 1.47 | 2.25 |
| A | any f_ch | 0.41 | 0.76 | 1.20 | 1.47 | 2.25 |
| B (burn T) | strict Te = Ti | 0.41 | 0.62 | 1.07 | 1.24 | **2.45** |
| B | f_ch ≤ 0.35 | 0.41 | 0.66 | 1.07 | 1.24 | 2.45 |
| B | any f_ch | 0.44 | 0.69 | 1.07 | 1.24 | 2.45 |

Breeder Q_eng alone is 0.23-0.31 (route A) and 0.37-0.68 (route B). The breeders carry 6-11% (A) or 47-50% (B) of the fleet's fusion power. Route A holds 219-288 kg of tritium in decay storage per D-He3 plant. At the route-A strict threshold (H 2.40), the D-He3 plant alone has Q_eng 4.5 but its breeder has 0.28 and makes 9.9% of the fusion power. A self-bred D-He3 fleet therefore needs H 2.25-2.45, the same as catalysed D-D (2.3).

### 4.6 Laser p-11B (`results/pb11_laser.csv`, input `data/pb_laser.csv`)

Q_eng = 1 at the reference ($\eta_L=0.2$, $\eta_{th}=0.45$) needs $2.40\times10^{13}$ α/J.

| Shot | Year | Laser J | α/J | $Q_{sci}$ | Gap to Q_eng = 1 | Tag |
|---|---|---|---|---|---|---|
| Wei, XG-III foam⁽⁷⁾ | 2023 | 250 | $7.5\times10^{8}$ | $3.5\times10^{-4}$ | $3.2\times10^{4}$ | M |
| Giuffrida, PALS⁽⁴⁾ | 2020 | 600 | $2.2\times10^{8}$ | $1.0\times10^{-4}$ | $1.1\times10^{5}$ | M |
| Margarone, LFEX⁽⁵⁾ | 2022 | 1400 | $1.0\times10^{8}$ | $4.6\times10^{-5}$ | $2.4\times10^{5}$ | M |
| Bonvalet, LFEX⁽³⁾ | 2021 | 1300 | $5.0\times10^{7}$ | $2.3\times10^{-5}$ | $4.8\times10^{5}$ | M |
| Krus, PALS B18H22⁽⁸⁾ | 2024 | 550 | $3.9\times10^{7}$ | $1.8\times10^{-5}$ | $6.2\times10^{5}$ | M |
| Picciotto, PALS | 2014 | 600 | $2.1\times10^{7}$ | | $1.1\times10^{6}$ | S, excluded |
| Istokskaia, HiLASE kHz⁽⁶⁾ | 2023 | 0.010 | $1.2\times10^{7}$ | | $2.0\times10^{6}$ | M |
| Wang, SIOM nanowire⁽⁹⁾ | 2025 | | $3.3\times10^{6}$ | | $7.3\times10^{6}$ | M |
| Labaune, ELFIE | 2013 | 420 | $2.7\times10^{5}$ | | $8.9\times10^{7}$ | S, excluded |
| Peking U (LPP symposium blog)⁽¹¹⁾ | 2024 | | $1\times10^{10}$ | $4.6\times10^{-3}$ | $2.4\times10^{3}$ | U, unverified |

Tags in this table: S means a secondary value that I did not open the primary for; it is excluded from the verdict. U means unverified; it is shown only as an upper bound.

Thick-target ceiling (best at a proton energy of 5.35 MeV):

| Target | α per J of proton energy | Energy gain |
|---|---|---|
| BN | $1.37\times10^{9}$ | $6.3\times10^{-4}$ |
| natural B | $3.28\times10^{9}$ | $1.5\times10^{-3}$ |
| pure 11B | $4.09\times10^{9}$ | $1.9\times10^{-3}$ |

**Avalanche.** Wei's shot is 11 times the ceiling for a 5% laser-to-proton conversion, but only 0.55 times the ceiling for 100% conversion. So a modest enhancement is possible, but the multiplier Q_eng = 1 needs is $1.75\times10^{4}$ to $3.5\times10^{5}$, i.e. $k\ge0.99994$, against Belloni's $M\approx1.01$⁽¹⁰⁾. Ochs et al. 2025⁽¹²⁾ independently find that ignition-type p-B ICF needs about 100× the ρR and about 1000× the pressure of D-T [X].

### 4.7 Electrostatic p-11B (`results/pb11.json` → `iec_*`, `neutralised_beam_target`)

| Model | Value |
|---|---|
| Coulomb cap G (lnΛ 5 / 10 / 20) | 0.82 / 0.41 / 0.20 at E_cm 2.52 MeV |
| Recirculation efficiency needed for Q_eng = 1 | 0.63 / 0.82 / 0.91 |
| Single-scatter-only cap (unphysical upper bound) | G = 33 |
| Space-charge limit, 300 kV, 1 cm well | $n\le10^{18}$ m⁻³, P_fus 0.2 mW |
| Space-charge limit, 1000 kV, 0.1 cm well | 22 mW |
| Neutralised beam-target, Te 10 / 100 / 200 keV | G = 0.021 / 0.20 / 0.25; Q_eng = 0.28 / 0.32 / 0.34 (injector 0.6, $\eta_{th}$ 0.45) |
| Fancher IEC record⁽¹³⁾ | Q = $2.2\times10^{-8}$ (D-D) |
| Becerra IEC p-B⁽¹⁴⁾ | far below the D-D record |
| Orbitron APS abstract⁽¹⁵⁾ | gives no performance numbers |

### 4.8 Thermal p-11B: confinement needed if the window opens (`results/pb11.json` → `thermal_pB_reproduction.need`)

$n_e=10^{20}$ m⁻³, paper composition, bremsstrahlung only (no synchrotron, no CD) [N].

| Exchange vs NRL | Window (keV) | Peak $P_{fus}/P_{br}$ | Best $\tau_E$ (s) | $n_e\tau_E$ (m⁻³ s) | $nT\tau_E$ (keV s m⁻³) |
|---|---|---|---|---|---|
| 1.0 (NRL sum, this model) | none | 0.847 at Ti 345, Te 160 | | | |
| 0.686 (proton exchange only) | none | 0.951 | | | |
| 0.58 (smallest cut that opens a window) | 345-420 | 1.003 at 380 | 11,253 | $1.1\times10^{24}$ | $4.3\times10^{26}$ |
| 0.314 (boron exchange only) | 210-800 | 1.22 at 430 | 159 | $1.6\times10^{22}$ | |
| 0.3 | 210-800 | 1.24 at 440 | 148 (Ti 370) | $1.5\times10^{22}$ | $5.5\times10^{24}$ |
| 0.2 | 185-800 | 1.42 | 93 | $9.3\times10^{21}$ | |
| 0.1 | 160-800 | 1.81 | 58 (Ti 340, Te 69) | $5.8\times10^{21}$ | $2.0\times10^{24}$ |
| mean-Z exchange, Z 3 / Z 1.67 (1.55× / 0.86×) | none | 0.744 / 0.886 | | | |

800 keV is the grid edge. Even if the exchange is cut by 10×, the plasma needs $n_e\tau_E\approx6\times10^{21}$ m⁻³ s (τE 58 s at $10^{20}$) before any synchrotron loss is counted.

## 5. What would change these verdicts

- **D-He3 ST.**
  - $H_{98}\ge1.95$ (strict Te = Ti; 2.1 if the synchrotron loss is 2× Albajar) sustained at $\beta_N\approx5.7$ and $f_{bs}\ge0.8$ makes the Te ≈ Ti D-He3 ST a Q_eng > 1 plant without electron cooling. $H_{98}\ge1.78$ is enough only if about 30% of the 14.7 MeV proton power can be channelled to ions.
  - Ash pumped to $\rho^*=\tau_p^*/\tau_E\le2$ lowers the strict Te = Ti threshold to 1.86; $\rho^*\ge5$ removes the strict Te = Ti solution.
  - Ash held at about 1% of $n_e$ (pumped ash) is worth almost a factor of 2 by itself at H 1.5, but that low an ash level implies $\rho^*$ well below 2.
  - Electron cooling would become relevant only with demonstrated proton channelling $f_{ch}\ge0.9$ **and** H ≥ 1.5 at $T_e/T_i\le0.8$. No experiment has shown channelling of MeV protons.
- **SyCD.** A wall element with momentum asymmetry close to the passive bound, together with a measured $\gamma_{sy}\gg1$, would help only at Te ≈ Ti. It cannot rescue electron cooling, because the power it needs disappears when $T_e$ drops.
- **Catalysed D-D.** H ≥ 2.3 at the same β.
- **He-3.** An operating lunar miner at the M-3 rate. A D-D breeder fleet works only at H 2.25-2.45 (section 4.5b), which is the catalysed-D-D confinement problem again.
- **Self-bred fleet.** $H_{98}\ge2.25$-2.45 in both machines, or a D-D breeder with Q_eng well above 0.3-0.7 at the D-He3 plant's H.
- **Laser p-B.**
  - A verified shot at ≥ $10^{12}$ α/J would reopen it; that is 1000 times beyond the best verified result.
  - So would any measurement of chain multiplication k above about 0.5.
  - The Peking U 1e10 α/J claim, if published, still leaves a gap of 2400.
- **Electrostatic p-B.** A measured ion recirculation efficiency ≥ 0.9 through Coulomb scattering at MeV energies, at densities above the space-charge limit.
- **Thermal p-B.**
  - A measured ion-electron coupling below 0.58× the NRL rate at Te about 150 keV, and then $n_e\tau_E$ of order $10^{22}$ m⁻³ s or more.
  - A reactivity notably higher than the arXiv 2601.00241 fit (already used here).
  - Even then $P_{fus}/P_{br}$ is about 1.0-1.2, so Q_eng > 1 would also need synchrotron and transport losses to be negligible.

## 6. Response to review

The independent review is kept in `REVIEW.md`, with the reviewer's own code in `review/`. Each point it raised, and what I did about it, is listed below. Every new number comes from `run.sh` and is in `results/`.

**Major issues**

1. **The Te ≈ Ti "survives" row was overstated.** The review was right: the 1.05 at H 1.8 was a Te/Ti 0.9 state with f_ch 0.32.
   - **Code change.** `dhe3_st.py` now writes two more columns per H in `by_H_max` (strict Te = Ti and Te/Ti ≥ 0.95) and finds the H needed for Q_eng 1, 1.5 and 2 for six constraint sets by bisection (`H_for_Qeng_target`).
   - **Result after rerun.** Q_eng ≥ 1 needs H 1.95 at strict Te = Ti, 1.85 at Te/Ti ≥ 0.95 and 1.78 with f_ch 0.32. Strict Te = Ti gives 0.79 at H 1.8 and 1.195 at H 2.0, which matches the review's own numbers.
   - **README change.** The verdict row now states these conditions. The self-bred fleet has a separate row (sections 1 and 4.1b).
2. **He-3 burn of about 35 kg/yr is more than 5× the supply, and self-breeding Q_eng was not computed.**
   - **Code change (`fuels.py`).** It now computes the He-3 burn of one plant at each threshold (`per_plant_at_Qeng1_threshold`), giving 31-39 kg/yr, or 0.085-0.11 plants on current supply.
   - **Code change, combined gain.** It also computes the combined Q_eng of a D-He3 plant plus the D-D breeders that make its He-3 (`self_breeding_combined`; same ST, same closure and H, two routes).
   - **Result.** The fleet needs H 2.25-2.45 for $Q_c\ge1$, against 2.3 for catalysed D-D. So I added a new row, "self-bred D-He3 fleet: killed", and the single-plant row now says "demonstration scale only, He-3 bought in" (sections 4.5, 4.5b).
3. **The Mitarai synchrotron benchmark used one term of two.** I agree.
   - **Benchmark table.** `benchmarks.py` now records both terms and their sum, and the table shows ratios 0.50 (proper case) and 0.77 (improper case) against the sum. It also shows the R_w that would match the sum (0.96 and 0.83).
   - **Code change (synchrotron multiplier).** I added `C_syn_cd` to `scan.py::post`, so the synchrotron multiplier can raise the loss without also raising the SyCD drive. That is a more conservative test than the review's: the review's ×2 test also scaled the drive, and that drive partly offsets the extra loss.
   - **Result.** Loss-only ×2 moves the H 1.5 best from 0.573 to 0.548 (electron-cool stays killed). It moves the strict Te = Ti threshold from 1.95 to 2.12, which the verdict row now states (section 4.1b).
   - **Fusion-power kind.** Caveat 2 is also fixed: Mitarai's proper and improper P_f values are charged power, and they are now compared with this model's charged power (1.03 and 1.07).
   - **Snyder case 3.** The comparison now uses the reduced-mass-weighted $T_{eff}$ of T_D 72.7 and T_He3 75.2, which gives 1.02 (it was 1.00 at T_D).
4. **The thermal p-B kill rests on the exchange coefficient, and the window was not reproduced.** I tried to reproduce the window (`pb11.py` → `thermal_pB_reproduction`).
   - **Inputs that match the paper.** Composition, Rider bremsstrahlung, the $P_{trans}=P_{brem}$ balance and the $S(E)$ fit are the paper's own.
   - **Exchange-rate variants (none opens the window).** The NRL two-species sum gives 0.85. Proton-only exchange gives 0.95, and two mean-ion forms give 0.74 and 0.89.
   - **Exchange-multiplier scan.** The largest multiplier that opens a window is 0.58× (345-420 keV, peak 1.003). A 170 keV lower edge needs 0.14×, and then the window stays open to the 800 keV grid edge. No uniform multiplier gives the paper's closed 170-380 keV window, so the paper's (unstated) rate must differ from NRL in its $T_e$ dependence.
   - **Why the kill still holds.** In every case where a window opens, steady state needs $n_e\tau_E\ge5.8\times10^{21}$ m⁻³ s (τE ≥ 58 s at $10^{20}$), with synchrotron left out. The kill does not need the exact coefficient. It is still labelled "in this model", and the benchmark is reported as failed (sections 3 and 4.8).
5. **IPB98 extrapolation and fixed ash.** IPB98 stays a disclosed weakest input: every threshold is quoted as an H, and section 5 names it.
   - **Code change (ash).** For ash I added `ash_selfconsistent`. The ash level now comes from the ash confinement ratio $\rho^*=\tau_p^*/\tau_E$, using the ash source rate and $\tau_E$ of each state.
   - **Result.** With Mitarai's design $\rho^*=2$, the best Q_eng at H 1.5 is 0.79 (electron-cool stays killed). With $\rho^*\ge3$ the strict Te = Ti threshold is H 2.02, with $\rho^*\ge4$ it is 2.11, and with $\rho^*\ge5$ there is no strict Te = Ti solution up to H 2.5 (section 4.1c).

**Citation notes**

- **DOE vs CRS.** The 8000 L/yr is now cited to CRS R41419 ⁽¹⁸⁾. DOE ⁽¹⁹⁾ is kept only as a demand reference and is labelled as such.
- **26,000 L/yr.** It is now "potential", not "now". Current supply is 2.8 kg/yr (0.053 GW_fusion). The potential, 6.3 kg/yr (0.12 GW), is shown separately. The He-3 row and its kill line now say "about 0.05 GW now (0.12 GW potential)".
- **0.1346 g/L.** No change, since the review confirmed it. CRS's implied 0.123 g/L would lower every supply figure by 9%, which only strengthens the He-3 kill.
- **Sources the reviewer did not open.** These are Giuffrida, Bonvalet, Istokskaia, Krus, Wang, Ochs, Fancher, Becerra, Orbitron, NASA M-3, CIM, LPPFusion, Liu and Rider. They are listed with their URLs in the Sources list and in `data/pb_laser.csv`. None of them decides a verdict:
  - The laser kill margin (3.2e4) is set by Wei 2023, which the review confirmed.
  - The IEC record (Fancher) only sets the "best measured" context for a kill that rests on the Coulomb-scattering ceiling.
  - The NASA miner count and the Interlune contract do not enter the supply total.

**Minor findings**

1. Q_sci formula without the 1/3: fixed in section 2.5 (the code already had it).
2. Albajar outside its fitted range: still disclosed. Its effect is now bounded by the loss-only ×1.5 and ×2 tests (section 4.1b), and it is listed as an open question.
3. IPB98 extrapolation: see major issue 5.
4. Fixed ash: replaced by the ash-confinement scan (section 4.1c). The fixed-ash sensitivity rows stay in section 4.3 for comparison.
5. Extra heating P_x goes to electrons: kept, since the review agreed it is conservative for the electron-cool case. The D-D breeders in the fleet calculation are allowed ion heating, which makes that fleet's threshold (H 2.25-2.45) optimistic.

**q95 and bootstrap fraction (fixed I_p).** The reviewer's own test found Q_eng 0.52 at q95 3.5, 0.47 at q95 3.0, 0.32 at (q95 5, f_bs 0.85) and 0.25 at (6, 0.9). With f_bs 0.9-1.0 it stays at 0.574. So fixing I_p does not flatter the verdict. I made no change.

## 7. Files

| File | Contents |
|---|---|
| `run.sh` | Runs everything in order: benchmarks, dhe3_st, fuels, pb11. |
| `physics.py` | Constants, Bosch-Hale, p-B $S(E)$, brems (Stott, Rider), Albajar synchrotron, NRL exchange, Stix, IPB98. |
| `plasma.py` | 1.5-D profile integrals. |
| `scan.py` | State scan and power-balance closure. |
| `benchmarks.py` | Writes `results/benchmarks.{json,csv}`. |
| `dhe3_st.py` | Writes `results/dhe3_scan.csv` and `results/dhe3_summary.json`. |
| `fuels.py` | Writes `results/fuels.json` and `results/catdd_scan.csv` (catalysed D-D and He-3 supply). |
| `pb11.py` | Writes `results/pb11.json` and `results/pb11_laser.csv`. |
| `data/pb_laser.csv` | Published laser p-B yields, each with its URL. |
| `data/pstar_carbon.csv` | NIST PSTAR proton stopping in carbon. |
| `REVIEW.md`, `review/` | The independent review and its recompute script (the reviewer's files, kept unchanged). |

## Sources

The review (`REVIEW.md`, section 5) opened and confirmed Mitarai ⁽²⁾, Snyder ⁽¹⁾, arXiv 2601.00241 ⁽¹⁶⁾, Wei 2023 ⁽⁷⁾, Belloni ⁽¹⁰⁾, Margarone 2022 ⁽⁵⁾ and CRS ⁽¹⁸⁾. The other values are as recorded from the URLs below and in `data/pb_laser.csv`; none of them decides a verdict.

1. Snyder, Fisch et al., "Optimization of D-He3 tokamak fusion reactors" (1994): https://w3.pppl.gov/~fisch/fischpapers/1994/snyder_optimization94.pdf
2. Mitarai et al., D-He3 tokamak design study, US-Japan workshop (2005): https://aries.pppl.gov/LIB/MEETINGS/0501-USJ-PPS/Mitarai.pdf
3. Bonvalet et al. 2021, LFEX p-B: https://pureadmin.qub.ac.uk/ws/files/246479171/ener.pdf
4. Giuffrida et al., Phys. Rev. E 101, 013204 (2020): https://pureadmin.qub.ac.uk/ws/files/201391993/PhysRevE.101.013204.pdf
5. Margarone et al., Appl. Sci. 12, 1444 (2022): https://www.mdpi.com/2076-3417/12/3/1444
6. Istokskaia et al., Commun. Phys. (2023): https://pureadmin.qub.ac.uk/ws/files/414765288/s42005_023_01135_x.pdf
7. Wei et al. 2023, foam p-B: https://arxiv.org/abs/2308.10878
8. Krus et al. 2024, B18H22: https://arxiv.org/abs/2407.06729
9. Wang et al. 2025, SIOM nanowire: https://nucl-ph.chinaxiv.org/abs/202501.00140
10. Belloni et al., avalanche multiplication analysis: https://arxiv.org/abs/2012.14533
11. LPPFusion symposium highlights (secondary): https://www.lppfusion.com/the-symposium-highlights/
12. Ochs et al. 2025, p-B ICF requirements: https://arxiv.org/abs/2511.10885
13. Fancher, IEC thesis (U. Wisconsin): https://asset.library.wisc.edu/1711.dl/LBXKEW6AQMUS58H/R/file-e8048.pdf
14. Becerra, TOFE 2010 IEC: https://fti.neep.wisc.edu/fti.neep.wisc.edu/presentations/becerra_tofe2010.pdf
15. Orbitron, APS DPP 2024 abstract: https://meetings-archive.aps.org/dpp/2024/go05/3/
16. Thermal p-11B window and $S(E)$ fit: https://arxiv.org/html/2601.00241v1
17. NIST PSTAR: https://physics.nist.gov/PhysRefData/Star/Text/PSTAR.html
18. CRS R41419, "The Helium-3 Shortage": https://www.congress.gov/crs_external_products/R/PDF/R41419/R41419.8.pdf
19. DOE Isotope Program, He-3 supply and demand (demand figures only; it is not the source of the 8000 L/yr, which is CRS ⁽¹⁸⁾): https://www.isotopes.gov/Supply-and-Demand-of-Helium-3
20. NASA AIAA ASCEND 2021, lunar He-3: https://ntrs.nasa.gov/api/citations/20210022801/downloads/AIAA%20ASCEND%202021%20Paper_211018.pdf
21. CIM Magazine 2025, "Mining the Moon's helium": https://magazine.cim.org/en/news/2025/mining-the-moon-s-helium-en/
22. Rider, "Fundamental limitations on plasma fusion systems not in thermodynamic equilibrium" (MIT thesis): https://dspace.mit.edu/handle/1721.1/11412
23. Liu et al. 2024, p-B: https://arxiv.org/abs/2405.13260
