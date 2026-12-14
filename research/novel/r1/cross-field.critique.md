# Critique of `cross-field.md` (lens `cross-field`, round 1)

Critic key: `cross-field-critic`. Scripts and outputs are in `$TMPDIR/a8917-nov-cross-field-critic/`:
- `scripts/k1_esrcd.py` and `scripts/k1b.py` for ESR-CD, output in `k1_out.txt`;
- `scripts/k2_cchi.py` for CCHI, output in `k2_out.txt`;
- `scripts/k3_mrw.py` for MRW, output in `k3_out.txt`.

Downloaded sources are in `dl/`.

Tags:
- **[M]** a measured or published number, from a source I opened (URL given).
- **[X]** an extrapolation from published numbers.
- **[N]** a new number from my own scripts.

Limitation: the shared web-search budget was used up before this review started. I could open URLs directly (WebFetch, curl) but could not run new searches. So I opened every source the proposal cites, plus a few direct URLs, but I could not run independent prior-art searches. Every "I found no prior proposal" claim in the proposal is therefore **unverified by me**, not confirmed.

## Summary

| Concept | Verdict | Decisive number |
|---|---|---|
| C1 ESR-CD (storage-ring runaway current drive) | **killed** as the reactor's main current drive | The injected electrons never leave the edge. Over a full slowing life their orbit centre moves at most $\Delta\approx7$ mm at 5 MeV and 26 mm at 20 MeV [N]. Deposited in a 7 mm shell, the 2.9 MA is $j\approx39$ MA/m², which is 37× the mean $\langle j\rangle=1.06$ MA/m² [N]. Radial diffusion does not fix this. Half the slowing life is kept only if $D\le10^{-3}$ m²/s, and the current then stays within ~17 mm of the LCFS. At $D=0.01$-1 m²/s only 19-2% is kept, so $\gamma_{eff}$ = 0.25-0.03, below LHCD [N]. The ideal $\gamma_{CD}=1.84$ is correct [N], but no profile can use it. |
| C2 CCHI (compressive-cascade hot-ion drive) | **killed** | **(1)** At the proposal's own best point ($\tau_{Ei}=10$ s, $Q=1.84$) its own formula gives $Q_{eng}=0.4\times2.84\times0.85=0.97<1$ [N]. I reproduce the $Q$ table to 3% [N]. **(2)** Turbulence that heats at 0.24 MW/m³ with injection scale $\ell\ge\rho_i$ (27 mm) mixes heat with $\chi\approx24$-78 m²/s. That gives $\tau_E\sim3$-10 ms, against the 10 s assumed [N]. $\chi$ falls to the needed 0.025 m²/s only for $\ell\approx0.07$-0.16 mm, which is $0.002$-$0.006\,\rho_i$. That is below $\rho_e$, where the cited partition law does not apply. |
| C3 MRW (metasurface ratchet wall) | **survives** (as a known-variant current-drive aid, not a route to $Q_{eng}>1$) | The proposal's formula $I\propto A\,R_w P_{syn}/(1-R_w)$ breaks passivity. $A$ cannot exceed $\delta\sigma_{max}=2(1-R_w)$ = 0.04 at $R_w$=0.98 [N], and the formula's $I$ diverges as $R_w\to1$, where the second law says the drive must vanish. The correct bound is directed power $\lesssim P_{net}$ (generously $2P_{net}$). The proposal's $P_{syn}$ also uses $B^{1.5}$ where the Trubnikov form is $B^{2.5}$, so $P_{net}$ is too small by 10×. Corrected, at 60 keV, 10 T, $R_w$=0.98: $P_{net}$=149 MW, $I\le$11-22 MA, and about 5.6 MA at $\delta\sigma/(1-\sigma_0)=0.5$ [N]. That same 149 MW of synchrotron loss, plus 47 MW of bremsstrahlung, against 145-303 MW of D-He3 fusion, holds the host at $Q\approx$0.2-1.2 for $\tau_E$=1-3 s [N]. |

---

## C1. Electron storage-ring current drive (ESR-CD)

