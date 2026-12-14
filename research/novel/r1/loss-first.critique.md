# Critique of `loss-first.md` (round 1, physics critic)

Date: 2026-12-14. Critic scratch dir: `$TMPDIR/a8917-nov-loss-first-critic/` (`common.py`, `c13.py`, `c1b.py`, `c2.py`, `c2b.py`, `c3b.py`).

Labels used on every number: **[M]** measured; **[X]** extrapolated, meaning a published model or simulation result, or a scaling law pushed outside its data; **[N]** new, my own estimate from the scripts above.

Tools (all in `common.py`):
- Bosch-Hale reactivities. Checked: $\langle\sigma v\rangle_{DT}(40)=8.0\times10^{-22}$, $\langle\sigma v\rangle_{DHe3}(100)=1.72\times10^{-22}$ m$^3$/s.
- Relativistic bremsstrahlung fit (Rider/Stott form).
- Albajar-Johner-Granata synchrotron fit as coded in PROCESS. Checked: an ITER-like case gives 8-11 MW, the expected range.
- NRL $e$-$i$ equilibration rate.
- Fisch-Boozer figure of merit $\gamma_{20}=n_{20}RI/P$.
- IPB98(y,2) for confinement-time context.

Summary verdicts:

| Concept | Verdict | Decisive number |
|---|---|---|
| 1. Metasurface synchrotron current drive (SyCD) | **survives** (advanced fuel only; killed for the D-T baseline) | Absorbed drive power is at most the net synchrotron loss. D-T compact HTS: $P_{syn,loss}=5$-20 MW [N] < 45 MW needed. D-He3 ST: 155 MW [N], but the host plasma needs $\tau_E\approx17$ s against IPB98 ≈ 3 s [N] |
| 2. Fusion dynamo (alpha-powered centrifugal mirror as a generator) | **survives** (as a centrifugal mirror; the generator add-on is marginal) | Published point: corrected losses are 0.28-1.3 MW [N] against a 0.15-0.19 MW alpha surplus. Generator ceiling is ≤2.2 % of $P_{fus}$ at the simulated channeling and ≤16.5 % if ideal |
| 3. Electron-starved hot-ion D-He3 | **survives**, narrowed to $T_e/T_i\approx0.65$-0.75 at $T_i\gtrsim100$ keV; the 0.3-0.5 window is **killed** | $P_{ie}/P_{fus}=2.1$ (point, $T_i=100$, $T_e/T_i=0.3$) [N]: it would need more than 100 % of the charged power |

---

## Concept 1: Metasurface synchrotron ratchet (SyCD)

### 1a. What the wall can and cannot do (new physics bound)

The proposal counts "about 100 MW reabsorbed after wall reflection" as the pool that drives current. That is the wrong pool.

