# killed-second-look (R2): second look at four round-1 kills whose family may still be alive

Rerun everything with one command from the repo root:

```
bash research/novel/r2/killed-second-look/run.sh
```

It writes `results/*.json`, `results/tandem_scan.csv` (every tandem grid point) and `results/run.log` (the full printout, with the time each step took). Each step goes through the lab's `heavy` queue when that exists, so wall time includes queue waits. Every number in the verdict table below comes from those files. This README was revised after an independent review (`REVIEW.md`); section 8 lists each issue and what changed.

Input tags: [M] measured, [X] extrapolated or designed by a source, [N] new here (my model), [A] assumption, given with the range scanned.

$Q_{eng}=P_{gross}/P_{recirc}$, computed with the lab plant ledger (`reactor/plant.py`) for the toroidal concepts. Its constants are $M_n$ 1.2, $\eta_{th}$ 0.40, and wall-plug efficiencies of ICRF 0.70, ECRH 0.35, LHCD 0.36 and NBI 0.25. Cryogenics, the site load and the fuel cycle scale with size as in `plant.py`. For the tandem mirror a copy of the same constants is used (`src/common.py::generic_ledger`), with the site load set explicitly by the machine footprint (section 2a). POPS is judged on plasma gain $Q_{pl}$ only, because it never comes near $Q_{pl}=1$.

## 1. Verdicts

| Concept | Verdict | $Q_{eng}$ (conditions) | Decisive numbers | Weakest input |
|---|---|---|---|---|
| **(a1) Thermal-barrier tandem mirror on 17-25 T HTS chokes** | **survives** (large machine only, conditional) | At MINIMARS plug physics ($f_{phys}=1$, $\nu=1$, plug mirror ratio 13.1), with prompt alpha loss and a footprint-scaled site load: $Q_{eng}\ge1$ at $L_c$ 60 m (97 m overall, $B_c$ 2.0 T, $P_{fus}$ 281 MW, $Q_{eng}$ 1.09) with 25 T chokes. At 20 T it needs 100 m (468 MW); at 17 T, 120 m (562 MW). The MINIMARS 26 T hybrid choke gives the same 60 m at $Q_{eng}$ 1.23. $Q_{eng}\ge2$ at 25 T needs $L_c$ 100 m (1487 MW). | With a 3× plug-physics penalty, $Q_{eng}\ge1$ needs $L_c$ 160 m (197 m overall, 749 MW) at 25 T and is never reached at 17-20 T (max 0.55 / 0.78). With a 10× penalty no length reaches 1 (max 0.40). Extra alpha transport loss of 10-20% moves the 25 T point to 70 m. The optimum $B_c$ is 2.0 T, inside the scanned 1.0-5.0 T; at 1.5 T and 60 m $Q_{eng}$ is only 0.53. MINIMARS on the lab ledger gives 2.29, against the published 5.35. | Plug physics: MINIMARS needs about 100× the plug and barrier potentials measured on GAMMA-10. Also the plug density scaling $n_p\propto n_c R_p^{-\nu}$. Then the site load (it sets the length near $Q_{eng}$ = 1). |
| **(a2) RF ponderomotive end plug** | **killed** | No $Q_{eng}$: the plug does not form. If it did, 1.09-1.57 at $L_c$ 10 m (36 m overall) for 20-5 MW of RF per end. | The RF field cannot reach the plasma. Plug radius over skin depth is 12-44 at $n_c$ = 1.8e20 m⁻³; the field at the axis is down by $e^{-12}$ to $e^{-44}$. Penetration needs $n<0.9$-$12\times10^{17}$ m⁻³, which is 146-1930× below the density the plug must hold. Even ignoring that, cavity wall loss is 12.8 MW per end at 10 T RF at the Kilpatrick limit. | Uniform-slab cold-plasma skin depth. The margin is a factor of 12-44 in the exponent, so the kill holds. |
| **(b) POPS (periodically oscillating plasma sphere)** | **killed** | D-T with ideal point cusps: $Q_{pl}\le0.029$ at $P_{fus}\le100$ MW. Reaching $Q_{pl}=1$ needs 5.7 GW at $r_0$ 0.3 m and 20 T, so $Q_{eng}\ll1$. | Line cusps give $Q_{pl}$ 2.2e-5, hybrid cusps 5.6e-6. Non-neutral POPS: $Q_{pl}$ 7.3e-3 at $\tau_e$ = 1 s with sub-milliwatt $P_{fus}$. Cold-electron POPS is not self-consistent: the Boltzmann mismatch is at least 1.2e6. D-D: $Q_{pl}<0.06$ in every self-consistent regime. | Hot-electron confinement through the cusps (wiffle-ball point-hole model). This is already the most favourable choice: the best D-T point at ≤ 100 MW assumes electrons survive 1.2e6 cusp transits, about 4000× the ≥ 300 measured at high β (Park et al., arXiv 1406.0133), and still gives $Q_{pl}$ 0.029. |
| **(c) Square-well QI chain (salvage: straight $B_{max}$ throats, bends on the flanks)** | **killed** for the lab goal; strictly dominated by a compact QI | At the central $A_{min}$ = 20 and 6 T with H 1.4: $Q_{eng}\ge1$ at $R$ 22 m ($P_{fus}$ 2.65 GW). At 8 T with H 2: $R$ 12 m (1.33 GW). At the CIEMAT-pw1 point ($R$ 18.5 m, $A$ 12.7): 0.41 (H 1) and 0.73 (H 1.4). | The geometry forces $A\ge A_{min}=1/(f_p\delta_{max})$ = 11-67, central 20-22. For the same physics, the minimum $R$ grows roughly as $A$: 4-5× the $R$ of an $A$ = 4.5 compact QI, which reaches $Q_{eng}\ge1$ at 3-7.5 m (5.5-8 T, H 1-2, $\beta_{max}$ 5%). | $f_p\,\delta_{max}$ in $A_{min}$, and whether a square well buys any H factor that a compact QI does not. |
| **(d) LiHF: ARC-class tokamak with a flowing-lithium, low-recycling wall, $R$ 2.6-3 m** | **killed** as a concept separate from the baseline; fold the Li wall into the baseline as a wall option | At equal H, Li wall vs ARC-profile baseline: $R$ 2.6 m, H 1.3: 0.67 vs 0.79. $R$ 3.0 m: 1.30 vs 1.24. Round 1's 1.7-2.5 is reached only with H 1.8-2.0, free core fuelling and optimistic CD ($\gamma$ 0.49, 26 T: 2.0-2.25), where the baseline also reaches 1.35-2.0. If core fuelling is by NBI, $Q_{eng}\le0.13$ (all fuel by beam) and $\le0.62$ (a quarter by beam, H 3). | The H a Li wall must deliver just to match the baseline is 1.11/1.39/1.70 at $R$ 2.6 against a baseline H of 1.0/1.3/1.8. The flat-T LiWF profile costs fusion power at fixed $\beta_N$. A beam that reaches $\rho$ 0.5 needs $E_b$ 160-510 keV, so it can carry at most 10-62% of a convective loss of 5T per particle (central stopping coefficient). | Core fuelling of a flat-T, low-recycling plasma without NBI (pellets), and whether a reactor-scale Li wall gives H ≥ 1.8. LTX-β is a 0.4 m, sub-MW device. |

