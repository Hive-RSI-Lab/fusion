# Novel concepts, round 1, lens `astra`

Three non-baseline routes to $Q_{\rm eng}>1$, chosen from Codex Astra's 8 brainstormed concepts. I re-derived and re-scored each one. This file also records how good Astra's raw output was.

Labels used for every number:
- **[M]** measured, from an opened source.
- **[X]** extrapolated from a published fit, code or formula (for example Bosch-Hale reactivity).
- **[N]** new: my own estimate or assumption, computed in Python here.

Scratch scripts are in `$TMPDIR/a8917-nov-astra/calc/`. Every table below comes from them:
- `c0_repro.py`
- `c1_mirror.py`, `c1b_scan.py`
- `c2_stell.py`, `c2b.py`
- `c3_zpinch.py`, `c3b_eps.py`
- `c3_dipole.py`
- `c4_nernst.py`

They use only numpy. scipy is not installed, so `rootf.py` provides a bisection root finder.

---

## 0. Summary

| | Concept | Fuel | Garage D-D demo | Astra's $Q_{\rm eng}$ | My $Q_{\rm eng}$ (same optimism) | What has to be true |
|---|---|---|---|---|---|---|
| A | Rotating mirror with static-field ponderomotive end barriers and end-loss direct conversion | D-T reactor; D-D bench | yes (about CAD 95k) | 3.17 | 1.3 to 1.8 at $\tau_p=0.65$ s; 4.7 at $\tau_p=2$ s | barrier worth $\Delta X_p\gtrsim2$; 2 to 3 MV rotation; DCLC stays under control |
| B | Ash-breathing quasi-isodynamic stellarator | D-T | no (about CAD 150k as a campaign on an existing machine) | 5.98 | 1.65 to 1.71 at $B=6$ T, $\beta=5\%$; 3.4 at 7 T | static $\rho=\tau_{He}^*/\tau_E\gtrsim10$ **and** exhaust-phase energy confinement $k_E\gtrsim0.7$ |
| C | Sheared-flow Z-pinch with inductive energy recovery and enthalpy return | D-T reactor; D-D bench | yes (about CAD 130k) | 1.89 | 0.75 with no recovery; 1.5 to 1.8 at $\eta_L=0.8$ and $\tau=40\ \mu$s | $\eta_L\ge0.41$ and an effective energy containment of 10 to 40 $\mu$s, or enthalpy return $\varepsilon\ge0.7$ at 5 $\mu$s |

All three survive the numbers, but with much thinner margins than Astra claimed. In every case Astra's headline gain fell by a factor of 2 to 4 once I added a missing energy channel.

---

## 1. Method

1. I ran Codex (lens Astra) on a brief: novel, non-tokamak, 2024-2026 literature, $Q_{\rm eng}$ ledger, garage D-D track. It returned 8 concepts with power balances and citations. The raw output is `$TMPDIR/a8917-nov-astra/astra.md`, 575 lines.
2. I opened every one of its 30 distinct URLs, or tried to, and checked each claim against the source (section 2).
3. `c0_repro.py` reproduced Astra's arithmetic. I then rebuilt each ledger with the physics Astra left out:
   - the Pastukhov end loss, with rotational and ambipolar energy per lost ion;
   - the $\beta$ limit, using pressure $p=2nT$ with $n_e=n_i=n$;
   - steady and cycled helium-ash dilution;
   - pinch inductive energy and axial transit time;
   - ICF burn-up fraction.