**Lossless walls give no drive under isotropic illumination.** For a passive, linear, reciprocal, lossless wall the scattering matrix $S$ is unitary. So $|S_{ij}|^2$ is doubly stochastic, and isotropic radiation stays isotropic after any number of bounces. No net $k_\parallel$ asymmetry appears, so there is no Fisch-Boozer drive. A "near-100 % efficient" metagrating (Ra'di et al.) with $\sigma_\pm\to1$ is the useless limit, not the ideal one. Asymmetry has to come from asymmetric **absorption** (Dawson-Kaw: reflect one toroidal direction, absorb the other) or from redirecting radiation that is still anisotropic before many bounces wash it out.

One more consequence of reciprocity matters for the bench test. The zeroth-order (specular) reflectance of any reciprocal grating is the same for $+\theta$ and $-\theta$. A 94 GHz bench test that measures only specular $\sigma(\theta)$ will find $\Delta\sigma=0$ by construction. It has to measure the total reflected power over all diffraction orders (equivalently the absorptance) for $\pm\theta$.

**Two-stream bound [N].** Let the co and counter streams have total wall reflectances $\sigma_\pm$, single-pass plasma absorption $a$, and emitted power $P$. In steady state $F_\pm=(P/2)/[1-(1-a)\sigma_\pm]$, the absorbed powers are $A_\pm=a\sigma_\pm F_\pm$, and the net loss is $L=\sum(1-\sigma_\pm)F_\pm$. In the opaque limit

$$\frac{A_+-A_-}{L}=D'\equiv\frac{\sigma_+-\sigma_-}{2-\sigma_+-\sigma_-}\le 1 .$$

Equality holds only for $\sigma_+=1$. For finite $a$ the ratio is smaller. Examples from `c1b.py`: $(\sigma_+,\sigma_-)=(0.95,0.85)$ gives 0.50 when opaque but 0.21 at $a=0.05$; $(1,0.8)$ gives 1.0. So

$$P_{asym}\le D'\,P_{syn,loss}(\sigma_0)\le P_{syn,loss}.$$

Every watt of asymmetric absorption costs at least one watt of synchrotron power leaving the plasma. That watt is not lost to the plant, because it lands on the first wall and goes through the thermal cycle. The real cost is that the plasma needs more confinement or more fusion heating. The trade is still good: an ECCD watt costs about 2.5 W of electricity at $\eta_{CD}=0.4$, while an SyCD watt costs one watt of plasma heating.

### 1b. Is the pool large enough?

The requirement is $D'\,P_{syn,loss}\,(\gamma_{SyCD}/\gamma_{ECCD})\ge P_{CD}$.

**D-T compact HTS baseline [N].** ARC-like geometry: $R=3.3$, $a=1.13$, $\kappa=1.84$, $B=9.2$ T, $n_{e0}=2.6\times10^{20}$, $T_{e0}=20$-27 keV. Albajar gives $P_{syn,loss}=$ 9.8-20 MW at $R_w=0.6$ and 5.1-10.7 MW at $R_w=0.9$. The baseline needs 25-45 MW of current drive (assumed: the proposal's 45 MW; I did not open an ARC source). Even at $D'=1$ and $\gamma_{SyCD}=\gamma_{ECCD}$ that falls short by 2-9×. **SyCD is killed for the D-T baseline.**

**D-He3 ST (the proposal's target) [N].** Settings: $R=3$, $A=1.6$, $\kappa=2.5$, parabolic profiles ($\alpha_n=0.5$, $\alpha_T=1$), 50:50 D:He3, $\beta_t=0.3$.

| $n_{e0}$ | $T_{i0}=T_{e0}$ | $B$ | $P_{fus}$ | $P_{br}$ | $P_{syn}$ ($R_w$=0.8/0.9/0.95/0.99) | $\tau_E$ needed ($R_w$=0.9) |
|---|---|---|---|---|---|---|
| $2\times10^{20}$ | 100 keV | 4.3 T | 369 MW | 107 MW | 207/155/115/55 MW | 16.7 s |
| $3\times10^{20}$ | 100 keV | 5.3 T | 830 MW | 240 MW | 418/312/231/110 MW | 9.6 s |
| $2\times10^{20}$ | 70 keV | 3.6 T | 200 MW | 81 MW | 45/33/24/11 MW | 14.7 s |

At $T\approx100$ keV the pool (155 MW at $R_w=0.9$) is larger than the proposal's 45 MW. So $D'_{req}=0.29\,\gamma_{ECCD}/\gamma_{SyCD}$, which is not killed by arithmetic. At 70 keV the pool is only 33 MW, below 45 MW, and fails even at $D'=1$. The proposal's "≈100 MW at 70 keV" is too high by about 3× under Albajar.

Two problems get in the way:

1. **The current is inconsistent [N].** At $A=1.6$, $\kappa=2.5$, $B=4.3$ T and $q_{95}=4$, the plasma current is about 57 MA. The proposal's $I_p=10$ MA implies $q_{95}\approx23$. At $q_{95}=4$-8 ($I_p\approx28$-57 MA) with 70 % bootstrap, $I_{CD}\approx8.5$-17 MA. That makes $P_{CD}=n_{20}RI/\gamma_{20}\approx130$-255 MW and $D'_{req}\approx0.8$-1.6. That is marginal or impossible.
2. **The host plasma does not close [N].** At $T_e=T_i$ the D-He3 ST needs $\tau_E=9.6$-17 s. IPB98(y,2) gives 3.1-3.3 s at H=1 for the same machine (this is an extrapolation; IPB98 was never validated at A=1.6 or 100 keV). So H≈3-5 is required. Adding SyCD makes it worse, because it raises the synchrotron loss that confinement has to cover.

**Conflict with Concept 3 [N].** At fixed $\beta$, going from $T_e/T_i=1$ to 0.7 cuts $P_{syn}$ from 155 to 57 MW (`c3b.py`). The two concepts compete for the same hot electrons.

### 1c. Most likely limit

Isotropization after many bounces kills $D'$. With $\sigma_0\approx0.9$ a photon bounces about 10 times. At high harmonics single-pass absorption is small, so we are in the thin limit, where $D'_{eff}\to aD'/(1-\sigma_0)$. A hot (≈800 K), neutron-damaged metagrating must also keep $\sigma_+\approx1$ over a broad band (roughly 3-15 $\omega_{ce}$ in a relativistic plasma) and over all angles. The proposal names both risks. The bound above makes them quantitative.

### 1d. Prior art and citations

- Dawson & Kaw, PRL 48, 1730 (1982): correct. Abstract opened. The wall reflects one direction and absorbs the other, with "rough estimates" of enough current at 30-50 keV. https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.48.1730. The proposal lists it as "not opened".
- Fidone, Giruzzi, Granata, FST 39, 33 (2001): correct. https://wx1.ans.org/pubs/journals/fst/a_149
- Ra'di, Sounas, Alù, PRL 119, 067404 (2017): correct. It claims unitary (100 %) anomalous reflection in theory. https://link.aps.org/accepted/10.1103/PhysRevLett.119.067404
- arXiv:1809.01938: the abstract says "highly-efficient" and gives no measured efficiency number, so "near 100 % demonstrated" overstates it. https://arxiv.org/abs/1809.01938
- **Missed prior art (a citation problem).** The claim "I found no experiment and nothing published after 2001" is fine, but the implied gap between 1982 and 2001 is wrong. Kernbichler & Kasilov, "Passive cyclotron current generation with fish-scale structures", Phys. Plasmas 3, 4128 (1996), DOI 10.1063/1.871545, with a companion paper in the same issue, already solved the photon equilibrium numerically and coupled it to current generation. That is the proposal's "first simulation". There is also a 1989 IAEA-INIS record on trapped-electron effects. I confirmed these only through search-result listings (for example https://vufind.katalog.k.utb.cz/SummonRecord/FETCH-LOGICAL-c319t-44a64677436a2e7b479fdff6a3b934b95320cb61aecc726005d0e3a1dfd25b83). The AIP page redirected and OSTI returned 404, so I have not read the paper's numbers. Read this paper before writing any new code.

**Novelty:** known-variant (Dawson-Kaw 1982 and Kernbichler-Kasilov 1996). The only new piece is the metagrating, and the unitarity argument shows the "high-efficiency" property is the wrong thing to optimize.

---

## Concept 2: Fusion dynamo (centrifugal mirror, alpha channeling, generator mode)

### 2a. Reproducing the published point (Fetterman & Fisch 2010)

From the PDF (https://w3.pppl.gov/~fisch/fischpapers/2010/Fetterman.POP10.pdf), all [X] (simulation): $B_0=2$ T, $\chi=0.046$, $r_0=1$ m, thickness 0.2 m, $R_m=5$, $T_i=40$ keV, $T_e=12$ keV, $n_0=1.5\times10^{19}$ m$^{-3}$, $L=40$ m, $\tau_{\parallel D}=\tau_{ii}\exp[W_{ED}(1-R_m^{-1})/T_i]=55$ s, loss 110 kW, net alpha power 150 kW, $P_{fus}=9$ MW, $Q\approx30$ without channeling. The proposal quotes these correctly.

My recomputation (`c2.py`), all [N]:
- $\omega=\chi\Omega_D=4.41\times10^6$ s$^{-1}$, $E_r=88.1$ kV/cm and $W_{ED}=203$ keV. These match the paper.
- Flat-profile D-T fusion power over 45 m³ is 5.7 MW. The paper gives 9 MW, within the profile uncertainty.
- The fusion rate is $3.19\times10^{18}$ s$^{-1}$. At $(1.38-1.0)$ MeV each, the net potential gain is **194 kW**. The proposal is right that the paper's 150 kW does not match its own 0.38 MeV per fusion.
- $\tau_{ii}$ (NRL) = 0.79 s. The paper uses 1 s.
- Cross-plasma voltage: $\Delta V=\omega B(r_0^2-r_1^2)/2=$ **1.59 MV**. Generator current at 194 kW is 122 mA gross, and 25-55 mA after the paper's own 110 kW loss.

### 2b. Corrections the ledger leaves out [N]

1. **Ambipolar potential.** The paper's $\tau_\parallel$ exponent leaves out $T_e$. With Boltzmann electrons the ion barrier drops to $W\,T_i/(T_i+ZT_e)$. The exponent goes from 4.05 to 3.12, $\tau_\parallel$ falls by 2.55×, and the 110 kW loss becomes **280 kW**. That is already larger than the 150-194 kW alpha surplus.
2. **Ion-electron equilibration.** At $T_e/T_i=0.3$, $P_{ie}=1.27$ MW, about 11× the whole loss ledger. Electron end loss, $\Gamma(e\phi+2T_e)$, removes only about 0.25 MW at $T_e=12$ keV, so $T_e=12$ keV cannot hold. Solving $P_{ie}=P_{e,end}+P_{br}$ self-consistently gives $T_e\approx18.6$ keV, and the total plasma loss (ion plus electron end loss) is **≈1.3 MW**. That figure counts the rotation energy carried by each lost ion, which may overstate the loss relative to the paper's accounting. I give it as the upper end of the range. On top of that, 42 % of alphas stay unchanneled, with $E_{crit}\approx395$ keV, and they put about 0.6 MW into electrons.
3. **Bremsstrahlung** is 20 kW, which is negligible.

The published point is therefore **not** self-sustaining once these corrections are included. Its plasma Q falls from ≈30 to roughly 7-30. This is not fatal for the confinement concept, because electrode drive at $\eta\approx0.9$ is cheap. It is fatal for "the electrodes run as a generator at this point".

### 2c. Q_eng ceiling of the generator add-on [N]

- Alpha-to-potential surplus over creation cost: $(1.38-1.0)/17.6=$ **2.2 % of $P_{fus}$** at the simulated channeling. With ideal channeling (all 3.5 MeV plus 0.4 MeV of rotation, minus the 1.0 MeV cost) it is $2.9/17.6=$ **16.5 %**.
- To break even ($Q_{plasma}$ with no drive), the losses must be below 2.2 % of $P_{fus}$, so $Q_{plasma}\ge17.6/0.38\approx46$ from the alpha-potential channel alone. Counting the 1.38 MeV gross against losses only gives $Q_{plasma}\ge12.8$.
- Plant model: $\eta_{th}=0.4$-0.45, blanket gain 1.1, electrode drive at $\eta=0.9$, 5 % auxiliary load. Without the generator, $Q_{eng}=7.5$-8.1 at $Q_p=30$ and 13.8 at $Q_p=100$. With the +2.2 % generator, $Q_{eng}=7.9$-8.4 and 14.4. **The generator changes $Q_{eng}$ by about 5 %.** What matters is whether centrifugal confinement reaches $Q_p\gtrsim10$, not the dynamo.

### 2d. Most likely limit

- **1.6 MV DC** must stand across the end insulators in a neutron environment. That is about 19× the 85 kV the proposal cites for CMFX and above ITER's 1 MV NBI.
- The critical ionization velocity for D is about 36 km/s [N], against a rotation of $4.4\times10^6$ m/s at the plasma edge. Any neutral gas near the electrodes clamps the rotation.
- The paper assumes rigid rotation, but suppressing flute modes needs velocity shear.
- The paper itself says stationary-wave channeling has never been demonstrated.

### 2e. Prior art and citations

- Fetterman & Fisch 2010: correct, opened.
- Fetterman & Fisch, "Alpha channeling in a rotating plasma" (PRL 2008, arXiv:0808.3999), is earlier prior art for alpha-to-potential conversion. I saw it in search results only.
- CMFX yield, arXiv:2505.23047 (https://arxiv.org/abs/2505.23047): $8.4\pm0.7\times10^6$ n/s peak [M]. The abstract says "submitted to Nuclear Fusion". **The proposal's "Nucl. Fusion 66, 016010" could not be verified, and the abstract gives no 85 kV figure.**
- arXiv:2603.10134 (https://arxiv.org/abs/2603.10134): $1.5\times10^7$ n/s is measured [M], and $T_i\approx950$ eV is inferred by MCTrans++ [X]. Correct.
- APS DPP 2025 JO05.5 (https://meetings-archive.aps.org/dpp/2025/jo05/5/): the archived abstract has no numbers. **It does not support the "~10⁷ n/s at up to 85 kV for hundreds of ms" claim.** Cite the source that does.
- Related work: "Massive, long-lived electrostatic potentials in a rotating mirror plasma" (arXiv:2310.18489, seen in search results). I found no generator-mode paper, so the add-on is new but small.

**Novelty:** known-variant. The core is Fetterman-Fisch. The generator mode is a new step but adds at most about 2 % of $P_{fus}$ at the simulated channeling efficiency.

---

## Concept 3: Electron-starved hot-ion D-He3

### 3a. Ion power balance [N]

The ions must supply $P_{ie}$. They receive the channeled fraction $f_{ch}$ of the charged power $P_{ch}$, plus the collisional ion share $f_{coll}$. Parisi et al. give $f_{coll}\approx0.2$ power-weighted at $T_e=60$ keV, with $E_{crit}=0.64$ MeV for the 14.7 MeV proton [X], https://arxiv.org/pdf/2607.25313 Appendix C. So we need

$$f_{ch}+f_{coll}\ \ge\ \frac{P_{ie}+P_{L,i}}{P_{ch}} .$$

$P_{ie}/P_{ch}$ does not depend on density (apart from $\ln\Lambda$).

| $T_i$ (keV) | $T_e/T_i$ | $P_{ie}/P_{fus}$, point model | $P_{ie}/P_{ch}$, profile ($T_{i0}$) |
|---|---|---|---|
| 98 | 0.67 | 0.31 | n/a (Mitarai: 0.83 [X]) |
| 100 | 0.7 / 0.5 / 0.3 | n/a / 0.68 / 2.06 | 0.56 / 1.54 / 4.64 |
| 70 | 0.5 / 0.3 | 1.30 / 3.90 | 3.40 / 10.2 |
| 150 | 0.7 / 0.5 / 0.3 | n/a | 0.29 / 0.79 / 2.38 |

In the profile model $T_e/T_i$ is held constant out to the cold edge, which overstates $P_{ie}$. The point model understates it. Mitarai's ARIES D-He3 point lies between the two: $T_i=98$, $T_e=65.3$, $P_{ie}=1798$ MW against $P_f=2171$ MW, which requires $f_i>0.8$, and $f_i>1$ ("impossible") at $R_w=0.9$ [X] (https://aries.pppl.gov/LIB/MEETINGS/0501-USJ-PPS/Mitarai.pdf).

**$T_e/T_i=0.3$ is killed at every $T_i\le150$ keV:** $P_{ie}$ is more than 2× the total charged power. **$T_e/T_i=0.5$ is killed below about 100 keV.** At 100-150 keV it needs $f_{ch}\approx0.5$ (point) to more than 1 (profile), i.e. channeling at least 60 % of the proton's power to ions. No such channeling has ever been demonstrated. The proposal's brems-only table (0.3 and 0.5 columns) is therefore not reachable. My brems values are also 15-25 % higher than the proposal's at $T_e=T_i$: 0.24 against 0.19 at 100 keV. The difference is minor, probably from the relativistic fit and $Z_{eff}$.

### 3b. What survives: the fixed-β reactivity lever [N]

At fixed $\beta$ and fixed $T_i$, cooler electrons let $n_e$ rise. In the ST of Concept 1 ($B=4.3$ T, $T_{i0}=100$ keV, $R_w=0.9$):

| $T_e/T_i$ | $n_{e0}$ | $P_{fus}$ | $P_{br}$ | $P_{syn}$ | $P_{ie}/P_{ch}$ | $\tau_E$ needed |
|---|---|---|---|---|---|---|
| 1.0 | 2.0e20 | 369 MW | 107 | 155 | 0 | 16.7 s |
| 0.7 | 2.4e20 | 549 MW | 120 | 57 | 0.56 | 4.7 s |
| 0.5 | 2.9e20 | 753 MW | 131 | 23 | 1.54 (infeasible) | 2.9 s |

At $T_e/T_i\approx0.7$ the required $\tau_E$ drops 3.5×, from 16.7 to 4.7 s, close to the IPB98 extrapolation of about 3 s. This needs $f_{ch}\approx0.35$-0.6 of the charged power, mostly from the 14.7 MeV protons. The gain comes mostly from the fixed-$\beta$ reactivity (+49 % $P_{fus}$) and the synchrotron cut. The brems cut contributes little. This matches Snyder et al. (1994), who find a 40-70 % reactivity gain with 75 % of charged power diverted, and +78 % for $T_e=T_i/2$ at constant pressure [X] (https://w3.pppl.gov/~fisch/fischpapers/1994/snyder_optimization94.pdf).

**Electron balance check [N].** $P_{ie}+(1-f_{ch}-f_{coll})P_{ch}=P_{br}+P_{syn}+P_{L,e}$. At $T_e/T_i=0.7$: 303 MW + (0.2-0.45)·549 MW in, against 177 MW radiated. Electron transport has to carry the rest, so it can close with $\tau_{Ee}<\tau_{Ei}$, which is the usual ordering.

**Q_eng ceiling [N].** Take the 549 MW point with $\eta_{th}=0.45$, giving about 247 MW gross. If bootstrap leaves $P_{CD}\approx45$-130 MW at $\eta_{CD}=0.4$, recirculation is 110-325 MW plus about 12 MW of auxiliaries, so $Q_{eng}\approx0.7$-2. It is above 2 only if current drive is nearly free. Every number assumes the proton channeling works, which has not been demonstrated.

### 3c. Prior art and citations

Mitarai (2005), Snyder-Herrmann-Fisch (1994) and Parisi-Diallo-Cook (2026) all check out against their opened PDFs. Hot-ion D-He3 with channeled fusion products is **known**. The proposal's new framing (also cutting synchrotron by cooling electrons) is already in Mitarai's $R_w$ scan. The proposal labels all three as "search summaries only", but they are real sources and its numbers match them.

---

## Citation problems found

1. Concept 1: the 1996 Kernbichler-Kasilov fish-scale simulation papers are missing, and they are the proposal's "first simulation".
2. Concept 1: arXiv:1809.01938 gives no measured efficiency number, so "near-100 % demonstrated" is not supported.
3. Concept 2: "Nucl. Fusion 66, 016010" for arXiv:2505.23047 could not be verified; the arXiv page says "submitted".
4. Concept 2: the APS DPP 2025 JO05.5 abstract has no numbers, so "10⁷ n/s at 85 kV for hundreds of ms" has no source.
5. Concept 2: the proposal's 194 kW against 150 kW check is correct. It reveals an internal inconsistency in Fetterman-Fisch, not a proposer error.
6. Concept 1: Albajar gives $P_{syn,loss}\approx33$ MW at 70 keV ($R_w=0.9$) for this ST, not about 100 MW.

## Sources opened by the critic

- https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.48.1730
- https://wx1.ans.org/pubs/journals/fst/a_149
- https://link.aps.org/accepted/10.1103/PhysRevLett.119.067404
- https://arxiv.org/abs/1809.01938
- https://w3.pppl.gov/~fisch/fischpapers/2010/Fetterman.POP10.pdf
- https://arxiv.org/abs/2505.23047
- https://arxiv.org/abs/2603.10134
- https://meetings-archive.aps.org/dpp/2025/jo05/5/
- https://arxiv.org/pdf/2607.25313
- https://aries.pppl.gov/LIB/MEETINGS/0501-USJ-PPS/Mitarai.pdf
- https://w3.pppl.gov/~fisch/fischpapers/1994/snyder_optimization94.pdf
- Seen only as search results, not read: Kernbichler-Kasilov 1996 (DOI 10.1063/1.871545), arXiv:0808.3999, arXiv:2310.18489.

## Next steps (ranked)

1. **Concept 3, the most promising lever.** Build a 1.5-D two-temperature solve with $f_{ch}$ as a free parameter over $T_e/T_i=0.6$-0.8. Then find the minimum proton-channeling fraction for which $\tau_E\le$ H·IPB98 with H≤1.5. Garage-relevant piece: none directly, since it needs D-He3 at 100 keV.
2. **Concept 1.** Get Kernbichler-Kasilov 1996 through a library. If the bench test is built, measure the **total** ±θ absorptance of a lossy blazed grating at 94 GHz, not the specular reflectance. Drop D-T as a target.
3. **Concept 2.** Rerun the published point in MCTrans++ with ambipolar $\tau_\parallel$ and self-consistent $T_e$. Treat the generator as a ≤2 % bonus. The garage D-D regenerative-braking test is cheap and still teaches electrode physics.
