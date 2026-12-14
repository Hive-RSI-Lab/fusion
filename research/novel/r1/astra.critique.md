# Critique of `astra.md` (round 1, physics critic)

Date: 2026-12-14. Critic scratch dir: `$TMPDIR/a8917-nov-astra-critic/`:
- `cA.py`, `cA3.py`, `cA4.py` cover concept A (`cA2.py` is superseded).
- `cB.py` covers concept B. It runs the proposer's own `c2_stell.py` ledger, then adds my own terms.
- `cC.py` covers concept C.
- `fus.py` and `rootf.py` are copies of the proposer's helpers: Bosch-Hale reactivity, bremsstrahlung, and a bisection root finder.

Labels on every number:
- **[M]** measured.
- **[X]** extrapolated, meaning a published model or simulation result, or a scaling law pushed outside its data.
- **[N]** new, my own estimate from the scripts above.

Ledger convention is the lab's. $Q_{\rm eng}=P_{\rm gross}/P_{\rm recirc}$, with:
- thermal conversion $\eta_{th}=0.42$;
- heating wall-plug efficiency $\eta_h$, taken as 0.85 for DC rotation drive, 0.4 for RF/NBI auxiliary heating, 0.6 for the stellarator and 0.7 for pulsed heating;
- fixed "other" loads as the proposer set them;
- direct-converter efficiency $\eta_{dc}$ applied only to directed exhaust.

The proposer's arithmetic reproduces exactly in all three concepts. Every disagreement below is about physics inputs or missing channels, not arithmetic.

## Summary verdicts

| Concept | Verdict | Decisive number |
|---|---|---|
| A. Centrifugal mirror + static-ripple ponderomotive plug + direct conversion | **survives** only as a plain centrifugal mirror with an end-loss direct converter, which is a known variant. **The static-ripple plug is killed.** | The DC rotation drive can only put in $\Gamma m_i u^2$. A plug lowers $u$, so it moves the heating onto 0.4-efficient auxiliary heating. At $\Delta X_p=2$: $Q_{\rm eng}=0.80$ / 1.04 at $\eta_{dc}=0$ / 0.6 [N]. With no plug: 0.89 / 1.24 [N]. At reactor scale the resonant ripple needs $k\approx100$-820 m⁻¹, and it decays as $e^{-k\,\cdot\,{\rm gap}}\sim10^{-14}$ across a 0.3 m gap [N]. |
| B. Ash-breathing QI stellarator | **survives**, downgraded. The breathing cycle loses to a static low-$\rho$ design, and the whole ledger depends on $\tau_E=1$ s. | Static $\rho=2$-3 gives $Q_{\rm eng}=1.90$-1.81 [N]. Breathing gives at most 1.56, and 1.06-1.46 with a realistic exhaust-state floor $\rho_2=3$-5 and $T_e>T_i$ [N]. ISS04 at $V=80$ m³, 6 T and 86 MW gives $\tau_E\approx0.29$-0.37 s [X], so $Q_{\rm eng}\approx0.6$ [N] unless the renormalisation factor $f_{ren}\approx3$. |
| C. Sheared-flow Z-pinch + inductive recovery + enthalpy return | **killed** at the proposed $L=0.5$ m point. A long-column variant survives on paper only. | Physical end-loss time $\tau=L/v$ with $v$ between $0.1v_A$ and $c_s$ is 0.46-2.0 μs, not 40 μs. That gives $Q_{\rm eng}=0.33$-0.42, or 0.65 with an $\eta_{dc}=0.6$ end converter, at $\eta_L=0.8$ [N]. "Enthalpy return" $\varepsilon\ge0.87$ has no physical path. $Q_{\rm eng}=1$ needs $L\ge3.1$-5.3 m even at $v=0.1v_A$ [N]. |

---

## Concept A: centrifugal mirror with static-field ponderomotive end plugs and rotational-energy direct conversion

### A1. Reproduction