Overall: no concept is promoted. (a1) is the only survivor, and only as a 97-240 m, 280-940 MW machine that depends on an untested 100× jump in plug physics. It does not meet "cheap and small". After the review it is longer than before (60 m central cell at 25 T, was 40 m): the lab site load is now scaled by footprint, and prompt alpha loss now pushes $B_c$ off the low-field edge.

## 2. Method

Each concept gets one decisive calculation. The code is in `src/`; shared physics is in `src/common.py`: constants, Bosch-Hale $\langle\sigma v\rangle$, NRL collision times, bremsstrahlung $P_{br}=5.35\times10^{-37}Z_{eff}n_e^2\sqrt{T_{keV}}$ W/m³, and the ledgers.

### (a) Tandem mirror (`src/tandem.py`) [N]

**Central cell.** Fixed $T_i=T_e=T$ = 30 keV [A, 20-40], and

$$n_c=\frac{\beta_cB_c^2}{2\mu_0\,2T},\qquad P_{fus}=C_{cal}\frac{n_c^2}{4}\langle\sigma v\rangle E_{DT}\,\pi a^2L_c.$$

$C_{cal}$ = 1.28 is fitted so the MINIMARS point gives 1219 MW.

**Prompt alpha loss.** Alphas are born with the D-T profile $\propto(1-r^2/a^2)^2$, isotropic, in a straight axisymmetric solenoid with the diamagnetic well $B(r)=B_c\sqrt{1-\beta(1-r^2/a^2)}$ ($\beta$ 0.6, $a$ 0.5 m). The first orbit is exact: the canonical angular momentum $P_\theta=mrv_\theta+q\Psi(r)$ and $v_\perp$ are conserved, and an alpha is lost if no turning point exists between its birth radius and the wall at $a$ + 0.2 m [A, gap 0.1-0.4 m]. Of the rest, those inside the loss cone $\sin^2\theta<B_{loc}/B_{ch}$ leave along the axis at once. Lost alpha power heats the wall (it joins the thermal cycle) but not the plasma. A further fraction $f_{ax}$ of the confined alphas, 0, 0.1 or 0.2 [A], is lost by multi-bounce transport in the non-axisymmetric end cells, which this model does not follow. The MINIMARS calibration point loses 3.8% (all loss cone), and $P_{trap,0}$ is recalibrated with it. In a uniform field the orbit code reproduces the closed-form test $|r_{gc}|+\rho\ge r_{wall}$ exactly (section 3).

**Axial loss.** Pastukhov:

$$\tau_\parallel=\tfrac{\sqrt\pi}{2}\tau_{ii}\,G(R)\,Xe^X/(1+1/2X),\qquad X=e\phi_c/T.$$

The order-unity factor $G$ is [A, ±2×].

**End-cell (plug) power.** It is scaled from MINIMARS as $P_{plug}\propto n_p^2V_p$. With $V_p\propto a_c^2(B_c/B_p)L_p$, $L_p\propto1/B_p$, $B_p=B_{ch}/R_p$ and $n_p\propto n_cR_p^{-\nu}$:

$$P_{plug}=P_{plug,MM}\,f_{phys}\left(\frac{n_c}{n_{c,MM}}\right)^2\frac{B_c}{B_{c,MM}}\left(\frac{R_{p,MM}}{R_p}\right)^{2\nu}\left(\frac{B_{p,MM}}{B_p}\right)^2\frac{\ln R_{p,MM}}{\ln R_p}.$$

- $P_{plug,MM}$ is the trapped-ion pumping power plus the NBI and ECRH power absorbed in the end cells. The trapped-ion pumping power is taken as the alpha power minus axial and bremsstrahlung loss, because MINIMARS is marginally ignited.
- $\nu$ is 0 or 1 [A]. $R_p$ is 3, 6 or 13.1 [A]; 13.1 is MINIMARS's 26 T choke over its 1.98 T plug field.
- $f_{phys}$ is 1, 3 or 10 [A]. It is a penalty for the 100× extrapolation of plug potentials from GAMMA-10.

**Ledger.** End-cell power is drawn at the MINIMARS NBI/ECRH split with the lab efficiencies. End-loss power goes to a direct converter at 0.68 [X].

**Site load.** `reactor/plant.py` charges a site load of 70.6 MW (EU-DEMO buildings, utilities, control, diagnostics, radwaste) scaled by the area the machine covers, $(R_0/8.94)^2$. For the mirror the same 70.6 MW is scaled by plan area: a rectangle $L_{tot}\times2(a+0.2+b)$ against DEMO's disc $\pi(8.94+2.88+b)^2$, with radial build $b$ = 3 m [A, 2-5 m]. This gives 73 MW at the 97 m headline machine and 89 MW at MINIMARS. Two other options are kept for comparison: `fixed70` (70.6 MW at any size) and `per_length` (10 MW per 50 m of machine, the round-1 rule that the review found about 5× too light).