4. Common accounting follows Astra's own convention so the numbers can be compared:
   - Bosch-Hale $\langle\sigma v\rangle$, coded from the paper's fit;
   - NRL bremsstrahlung, $5.35\times10^{-37}n_e^2Z_{\rm eff}\sqrt{T_{\rm keV}}$ W/m³;
   - $P_h=P_{\rm loss}-0.2f_\alpha P_f$, $P_{\rm recirc}=P_h/\eta_h+P_{\rm other}$, $P_{\rm gross}=0.42(P_f+P_h)$, $Q_{\rm eng}=P_{\rm gross}/P_{\rm recirc}$;
   - no blanket multiplication. The 0.42 thermal efficiency is optimistic [N].

   Sources: [Bosch-Hale 1992](https://iopscience.iop.org/article/10.1088/0029-5515/32/4/I07), [cfspopcon fusion_data](https://cfspopcon.readthedocs.io/en/stable/_modules/cfspopcon/formulas/fusion_power/fusion_data.html), [NRL formulary](https://homepage.physics.uiowa.edu/~ghowes/teach/phys4731/resources/NRL_Plasma_Formulary_2023.pdf).

Reference value: $\langle\sigma v\rangle_{DT}(15\ {\rm keV})=2.740\times10^{-22}$ m³/s [X]. Astra rounded this to $2.7\times10^{-22}$, so its $P_f$ coefficient ($1.903\times10^{-34}n^2V$) is 1.4% low against the exact $1.930\times10^{-34}$. That error is harmless.

---

## 2. How good was Astra? (model-quality record)

### 2.1 Citation accuracy

There are 30 distinct URLs, each opened or attempted this session.

| Status | Count | Items |
|---|---|---|
| Verified, supports the claim as worded | 23 | Rubin & Fisch 2025 (arXiv 2502.02008); Tran et al. DCLC (2412.04656); Rosen 2026 Gkeyll HTS mirror (2604.11684); SQuID-τ (2507.19319); Wurzel & Hsu (2505.03834); Rider 1997; Shumlak, Meier & Levitt FST 2024; JPP 2025 electron-root optimisation; Simpson 2026 dipole (2602.20564); Ochs, Kolmes & Fisch 2025; RT-1 NF 2026; Belova 2025; Ma 2025; Chen 2025 (2508.17309); Chen HPLPB 2024; Frontiers 2024 kinetic burn; Delgado-Aparicio PRL 2026 (mmc9-nzfx); Gkeyll, SIMSOPT, WarpX and OpenMC repos; NRL formulary; cfspopcon |
| Verified but the claim is slightly misstated | 1 | Levitt et al. 2024 (FuZE): the paper reports Thomson-scattering electron temperatures of 1 to 3 keV. Astra called this "fusion-associated electron heating", which overstates it. |
| Real but weak or loosely framed | 2 | APS-DPP 2024 PO09.3 is a laser-plasma magnetic-cavitation measurement, not the ICF Nernst-jacket context Astra framed it in. GA-A24527 is a generic FY2003 GA theory annual report, cited for "doublet FRC equilibria". |
| Wrong attribution | 1 | "O'Neill et al. 2025, York" (burn propagation in magnetized ICF). The first author is S. T. Appelbe ([arXiv 2410.02063](https://arxiv.org/abs/2410.02063)). The content matches. |
| Unverifiable (link dead or blocked) | 3 | IAEA FEC 2025 GOL-NB poster (HTTP 403); INIS Bosch-Hale record (402; the paper itself is real and verified at IOP); MIT LDX T-suppression PDF (host unreachable) |
| Fabricated | 0 | none found |

**Verdict:** 0 fabrications, 1 misattribution, 3 framing problems, 3 dead links out of 30.

This is good citation hygiene for a brainstorming model. Astra preferred very recent (2025-2026) arXiv items, and all of those were real and on topic.

### 2.2 Physics errors caught

| # | Concept | Error | Effect |
|---|---|---|---|
| 1 | Mirror | End loss booked as $3T$ per particle over an assumed $\tau_{\rm tr}=0.65$ s. In a centrifugal mirror, each lost ion also carries rotational kinetic energy plus the ambipolar potential drop, about 180 keV per pair against 45 keV. | $P_{\rm end}$ is 270 MW, not 66 MW; $Q_{\rm pl}$ falls from 17.6 to 1.6 |
| 1 | Mirror | Never checked that 0.65 s is reachable: $\tau_{ii}=11.9$ ms, so the plug must reach 55 times the ion collision time, which needs about 4.6 MV of rotation voltage. CMFX has measured 70 kV ([Mackie 2026](https://arxiv.org/abs/2603.10134)). | feasibility gap left unstated |
| 1 | Mirror | "Regenerative circuit recovering 80% of 50 MW of barrier power". The cited Rubin & Fisch barrier uses *static* fields, so there is no circulating barrier power to regenerate. The invention addressed a cost that does not exist and missed the cost that does (rotation energy). | wrong lever |
| 1, 2 | Mirror, stellarator | $\beta$ never computed. At $n=3\times10^{20}$, 15 keV and 5 T, the mirror has $\beta=0.145$. The stellarator at $n=2\times10^{20}$ and 5 T has $\beta=0.097$, about twice a credible QI limit of about 5% [N]. | at $\beta=5\%$ and 6 T the stellarator's $Q_{\rm eng}$ is 2.13 clean, not 5.98 |
| 2 | Stellarator | The ash mechanism, which is the whole invention, never appears in the ledger. $f_{He}$ is effectively 0. | with $\rho=5$, $Q_{\rm eng}=1.65$ |
| 3 | Z-pinch | Ledger omits the pinch's magnetic energy $LI^2/2\approx0.29$ MJ per pulse, which is 4 times the plasma thermal energy. | $Q_{\rm eng}$ is 0.75 without recovery, not 1.89 |
| 3 | Z-pinch | $\tau_{\rm tr}=40\ \mu$s assumed, but the axial sound transit $L/c_s=0.46\ \mu$s. Flow-through pinches lose enthalpy on that timescale. The Shumlak et al. FST 2024 paper Astra itself cites says ignition does not occur *because* the flow is externally driven. | $Q_{\rm eng}=0.33$ at the transit time |
| 4 | Nernst jacket | Burn of 100 ps at constant density, versus disassembly $r/c_s=58$ ps ($r/4c_s=14$ ps). $\rho R=0.258$ g/cm² gives burn-up $\approx\rho R/(\rho R+6)=4.1\%$, so $E_f\approx0.58$ MJ, not 1.90 MJ. "External heating during the burn" has no meaning in an inertial target. | $E_f$ overestimated 3.3 times; $Q_{\rm eng}<1$ |
| 6 | Dipole | $\tau_{\rm tr}=0.65$ s and $\beta=0.40$ at 3 T are stated without support. | unchecked |
| 8 | D-D mirror | $\tau_{\rm tr}=40$ s at 100 keV. The concept's own synchrotron caveat (0.08% escape allowed) already kills it, as Astra admitted. | not rescued |

What Astra got right:
- Its arithmetic is exact given its inputs (`c0_repro.py` reproduces every headline number).
- It separated $\tau_{\rm tr}$ from $\tau_E$ and plasma Q from engineering Q.
- It correctly warned that D and He-4 have the same $q/m$, so cyclotron selection cannot separate them.
- It flagged synchrotron escape fractions as budgets, not predictions.
- It ranked the burn relay and the D-D mirror last.

The pattern: **Astra sets the parameter that makes the ledger close, then omits the energy channel that the invention itself creates** (rotation energy, ash, circuit energy). Every concept needs a "where does the new mechanism's energy go?" audit.

---

## 3. Concept A: Centrifugal mirror with static-field ponderomotive end plugs and rotational-energy direct conversion

**One line.** A supersonically rotating D-T mirror whose dominant end loss, the rotation energy carried out by escaping ions, is cut by static azimuthal ripple coils at the throats and recovered by end-loss direct converters.

### Mechanism

- A central cathode, or biased end rings, drives radial current. The resulting $E_r$ spins the plasma in $E\times B$ at Mach $M=u/c_s$. Centrifugal confinement gives ions an extra potential well, as in CMFX and MCTrans++ ([Schwartz et al. JPP 2024](https://arxiv.org/html/2304.01496v3)).
- Ions are lost by Pastukhov scattering over the barrier. In the MCTrans++ form (their eq. 21), the ion particle lifetime is
  $\tau_p=\frac{\sqrt\pi}{2}\tau_{ii}\ln R\,X e^{X}$, with $X_i\simeq\frac{M^2}{4}(1-1/R)$ for $T_i=T_e$ and $Z=1$.
- Static azimuthal field perturbations near the throat look time-dependent in the rotating frame, at frequency $m\omega_{\rm rot}$. They therefore set up a ponderomotive potential with no RF source ([Rubin & Fisch 2025](https://arxiv.org/abs/2502.02008)). I write this as an extra barrier $\Delta X_p$, in units of $T$, added to $X$.
- **The key accounting point (new).** Each lost ion leaves with its rotational kinetic energy $\frac12 m_i u^2$ plus thermal and ambipolar energy. That energy is directed and electrostatic, so it can be recovered in an expander by a venetian-blind direct converter. Such converters measured 48% capture on TMX and have about a 70% design upper limit ([Direct energy conversion overview](https://en.wikipedia.org/wiki/Direct_energy_conversion), citing Barr & Moir 1983) [M].
- The barrier and the converter attack the same loss from both sides. The barrier lowers the rotation needed, and the converter recovers what still leaks.

### Fuel
- Reactor: D-T, 15 keV.
- Bench: D-D only.

### Prior art and what is new
- **Prior art:**
  - Rotating mirrors: CMFX measured D-D neutron rates of $8.4\times10^{6}$ n/s peak [M] and an inferred triple product of $1.9\times10^{17}$ m⁻³ keV s [M, inferred] ([Ball et al. NF 2025](https://arxiv.org/abs/2505.23047)). Interpretive modeling covers voltages up to 70 kV, D-D yields up to $1.5\times10^7$ n/s and inferred $T_i\approx950$ eV [M, inferred] ([Mackie et al. 2026](https://arxiv.org/abs/2603.10134)).
  - The 0-D model is MCTrans++ (same Schwartz et al. link).
  - Static-field ponderomotive barriers: Rubin & Fisch 2025 (theory only).
  - HTS mirror: WHAM, 17 T HTS coils, first plasmas ([APS DPP 2024 ZI03.1](https://meetings-archive.aps.org/dpp/2024/zi03/1/)), with Gkeyll modeling of the HTS mirror ([Rosen 2026](https://arxiv.org/abs/2604.11684)).
  - Mirror direct converters: TMX.
- **New here:**
  1. Combining all three in one device.
  2. Recognising and quantifying that rotational energy, not thermal energy, dominates the end-loss bill. It is 85 keV per ion centrifugal-only against 2 to 3 times $T$.
  3. Showing that a modest static barrier ($\Delta X_p=2$) cuts the required rotation voltage from 4.6 to 2.0 MV and the rotational energy per lost ion from 85 to 16 keV [N].
  4. Suggesting the ripple mode number $m$ be chosen so that $m\omega_{\rm rot}$ sits near $\Omega_{ci}$, to boost the barrier. On the bench (0.5 T, 10 kV across 5 cm, $r=5$ cm): $\omega_{\rm rot}\approx8\times10^6$ s⁻¹ and $\Omega_{cD}=2.4\times10^7$ s⁻¹, so $m=3$ is near resonance [N].
- Astra's time-dependent "regenerative barrier circuit" is dropped (section 2.2).

### Power balance (Python: `c1_mirror.py`, `c1b_scan.py`)

Plant point, kept from Astra: $n=3\times10^{20}$ m⁻³, $T_i=T_e=15$ keV, $V=20$ m³, $f_\alpha=0.8$.

Derived values:
- $P_f=347.5$ MW [X];
- $\tau_{ii}=11.9$ ms (NRL, $\ln\Lambda=17$) [X];
- $c_s=\sqrt{T_e/m_i}=7.6\times10^5$ m/s [X].

Plant assumptions [N]: DC drive efficiency $\eta_{\rm in}=0.85$, other loads 8 MW, synchrotron 2 MW, impurity radiation 2 MW.

Ledger [N]:
- Energy per lost pair: $E_{\rm pair}=\tfrac12 m_iu^2+2T_i+2T_e+XT$.
- End loss: $P_{\rm end}=(nV/\tau_p)E_{\rm pair}$.
- Drive power: $P_{\rm in}=P_{\rm end}+P_{\rm rad}+P_\perp-0.2f_\alpha P_f$.
- Gross output: $P_{\rm gross}=0.42[0.8P_f+P_{\rm rad}+P_\perp+(1-\eta_{dc})P_{\rm end}+0.2(1-f_\alpha)P_f]+\eta_{dc}P_{\rm end}$.

Required barrier for $\tau_p=0.65$ s, which is Astra's $\tau$ and 55 times $\tau_{ii}$:
- $X=2.48$ at mirror ratio $R=8$;
- $X=2.59$ at $R=6$.

Voltages below are estimated as $uB\,\Delta r$, with $B_{\rm mid}=3$ T and $\Delta r=0.6$ m [N].

| $R=8$, $\tau_p=0.65$ s | $M$ | Voltage | $KE_{\rm rot}$/ion | $P_{\rm end}$ | $Q_{\rm pl}$ | $Q_{\rm eng}$, $\eta_{dc}=0$ / 0.5 / 0.7 |
|---|---|---|---|---|---|---|
| centrifugal only ($\Delta X_p=0$) | 3.37 | 4.6 MV | 85 keV | 270 MW | 1.6 | 0.89 / 1.18 / 1.30 |
| with static barrier, $\Delta X_p=2$ | 1.48 | 2.0 MV | 16 keV | 168 MW | 2.9 | 1.31 / 1.64 / 1.77 |

$R=6$ is almost the same: 0.86 / 1.15 / 1.26 without the barrier and 1.25 / 1.57 / 1.70 with it.

Break-even needs $\eta_{dc}\ge0.19$ without the barrier. With $\Delta X_p=2$, $Q_{\rm eng}>1$ even with no direct conversion.

Scan of confinement time, at $R=8$, $\Delta X_p=2$, $\eta_{dc}=0.6$:

| $\tau_p$ (s) | 0.3 | 0.65 | 1.0 | 2.0 | 4.0 |
|---|---|---|---|---|---|
| $Q_{\rm eng}$ | 1.20 | 1.71 | 2.26 | 4.67 | ignited |
| voltage | | 2.0 MV | 2.6 MV | 3.4 MV | 4 MV |

Without the barrier, $Q_{\rm eng}$ is 1.24 at 0.65 s, 2.67 at 2 s and 7.68 at 4 s, but 4 s needs $M=4.2$ and about 5.75 MV.

Radial energy loss, for $\tau_{\perp,E}=5$ / 2 / 1 s, lowers $Q_{\rm eng}$ from 1.71 to 1.62 / 1.51 / 1.36.

Midplane thermal $\beta$ [N] is 0.40 at 3 T, 0.23 at 4 T and 0.14 at 5 T. A 4 T midplane is preferred, and raises the voltage estimate by 4/3.

**Bottom line:** $Q_{\rm eng}\approx1.3$ to 1.8 at Astra's confinement time, and about 4.7 if $\tau_p=2$ s, all [N]. Lawson status at the baseline point: $n T\tau_E\approx2.6\times10^{21}$ keV s m⁻³ needed, against the CMFX inferred value of $1.9\times10^{17}$ [M]. That is a gap of $10^4$.

### Biggest risk
Three linked unknowns:
1. Whether a static ripple produces $\Delta X_p\sim2T$, about 30 keV, at reactor temperatures without stirring up end-cell instabilities. DCLC can relax mirror ions to gas-dynamic confinement within microseconds ([Tran et al. 2024](https://arxiv.org/abs/2412.04656)).
2. Holding 2 to 3 MV across the plasma without arcing at insulators. CMFX runs at under 0.1 MV [M].
3. Direct-converter efficiency for a rotating, broad-energy exhaust.

### First simulation
1. A 0-D MCTrans++-style model in Python, extending `c1_mirror.py`. Add $\Delta X_p(m,\delta B/B,\omega_{\rm rot}/\Omega_{ci})$ from the Rubin-Fisch formula, viscous heating and momentum confinement. Calibrate first against the CMFX numbers of 70 kV and $10^7$ n/s.
2. Then [Gkeyll](https://github.com/gkeyllorg/gkeyll) gyrokinetic or Vlasov end-cell runs with the 3-D ripple, checking for DCLC and the barrier magnitude.

### First bench test (garage, D-D only)
A small rotating mirror in a garage:
- 2 L plasma, 0.5 T copper coils at mirror ratio about 5, 10 to 20 kV on a central cathode, $n\approx5\times10^{18}$ m⁻³;
- interchangeable m=2/3/4 static ripple coils at each throat;
- gridded retarding-field energy analyzers and Faraday cups on the end walls, plus a He-3 neutron counter.

Primary observable: end-loss current and its energy spectrum with the ripple coils on and off, at fixed drive voltage and power. The pass criterion is a 2-times drop in end-loss flux at equal $P_{\rm in}$ [N].

Expected D-D neutron rates [X]:

| $T$ (keV) | 0.3 | 0.5 | 1 |
|---|---|---|---|
| neutrons/s | $5\times10^2$ | $3\times10^4$ | $2.5\times10^6$ |

Neutrons are a secondary signal.

Cost about **CAD 95k** [N]:

| Item | CAD |
|---|---|
| vacuum chamber and pumps | 15k |
| coils and power supply | 20k |
| 20 kV, 2 A HV supply | 10k |
| cathode and insulators | 5k |
| ripple coils | 5k |
| analyzers and cups | 5k |
| neutron detectors | 18k |
| DAQ | 5k |
| shielding and radiation survey | 10k |

Before first D-D operation, check the radiation-device licensing that applies to neutron production in Canada.

---

## 4. Concept B: Ash-breathing quasi-isodynamic stellarator

**One line.** A D-T QI stellarator that alternates between an inward-pinch fuelling state (SQuID-τ-like) and a brief electron-root exhaust state. Helium ash is pumped out without paying for the exhaust state continuously.

### Mechanism
- **Accumulation phase** (about 4 s): turbulent inward particle pinch keeps peaked density ([SQuID-τ, 2025](https://arxiv.org/abs/2507.19319)), but it also traps helium, so $\rho=\tau_{He}^*/\tau_E$ is high.
- **Exhaust phase** (about 1 s): ECRH plus trim coils push the core into the electron root. The positive $E_r$ expels impurities and helium ([electron-root optimisation, JPP 2025](https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/electron-root-optimisation-for-stellarator-reactor-designs/561E095AE771C1582252347106823968)), so $\rho\to1$.
- The cycle-averaged helium fraction falls while energy confinement mostly stays in the good state.
- Ash dilution is modelled with the standard $f_{He}=S\,\rho\,\tau_E/n_e$ ([Reiter, Wolf & Kever NF 30 2141 (1990)](https://api.crossref.org/works/10.1088/0029-5515/30/10/012) define the $\rho$ criterion).

### Fuel
D-T. There is no garage version, because the mechanism needs a stellarator.

### Prior art and what is new
- **Prior art:** SQuID-τ (inward pinch); electron-root optimisation (exhaust); Reiter et al. (the $\rho\lesssim10$ to 15 burn requirement); W7-X-class QI devices; [SIMSOPT](https://github.com/hiddenSymmetries/simsopt).
- **New here:**
  1. Treating the two regimes as phases of a limit cycle and optimising the cycle-integrated balance.
  2. The quantitative finding that breathing only pays when the static state has $\rho\gtrsim10$ and the exhaust state keeps $\ge70\%$ of the energy confinement [N]. This turns Astra's vague "cycle-integrated selectivity" into two measurable numbers.

### Power balance (Python: `c2_stell.py`, `c2b.py`)

Plant point [N]:
- $\beta=5\%$ at $B=6$ T, so $p=7.2\times10^5$ Pa and clean $n_e=1.49\times10^{20}$;
- $T=15$ keV, $V=80$ m³, $\tau_{\rm tr}=1$ s (Astra's value), $f_\alpha=0.95$;
- $\eta_h=0.6$, other loads 20 MW, synchrotron 5 MW, impurity radiation 3 MW.

Pressure is held fixed while helium dilutes the fuel. $Z_{\rm eff}=1+2f_{He}$.

Clean plasma: $P_f=343$ MW, $P_h=32.5$ MW, **$Q_{\rm eng}=2.13$**, against Astra's 5.98 at $\beta=9.7\%$.

Steady ash, by $\rho$:

| $\rho=\tau_{He}^*/\tau_E$ | 1 | 3 | 5 | 7 | 10 | 15 | 20 |
|---|---|---|---|---|---|---|---|
| $f_{He}$ | 0.009 | 0.025 | 0.039 | 0.052 | 0.069 | 0.093 | 0.113 |
| $P_f$ (MW) | 334 | 318 | 303 | 291 | 274 | 250 | 231 |
| $Q_{\rm eng}$ | 2.01 | 1.81 | 1.65 | 1.53 | 1.38 | 1.20 | 1.07 |

$Q_{\rm eng}=1$ at $\rho=23.8$, and $Q_{\rm eng}=1.5$ at $\rho=7.5$.

Sensitivity at $\rho=5$:
- Field: $B=7$ T gives $Q_{\rm eng}=3.40$ ($P_f=540$ MW); $B=8$ T gives 11.9, near ignition.
- Transport time at $B=6$ T:

| $\tau_{\rm tr}$ (s) | 0.5 | 0.7 | 1.0 | 1.5 |
|---|---|---|---|---|
| $Q_{\rm eng}$ | 0.83 | 1.12 | 1.65 | 2.90 |

Breathing cycle, time-integrated ODE: exhaust phase $\rho_2=1$, energy confinement times $k_E$ during exhaust, $t_1/t_2=4/1$ s, plus 5 MW switching power.

| Static $\rho$ | Static $Q_{\rm eng}$ | Breathing, $k_E=1$ | $k_E=0.7$ | $k_E=0.5$ |
|---|---|---|---|---|
| 5 | 1.65 | 1.71 | 1.56 | 1.39 |
| 10 | 1.38 | 1.65 | 1.52 | 1.37 |
| 15 | 1.20 | 1.62 | 1.50 | 1.36 |

A 2/0.5 s cycle is slightly better and 8/1 s is worse.

**Bottom line:** $Q_{\rm eng}\approx1.5$ to 1.7 at 6 T, and 3 to 4 at 7 T [N]. Breathing adds +0.3 to +0.4 only for strongly ash-trapping configurations. The $B$ and $\tau_{\rm tr}$ levers matter more than the ash trick.

### Biggest risk
The exhaust phase degrades energy confinement. With $k_E<0.7$, breathing loses to a static compromise.

The second risk is that $\tau_{\rm tr}=1$ s at 80 m³ and 6 T is itself an assumption [N]. The whole ledger rests on it (0.7 s gives 1.12).

### First simulation
1. A 0-D species-resolved ODE: the one in `c2_stell.py`, extended with a fuel-density ODE and power-dependent $\tau_E$.
2. A SIMSOPT QI configuration whose neoclassical $E_r$ root can be switched by trim-coil and ECRH changes.
3. Neoclassical helium and D/T fluxes in both roots, then a 1-D transport code (TORAX-like, stellarator-adapted) to get $k_E$ and the switching transients.

### First bench test
Not garage-scale. Run a helium-tracer modulation campaign on an existing stellarator through a collaboration:
- puff He, switch between ion-root and electron-root ECRH every 0.3 to 1 s;
- measure $\tau_{He}^*$ by charge-exchange spectroscopy and $\tau_E$ by diamagnetic loop in each phase.

Pass criterion: $\tau_{He}^*$ falls by at least 3 times while $\tau_E$ stays at $\ge0.7$ of its ion-root value.

Cost about **CAD 150k** [N]: a gas valve and fast spectroscopy channel, travel, and 0.5 FTE-year of analysis. Machine time comes through collaboration.

---

## 5. Concept C: Sheared-flow Z-pinch with inductive recovery and enthalpy return

**One line.** A sheared-flow-stabilised (SFS) D-T Z-pinch whose two hidden energy sinks, the circuit's magnetic energy and the axial enthalpy outflow, are both recycled.

### Mechanism
- An SFS pinch (FuZE lineage) is a flow-through column held by Bennett equilibrium: $\mu_0I^2/8\pi=N(T_e+T_i)$.
- **Inductive recovery:** at the end of each pulse, an opening switch and diode path commutate the pinch current back into the storage bank instead of dumping it in the plasma and electrodes. The recovered fraction is $\eta_L$.
- **Enthalpy return:** the axial outflow, which leaves on the sound-transit time, is decelerated in a magnetic nozzle region and re-injected as part of the next column's inflow, or its energy is returned to the plasma. $\varepsilon$ is the fraction of advected energy returned.

### Fuel
- Reactor: D-T.
- Bench: D-D only.

### Prior art and what is new
- **Prior art:**
  - SFS pinch gain scaling: Shumlak, Meier & Levitt, FST 2024 ([ANS](https://wx1.ans.org/pubs/journals/fst/a_54919)). It includes the flow-drive cost and states that ignition does not occur because the flow is externally driven.
  - FuZE electron temperature 1 to 3 keV by Thomson scattering ([Levitt et al. PRL 2024](https://www.p3ucsd.com/_files/ugd/94847e_49114259a4954a6393701e07ff3d4796.pdf)) [M].
  - Neutron production of about $10^7$ n/μs for about 2 μs at $n\sim10^{22}$ m⁻³ ([Datta, Meier & Shumlak 2024](https://arxiv.org/abs/2401.10366)) [M].
- **New here:**
  1. Putting $LI^2/2$ and the advective enthalpy explicitly into the $Q_{\rm eng}$ ledger.
  2. Showing that inductive energy is 4 times the plasma thermal energy at the reactor point and decides break-even.
  3. Proposing a recovery and return architecture with two measurable efficiencies, $\eta_L$ and $\varepsilon$, that a garage bench can measure.

### Power balance (Python: `c3_zpinch.py`, `c3b_eps.py`)

Reactor pulse (Astra's point): $n=10^{25}$ m⁻³, $T=15$ keV, $V=1$ cm³, $L=0.5$ m.

Derived values [N]:
- column radius $a=0.80$ mm, line density $N=2\times10^{19}$ m⁻¹;
- Bennett current $I=1.39$ MA, $B_\theta=348$ T.

Inductance, including a 50 nH feed:

| Return radius | 5 mm | 10 mm | 20 mm |
|---|---|---|---|
| $L$ | 234 nH | 303 nH | 372 nH |
| $LI^2/2$ | 0.22 MJ | 0.29 MJ | 0.36 MJ |

Per pulse (exact $\langle\sigma v\rangle$): $E_f=0.772$ MJ, $W=0.072$ MJ, bremsstrahlung 0.0083 MJ. Recirculating energy adds $(1-\eta_L)LI^2/2$ (0.29 MJ case), with Astra's $\eta_h=0.7$, 0.05 MJ flow work and 0.02 MJ auxiliaries.

With Astra's $\tau=40\ \mu$s and burn time 40 μs:

| $\eta_L$ | 0 | 0.5 | 0.8 | 0.9 |
|---|---|---|---|---|
| $Q_{\rm eng}$, $\varepsilon=0$ | 0.75 | 1.08 | 1.47 | 1.67 |
| $Q_{\rm eng}$, $\varepsilon=0.5$ | 0.81 | 1.23 | 1.78 | 2.10 |

Break-even needs $\eta_L\ge0.41$ at $\varepsilon=0$.

The axial sound transit is $L/c_s=0.46\ \mu$s ($c_s=1.08\times10^6$ m/s). At that $\tau$, $Q_{\rm eng}=0.33$ (with $\eta_L=0.8$).

Scan at $\eta_L=0.8$:

| $\tau$ (μs) | 2 | 5 | 10 | 20 | 40 |
|---|---|---|---|---|---|
| $\varepsilon=0$ | 0.42 | 0.59 | 0.81 | 1.12 | 1.47 |
| $\varepsilon=0.5$ | 0.54 | 0.81 | 1.12 | 1.47 | 1.78 |
| $\varepsilon=0.8$ | 0.81 | 1.23 | 1.58 | 1.86 | 2.06 |

Enthalpy return needed for $Q_{\rm eng}=1$ ($\eta_L=0.8$):

| $\tau$ (μs) | 0.46 | 1 | 2 | 5 |
|---|---|---|---|---|
| $\varepsilon$ needed | 0.97 | 0.94 | 0.87 | 0.68 |

**Bottom line** [N]:
- With good inductive recovery ($\eta_L\approx0.8$), break-even needs either an effective energy containment of about 15 μs, which is 30 times axial transit, or $\varepsilon\gtrsim0.7$ at 5 μs.
- Without recovery, the pinch cannot reach $Q_{\rm eng}=1$ at this point.

### Biggest risk
The effective energy containment time. The column is flow-through, so unless the flow is plugged or its enthalpy returned, $\tau\approx L/c_s\approx0.5\ \mu$s and nothing closes. Second risks are electrode erosion at MA currents and repetition rate, and opening-switch losses that cap $\eta_L$.

### First simulation
1. A 0-D circuit and plasma model: RLC bank, Bennett column, axial enthalpy outflow, nozzle return fraction, opening switch. Extend `c3_zpinch.py` into a time-dependent ODE.
2. Then 2-D axisymmetric two-fluid runs of the column plus nozzle in [Gkeyll](https://github.com/gkeyllorg/gkeyll), with [WarpX](https://github.com/BLAST-WarpX/warpx) for kinetic checks of the nozzle.

### First bench test (garage, D-D only)
A 30 to 50 kA coaxial SFS pinch:
- about 20 kJ, 20 kV capacitor bank, 0.3 m column;
- a second recovery capacitor on a diode or ignitron path;
- Rogowski coils and B-dot probes, plus a time-resolved bolometer and calorimeter in the end nozzle.

Measure:
1. $\eta_L$: energy returned to the recovery bank divided by the peak $LI^2/2$.
2. The fraction of exhaust enthalpy that reaches a downstream collector as directed flow, an upper bound on $\varepsilon$.
3. D-D neutrons, as a stability and temperature check.

Expected D-D neutrons per 5 μs pulse [X]:

| Density, radius, temperature | Bennett current | Neutrons/pulse |
|---|---|---|
| $10^{23}$ m⁻³, 1 mm, 0.5 keV | 32 kA | $2.8\times10^4$ |
| $10^{23}$ m⁻³, 1 mm, 1 keV | 45 kA | $2.3\times10^6$ |
| $3\times10^{22}$ m⁻³, 2 mm, 0.3 keV | 27 kA | $1.7\times10^2$ |

Pass criterion: $\eta_L\ge0.4$ measured on a plasma load.

Cost about **CAD 130k** [N]:

| Item | CAD |
|---|---|
| capacitor bank and switches | 40k |
| recovery bank and diodes | 15k |
| gun electrodes | 10k |
| vacuum | 15k |
| gas puff valves | 5k |
| current probes | 3k |
| interferometer | 20k |
| neutron detectors | 12k |
| safety | 10k |

---

## 6. Concepts not carried forward (killed or deferred by numbers)

- **#4 Nernst-jacket implosion** (`c4_nernst.py`). Astra's target has $\rho=41.5$ g/cc, $r=62\ \mu$m, $\rho R=0.258$ g/cm² and full-burn energy 14.1 MJ.
  - Burn-up is 4.1%, so $E_f\approx0.58$ MJ [N], against Astra's 1.90 MJ. Astra's 100 ps constant-density burn implies 13.7% depletion.
  - Disassembly takes 14 to 58 ps.
  - With Astra's 15% driver efficiency, $Q_{\rm eng}<1$. The jacket idea may still matter for MagLIF-class targets, but it is not a reactor concept at this $\rho R$.
- **#6 Dipole ash annulus** (`c3_dipole.py`). With exact $\langle\sigma v\rangle$, Astra's point gives $Q_{\rm eng}=4.29$ with no ash, but that assumes $\tau_{\rm tr}=0.65$ s and $\beta=0.40$ at 3 T [N], both unsupported. With the inward pinch, $Q_{\rm eng}$ by ash $\rho$ [N]:

  | $\rho$ | 5 | 10 | 20 | 40 |
  |---|---|---|---|---|
  | $Q_{\rm eng}$ | 2.59 | 1.93 | 1.34 | 0.91 |

  An energy-gated alpha exhaust at $E_x$ costs about $\dot N_{He}E_x/0.5$ in RF power ($\dot N_{He}=1.7\times10^{20}$ s⁻¹), which gives 5.5 MW at 100 keV and 28 MW at 500 keV. Fuel ions with the same $E/q$ are rare: tail fraction $8\times10^{-2}$ at 100 keV and $3\times10^{-7}$ at 500 keV. So $Q_{\rm eng}\approx2$ to 3 if the drift-resonant gate works. This is interesting but scored below C because no garage-scale test of the gate exists and the internal coil's neutron survival is open ([Simpson et al. 2026](https://arxiv.org/abs/2602.20564)). It is deferred to round 2.
- **#5 FRC doublet**, $Q_{\rm eng}$ 1.22 as stated. Tilt instability under compression is unresolved ([Ma et al. 2025](https://arxiv.org/abs/2506.20443)). It also carries the same unbooked compression-circuit energy as #3.
- **#7 Burn relay.** Compression energy dominates. Burn propagation is hindered by magnetization ([Appelbe et al. 2025](https://arxiv.org/abs/2410.02063)).
- **#8 D-D product mirror.** Synchrotron escape must be under 0.08% (Astra's own number) and $\tau_{\rm tr}=40$ s is unsupported. Killed.

---

## 7. Sources (all opened during this work)

- Rubin & Fisch 2025, static-field ponderomotive barriers in rotating mirrors: https://arxiv.org/abs/2502.02008
- Tran et al. 2024, DCLC in WHAM-like mirror: https://arxiv.org/abs/2412.04656
- Rosen et al. 2026, Gkeyll HTS mirror: https://arxiv.org/abs/2604.11684
- Schwartz et al., MCTrans++, JPP 90 905900217 (2024): https://arxiv.org/html/2304.01496v3
- Ball et al., CMFX fusion yield, NF 66 016010 (2025): https://arxiv.org/abs/2505.23047
- Mackie et al. 2026, CMFX interpretive modeling: https://arxiv.org/abs/2603.10134
- WHAM first results, APS DPP 2024 ZI03.1: https://meetings-archive.aps.org/dpp/2024/zi03/1/
- Direct energy conversion (TMX 48%, venetian blind limits): https://en.wikipedia.org/wiki/Direct_energy_conversion
- SQuID-τ 2025: https://arxiv.org/abs/2507.19319
- Electron-root optimisation, JPP 2025: https://www.cambridge.org/core/journals/journal-of-plasma-physics/article/electron-root-optimisation-for-stellarator-reactor-designs/561E095AE771C1582252347106823968
- Reiter, Wolf & Kever, NF 30 2141 (1990), metadata: https://api.crossref.org/works/10.1088/0029-5515/30/10/012
- Shumlak, Meier & Levitt, FST 2024: https://wx1.ans.org/pubs/journals/fst/a_54919
- Levitt et al., PRL 132 155101 (2024): https://www.p3ucsd.com/_files/ugd/94847e_49114259a4954a6393701e07ff3d4796.pdf
- Datta, Meier & Shumlak 2024 (FuZE neutrons): https://arxiv.org/abs/2401.10366
- Wurzel & Hsu 2025, Lawson update: https://arxiv.org/abs/2505.03834
- Rider 1997: https://doi.org/10.1063/1.872556
- Simpson et al. 2026, D-T dipole: https://arxiv.org/abs/2602.20564
- Ochs, Kolmes & Fisch 2025: https://doi.org/10.1063/5.0266369
- RT-1 inward transport, NF 2026: https://iopscience.iop.org/article/10.1088/1741-4326/ae855d/meta
- Belova et al. 2025: https://arxiv.org/abs/2501.03425
- Ma et al. 2025: https://arxiv.org/abs/2506.20443
- Chen et al. 2025, nonlocal transport: https://arxiv.org/abs/2508.17309
- Chen et al. HPLPB 2024: https://www.cpsjournals.cn/article/doi/10.11884/HPLPB202436.240106
- Appelbe et al. 2025, magnetized burn propagation: https://arxiv.org/abs/2410.02063
- Kinetic burn, Frontiers 2024: https://www.frontiersin.org/journals/physics/articles/10.3389/fphy.2024.1440037/full
- APS DPP 2024 PO09.3: https://meetings-archive.aps.org/dpp/2024/po09/3/
- GA-A24527: https://fusion.gat.com/pubs-ext/AnnSemiannETC/A24527.pdf
- Delgado-Aparicio et al. PRL 2026: https://doi.org/10.1103/mmc9-nzfx
- Bosch & Hale 1992: https://iopscience.iop.org/article/10.1088/0029-5515/32/4/I07
- cfspopcon fusion_data: https://cfspopcon.readthedocs.io/en/stable/_modules/cfspopcon/formulas/fusion_power/fusion_data.html
- NRL Plasma Formulary 2023: https://homepage.physics.uiowa.edu/~ghowes/teach/phys4731/resources/NRL_Plasma_Formulary_2023.pdf
- Codes: https://github.com/gkeyllorg/gkeyll , https://github.com/hiddenSymmetries/simsopt , https://github.com/BLAST-WarpX/warpx , https://github.com/openmc-dev/openmc