`cA.py` copies the proposer's ledger. The plant point is $n=3\times10^{20}$ m⁻³, $T=15$ keV, $V=20$ m³, $R=8$ and $\tau_p=0.65$ s. It reproduces:
- centrifugal-only: $M=3.37$, 4.6 MV, $Q_{\rm eng}=0.89$ / 1.18 / 1.30;
- with $\Delta X_p=2$: $M=1.48$, 2.0 MV, $Q_{\rm eng}=1.31$ / 1.64 / 1.77 (the proposer's numbers, all [N]).

The physics uses the MCTrans++ relations, which I checked in the source ([Schwartz et al. JPP 2024](https://arxiv.org/html/2304.01496v3)):

$$X\simeq\frac{M^2}{4}\left(1-\frac1R\right),\qquad \tau_p=\frac{\sqrt\pi}{2}\,\tau_{ii}\ln R\;X e^{X}.$$

The proposer's section 2.2 already corrected its earlier mistake of booking the end loss at $3T$ per particle. Each lost pair now carries $\tfrac12 m_iu^2+(4+X)T$, which is right.

### A2. Independent power balance: the drive cannot supply what the ledger assumes (decisive)

In MCTrans++ the radial current is set by angular-momentum balance: the $J_r\times B$ torque equals the angular momentum lost by parallel end loss plus viscous torque. The electrical power the rotation drive can deliver is therefore

$$P_{\rm drive}=I V = T_{\rm torque}\,\omega=\Gamma\,m_i u r\cdot\frac{u}{r}+P_{\rm visc}=\Gamma m_i u^2+P_{\rm visc}.$$

Here $\Gamma=nV/\tau_p$ is the ion loss rate.

Classical perpendicular viscosity at the proposer's point is $\eta_1\approx(1$-$1.4)\times10^{-9}$ Pa s. Over a 0.6 m shear layer this gives $P_{\rm visc}\approx0.07$-0.1 MW [N], which is negligible. Anomalous viscosity would raise it, but it would raise the momentum loss and $\Gamma$ along with it.

So any heating the plasma needs beyond $\Gamma m_iu^2$ must come from auxiliary heating at about 0.4 wall-plug efficiency. The proposer's ledger charges all of $P_{in}$ at the DC-drive efficiency of 0.85. With the drive limit applied (`cA.py`, `drive_limit=True`, all [N]):

| $\Delta X_p$ | $P_{in}$ needed (MW) | DC drive max $\Gamma m u^2$ (MW) | Aux (MW) | $Q_{\rm eng}$ at $\eta_{dc}=0$ / 0.6 |
|---|---|---|---|---|
| 0 | 222 | 252 | 0 | 0.89 / 1.24 |
| 1 | 171 | 150 | 21 | 0.92 / 1.24 |
| 2 | 120 | 49 | 72 | **0.80 / 1.04** |

The plug does what it says: it cuts the rotation energy lost per ion. But that same rotation energy was the only cheap heating channel. The net result is no better, and at $\Delta X_p=2$ worse, than having no plug. This is the "where does the new mechanism's energy go" audit the proposer's own section 2.2 asks for, applied to the plug.

The drive-limit point also clips the centrifugal-only case. `cA3.py` charges $P_{dc}=\max(P_{in},\Gamma m u^2)$ for the momentum the drive must replace anyway. That gives $Q_{\rm eng}=0.79$ / 1.10 at $\eta_{dc}=0$ / 0.6 [N], because $\Gamma m u^2=251$ MW exceeds the 220 MW the plasma needs.

### A3. Is the static-ripple barrier physical at reactor scale? (killed)

The Rubin & Fisch paper is a cold-fluid, linear theory ([arXiv 2502.02008](https://arxiv.org/abs/2502.02008), [HTML](https://arxiv.org/html/2502.02008), opened). What it contains:
- It does not give barrier heights in units of $T$ and does not give $\delta B/B$ values.
- A net ion effect requires the rotating-frame frequency $m\omega_{\rm rot}$ to be near cyclotron resonance. The $\omega\approx0$ pole gives no net confinement in an electron-proton plasma.
- Its worked figures use $B_0=10$ T and $k=40$-100 m⁻¹.

The proposer's "modest $\Delta X_p=2$" is therefore an input, not a result.

Resonance geometry from `cA.py` [N], with resonance $m\omega_{\rm rot}\approx\Omega_{ci}$, $\omega_{\rm rot}=u/r$ and $k=m/r$:

| Location | $k_{res}$ (m⁻¹) | Wavelength | Azimuthal $m$ | Doppler spread $\Delta\omega/\omega$ from thermal $v_\perp$ |
|---|---|---|---|---|
| Reactor midplane, 3 T | 103 | 6.1 cm | 62 | 0.67 |
| Reactor throat, 24 T | 822 | 0.8 cm | 174 | 0.67 |
| Proposer's bench, 0.5 T | 60 | — | 3 | 0.30 |

Three problems follow, all [N]:
1. **Penetration.** A vacuum ripple of wavenumber $k$ decays as $e^{-kd}$ from the coil. Behind a blanket or first-wall gap of $d=0.3$ m the factor is $4\times10^{-14}$ at the midplane $k$. At $d=1$ m it is $2.5\times10^{-45}$. The coils would have to sit inside the vacuum vessel at the plasma edge, where they face 14 MeV neutrons. At the throat, $k=822$ m⁻¹ makes it worse.
2. **Doppler smearing.** At $T=15$ keV the thermal spread in rotating-frame frequency is 0.67 of the resonance frequency. A resonance this broad needs a velocity perturbation $v_1/u\approx1.56$ at detuning 0.67, 1.05 at 0.3 and 0.60 at 0.1. That means $\delta E/E_0\sim1$, which is not a perturbation and is outside the linear theory.
3. **Braking.** Resonant absorption of the ripple's rotating-frame energy is a drag torque on the rotor. The drive must replace that power, and the ledger does not book it.

The bench at 0.5 T with $m=3$ and a Doppler spread of 0.30 is a different regime. A positive bench result would not transfer to $m\sim60$-170 with a spread of 0.67.

The DCLC citation is overstated. [Tran et al. 2412.04656](https://arxiv.org/abs/2412.04656) (abstract opened) says the drift-cyclotron loss-cone mode grows and saturates within 1-10 μs in simulation and can be stabilised by a cool-ion population. The proposer's "relax mirror ions to gas-dynamic confinement within microseconds" is not in the abstract. Either way, DCLC is a real risk for any ripple-perturbed end cell.

### A4. What the concept is without the plug: an optimistic 0-D ceiling

`cA4.py` scans $R\in\{4,6,8\}$, the midplane field (set by $B_{max}/R$), $T$, $n$ and $M$. It uses the drive-limited ledger, $\eta_{dc}=0.5$, $V=20$ m³, a 0.3 m shear layer and **no radial transport**. Points that are ignited in 0-D ($P_{in}\le0$) are flagged and excluded, because with no radial loss they are artifacts. All results are [N].

| Voltage cap | $M_A$ cap | $B_{max}$ | Best $Q_{\rm eng}$ | At |
|---|---|---|---|---|
| 3 MV | 0.8 | 17 T | 1.08 | $R=6$, $B_{mid}=2.83$ T, 20 keV, $10^{20}$, $M=3.5$, 2.61 MV |
| 3 MV | 0.8 | 25 T | 1.28 | $R=8$, $B_{mid}=3.12$ T, 30 keV, $10^{20}$, $M=2.9$ |
| 5 MV | 0.8 | 17 T | 1.80 | $R=4$, $B_{mid}=4.25$ T, 15 keV, $1.5\times10^{20}$, $M=5.0$, 4.85 MV, $\tau_p=14.9$ s |
| 5 MV | 0.8 | 25 T | 2.02 | $R=6$, 20 keV, $1.5\times10^{20}$, $M=4.2$, 4.61 MV, $\tau_p=8.4$ s (9 ignited points excluded) |
| 5 MV | 1.0 | 25 T | 2.24 | 56 ignited points excluded |

These are consistent in kind with the published MCTrans++ D-T reactor point [X]: $B_{max}=18$ T, $B_{min}=3$ T, $n=6\times10^{19}$, 5000 kV, $M\approx4.5$, $M_A=1.25$, $\beta=0.27$, $T_i\approx45$ keV, 20 MW input and $Q_{sci}=7.0$ ([Schwartz et al.](https://arxiv.org/html/2304.01496v3)). That published point already needs 5 MV.

Two warnings on the proposer's point:
- It sits at $M_A=1.07$ with 4.6 MV. MCTrans++ treats $M_A\gtrsim1$ as the edge of validity.
- Its $\beta=0.40$ at 3 T is beyond the published design. The proposer's own text prefers 4 T, which raises the voltage.

**Measured reality** ([M]):
- CMFX has run at about 70 kV, with D-D yields up to about $1.5\times10^7$ n/s from interpretive modeling ([Mackie et al. 2603.10134](https://arxiv.org/abs/2603.10134), abstract opened).
- The peak measured rate is $8.4\times10^6$ n/s, with an inferred triple product of $1.9\times10^{17}$ m⁻³ keV s ([Ball et al. 2505.23047](https://arxiv.org/abs/2505.23047), abstract opened).
- WHAM uses 17 T HTS coils with a 55 mm bore ([APS DPP 2024 ZI03.1](https://meetings-archive.aps.org/dpp/2024/zi03/1/), opened). The page gives no plasma performance numbers.

The voltage gap is a factor of 40-70 and the triple-product gap is about $10^4$.

### A5. Citation check (concept A)

| Citation | Opened | Finding |
|---|---|---|
| Schwartz et al. MCTrans++ (2304.01496v3) | yes | Supports the formulas and the reactor point. It is also the prior art for "rotating mirror + Q > 1 at ≥ 5 MV". |
| Rubin & Fisch 2502.02008 | yes | Real. It does **not** support "$\Delta X_p\sim2T$" or any barrier height. Its theory is cold-fluid, and its worked cases use 10 T with $k=40$-100 m⁻¹. |
| Tran et al. 2412.04656 | yes (abstract) | **Overstated.** "Relax to gas-dynamic confinement within microseconds" is not in the abstract, which says the mode grows and saturates in 1-10 μs and can be stabilised by cool ions. |
| Wikipedia, Direct energy conversion | yes | Shows TMX at 48 % energy-capture efficiency, and venetian-blind converters at about 60 % (economic optimum) and up to 70 % "ignoring economic limitations". The page as fetched did not visibly name Barr & Moir 1983, so "citing Barr & Moir 1983" is unconfirmed. The proposer labels the 70 % [M], but it is a design limit, so it should be [X]. |
| Ball et al. 2505.23047, Mackie et al. 2603.10134 | yes (abstracts) | Correct as cited. |
| WHAM APS DPP 2024 ZI03.1 | yes | Supports 17 T HTS. No plasma numbers. |
| Rosen 2604.11684 | yes (abstract) | Generic Gkeyll mirror-equilibrium work. It is fine as a code reference, but it contains no reactor numbers for an HTS mirror. |

### A6. Verdict (A)

- **Static-ripple ponderomotive plug: killed.**
  - It moves heating from the 0.85-efficient rotation drive onto 0.4-efficient auxiliary heating. At $\Delta X_p=2$ that gives $Q_{\rm eng}$ 0.80 / 1.04, against 0.89 / 1.24 with no plug.
  - It needs in-vessel coils with $m\sim60$-170.
  - It operates in a regime with Doppler spread 0.67, where the source theory gives no barrier height.
- **The centrifugal mirror with an end-loss direct converter survives**, as a known variant of MCTrans++ plus TMX-style conversion.
  - $Q_{\rm eng}$ ceiling ≈ 1.0-1.3 at ≤ 3 MV and ≈ 1.8-2.2 at 5 MV [N]. Both are optimistic, because they assume no radial transport.
  - The real gate is holding 3-5 MV across insulators (CMFX is at 0.07 MV [M]).

---

## Concept B: ash-breathing quasi-isodynamic stellarator

### B1. Reproduction

`cB.py` runs the proposer's `c2_stell.py` ledger. The point is $\beta=5\%$ at 6 T, $n=1.49\times10^{20}$, $V=80$ m³, $\tau_{tr}=\tau_E=1$ s, $\eta_h=0.6$ and 20 MW of other loads. (I checked $\beta$: $2nT\cdot2\mu_0/B^2=0.050$.) It reproduces:
- clean (no ash): 2.13;
- static $\rho=5$ / 10 / 15: 1.65 / 1.38 / 1.20;
- breathing for 4 s with $\rho_1=10$, then 1 s with $\rho_2=1$, keeping a fraction $k_E=0.7$ of the energy confinement in the exhaust state: 1.52.

All of these are [N].

### B2. The breathing cycle loses to a static design (decisive for the invention)

The invention pays only if the static accumulation state has $\rho\gtrsim10$. A QI stellarator designed to sit at $\rho=2$-3 does better with no cycling [N]:

| Static $\rho$ | Static $Q_{\rm eng}$ |
|---|---|
| 2 | 1.90 |
| 3 | 1.81 |
| 5 | 1.65 |

Breathing at $k_E=0.7$ on a 4 s / 1 s cycle, with a realistic floor on the exhaust-state $\rho_2$ and a temperature penalty $g$ on the exhaust phase [N]:

| Static $\rho$ (static $Q_{\rm eng}$) | $\rho_2=1$, $g=1$ | $\rho_2=1$, $g=0.41$ | $\rho_2=3$, $g=1$ | $\rho_2=3$, $g=0.41$ | $\rho_2=5$, $g=1$ | $\rho_2=5$, $g=0.41$ |
|---|---|---|---|---|---|---|
| 5 (1.65) | 1.56 | 1.28 | 1.46 | 1.23 | 1.43 | 1.20 |
| 10 (1.38) | 1.52 | 1.26 | 1.37 | 1.16 | 1.30 | 1.11 |
| 15 (1.20) | 1.50 | 1.25 | 1.31 | 1.13 | 1.22 | 1.06 |

Why the two penalties:
- **$\rho_2$ floor.** $\tau_{He}^*$ includes pumping and recycling. Even with perfect core expulsion, $\tau_{He}^*$ cannot drop below the divertor exhaust time. $\rho_2=1$ is the optimistic end, and $\rho_2=3$-5 is more typical of what the Reiter criterion treats as good exhaust.
- **Exhaust-phase temperature.** The electron root is reached with strong ECRH, so $T_e>T_i$. If $T_i$ falls from 15 to 10 keV during exhaust, the D-T fusion power falls to 0.41 of its value. That is the $g=0.41$ column.
  - $T_e-T_i\sim T_i$ can only be sustained if $\tau_E$ for the ions is no longer than the electron-ion equilibration time. From the NRL formulary that time is 0.55 s at $1.49\times10^{20}$ with $T_e=T_i=15$ keV, 0.85 s at $T_e=20$, $T_i=10$ keV, and 0.83-1.27 s at $10^{20}$ [N].
  - So a large $T_e/T_i$ split is possible but not free. The truth lies between the $g=1$ and $g=0.41$ columns.

The electron-root source shows the static alternative is real ([Lascas Neto, Jorge, Beidler & Lion, JPP 2025](https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/electron-root-optimisation-for-stellarator-reactor-designs/561E095AE771C1582252347106823968), opened):
- It optimises a reactor configuration whose core sits in the electron root **at $T_e=T_i$**: $n_0=4.21\times10^{20}$, $T_0=17.8$ keV, with the root transition at $r/a\approx0.57$ [X].
- It says helium "can also be considered", and states benefits for impurity and helium exhaust as expectations. It does not give a helium transport result.
- So a static core electron root is a published design target. It makes breathing unnecessary if it works, and breathing does not help if it fails.

### B3. Confinement: the $\tau_E=1$ s assumption carries everything

ISS04 [X], as $\tau=0.134\,a^{2.28}R^{0.64}P^{-0.61}n_{19}^{0.54}B^{0.84}\iota_{2/3}^{0.41}$, at $V=80$ m³, $P=86$ MW, $n_{19}=14.9$, $B=6$ T and $\iota=1$:

| Aspect ratio $A$ | 6 | 8 | 10 | 12 |
|---|---|---|---|---|
| $\tau_E$ (s) | 0.37 | 0.33 | 0.31 | 0.29 |

Reaching 1 s needs a configuration renormalisation $f_{ren}\approx2.7$-3.4 over ISS04 [N]. $Q_{\rm eng}$ against $\tau_E$ [N]:

| $\tau_E$ (s) | 0.33 | 0.5 | 0.66 | 1.0 |
|---|---|---|---|---|
| Clean | 0.63 | 0.89 | 1.19 | 2.13 |
| $\rho=5$ | 0.61 | 0.83 | 1.06 | 1.65 |

The proposer's own sensitivity (0.83 at $\tau=0.5$ s) agrees. Its own table (0.83 at 0.5 s, 1.12 at 0.7 s, with $\rho=5$) needs $\tau\approx0.6$-0.7 s just for $Q_{\rm eng}>1$.

Caveat: I wrote the ISS04 coefficients from memory. The source ([DOI 10.1088/0029-5515/45/12/024](https://doi.org/10.1088/0029-5515/45/12/024)) redirected to iopscience, which returned HTTP 429. The cfspopcon scaling file I downloaded does not contain ISS04, and the web-search budget for this session was used up. So the 0.29-0.37 s figure should be checked against the paper.

### B4. Citation check (concept B)

| Citation | Opened | Finding |
|---|---|---|
| SQuID-τ, Plunk et al. 2507.19319 | yes (abstract) | Supports the turbulent inward pinch and peaked density. It says **nothing about helium**. "It also traps helium" is the proposer's inference and should be labelled [N]. |
| Electron-root optimisation, JPP 2025 | yes | Real and on topic. But it designs a *static* electron root at $T_e=T_i$, which undercuts the need for breathing, and it has no helium results. |
| Reiter, Wolf & Kever NF 30 2141 (1990) via Crossref | yes | Metadata confirmed: "Burn condition, helium particle confinement and exhaust efficiency", NF 30(10) 2141-2155. Correct as cited. |
| W7-X helium exhaust $\rho$, ISS04 source | no | Not checkable this session (search budget used up; IOP returned 429). |

### B5. Verdict (B)

**Survives, downgraded.** Novelty is a new combination: a limit cycle between two published regimes.
- The breathing cycle itself is dominated by a static low-$\rho$ electron-root design: 1.81-1.90 against at most 1.56, and 1.06-1.46 with realistic penalties.
- The plant closes only if a QI configuration reaches about 3 times ISS04.
- $Q_{\rm eng}$ ceiling [N]: about 0.6 at ISS04, 1.6-1.9 at $\tau_E=1$ s, and above 3 only with higher field (7 T or more) plus $f_{ren}\gtrsim3$.

---

## Concept C: sheared-flow Z-pinch with inductive recovery and enthalpy return

### C1. Reproduction

`cC.py` reproduces the proposer's point [N]:
- $n=10^{25}$ m⁻³, 15 keV, 1 cm³, $L=0.5$ m, so $a=0.80$ mm;
- Bennett current $I=1.39$ MA, $B_\theta=348$ T;
- $L_p=303$ nH, $E_L=0.29$ MJ, $E_f=0.772$ MJ, $W=0.072$ MJ;
- $Q_{\rm eng}=0.75$ / 1.08 / 1.47 / 1.67 for $\eta_L=0$ / 0.5 / 0.8 / 0.9 at $\tau=40$ μs;
- at $\tau=L/c_s=0.46$ μs: 0.33.

### C2. Independent power balance: the end-loss time is set by flow, not chosen

A flow-through SFS pinch loses enthalpy out the ends at the flow speed. Shear stabilisation needs $dv_z/dr\gtrsim0.1\,k\,v_A$. Over the pinch radius that means $v_z\gtrsim0.1v_A$. Here $v_A=1.52\times10^6$ m/s and $c_s=1.08\times10^6$ m/s [N].

At $L=0.5$ m, $\tau_{adv}\approx L/v=1.97$ μs for $v=0.1v_A$, and 0.46 μs for $v=c_s$. The proposer's 40 μs is 20-90 times too long.

Length scan at $\eta_L=0.8$ [N]:

| $L$ (m) | $\tau_{c_s}$ (μs) | $Q_{\rm eng}$ | $\tau_{0.1v_A}$ (μs) | $Q_{\rm eng}$ | $Q_{\rm eng}$ with end converter $\eta_{dc}=0.6$ | $E_L$ (MJ) |
|---|---|---|---|---|---|---|
| 0.5 | 0.46 | 0.33 | 1.97 | 0.42 | 0.65 | 0.29 |
| 1 | 0.93 | 0.36 | 3.94 | 0.54 | 0.76 | 0.53 |
| 2 | 1.86 | 0.42 | 7.9 | 0.75 | 0.95 | 1.02 |
| 3 | 2.79 | 0.48 | 11.8 | 0.93 | 1.11 | 1.51 |
| 5 | 4.65 | 0.59 | 19.7 | 1.20 | 1.36 | 2.48 |
| 10 | 9.29 | 0.82 | 39.4 | 1.65 | 1.77 | 4.91 |

Length needed for $Q_{\rm eng}=1$ [N]:
- at $v=0.1v_A$: 5.3 / 3.5 / 3.1 m for $\eta_L=0.5$ / 0.8 / 0.9;
- at $v=c_s$: 22 / 14.5 / 13.1 m.

Ceiling as $\tau\to\infty$ (no end loss at all) [N]: 1.44 / 2.32 / 2.92 / 3.95 for $\eta_L=0.5$ / 0.8 / 0.9 / 1.0. The $LI^2/2$ term dominates, just as the proposer found.

**"Enthalpy return" $\varepsilon$.** In a linear flow-through device the exhaust leaves the column. Returning its enthalpy to the plasma *in the same column* needs either a physical return path (none is described) or conversion to electricity and reinjection through heating.
- The second route is just a direct converter. At $\eta_{dc}=0.6$ it is equivalent to $\varepsilon_{\rm eff}=0.68$ at $L=0.5$ m [N].
- The proposer's needed values, $\varepsilon=0.97$ / 0.94 / 0.87 at $\tau=0.46$ / 1 / 2 μs, are not reachable by that route.

### C3. Stability and engineering limits

- **Measured FuZE regime** ([Levitt et al. PRL 132 155101 (2024)](https://www.p3ucsd.com/_files/ugd/94847e_49114259a4954a6393701e07ff3d4796.pdf), full text opened) [M]:
  - $T_e$ 1-3 keV by Thomson scattering, $T_i$ 1-3 keV;
  - $n\approx10^{23}$ m⁻³, pinch radius 3-10 mm;
  - quiescent lifetime 1-10 μs, limited by engineering (plasma supply), which is 1000-10000 growth times;
  - assembly region 50 cm, neutron source about 32 cm long, about $3\times10^7$ n/μs.
- The proposer's point is 100 times denser, 4-12 times narrower and 5-15 times hotter, and it needs a 40 μs stable burn [X].
- **Alpha confinement.** The 3.5 MeV alpha Larmor radius at $B_\theta(a)=348$ T is 0.78 mm, against $a=0.80$ mm [N]. Alphas are barely confined, which strains the $f_\alpha=0.5$ ledger assumption.
- **Repetition.** 300 MW from 0.772 MJ shots means 389 Hz, or $1.2\times10^{10}$ shots per year [N], on electrodes carrying 1.4 MA.
- **End heat load.** The heat-flux factor per end is 11565 / 1156 / 116 MJ m⁻² s⁻⁰·⁵ on 0.01 / 0.1 / 1 m² [N]. Tungsten tolerates about 50. That needs more than about 23 m² of expanded deposition area per end, a large magnetic or gas expander not in the design.
- **No ignition.** Shumlak, Meier & Levitt FST 2024 ([ANS](https://wx1.ans.org/pubs/journals/fst/a_54919), abstract opened) state that ignition does not occur because the flow must be externally driven. Their scaling includes the flow-drive power and the advection loss, which is the same physics as C2.

### C4. Citation check (concept C)

| Citation | Opened | Finding |
|---|---|---|
| Levitt et al. PRL 2024 (FuZE) | yes (PDF, text extracted) | Verified. The PDF metadata title field is wrong (a Hubbard-model string), but the text is the real PRL 132 155101. The proposer's own audit already flags "fusion-associated electron heating" as an overstatement. |
| Datta, Meier & Shumlak 2401.10366 | yes (abstract) | **Mislabelled.** The "$10^7$ n/μs for about 2 μs at $10^{22}$ m⁻³" result is from whole-device *simulation*, so it is [X], not [M]. |
| Shumlak, Meier & Levitt FST 2024 | yes (abstract) | Correct as cited. It also argues against the concept's premise that flow can be made cheap. |
| Helion-style inductive energy recovery (prior art for $\eta_L$) | no | Not checkable this session (search budget used up). The concept's $\eta_L=0.8$-0.9 is therefore unanchored and should be [N] until a measured pulsed-power recovery figure is cited. |

### C5. Verdict (C)

**Killed at the proposed point.** At $L=0.5$ m, every physical end-loss time gives $Q_{\rm eng}=0.33$-0.65 [N].

A long-column variant survives on paper as a new combination of a known SFS pinch with explicit $LI^2/2$ recovery:
- $L\ge3.5$ m with $\eta_L\ge0.8$ and stable $v\approx0.1v_A$ shear flow;
- $Q_{\rm eng}\approx1.2$ at 5 m, with a ceiling of 2.3 at $\eta_L=0.8$.

But the evidence base is a 0.5 m, 1-10 μs, 1-3 keV device.

---

## Sources actually opened by the critic

- Schwartz et al., MCTrans++, JPP 2024: https://arxiv.org/html/2304.01496v3
- Rubin & Fisch 2025: https://arxiv.org/abs/2502.02008 and https://arxiv.org/html/2502.02008
- Tran et al. DCLC: https://arxiv.org/abs/2412.04656
- Rosen 2026: https://arxiv.org/abs/2604.11684
- Mackie et al. 2026: https://arxiv.org/abs/2603.10134
- Ball et al. 2025: https://arxiv.org/abs/2505.23047
- WHAM, APS DPP 2024 ZI03.1: https://meetings-archive.aps.org/dpp/2024/zi03/1/
- Direct energy conversion overview: https://en.wikipedia.org/wiki/Direct_energy_conversion
- Electron-root optimisation, JPP 2025: https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/electron-root-optimisation-for-stellarator-reactor-designs/561E095AE771C1582252347106823968
- SQuID-τ: https://arxiv.org/abs/2507.19319
- Reiter, Wolf & Kever 1990 (Crossref metadata): https://api.crossref.org/works/10.1088/0029-5515/30/10/012
- cfspopcon confinement scalings (checked for ISS04, not present): https://cfspopcon.readthedocs.io/en/stable/_modules/cfspopcon/formulas/energy_confinement/read_energy_confinement_scalings.html
- Shumlak, Meier & Levitt FST 2024: https://wx1.ans.org/pubs/journals/fst/a_54919
- Datta, Meier & Shumlak 2024: https://arxiv.org/abs/2401.10366
- Levitt et al. PRL 2024: https://www.p3ucsd.com/_files/ugd/94847e_49114259a4954a6393701e07ff3d4796.pdf

Attempted but blocked: the ISS04 paper (https://doi.org/10.1088/0029-5515/45/12/024 redirected to iopscience, HTTP 429).

The web-search budget was used up during this critique. The following searches could not be done and remain open:
- W7-X helium-exhaust $\rho$ values;
- the primary ISS04 coefficients;
- Helion or other measured pulsed inductive-recovery efficiencies.

The garage bench proposals are all D-D or no fuel, consistent with the D-D-only rule.