### What is right
- **$E_c$.** The Connor-Hastie field on the cited page is $E_c=e^3n_e\ln\Lambda/(4\pi\varepsilon_0^2m_ec^2)$ [M] (https://en.wikipedia.org/wiki/Runaway_electrons). I get $E_c$ = 0.0867, 0.1127 and 0.1734 V/m at $n_e$ = 1.0, 1.3 and 2.0 $\times10^{20}$ [N]. These match the proposal.
- **Ideal efficiency.** Ideal $I/P=1/(2\pi RE_c)$ = 0.428 A/W. In the proposal's units this is $\gamma_{CD}=n_{20}RI/P=1/(2\pi E_c/n_{20})$ = 1.84, which does not depend on $R$, $T$ or energy [N]. This is the ultra-relativistic limit of current drive by a particle that slows on drag. The number is right. The efficiency is not where the concept fails.
- **Other checked numbers:**
  - slowing time at 5 MeV: 0.148 s [N];
  - orbit shift: $\Delta$ = 7.0 mm at 5 MeV and 26 mm at 20 MeV ($q$=3.5) [N];
  - drag drift: $d\Delta/dt$ = 42.9 mm/s [N];
  - ARC: $R$=3.3 m, $B$=9.2 T, $f_{BS}\approx63\%$, 25 MW LHCD, 13.6 MW ICRF [M] (https://arxiv.org/abs/1409.3540).
- **Threshold fields.** Aleynikov and Breizman give two threshold fields, a lower one to sustain an existing runaway population and a higher one for avalanche onset [M] (https://link.aps.org/accepted/10.1103/PhysRevLett.114.155001). At $E=0$ the proposal's "no avalanche" claim follows.

### Decisive problem: the current is deposited at the LCFS and nowhere else
Liouville is not the deepest problem; the proposal already treats it as its biggest risk. The deeper problem is where a trapped electron ends up.

**No transport.** A passing electron's drift surface lies within $\Delta=qp/(eB)$ of the flux surface it was born on. As it slows, $\Delta$ shrinks to zero. The total inward motion over its life is therefore the drag drift times $\tau_s$, which is 6.3 mm [N]. That equals $\Delta(W_0)$, not more. The injection surface itself must be the boundary of the closed surfaces: any material septum inside the LCFS becomes a limiter and defines a new LCFS.

I estimate the parallel heat flux at that boundary as follows [N]:
- half of an assumed $P_{sep}$ of 100 MW flows to the outboard side;
- $\lambda_q$ = 0.4-1 mm;
- $B_p/B$ = 0.93 T / 6.9 T at the outboard midplane.

That gives $q_\parallel\approx$13-33 GW/m² [N]. A septum blade or a bump coil "within a septum thickness" of the LCFS sits in that flux.

Result: the whole non-inductive current of 2.9 MA [N, from $(1-0.63)\times7.8$ MA] lies in a shell 7 mm (5 MeV) to 26 mm (20 MeV) thick on a perimeter of 10.5 m. That is $j$ = 39 MA/m² (7 mm) or 10.6 MA/m² (26 mm), against a mean of 1.06 MA/m² [N]. A current sheet of 37% of $I_p$ at the edge is a strong drive for peeling and external kink modes. It is also the opposite of the profile the non-inductive fraction must supply, which in ARC is the off-axis part the bootstrap current misses.

**With transport.** I modelled the electrons with a 1-D random walk in minor radius:
- an absorbing wall at the LCFS, since an MeV electron that crosses it reaches the wall in microseconds;
- a reflecting axis at $L=a$;
- birth at $x_0$ = 7 mm.

The fraction of the slowing life kept, $\frac{1}{\tau_s}\int_0^{\tau_s}S(t)\,dt$, from `k1b.py` and `k1_esrcd.py` [N]:

| $D$ (m²/s) | fraction of life kept | rms spread in $\tau_s$ | effective $\gamma_{CD}$ | beam power for 2.9 MA |
|---|---|---|---|---|
| $10^{-4}$ | 0.92 | 5 mm | 1.2 | 10 MW |
| $10^{-3}$ | 0.50 | 17 mm | 0.66 | 19 MW |
| $10^{-2}$ | 0.19 | 54 mm | 0.25 | 49 MW |
| 0.1 | 0.063 | 0.17 m | 0.08 | 147 MW |
| 1.0 | 0.020 | 0.54 m | 0.03 | 457 MW |

The geometry allows two outcomes and both fail:
- $D$ is small, the current is kept, and it stays at the edge;
- $D$ is large enough to spread the current, and most electrons are lost within a few ms.

The gambler's-ruin chance of reaching 0.3 m depth before exit is $x_0/0.3\approx2\%$ [N]. Runaway diffusion in the stochastic edge of a real H-mode is not small. I did not open a measured value, so I leave $D$ as the scan above.

### Second problems
- **Local runaway density.** The proposal's $n_{RE}/n_e=6\times10^{-5}$ averages over the whole plasma volume. In the 7 mm shell, $n_{RE}=8.2\times10^{17}$ m⁻³, so $n_{RE}/n_e$ = 0.006 at $1.3\times10^{20}$ and 0.016-0.027 at separatrix densities of 0.5 and $0.3\times10^{20}$ [N]. That is 100-450× above the proposal's figure. Kinetic (whistler / anomalous Doppler) instabilities are then likely, not a second-order risk.
- **Disruptions.** With 2.9 MA already relativistic, every disruption starts with a full-size runaway seed. Coupled magnetic energy $\tfrac12L_pI_p^2$ = 196 MJ with $L_p$ = 6.4 µH [N].
- **Pulsed source.** The stacking cycle needs 88-440 A peak at a 4e-3 duty factor (proposal's numbers, which I checked). A CW Rhodotron cannot supply this. The proposal says so but still uses the CW Rhodotron efficiency.
- **Bump timing.** The edge bump must reverse in ≪49 µs through or inside the first wall. A blanket and vessel shell carry eddy currents with ms time constants, so the bump coil would have to be in-vessel, in the SOL heat flux above.

### Efficiency and $Q_{eng}$, redone
- **Source wall-plug efficiency.** The 0.55 is not supported.
  - In [S6] the 60-70% is RF-to-beam with cavity wall loss counted once: the TT-1000 has about 600 kW of beam against about 400 kW of wall loss. The same paper puts the TT300-HE electrical efficiency, including 50%-efficient RF generators, near 12%, and linacs at 15-20% [M] (https://arxiv.org/pdf/1911.06887).
  - Wall-plug for the TT-1000 is then about 0.6×0.5 = 0.30 [X].
  - The TT200 paper reports "an efficiency of 40 % is attained at full beam power" [M] (https://proceedings.jacow.org/e94/PDF/EPAC1994_0527.PDF).
  - I use 0.30-0.40.
- **Unequal comparison.** The proposal's plant model uses ICRF at 0.4 in the baseline but at 0.6 in the ESR case, which adds about 0.24 to the ESR $Q_{eng}$.
- **Recomputed with the proposal's model** ($P_{gross}$ = 242 MWe, same fixed loads) [N]:
  - baseline: 1.81 (reproduced);
  - ESR at 0.55 with ICRF at 0.6 (as proposed): 3.16;
  - ESR at 0.40 with ICRF at 0.4: **2.56**;
  - ESR at 0.30 with ICRF at 0.4: 2.37.
- **With the fraction of life kept** ($\eta_{wp}$=0.40): 0.5 gives 2.06; 0.2 gives 1.29; 0.1 gives 0.80; 0.05 gives 0.45 [N].
- **Ceiling.** About 2.6 on an ARC host only if every electron is kept for its whole life, and that is exactly the case where the current is an edge sheet.

### Prior art
The 1983 source the proposal cites, Bailey, Creedon, Ecker and Helava, is titled "Intense relativistic electron beam injector system for **tokamak current drive**" (50-100 kA, 0.1-1 MeV) [M] (https://www.osti.gov/biblio/5574835). It is current-drive prior art, not only start-up. The proposal's new elements are CW operation, stacking logic and deliberate synchrotron pitch damping. That makes it a **known-variant**.

### Verdict C1: **killed** (as reactor current drive)
The efficiency is real, but the electrons cannot be placed where current is needed. Kept electrons form an edge current sheet; spread electrons are lost.

The next step, if anyone keeps it, is not the bench test. It is a full-orbit calculation in an ARC equilibrium with a realistic edge magnetic-fluctuation level, giving the deposition profile $j(\rho)$ and the fraction of life kept.

The verdict would change if that calculation, or any mechanism, put more than 50% of the injected electron-lifetime inside $\rho<0.8$.

---

## C2. Compressive-cascade hot-ion drive (CCHI)

### Checks that pass
- **Partition fit.** Kawazura et al. 2019 give $Q_i/Q_e=35/[1+(\beta_i/15)^{-1.4}e^{-0.1T_e/T_i}]$ from Alfvénic-only driving. The setup is nearly collisionless, a uniform-mean-field slab box, with a Langevin antenna driving an external parallel current [M] (https://ar5iv.labs.arxiv.org/html/1807.07702). I evaluate 0.035, 0.852 and 13.48 at $\beta_i$ = 0.1, 1 and 10 [N], matching the proposal.
- **Compressive driving.** The PRX 2020 statements quoted in the proposal are accurate [M] (https://arxiv.org/abs/2004.04922v1).
- **TCV control.** The RL controller drives 19 TCV coils at a 10 kHz control rate [M] (https://pmc.ncbi.nlm.nih.gov/articles/PMC8850200). That is a shape-control rate. It is not evidence for broadband 10-100 kHz power drive.
- **Independent D-He3 0-D** (`k2_cchi.py`). I used Bosch-Hale D-He3 coefficients recalled from memory (not opened), a Stix split of fusion-product heating, NRL equipartition, and relativistic bremsstrahlung. At $T_i$=70 keV, $n_e=10^{20}$ and $\tau_{Ee}=\tau_{Ei}/3$:
  - $\tau_{Ei}$ = 10 s gives $Q$ = 1.23 at $h_i$=0.3 and 1.80 at $h_i$=0.97, against the proposal's 1.26 and 1.84;
  - $\tau_{Ei}$ = 3 s gives 0.26-0.41 [N].

  The model reproduces the proposal's table.

### Decisive problem 1: the proposal's own numbers give $Q_{eng}<1$
The $Q_{eng}$ table uses $Q$ = 3, 5 and 10. The physics table never gets above $Q$ = 1.84, and that needs $n\tau_{Ei}=10^{21}$ m⁻³ s for the ions. Putting the proposal's own best point into its formula $Q_{eng}=\eta_{th}(Q+1)\eta_{aux}$:
- CCHI ($h_i$=0.97) with $\eta_{aux}$=0.85: $Q_{eng}$ = **0.97**;
- CCHI with the RF-class $\eta$ = 0.6: 0.68;
- NBI at $h_i$=0.3: 0.32 [N].

The headline "3.5×" is a ratio of two sub-unity numbers; at the computed points it is 3.0. To reach $Q_{eng}$=1 needs $Q$ = 1.94, 3.17 or 6.14 at $\eta_{aux}$ = 0.85, 0.6 or 0.35 [N].

### Decisive problem 2: turbulence that heats also transports, by about 3 orders of magnitude here
The proposal names this as a risk. A scaling check shows it decides the outcome.

For a cascade with outer velocity $\delta u$ at injection scale $\ell$:
- heating rate $\varepsilon\simeq\rho\,\delta u^3/\ell$;
- mixing-length diffusivity $\chi\simeq\delta u\,\ell$.

Plasma at $\beta$=1 with the proposal's D-He3 numbers [N]:
- $p$ = 1.56 MPa, $B$ = 1.98 T, $\rho$ = 2.78e-7 kg/m³;
- $\rho_i$(D, 70 keV) = 27 mm, $\rho_e$(51 keV) = 0.38 mm.

The heating needed to hold $W$ = 2.35 MJ/m³ for 10 s is 0.24 MW/m³ [N]. Results:
- **All heating via the cascade at $\ell=\rho_i$:** $\delta u$ = 2.9 km/s, $\chi$ = 78 m²/s, $\tau_E\sim a^2/4\chi$ = 3 ms [N].
- **Only 3% Alfvénic, 97% compressive** (the $Q_i/Q_e\approx32$ setting): $\chi$ = 24 m²/s and $\tau_E$ ~ 10 ms.

I assume the compressive part is mixed passively by the Alfvénic part, as in reduced-MHD cascade theory. That is from theory; I opened no source for it. Slow modes alone do not cascade, and in [S9] the law $Q_i/Q_e\simeq P_{compr}/P_{AW}$ needs both channels.

Required scale: for $\chi$ = 0.025 m²/s ($\tau_E$ = 10 s at $a$ = 1 m), $\ell$ = 0.065 mm (all Alfvénic) or 0.16 mm (3% Alfvénic). That is 0.002-0.006 $\rho_i$, below $\rho_e$ [N]. The Kawazura result is that the split is set at injection scales above $\rho_i$. Injecting below $\rho_e$ is outside its premise.

The 1000× gap between 10 ms and 10 s is too large for any $O(1)$ factor in the mixing-length estimate to close.

### Engineering checks
- **Fast wave.** At 10-100 kHz in this plasma ($v_A$ = 3.35e6 m/s) the fast-wave wavelength is 34-335 m [N]. Coil fields are therefore quasi-static, device-scale compressions; that is magnetic pumping, not a broadband slow-mode spectrum.
- **TTMP resonance.** The transit-time resonance parameter is $\zeta=\omega/(k_\parallel v_{ti})$ = 0.009-0.09 at $k_\parallel$ = 2.7 m⁻¹ [N], far below the $\zeta\sim1$ needed for strong ion TTMP. Most coil power circulates reactively, so the 0.85 coupling efficiency [N in the proposal] has no support.
- **Skin depth.** 316 stainless at 10-100 kHz: 4.3-1.4 mm [N]. The coils have to be in-vessel.

### Prior art
Magnetic pumping, TTMP, and compressional heating are all old, as the proposal states. What is new is the injection-scale partition law as a design rule plus RL closed-loop control. That makes it a **new-combination**, but the physics it borrows does not hold where it would be used.

### Bench test
Bench work in H or D with no fusion is compatible with the D-D-only garage rule. At $\beta_i\sim10^{-4}$ it cannot test the reactor claim, as the proposal admits.

### Verdict C2: **killed**
Two independent points kill it:
- its own best $Q$ point gives $Q_{eng}<1$;
- the turbulence that does the heating sets $\tau_E$ near 10 ms against the 10 s assumed.

The verdict would change if a bounded gyrokinetic simulation (Gkeyll-class) showed ion-selective turbulent heating with heat flux below about 1% of the injected power at $\ell\gtrsim\rho_i$. The proposal's own first simulation should measure exactly this: heating against transport, not only $Q_i/Q_e$.

---

## C3. Metasurface ratchet wall (MRW)

### Source checks
- **Dawson-Kaw.** Dawson and Kaw (1982) describe the one-way-reflecting, absorbing fish-scale wall sustaining current at 30-50 keV [M] (https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.48.1730). The proposal cites it correctly.
- **Fidone et al.** Fidone, Giruzzi and Granata (2001) state that the radiation loss depends on the direction-averaged reflection coefficient $\sigma_0$ and that passive current drive depends on $\delta\sigma/(1-\sigma_0)$ [M] (https://www.ans.org/pubs/journals/fst/article-149/). The abstract gives no feasible values for either.
- **Hagen-Rubens.** I reproduce the proposal's numbers: Cu 0.9973 and W(300 K) 0.9950 at 1 THz, and W at about 800 K: 0.990 at 1 THz and 0.983 at 3 THz [N]. The relation itself is at https://en.wikipedia.org/wiki/Hagen%E2%80%93Rubens_relation [M].

### Problem 1: the drive formula breaks passivity and diverges
The proposal's formula is $I\approx(\gamma/n_{20}R)\,A\,R_w\,P_{syn}/(1-R_w)$ with $P_{syn}\propto(1-R_w)^{1/2}$. So $I\propto(1-R_w)^{-1/2}\to\infty$ as $R_w\to1$, at fixed $A$. Two reasons this cannot hold:
- **Passivity.** The reflectivity in each direction is at most 1, so $\delta\sigma=\sigma_+-\sigma_-\le2(1-\sigma_0)$: 0.04 at $R_w$ = 0.98 and 0.02 at 0.99 [N]. The proposal's $A$ = 0.05-0.1 at those $R_w$ breaks this.
- **Second law.** A lossless reciprocal wall in a cavity filled with near-isotropic radiation gives no net momentum bias. The drive must vanish as $R_w\to1$, not diverge. The proposal itself notes the heat-engine limit in its risks.

The correct bound is that the directed net power is at most the net escaping power. With Fidone's parameter: $P_{dir}\approx\tfrac12[\delta\sigma/(1-\sigma_0)]P_{net}\le P_{net}$. Even a generous count gives $P_{dir}\le2P_{net}$.

### Problem 2: the synchrotron formula has the wrong $B$ exponent
The proposer's script and text use $P_{syn}\propto B^{1.5}$, attributed to [S10] eq. 30 (https://arxiv.org/pdf/2201.12818). The extracted PDF glyph for the $B$ exponent is garbled. The rest of the formula is the Trubnikov form, $n^{0.5}T^{2.5}(1-R)^{0.5}a^{-0.5}$.

Dimensional consistency fixes the $B$ exponent. Optically thick emission up to harmonic $s_*\propto T^{1/2}p_a^{1/6}$, with $p_a\propto na/B$, gives:

$$P/V\propto T(s_*\omega_{ce})^3/a\propto n^{0.5}T^{2.5}B^{2.5}a^{-0.5}$$

Only $B^{2.5}$ goes with the other exponents [N]. With the correct exponent, $P_{net}$ at $B$=10 T is 10× larger than the proposal's.

### Corrected numbers (`k3_mrw.py`)
The machine is the proposal's: $R$=4, $a$=1.3, $\kappa$=1.8, $B$=10 T, $n_{20}$=1.5, $V$=240 m³, $\gamma$=0.45, so $\gamma/(n_{20}R)$ = 0.075 MA/MW [N].

| $T_e$, $R_w$ | $P_{net}$, $B^{1.5}$ (proposal) | $P_{net}$, $B^{2.5}$ | proposal $I$ ($A$=0.1, $B^{1.5}$) | bound $P_{dir}\le P_{net}$ | generous $2P_{net}$ | $\delta\sigma/(1-\sigma_0)$=0.5 |
|---|---|---|---|---|---|---|
| 40 keV, 0.98 | 5.0 MW | 49.9 MW | 1.8 MA | 3.7 MA | 7.5 MA | 1.9 MA |
| 60 keV, 0.98 | 14.9 | 148.8 | 5.5 | 11.2 | 22.3 | 5.6 |
| 60 keV, 0.99 | 10.5 | 105.2 | 7.8 | 7.9 | 15.8 | 3.9 |
| 60 keV, 0.999 | 3.3 | 33.3 | 24.9 | 2.5 | 5.0 | 1.25 |

All values [N]. The proposal reached its headline 5-8 MA by two errors in opposite directions: a formula that inflates the drive, and a $B$ exponent that shrinks $P_{syn}$. The corrected bound is still MA-level. The trend is the reverse of the proposal's, though: a better wall gives less current.

### Problem 3: the host cannot pay for the radiation that powers the drive
This is a D-He3 50:50 plasma at $T_e$=60 keV and $n_e$ = 1.5e20 in the same 240 m³, at $R_w$=0.98 [N]:
- synchrotron: $P_{syn}$ = 149 MW;
- bremsstrahlung: $P_{brems}$ = 47 MW;
- fusion: $P_{fus}$ = 145, 234 and 303 MW at $T_i$ = 60, 80 and 100 keV;
- stored energy: $W$ ≈ 0.87-1.1 GJ.

With $\tau_E$ = 1-3 s, $Q$ = 0.16-1.17 [N]. Every MW of passive drive is at least one MW of synchrotron loss the plasma must make up. Raising $R_w$ to cut that loss cuts the drive bound in proportion. MRW can save the recirculating power of active current drive, but it cannot be the step that lifts $Q_{eng}$ above 1 in a host where synchrotron already sinks the power balance.

### Other caveats
- The ECCD-like $\gamma$ = 0.45 for broadband, multiply reflected, high-harmonic absorption is not established. The proposal says so.
- The W-band bench test (no plasma) is cheap and compatible with the garage rules. It measures $\delta\sigma$ and $\sigma_0$ directly. The pass criterion should be restated as $\delta\sigma/(1-\sigma_0)\ge0.5$ at $\sigma_0\ge0.98$. "$A\ge0.1$ with $R\ge0.98$" is physically impossible for a passive wall.

### Prior art
Dawson-Kaw (1982) and the Fidone et al. review cover the mechanism. A metasurface or inverse-designed relief is a new way to build $\delta\sigma$. That makes it a **known-variant**.

### Verdict C3: **survives** (as a current-drive aid, with corrected scaling)
It is not killed, because the corrected bound still allows MA-level current at $T_e\ge40$ keV.

It is not promising, because:
- the proposal's formula is wrong;
- the achievable $\delta\sigma/(1-\sigma_0)$ is unknown;
- the hosts where it works are those whose synchrotron loss sinks the power balance.

Next step: a cavity radiation-transport calculation with a reciprocal, energy-conserving anisotropic wall kernel, coupled to relativistic EC absorption, to get $I$ against $R_w$ and $\delta\sigma$. Use $B^{2.5}$ synchrotron. Run the W-band reflectance test with the restated criterion.

---

## Citation problems found

1. **[S6] Rhodotron efficiency.** The paper's "60-70% efficiency" is RF-to-beam with wall loss counted once. The same paper gives about 12% electrical efficiency for a TT300-HE with 50%-efficient RF generators (https://arxiv.org/pdf/1911.06887). The proposal's wall-plug 0.55 [E] is not supported; 0.30-0.40 is.
2. **[S5] Bailey et al. 1983.** The proposal describes it as "start-up or current rise". Its title and abstract say **tokamak current drive** (https://www.osti.gov/biblio/5574835), which makes it closer prior art for C1 than the proposal admits.
3. **[S10] eq. 30, $B$ exponent.** The proposal uses $P_{syn}\propto B^{1.5}$ and says "grows as $B^{1.5}$". The dimensionally consistent Trubnikov form is $B^{2.5}$. The PDF glyph is garbled in extraction, so I could not read the exponent from the source, but $B^{1.5}$ does not fit with the other exponents in the formula. It changes $P_{syn}$ by 10× at 10 T.
4. **[S11] Tentori-Belloni against Nevins-Swain.** The proposal quotes +12% at 100 keV and +50% at 500 keV "as quoted in [S11]". I searched the S11 HTML text (https://arxiv.org/html/2601.00241v1) and found no such reactivity percentages. Tentori et al. appear only in the S-factor comparison (Fig. 1), and the nearest number is a 12.4% mean deviation of the S-factor fit. The window $T\simeq$ 0.17-0.38 MeV is quoted correctly.
5. **[S16] TCV.** "RL has already run all 19 TCV coils at 10 kHz" is accurate (https://pmc.ncbi.nlm.nih.gov/articles/PMC8850200). It is a 10 kHz control rate and does not support a 10-100 kHz broadband power actuator.
6. **[S14] Fidone et al.** Cited correctly. Its own framework ($\delta\sigma/(1-\sigma_0)$) is the one that shows the proposal's $A$ breaks passivity.

The following were checked and found correct: S1 (ARC), S2 ($E_c$ formula), S3 (two thresholds), S7 (TT200, 40%), S8 and S9 (Kawazura), S12 (Rider revisited, checked in an earlier pass), S13 (Dawson-Kaw). Not opened by me: S4 (DREAM), S17 (Wikipedia reactivity table). The ARC abstract gives 200-250 MWe and no $Q_{eng}$, so the proposal's baseline $Q_{eng}$ = 1.8 comes from its own simple plant model, not from ARC.

## Sources opened
- https://arxiv.org/abs/1409.3540 (ARC)
- https://en.wikipedia.org/wiki/Runaway_electrons
- https://link.aps.org/accepted/10.1103/PhysRevLett.114.155001
- https://www.osti.gov/biblio/5574835
- https://arxiv.org/pdf/1911.06887
- https://proceedings.jacow.org/e94/PDF/EPAC1994_0527.PDF
- https://ar5iv.labs.arxiv.org/html/1807.07702
- https://arxiv.org/abs/2004.04922v1
- https://arxiv.org/pdf/2201.12818 and https://arxiv.org/abs/2201.12818
- https://arxiv.org/html/2601.00241v1
- https://arxiv.org/abs/2405.13260
- https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.48.1730
- https://www.ans.org/pubs/journals/fst/article-149/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC8850200
- https://en.wikipedia.org/wiki/Hagen%E2%80%93Rubens_relation

Not opened (used from memory and tagged so): the Bosch-Hale D-He3 coefficients; the reduced-MHD passive-advection result for slow modes; and the Trubnikov derivation, which I re-derived here by dimensional scaling.