**Scan.** $L_c$ 10-200 m, $B_c$ 1.0, 1.25, 1.5, 2.0, 2.67, 3.5 and 5.0 T, choke field $B_{ch}$ 17, 20, 25 or 26 T (26 T is MINIMARS's hybrid choke: about 18 T superconducting plus an 8 T copper insert), with central-cell mirror ratio ≥ 3. Each case is run for the three site options and $f_{ax}$ 0 / 0.1 / 0.2: 52,920 grid points, all in `results/tandem_scan.csv`.

**Ponderomotive plug.** The required RF field comes from $\Phi_p=e^2E^2/(4m\omega^2)$ = 132 kV with ICRF at a wall loss ratio $\delta=\omega_{ci}/\omega$ of 0.05-0.1. Wall loss is computed for cavity Q of $10^4$-$10^5$ and compared with the Kilpatrick limit. Penetration is computed from the cold-plasma L-wave skin depth $c/(\omega\sqrt{-L})$ against the plug radius.

### (b) POPS (`src/pops.py`) [N]

The model is a breathing Maxwellian in the harmonic well $\phi=\phi_0(r/r_0)^2$, with

$$s^2(t)=s_0^2\cos^2\omega t+s_c^2\sin^2\omega t,\qquad T=T_c(s_c/s)^2,\qquad m\omega^2=2e\phi_0/r_0^2.$$

Fusion is time-averaged over the cycle; the compression gain matches the analytic $\langle n^2\rangle$ result (section 3).

**Three regimes, each with its own cap:**

- **Non-neutral (NN).** This is the regime POPS was demonstrated in. Ions are a minority in the electron cloud $n_e=6\epsilon_0\phi_0/(er_0^2)$. Loss is $N_ee\phi_0/\tau_e$.
- **Quasi-neutral, hot electrons (QN-hot).** Converging electrons are injected at $e\phi_0$. The cap is hot-electron $\beta$ = 1 at $r_0$. Cusp loss is computed for:
  - point cusps: 14 holes of radius $\rho_e$, the wiffle-ball best case;
  - line cusps: width $2\rho_e$;
  - hybrid cusps: width $\sqrt{\rho_e\rho_i}$.
- **Quasi-neutral, cold Boltzmann electrons (QN-cold).** This needs $T_e\ln C<e\phi_0$. A ratio above 1 is the "Boltzmann mismatch".

**Gain.** $Q_{pl}=P_{fus}/P_{loss}$, scanned over $\phi_0$ 30-300 kV, $r_0$ 3 mm-10 m and $B$ 2-20 T, for D-T and D-D.

### (c) Square-well QI (`src/sqwell_qi.py`) [N]

**Geometry.** From the round-1 critique: with curvature only on the flanks (fraction $f_p$ of the length), $\delta=a\bar\kappa=1/(f_pA)$, so

$$A\ge A_{min}=\frac{1}{f_p\,\delta_{max}}.$$

$f_p$ is 0.3-0.6 [A] and $\delta_{max}$ 0.05-0.15 [A].

**Power balance.** A 0-D balance with profiles $n_0(1-\rho^2)^{0.5}$ and $T_0(1-\rho^2)$, and

$$\tau_E=H\,\tau_{ISS04}=H\cdot0.134\,a^{2.28}R^{0.64}P^{-0.61}n_{19}^{0.54}B^{0.84}\iota^{0.41}\ \mathrm{s}.$$

- Limits: $\beta\le\beta_{max}$, the Sudo density limit, and neutron wall load ≤ 3 MW/m².
- Heating: ECRH at 0.35, with $P_{aux}$ ≥ 2 MW.
- H is read as an upper bound on confinement. A grid point that would be over-ignited ($P_{aux}<0$) is assumed to be held at balance by spoiled confinement and runs at the 2 MW minimum aux power, so $Q_{eng}$ can only rise with H.
- Ledger: the lab ledger, vectorised and asserted equal to `plant.power_ledger`.

**Scan.** $A$ 4.5-30, $B$ 5.5/6/8 T, H 1/1.4/2, $\beta_{max}$ 3%/5%, $R$ 3-60 m. The output is the minimum $R$ for $Q_{eng}\ge1$ and $\ge2$.

### (d) LiHF (`src/lihf.py`) [N]

**Common 0-D tokamak.** Both arms use the same model; only the wall option changes.

- Geometry: ARC aspect ratio 2.92 and $\kappa$ 1.84. The volume factor is fitted to ARC's 141 m³. $B_0=B_{coil}(1-a/R-\Delta/R)$ with $\Delta$ 0.85 m, which maps 23 T to 9.2 T at $R$ 3.3.
- Current: $I_p$ from the ITER $q_{95}$ formula, with $q_{95}$ 4.5-8.
- Limits: $\beta_N\le2.6$, $f_{GW}\le0.9$.
- Transport: IPB98(y,2)×H, solved for $P_{loss}$.
- Current drive: fully non-inductive, $P_{CD}=n_{20}RI_p(1-f_{bs})/\gamma$ with $f_{bs}$ 0.6 and $\gamma$ 0.3 [A]. $\gamma$ 0.49 is also scanned; it is the value implied by ARC's own numbers.
- Heating: CD and heating at the LHCD wall-plug efficiency.

**Arms.**

- **`base`**: ARC profiles, $\alpha_n$ 0.385 and $\alpha_T$ 0.93 (from ARC's peak-to-average ratios).
- **`li_ideal`**: LiWF profiles (flat T, $\alpha_T$ 0.1; peaked n, $\alpha_n$ 1), plus 5 MW for the Li loop [A, 1-10]. Core fuelling is free.
- **`li_nbi`**: the same, but a fraction $f_{conv}$ of the particle loss must be refuelled by beams that reach $\rho$ ≈ 0.5.
  - Beam stopping: $\lambda=5.5\times10^{17}E_b/(A_bn_e)$ [A, coefficient 4-7e17].
  - Beam energy: $E_b=\max(100,\;A_bn_ea/2/\lambda_{coef})$ keV.
  - Each beam particle brings $E_b$ and removes a convective $5T$. With $x=f_{conv}E_b/5T$, self-consistency gives
    $$P_{NBI}=\frac{x}{1-x}\left(P_\alpha-P_{br}+\max(P_{heat},P_{CD})\right),\qquad x<1.$$

**Outputs.** For each arm and H, the best $Q_{eng}$ over a grid of $\bar n$, $\bar T$ and $q_{95}$. Also, by bisection, the H the Li arms need to match the baseline.

## 3. Benchmarks

| Benchmark | Published | This code | Agreement |
|---|---|---|---|
| MINIMARS thermal-barrier tandem (Perkins 1985)[^mm] [X] | $Q_{eng}=1/f_{recirc}$ = 5.35; 1219 MW fusion, 600 MW net; 26 T choke (Table 1) | 2.29 with lab efficiencies and the footprint site load (89 MW); 2.44 with fixed 70.6 MW; 4.60 with 0.6 NBI/ECRH efficiencies and no site load. $C_{cal}$ = 1.28 fitted to $P_{fus}$. Axial Pastukhov loss = 8.4% of alpha power. Prompt alpha loss 3.8% (loss cone; no first-orbit loss at 2.67 T), consistent with "nearly all the 3.5 MeV fusion alpha particles are born mirror trapped". | Ledger difference explained by efficiencies (lab 0.25/0.35 vs MINIMARS-era optimism) and the lab site load. |
| POPS oscillation in a gridded IEC device, INS-e (Park et al., PRL 95, 015003)[^park] [M] | 350 kHz (H2+, $r_{vc}$ 4.55 cm, $\phi_0$ 148 V) | 416 kHz | +19% |
| Polywell cusp electron confinement at high β (Park et al., arXiv 1406.0133)[^park15] [M] | 7 keV beam electrons confined "for at least 300 bounces", 7 ns transit: $\tau_e\ge$ 2.1 µs, at 2.7 kG, cusp system 22 cm across | Wiffle-ball point holes: 8.9 µs (1270 transits); line cusps 0.16 µs; hybrid 0.04 µs | Point-hole model is 4.2× the measured lower bound, so it is not contradicted; line and hybrid holes are below it. Point holes remain the favourable choice. |
| POPS compression gain, numeric vs analytic | analytic $\langle n^2\rangle$ gain 5.73 / 63.7 / 573 at ratio 3/10/30 | 6.38 / 64.7 / 574 | ≤ 11%, → 0.2% at high compression |
| W7-X OP1.2 record (IPP press release)[^w7x] [M] | $\tau_E$ ≈ 0.2 s | ISS04: 0.267 / 0.233 / 0.209 s at 4/5/6 MW | renormalisation factor 0.75-0.95, inside the scan of H |
| Helios (Thea, arXiv 2512.08027)[^helios] [X] | 958 MW, 390 MWe net, $\beta$ 2.7%, $\tau_E$ 1.8 s at H 1.4 | At published peaks: 1050-1465 MW, $\beta$ 2.9-3.8%, $\tau_E$ 1.9-2.6 s. Best at $\beta\le3\%$ ($R$ 8 m, $A$ 4.4, 6 T, H 1.4): 989 MW, $\tau_E$ 2.3 s, $Q_{eng}$ 3.13 | 10-50%. Lab ledger $Q_{eng}$ 3.13. The paper states no plant Q; derived from it: 438/(438−390) = 9.1 (gross 438 MWe and net 390 MWe, Sec 4.4) or 438/70 = 6.3 (about 70 MW auxiliary, Sec 4.6). The gap to 3.13 is mostly the lab's $R^2$ site load. |
| Lab ledger vectorised vs `plant.power_ledger` | 1.5959 / 3.1334 / 1.6374 | identical | exact (assert) |
| ARC (Sorbom et al., arXiv 1409.3540, Table 1)[^arc] [X] | $P_{fus}$ 525 MW, $\beta_N$ 2.59, $\beta_T$ 1.9%, $I_p$ 7.8 MA, H98 1.8, $Q_e$ 3.0 | 470 MW, 2.46, 1.85%, 7.70 MA from $q_{95}$ 7.2, H98 1.93. Lab-ledger $Q_{eng}$ 1.84. | −10% $P_{fus}$, +7% H. ARC's $\tau_E$ 0.64 s is not $W/P_{loss}$ (1.07 s here). |

## 4. Results

### (a) Tandem mirror: shortest central cell for $Q_{eng}\ge1$ and $\ge2$ (`results/tandem_summary.json`)

The plug density scales as $1/R_p$ ($\nu$ = 1). The plug mirror ratio is MINIMARS's 13.1. Footprint site load, prompt alpha loss, $f_{ax}$ = 0. $B_c$ is the optimum on the 1.0-5.0 T grid.

| $B_{ch}$ (T) | $f_{phys}$ | $Q\ge1$: $L_c$ / overall / $B_c$ / $P_{fus}$ / $Q_{eng}$ | $Q\ge2$: $L_c$ / $P_{fus}$ | $Q_{max}$ (≤ 200 m) |
|---|---|---|---|---|
| 17 | 1 | 120 m / 164 m / 2.0 T / 562 MW / 1.03 | 200 m / 2973 MW | 2.44 |
| 17 | 3 | none | none | 0.55 |
| 20 | 1 | 100 m / 141 m / 2.0 T / 468 MW / 1.27 | 160 m / 2379 MW | 3.12 |
| 20 | 3 | none | none | 0.78 |
| 25 | 1 | 60 m / 97 m / 2.0 T / 281 MW / 1.09 | 100 m / 1487 MW | 3.82 |
| 25 | 3 | 160 m / 197 m / 2.0 T / 749 MW / 1.04 | none | 1.51 |
| 25 | 10 | none | none | 0.40 |
| 26 (MINIMARS hybrid) | 1 | 60 m / 96 m / 2.0 T / 281 MW / 1.23 | 82 m / 1219 MW | 3.94 |
| 26 | 3 | 160 m / 196 m / 2.0 T / 749 MW / 1.18 | none | 1.54 |

**$Q_{eng}$ against $B_c$** at the $Q\ge1$ length (25 T, 60 m): 0.12 / 0.27 / 0.53 / 1.09 / 0.98 / 0.72 at $B_c$ 1.0 / 1.25 / 1.5 / 2.0 / 2.67 / 3.5 T. Every $f_{phys}$ = 1 case has its optimum inside the grid. Below 2 T fusion power falls as $B_c^4$ while the site load does not; prompt alpha loss adds to that.

**Prompt alpha loss** (25 T chokes, $\beta$ 0.6, `alpha_prompt_loss` in the summary):

| $B_c$ (T) | 1.0 | 1.25 | 1.5 | 2.0 | 2.67 | 3.5 | 5.0 |
|---|---|---|---|---|---|---|---|
| first orbit to wall, gap 0.2 m | 18.4% | 6.4% | 2.0% | 0.1% | 0 | 0 | 0 |
| same, gap 0.1 m / 0.4 m | 38.7 / 0.9% | 21.0 / 0% | 11.1 / 0% | 3.2 / 0% | 0.6 / 0% | 0.05 / 0% | 0 |
| loss cone | 1.6% | 1.9% | 2.3% | 3.0% | 4.0% | 5.2% | 7.4% |
| uniform-field check: orbit code / closed form | 14.80 / 14.80% | 5.32 / 5.32% | 1.74 / 1.74% | 0.09 / 0.09% | 0 / 0 | 0 / 0 | 0 / 0 |

**Site load and extra alpha transport** (25 T, $f_{phys}$ 1, shortest $L_c$ for $Q_{eng}\ge1$):

| Site option | $f_{ax}$ 0 | 0.1 | 0.2 |
|---|---|---|---|
| footprint (default) | 60 m, 2.0 T, 281 MW | 70 m, 2.0 T, 328 MW | 70 m, 2.0 T, 328 MW |
| fixed 70.6 MW | 60 m, 2.0 T, 281 MW | 70 m, 2.0 T, 328 MW | 70 m, 2.0 T, 328 MW |
| 10 MW per 50 m (round 1) | 50 m, 1.5 T, 74 MW | 50 m, 1.5 T, 74 MW | 60 m, 1.5 T, 89 MW |

Other sensitivities at 25 T, $f_{phys}$ 1, footprint: radial build $b$ 2 / 3 / 5 m gives 60 / 60 / 70 m; wall gap 0.1 / 0.2 / 0.4 m gives 60 m each ($Q_{eng}$ 1.04 / 1.09 / 1.09); $T$ 20 / 25 / 30 / 35 / 40 keV gives 82 / 70 / 60 / 60 / 60 m; no alpha loss at all gives 60 m at $Q_{eng}$ 1.14.

**Optimistic corner.** $\nu$ = 0 (plug density does not fall with $R_p$) and $R_p$ = 3. At 25 T this gives $Q_{eng}\ge1$ at $L_c$ 10 m (34 m overall, 2.67 T, 149 MW), and 70 m (94 m overall, 328 MW) at $f_{phys}$ 10. This corner needs dense plugs at low mirror ratio, which is exactly the regime where the sloshing-ion and barrier physics are least demonstrated.

**Ponderomotive plug** (`results/tandem_ponderomotive.json`). Over $B_{rf}$ 10-25 T and $\delta$ 0.05-0.5, plug radius over skin depth is 12.1-43.9 at $n_c$ (field at the axis ≤ $10^{-5}$ of the edge). At $n$ = 2.1e18 m⁻³ (85× below $n_c$) it is 0.8-4.8. The penetration ceiling is $n\approx0.9$-$12\times10^{17}$ m⁻³, 146-1930× below $n_c$. The best cavity case is 10 T RF, Q $10^4$, with a field of 10.6 MV/m = 1.09 Kilpatrick, 12.8 MW wall loss per end and 0.32-24 MW absorbed. Even if the field did penetrate, the ledger (same alpha and site model) would give $Q_{eng}$ 1.57 (5 MW/end) to 1.09 (20 MW/end) at $L_c$ 10 m (36 m overall, 2.67 T, 149 MW).

### (b) POPS (`results/pops.json`)

| Regime, fuel | Best $Q_{pl}$ at $P_{fus}\le$ 100 MW | $P_{fus}$ for $Q_{pl}=1$ |
|---|---|---|
| NN, D-T, $\tau_e$ = 1 s | 7.3e-3 (0.44 mW) | needs $\tau_e$ 138 s |
| QN-hot, D-T, point cusps | 0.029 ($r_0$ 0.3 m, 5 T, 30 kV) | 5.7 GW ($r_0$ 0.3 m, 20 T, 100 kV) |
| QN-hot, D-T, line cusps | 2.2e-5 | never |
| QN-hot, D-T, hybrid cusps | 5.6e-6 | never |
| QN-cold, D-T | inconsistent (Boltzmann mismatch ≥ 1.2e6) | n/a |
| QN-hot, D-D, point cusps | 0.023 | never |
| NN, D-D, $\tau_e$ = 1 s | 7.8e-5 | needs $\tau_e$ 1.3e4 s |

Without cusp losses, QN-hot D-T would need only $\tau_e$ = 0.041 s for $Q_{pl}=1$. The cusps, and nothing else, are what kill it. **Cusp margin** (`cusp_margin_le_100MW` in `pops.json`): at the best D-T point with $P_{fus}\le$ 100 MW ($r_0$ 0.3 m, 5 T, 30 kV) the point-hole model already gives $\tau_e$ = 7.4 ms, which is 1.2e6 electron transits of 6.1 ns, about 4000× the ≥ 300 transits Park et al. measured at high β (arXiv 1406.0133). With that, $Q_{pl}$ is 0.029, so $Q_{pl}=1$ needs roughly 30× more again. With line cusps the same point assumes 880 transits (3× the measured lower bound) and gives $Q_{pl}$ 2.2e-5. That is the same loss channel that killed Polywell in round 1. Breathing does not touch it: the compression gain multiplies fusion, but electrons are lost at the cusps every transit regardless of the ion phase.

### (c) Square-well QI: minimum $R$ (m) for $Q_{eng}\ge1$, with $P_{fus}$ (MW) (`results/sqwell_qi.json`)

$\beta_{max}$ = 5%. "none" means not reached by 60 m.

| $B$, H | $A$ = 4.5 | 8 | 12.7 | 15 | 20 | 30 |
|---|---|---|---|---|---|---|
| 6 T, 1.0 | 6.5 (1309) | 12 (2691) | 18 (3490) | 22 (4717) | 30 (6729) | 46 (10781) |
| 6 T, 1.4 | 5.0 (615) | 8.5 (926) | 14 (1696) | 17 (2177) | 22 (2654) | 36 (5380) |
| 6 T, 2.0 | 3.5 (204) | 6.5 (428) | 11 (856) | 13 (1013) | 17 (1275) | 27 (2294) |
| 8 T, 1.4 | 3.5 (428) | 6.5 (867) | 10 (1253) | 12 (1552) | 16 (2069) | 25 (3508) |
| 8 T, 2.0 | 3.0 (362) | 4.5 (386) | 7.5 (709) | 8.5 (740) | 12 (1327) | 18 (1990) |

$A_{min}=1/(f_p\delta_{max})$: 66.7 / 33.3 / 22.2 at $f_p$ 0.3; 44.4 / 22.2 / 14.8 at $f_p$ 0.45; 33.3 / 16.7 / 11.1 at $f_p$ 0.6 (each for $\delta_{max}$ 0.05 / 0.1 / 0.15). At $\beta_{max}$ = 3% every entry is larger. The $A$ = 20 column at 5.5 T is 46 m (H 1) and 42 m (H 1.4 and H 2, where the $\beta$ limit binds and extra H no longer helps), and $A$ = 30 is not reached by 60 m below 8 T.

The salvage keeps the QI physics but pays a factor of about $A/4.5$ in $R$ and about 4-8× in $P_{fus}$. A compact QI at the same $B$ and H is strictly better, so the square well has no niche on the lab goal.

### (d) LiHF: best $Q_{eng}$ by $R$ (`results/lihf.json`)

$B_{coil}$ = 23 T, $\gamma$ = 0.3, $f_{bs}$ = 0.6.

| Arm, H | $R$ 2.0 | 2.3 | 2.6 | 3.0 | 3.3 | 3.6 |
|---|---|---|---|---|---|---|
| base, 1.0 | 0.18 | 0.26 | 0.44 | 0.83 | 1.20 | 1.52 |
| base, 1.3 | 0.23 | 0.44 | 0.79 | 1.24 | 1.50 | 1.70 |
| base, 1.8 | 0.37 | 0.73 | 1.04 | 1.34 | 1.53 | 1.70 |
| li_ideal, 1.0 | 0.17 | 0.23 | 0.35 | 0.68 | 1.10 | 1.60 |
| li_ideal, 1.3 | 0.19 | 0.34 | 0.67 | 1.30 | 1.62 | 1.91 |
| li_ideal, 1.8 | 0.29 | 0.67 | 1.09 | 1.51 | 1.69 | 1.91 |
| li_ideal, 2.0 | 0.34 | 0.77 | 1.17 | 1.51 | 1.69 | 1.91 |
| li_nbi $f_{conv}$ 1, H 2.0 | 0.10 | 0.11 | 0.13 | 0.13 | 0.13 | 0.13 |
| li_nbi $f_{conv}$ 0.5, H 2.0 | 0.14 | 0.22 | 0.32 | 0.34 | 0.34 | 0.35 |
| li_nbi $f_{conv}$ 0.25, H 3.0 | 0.35 | 0.54 | 0.58 | 0.62 | 0.61 | 0.59 |

Changing the Li-loop power from 1 to 10 MW moves $Q_{eng}$ by ±0.01-0.03.

**H the Li arm needs to match the baseline** (bisection):

| $R$ (m) | base H 1.0 | base H 1.3 | base H 1.8 |
|---|---|---|---|
| 2.6 | 1.11 | 1.39 | 1.70 |
| 3.0 | 1.07 | 1.26 | 1.34 |
| 3.3 | 1.03 | 1.16 | 1.18 |

At NBI fuelling with $f_{conv}$ = 1, no H in 0.5-6 matches the baseline.

**Sensitivity** at H 1.3 for base and Li, and H 1.8 for Li:

| $\gamma$, $B_{coil}$ | base 1.3 at $R$ 2.6 / 3.0 | li 1.3 at $R$ 2.6 / 3.0 | li 1.8 at $R$ 2.6 / 3.0 |
|---|---|---|---|
| 0.30, 23 T | 0.79 / 1.24 | 0.67 / 1.30 | 1.09 / 1.51 |
| 0.30, 26 T | 1.04 / 1.47 | 0.99 / 1.59 | 1.32 / 1.67 |
| 0.49, 23 T | 0.97 / 1.69 | 0.69 / 1.65 | 1.44 / 2.03 |
| 0.49, 26 T | 1.35 / 2.01 | 1.19 / 2.14 | 1.77 / 2.25 |

**Fuelling ceiling** (`fuelling_consistency`). With the central stopping coefficient (5.5e17), that means $E_b$ = 160-510 keV for $R$ 2-3.3 m and $\bar n$ 1.3-2.5e20, so beams can carry at most $5T/E_b$ = 10-62% (T 10-20 keV) of a purely convective loss. Over the full coefficient range of 4-7e17 it is 127-706 keV and 7-79%.

Reading. At equal H the Li wall is −20% to +5% at $R$ 2.6 and −18% to +13% at $R$ 3.0 against the baseline (H 1.0 to 1.8). A flat T profile gives less fusion per unit $\beta_N$ than ARC's peaked T, and the small gain at 3.0-3.6 m comes from the peaked density. The round-1 number therefore rests entirely on a hoped-for H of 1.8-2 and on free core fuelling. The fuelling route that is known to work in a hot, low-recycling core (NBI) costs more than the confinement gain at any H.

## 5. What would change these verdicts

- **(a1) Up to promoted.** Measured thermal-barrier potentials at $e\phi/T_e\gtrsim3$ with end-cell power per unit central-cell volume near MINIMARS's (that is, $f_{phys}\le1$) at a WHAM-class or larger HTS mirror. Or a plug design with $\nu\approx0$ at $R_p\approx3$ (34-49 m overall at 25 T, $f_{phys}$ 1-3).
- **(a1) Down to killed.** $f_{phys}\ge3$ at 17-20 T, or GAMMA-10-like barrier efficiency at reactor density. Also, at 25 T and $f_{phys}$ 1, alpha transport loss well above 20% in the end cells, or a site load well above 70 MW for a 100 m machine.
- **(a2) Ponderomotive plug.** Only a field-penetration route through a dense plasma (for example a vacuum-side static ripple that keeps the plasma out of the RF region, at a power below the 5-20 MW/end window) would reopen it.
- **(b) POPS.** Electron confinement at a magnetic cusp better than the wiffle-ball point-hole limit by more than ×30 at ≤ 100 MW. Or a demonstrated non-neutral POPS with $\tau_e$ > 100 s.
- **(c) Square-well QI.** A 3-D equilibrium showing $\delta_{max}f_p\ge0.2$ (that is, $A_{min}\le5$) with the square well kept. Or a demonstrated H ≥ 2 that only the square-well geometry gives.
- **(d) LiHF.** H ≥ 1.8 at reactor scale with a Li wall, plus core fuelling by pellets that costs under 10 MW of electric power with no beams. Then the Li arm is worth +0.3-0.4 in $Q_{eng}$ over a baseline held at H 1.3, at $R$ 2.6-3.0 m. That is a wall-option result inside the baseline, not a new concept.

## 6. Open questions

- Multi-bounce alpha transport in the non-axisymmetric (quadrupole) end cells is scanned as a flat 0-20% ($f_{ax}$), not computed. A guiding-centre orbit code in the real MINIMARS end-cell field would replace the assumption.
- The MINIMARS 26 T choke has an 8 T copper insert. UCRL-92631 as opened gives no insert power, so the recirculating power it removes when an all-HTS 25 T choke replaces it is not counted here. The HTS gain is losing the insert, not extra field.
- The site load for a linear machine is the lab's DEMO site load scaled by plan area. A mirror-specific building and services estimate would firm up the length near $Q_{eng}$ = 1.
- The MINIMARS-era plug scaling has not been checked against a modern gyrokinetic or Fokker-Planck end-cell code; MCTrans++ only has simple mirrors.
- The ARC $\tau_E$ definition: Table 1's 0.64 s implies $W\approx86$ MJ, while this code gives 132 MJ for the stated profiles.
- Pellet fuelling depth in a flat-T, $T_{edge}$ ≈ 10 keV plasma has no published reactor-scale model that I opened.

## 7. Install and reproduce

Nothing was installed. All the models are my own numpy code ([N]); no open code models these four concepts at this level. Steps:

1. Python 3.12.16 with numpy 2.5.5, from the repo's existing environment `.envs/sys`. If that is missing, any Python ≥ 3.10 with numpy works: `python3 -m venv .venv && .venv/bin/pip install numpy`. `run.sh` falls back to `python3` on the PATH.
2. The lab plant model `reactor/plant.py` is imported from the repo; no other dependency.
3. Run `bash research/novel/r2/killed-second-look/run.sh`. It runs `tandem.py`, `pops.py`, `sqwell_qi.py` and `lihf.py` in `src/`, each under `heavy timeout 900` when the `heavy` queue exists, with 4 threads. `HEAVY_QUICK=1 bash .../run.sh` sends each step to the short-job lane instead (`heavy --quick timeout 290`), which starts sooner when the main queue is full.
4. Check after the review: one uninterrupted pass, `HEAVY_QUICK=1 bash research/novel/r2/killed-second-look/run.sh`, exited 0. It ran from 21:07:17 to 21:15:06 Eastern time on 2026-12-14 (7 min 49 s, including short waits for a slot). Per step: tandem 105 s, pops 66 s, sqwell_qi 259 s, lihf 39 s. Every file in `results/` comes from that pass, and `results/run.log` is its full printout. The tandem numbers are identical to an earlier separate run (fixed random seeds). A first attempt on the default lane waited 15 minutes in the shared queue without starting and was stopped. The sqwell_qi step is within 31 s of the quick lane's 290 s cap, so on a slower machine use the default lane.

**Garage test (D-D only, optional, not decisive).** The POPS breathing frequency $f=\sqrt{2e\phi_0/(m r_0^2)}/2\pi$ can be checked against well depth in a small gridded IEC device (the INS-e type in which it was first seen) run on D2 gas, D-D only. The predicted value is 416 kHz scaled by $\sqrt{\phi_0/148\,\mathrm{V}}\cdot(4.55\,\mathrm{cm}/r_0)\cdot\sqrt{2/m_{D_2^+}}$. That only re-tests the benchmark; the kill rests on cusp electron loss, which a garage device cannot reach.

## 8. Response to review

The independent review is in `REVIEW.md` (kept as written). Each issue, what I did, and what changed:

1. **MINIMARS choke is 26 T, not 24 T.** Agreed and fixed. `MM["B_ch"]` = 26 and the plug mirror ratio is now 26/1.98 = 13.13 (was 12.1). The scan now has $B_{ch}$ 17, 20, 25 and 26 T (24 T dropped). The benchmark was recalibrated: $C_{cal}$ 1.283, $P_{trap,0}$ 206 MW, axial loss 8.4% of alpha power. This changes the framing. An all-HTS 25 T choke is *below* the MINIMARS hybrid, not above it, so the HTS gain is losing the 8 T copper insert and its power, not reaching a higher field. At equal plug physics 26 T gives $Q_{eng}$ 1.23 against 1.09 at 25 T, both at $L_c$ 60 m. The insert power is not in the ledger (section 6).

2. **No alpha finite-orbit loss; optima sit on the $B_c$ = 1.5 T grid edge.** Agreed on direction, fixed in code, but the review's loss is too high. `alpha_losses()` now follows each alpha's first orbit exactly via conserved canonical angular momentum in the diamagnetic well. It also removes the loss cone $\sin^2\theta<B/B_{ch}$, which the review's check left out. With 25 T chokes and a wall gap of 0.2 m, the first-orbit loss is 2.0 / 0.1 / 0% at $B_c$ 1.5 / 2.0 / 2.67 T. The review had 7.1 / 0.3 / 0%. The gap is because the review uses the depleted on-axis field ($\sqrt{1-0.6}=0.63\,B_c$) for the whole orbit, while the field rises back to $B_c$ toward $r=a$, where the orbits reach the wall. In a uniform field the orbit code and the closed-form wall test agree to all digits (14.80, 5.32, 1.74, 0.09% at 1.0-2.0 T), so the orbit integrator is not the source of the difference. The loss cone adds 2.3 / 3.0 / 4.0%, so the total prompt loss is 4.3 / 3.1 / 4.0%. I also added: a scanned multi-bounce loss $f_{ax}$ of 0 / 0.1 / 0.2; a wall-gap sensitivity of 0.1 / 0.4 m (11% / 0% first-orbit loss at 1.5 T); and a $B_c$ grid extended to 1.0-5.0 T. Effect: with alpha losses alone the 25 T, $f_{phys}$ 1 point moves from $Q_{eng}$ 1.14 to 1.09 at the same 60 m. Every $f_{phys}$ = 1 optimum is now at an interior $B_c$ = 2.0 T, with $Q_{eng}$ 0.53 at 1.5 T and 0.98 at 2.67 T at that length. Most of the shift off 1.5 T comes from issue 3, not alphas.

3. **Site load about 5× too light.** Agreed and fixed. The round-1 rule (10 MW per 50 m) gave 17 MW at an 87 m machine. The mirror now uses the lab's 70.6 MW site load from `reactor/plant.py`, scaled by plan area against DEMO's footprint (73 MW at 97 m, 89 MW at MINIMARS). `fixed70` and the old rule are kept as options in every scan. Results at 25 T, $f_{phys}$ 1, shortest $L_c$ for $Q_{eng}\ge1$: footprint 60 m / 281 MW; fixed70 60 m / 281 MW; old rule 50 m / 74 MW. The review found 40 → 60 m with fixed 70.6 MW (2.0 T, 281 MW, $Q_{eng}$ 1.09 with the 26 T calibration), and that is reproduced: 60 m, 2.0 T, 281 MW, $Q_{eng}$ 1.11 (the small difference is the alpha loss and the $P_{trap,0}$ recalibrated with it). With the old rule this code gives 50 m / 1.5 T / 74 MW / $Q_{eng}$ 1.21, the same as the review's 26 T recompute. The verdict table, the overall line (97-240 m, 280-940 MW) and section 5 now use the footprint option. The verdict stays "survives", but the machine is larger.

4. **Park PRL 95, 015003 mislabelled as a Penning trap, and the footnote fuses two titles.** Agreed and fixed. The paper is by Park, Nebel, Stange and Murali, measured in INS-e, a gridded IEC device. The README, the `pops.py` docstrings, the footnote and the garage test now say so. The review also noted that the POPS kill rests on cusp loss, so I added a measured cusp benchmark: arXiv 1406.0133 (Park et al.), at least 300 bounces of 7 ns for 7 keV electrons at 2.7 kG, so $\tau_e\ge$ 2.1 µs. The point-hole model gives 8.9 µs there (4.2× the bound, not contradicted), while line and hybrid holes give 0.16 and 0.04 µs. At the best D-T point with $P_{fus}\le$ 100 MW, the point-hole model already assumes 1.2e6 transits, about 4000× the measured bound, and still gives $Q_{pl}$ 0.029. The kill stands, and the benchmark makes it stronger.

5. **Helios "published 9.1" is not in Table 1.** Agreed: the paper states no plant Q. Fixed in `sqwell_qi.py` (the key is now `Q_eng_derived_gross_over_gross_minus_net`) and in section 3. From Sec 4.4 (438 MWe gross, 390 MWe net) it is 438/48 = 9.1. With the about 70 MW auxiliary of Sec 4.6 it is 438/70 = 6.3. The review's "about 8.8" is the same ratio with rounded inputs (about 440/50). The lab ledger value 3.13 and the (c) verdict do not change.

6. **`run.sh` not shown to run in one pass.** Fixed and run. `run.sh` now logs everything to `results/run.log` with start and end times and the time per step. One uninterrupted pass ran and exited 0 in 7 min 49 s (tandem 105 s, pops 66 s, sqwell_qi 259 s, lihf 39 s; section 7). All of `results/` comes from that pass. `results/tandem_scan.csv` now holds every tandem grid point (52,920 rows), so the tables can be checked without rerunning.

What I did not change: the (b), (c) and (d) verdicts and their numbers (the review raised nothing that moves them), and the a2 kill (field penetration, unchanged).

## Sources

[^mm]: Perkins et al., MINIMARS conceptual design, UCRL-92631 (1985), https://www.osti.gov/servlets/purl/6072665 (opened). The MARS design summary, UCRL-94609, https://www.osti.gov/servlets/purl/5521261, was also opened for context. [X]
[^park]: J. Park, R. A. Nebel, S. Stange and S. K. Murali, "Experimental observation of a periodically oscillating plasma sphere in a gridded inertial electrostatic confinement device", Phys. Rev. Lett. 95, 015003 (2005), https://zenodo.org/record/1233951/files/article.pdf (opened). Measured in INS-e, a gridded IEC device, not a Penning trap. [M]
[^park15]: J. Park, N. A. Krall, P. E. Sieck et al., "High energy electron confinement in a magnetic cusp configuration", arXiv 1406.0133v1 (2014), https://arxiv.org/abs/1406.0133 (opened; the PDF text was read). Electrons of 7 keV confined "for at least 300 bounces" with a 7 ns transit at 2.7 kG and high β. [M]
[^w7x]: IPP press release 04/2018, "Wendelstein 7-X achieves world record", https://www.ipp.mpg.de/4413312/04_18 (opened). [M]. ISS04 as written in arXiv 2004.11426, eq. A1, https://arxiv.org/abs/2004.11426 (opened).
[^helios]: Thea Energy, Helios design point, arXiv 2512.08027v3, Table 1, Sec 4.4 (438 MWe gross, 390 MWe net) and Sec 4.6 (about 70 MW auxiliary), https://arxiv.org/abs/2512.08027 (opened). The paper states no plant Q; the 6.3-9.1 range in section 3 is derived. [X]. Also CIEMAT-pw1 QI reactor, arXiv 2601.14886v1, https://arxiv.org/abs/2601.14886 (opened), and the QI near-axis curvature rule, arXiv 2508.12820, https://arxiv.org/abs/2508.12820 (opened in the round-1 critique). [X]
[^arc]: Sorbom et al., "ARC: a compact, high-field, fusion nuclear science facility and demonstration power plant", arXiv 1409.3540, Table 1 and eqs. 12-13, https://arxiv.org/abs/1409.3540 (opened). [X]. LTX-β confinement, https://www.osti.gov/biblio/1968526, carried from `research/novel/r1/materials-frontier.md`, not reopened. [M]
