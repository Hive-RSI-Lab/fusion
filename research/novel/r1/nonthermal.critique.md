# Critique of `nonthermal.md` (lens `nonthermal`, round 1)

Critic key: `ntcrit`. Scratch work and scripts are in `$TMPDIR/a8917-nov-ntcrit/`: `crit.py` covers spin, loss cone, hyperfine, $R_{ii}$, Brillouin and the C3 signal, and `qeng.py` covers the mirror $Q_{eng}$ scan and depolarization.

Tags:
- **[M]** a measured or published number, from a source I opened.
- **[X]** an extrapolation from published numbers.
- **[N]** a new number from my own scripts.

## Summary

| Concept | Verdict | Decisive number |
|---|---|---|
| C1 PolAC mirror | **survives** (as a ×1.2-1.5 add-on study, not as a route to $Q_{eng}>1$) | With the proposal's efficiencies, a simple mirror with the BEAM confinement scaling reaches $Q_{eng}$ = 0.59 unpolarized and 0.70 fully polarized at $R_m$=10, 100 keV. At 150 keV and $R_m$=20 it reaches 0.72 and 0.90 [N]. The polarized injector must keep ≥84-93% of the wall-plug efficiency of an unpolarized NBI, or the gain is lost [N]. Polarized-ion sources give a few mA, pulsed, against the ~50 A CW needed [M→X]. |
| C2 electron-free beam target | **killed** | At the Brillouin limit and 40 T, with a 1 MV well, the power density is $2.1\times10^{3}$ W/m³. That is 2.4e3 below the ~5 MW/m³ class of a reactor [N]. The proposal's "6 orders" is wrong; the gap is 3-4 orders in power density, and that still kills it. |
| C3 garage D-D Penning stopping test | **killed** | The ion-ion stopping signal is $1.2\times10^{-5}$ eV per metre per pass at $n_B$(D, 1 T) [N]. That is 5-6 orders below the resolution of an electrostatic analyzer (ESA), and below stopping on residual gas at 1e-9 Torr ($3\times10^{-5}$ eV/m) [N]. The physics it would test (Coulomb drag on ions) is not in doubt. |

---

## 0. Checks of the shared physics (Section 0 of the proposal)

**Spin factor [N, `crit.py` §1].** I summed the Clebsch-Gordan weights of the $S=3/2$ channel over D ($I=1$) and T ($I=1/2$) substate populations. This reproduces $\sigma/\sigma_0=1+\tfrac12P_DP_T$ exactly:
- with one species polarized: 1.000;
- with $P_D=0.6$, $P_T=0.8$: 1.24;
- with both fully polarized: 1.5.

The opened JLab/DIII-D paper confirms both the ×1.5 factor and the $W(\theta)=\tfrac94\sin^2\theta$ law for parallel spins (its eq. 2), and it states that both species must be polarized [M] (Sandorfi et al., https://arxiv.org/pdf/1703.06165). The proposal's "to verify: Kulsrud 1982" can therefore be closed using this source. Kulsrud et al., PRL 49, 1248 (1982) is the original; I did not open it.

**Beam-target reactivity ratio $R_{ii}$ [N, `crit.py` §4].** I used Bosch-Hale $\sigma_{DT}$ for a D beam on cold T, $R=\sigma E_f m_t v^2/(4\pi (e^2/4\pi\epsilon_0)^2\ln\Lambda)$. This is the fusion energy returned per unit of beam energy lost to ion-ion drag.

| $E_b$ (keV) | $\sigma$ (b) | $R$ ($\ln\Lambda$=20) | $R$ ($\ln\Lambda$=10) |
|---|---|---|---|
| 100 | 4.98 | 5.0 | 10.1 |
| 150 | 3.98 | 6.0 | 12.1 |
| 300 | 1.34 | 4.1 | 8.1 |
| 500 | 0.62 | 3.2 | 6.3 |

The proposal's 5-12 is confirmed. Kishimoto's own figures are R≈0.01 with electrons and 3-10 electron-free [M] (https://arxiv.org/html/2601.09458v2). Kishimoto uses $10^{18}$-$10^{20}$ m⁻³ only as the inter-ion spacing inside $\ln\Lambda$. The paper has no space-charge or confinement treatment, and the companion abstract says only "electron-suppressed targets" [M] (https://arxiv.org/abs/2605.04104). The proposal reports both papers correctly.

**Rider and Liu [M].** Liu et al. (https://arxiv.org/abs/2405.13260) confirm Rider's recirculating-power result for p-11B at the usual parameters. They also report a narrow regime near $T_e\approx140$ keV with net gain. The proposal leaves this out. It is a citation omission, not a change to any verdict here.

**Ochs & Fisch [M].** https://ar5iv.labs.arxiv.org/html/2310.18508 is a 0-D p-11B balance with alpha power capture and direct conversion, and it has no mirror. Its breakeven $\tau_E$ falls from 11.8 s to about 1.4 s with every strategy applied. The proposal describes it accurately, but lists it as "search only" although it is the same ar5iv page I opened.

---

## C1. PolAC mirror

### Power balance, redone

The proposal's own mirror model takes $n\tau\approx10^{19}(E_b/100)^{1.5}\log_{10}R_m$ and gives $Q_{pl}$=0.34 at $R_m$=10, 100 keV. The best published 0-D/Fokker-Planck design for exactly this machine class is BEAM (Forest et al., J. Plasma Phys. 90, 975900101 (2024), https://cambridge.org/core/services/aop-cambridge-core/content/view/S0022377823001290) [M]. It gives:
- **Confinement:** $n_{20}\tau_p=0.25\,E_{b100}^{1.5}\log_{10}R_M$ s, about 2.5× the proposal's.
- **Gain scaling:** $Q_{sci}\approx E_{b100}^{0.5}\log_{10}R_M$ on a 22.4 MeV basis, so $Q_{fuel}=Q_{sci}/1.27$.
- **CQL3D design point:** $Q_{fuel}\approx0.75$ at $B_0$≈3 T, $B_M$≈25 T, $a_0$=0.3 m, 100 keV, 45° NBI, 10 MW (5 MW of D and 5 MW of T), $T_e$ = 6 keV.

**The proposal's $Q_{pl}$ is therefore about 2.2× pessimistic, and its "needs 3-4× more $n\tau$" claim is too strong** [X].

My $Q_{eng}$ model [N, `qeng.py`] is

$$Q_{eng}=\frac{\eta_E\cdot0.8\,M\,Q+\eta_D(1+0.2Q)}{1/\eta_I}.$$

- $M$=1.13 is the blanket multiplication.
- Neutrons carry 80% of the fusion power and go to the thermal cycle.
- The injected power plus the alpha power leave through the ends to a direct converter.
- Balance-of-plant power is set to 0, which is optimistic.

| Efficiencies ($\eta_I,\eta_D,\eta_E$) | $Q$ needed for $Q_{eng}$=1 | 100 keV, $R_m$=10: unpol / $P$≈0.6-0.8 / $P$=1 | 150 keV, $R_m$=20: unpol / mid / $P$=1 |
|---|---|---|---|
| proposal (0.6, 0.6, 0.4) | 2.21 (1.77 if DC waste heat is cycled) | 0.59 / 0.63 / 0.70 | 0.72 / 0.80 / 0.90 |
| good (0.8, 0.8, 0.45) | 0.79 | 1.00 / 1.07 / 1.18 | 1.21 / 1.32 / 1.49 |
| BEAM-optimistic (0.9, 0.85, 0.45) | 0.45 | 1.17 / 1.26 / 1.38 | 1.42 / 1.55 / 1.74 |

What the table shows [N]:
1. With the proposal's efficiencies, no simple mirror reaches $Q_{eng}$=1, even at $P$=1. The ceiling is about 0.9.
2. With good efficiencies, the **unpolarized** mirror already sits at $Q_{eng}\approx1$. Polarization adds +0.07 to +0.3.
3. Polarization is therefore not "the biggest single lever". Injector and converter efficiency matter as much or more. With the proposal's efficiencies, raising only $\eta_I$ from 0.6 to 0.8 gives 0.78 unpolarized. Full polarization at $\eta_I$=0.6 gives 0.70.
4. Break-even for the polarized injector: a ×1.2 gain is lost if the polarized NBI's wall-plug efficiency falls below 93% of the unpolarized one. A ×1.5 gain is lost below 84%. This holds for all three efficiency sets.

A realistic $f$ is about 1.2-1.3. RHIC-class sources reach 80-84% polarization [M, below], and the hyperfine and wave dilutions below come on top of that.

### Perpendicular alphas: real but negligible

- **Loss cone [N, `crit.py` §2].** The prompt alpha loss-cone fraction falls from 5.13% to 0.388% at $R_m$=10 and from 2.53% to 0.095% at $R_m$=20. This confirms the proposal. Because alphas carry 20% of the fusion power, the power saved is **0.95% and 0.49% of $P_{fus}$**, which is below any other uncertainty in the balance.
- **Alpha orbit [N].** The alpha gyroradius is 0.090 m at 3 T and 0.054 m at 5 T. Against $a_0$=0.3 m, finite-orbit and non-adiabatic losses dominate over the loss-cone effect. BEAM notes that alpha adiabaticity is stricter because $\rho_\alpha\approx4\rho_D$ [M].
- **Channeling [N].** $\Omega_{c\alpha}/\Omega_{cD}=1.006$, so alpha fundamental-cyclotron channeling waves lie at about $1.17\times$ the D NMR frequency at the same field. In a mirror spanning $B_0$ to $R_mB_0$, any frequency from $0.857\,\Omega_{cD}(B_0)$ to $0.857R_m\Omega_{cD}(B_0)$ has an NMR layer somewhere along the field line. The proposal's own design rule therefore bans fundamental and low-harmonic alpha channeling inside the trap. That leaves only $\omega<0.857\,\Omega_{cD}(B_0)$, or harmonics above about $0.86R_m$ (≥9 at $R_m$=10). The channeling term (3-9%) should be dropped from the "best" column until a compatible wave is named.

### Limiting instability: AIC on the D spin resonance

- **AIC band [M].** GAMMA10 measured AIC modes at $\omega/\Omega_{ci}$=0.8-0.9, with $k_\parallel\to0$ at large amplitude (https://www.jspf.or.jp/JPFRS/PDF/Vol2/jpfrs1999_02-314.pdf). This brackets the D NMR line at 0.857 $\Omega_{cD}$. The clash the proposal flags is real and confirmed.
- **Driver.** BEAM relies on the sloshing-ion distribution to mitigate AIC and DCLC [M]. It does not suppress the fluctuations to zero.
- **Tolerance [N].** I used a Redfield estimate with in-band noise spread over $\Delta\omega\approx0.1\Omega_{cD}$ at 3 T. It gives $1/T_1\approx$:

| $\delta B/B$ | $1/T_1$ (s⁻¹) |
|---|---|
| $10^{-5}$ | 0.11 |
| $3\times10^{-5}$ | 0.95 |
| $10^{-4}$ | 10.6 |
| $10^{-3}$ | 1060 |

  The particle confinement time is $\tau_p\approx0.25$ s. **The in-band amplitude must therefore be ≲ 3e-5**, which is tighter than Cook et al.'s 1e-4 "harmless" level. Their 1e-4 is for tokamak eigenmodes and confinement times, not for broadband AIC that sits in band at the mirror midplane. This difference is my reading, not their statement.
- **Cook et al. [M]** (https://arxiv.org/html/2509.25506v1). D precesses at 0.86 $\omega_{c}$. $10^{-3}$ on resonance depolarizes D in hundreds of cyclotron periods. The SPARC $3\times10^{-3}$ eigenmode gives up to 7.4% D depolarization. T stays nearly polarized. The paper has no mirror and no AIC. The proposal describes all of this correctly.
- **Landau-Zener check [N].** I reproduced the proposal's LZ numbers: $6.45\times10^{-8}$ per pass at 1 G and $6.5\times10^{-6}$ at 10 G. With a bounce rate of about $5\times10^5$ s⁻¹ these give 0.032 s⁻¹ and 3.2 s⁻¹. The proposal's per-second figures (0.06/s and 6/s) assume about twice my bounce rate; the conclusion does not change.
- **Diluting fuel [N, qualitative].** DCLC stabilization by a warm unpolarized ion stream (Tran et al., arXiv:2412.04656, search only) and any recycled wall fuel are unpolarized, so they dilute $f$ further.

### Engineering limit: the polarized source

- **Current gap [M].** The best operating polarized $H^-$ source (RHIC OPPIS upgrade, Zelenski et al., PoS(PSTP2013)048, https://pos.sissa.it/182/048/pdf) gives "exceeds 4.0 mA" of polarized beam at a 1 Hz pulse rate. Polarization is 80-84% at 0.3-0.5 mA after the linac.
- **Requirement [X].** BEAM needs about 50 A of each species CW. The gap is about 1e4 in peak current and far more in average current. It is a proton source, and no D/T source of this class is reported.
- **Rakitzis method [M].** https://arxiv.org/abs/1807.08796 gives ≥10¹⁹ cm⁻³ of polarized H/D from photodissociation of HBr and DI with circularly polarized UV **pulses**, with about 10 ns lifetimes. The abstract quotes no polarization number. Turning ns-pulsed dense polarized atoms into a CW ionizer and $D^-$ beamline is unproven. The proposal's "190 W of UV" counts photons only, with no dissociation, ionization, extraction or transport losses.
- **Hyperfine dilution [N, `crit.py` §3].** Any time-averaged passage of the neutral beam through a field below $B_c$ removes nuclear polarization. The time-averaged nuclear polarization kept is **0.500 for T (I=1/2) and 0.778 for D (I=1)**. $B_c$ is 11.7 mT for D and about 54 mT for T. NBI neutralizers and drift ducts are normally magnetically shielded. A guide field of ≳0.1-0.5 T over many metres of neutral path is therefore needed, and that is a new beamline-engineering item.

### Bench test

The proposed $^3$He MEOP discharge does not test the critical physics.
- $^3$He⁺ has NMR/cyclotron ≈ 6.4 [N], so it has no D-like 0.857 overlap with ion-cyclotron waves.
- LZ and adiabatic-fast-passage spin flip is textbook NMR.

A better step costs nothing: measure the $\tilde B_\perp$ spectrum at $0.857\,\Omega_{cD}(B)$ on an existing sloshing-ion mirror (WHAM, GAMMA10 archives) and compare it with the 3e-5 tolerance.

### Prior art
- Directional fusion products from polarized fuel are old (Kulsrud 1982). A US statutory invention registration, USH446, covers steering emission direction with polarized fuel (https://patents.google.com/patent/USH446, search only, not opened).
- I did not find mirror plus polarized NBI plus the AIC/NMR clash as a combination. Novelty: **new-combination**. The AIC/NMR overlap is the genuinely new observation.

### Verdict C1: **survives**

It is not a reactor path on its own. The $Q_{eng}$ ceiling for a simple mirror is about 0.6-0.9 with the proposal's efficiencies, and about 1.1-1.5 with good efficiencies, where the unpolarized device already reaches about 1. It survives as a ×1.2-1.3 add-on that is gated on two things: (a) in-band AIC amplitude ≲3e-5 measured on a real mirror, and (b) a CW polarized-ion source path within about 10× of NBI current.

---

## C2. Brillouin-limited electron-free beam target

**Brillouin numbers [N, `crit.py` §5].** $n_B(T)=\epsilon_0B^2/2m_T$. Fusion power assumes the beam and target share $n_B/2$ each, with D at 150 keV.

| $B$ (T) | $n_B$ (m⁻³) | $r$ for 1 MV well | $P/V$ (W/m³) | per length (W/m) | gap to 5 MW/m³ |
|---|---|---|---|---|---|
| 10 | 8.8e16 | 5.0 cm | 8.3 | 0.07 | 6e5 |
| 20 | 3.5e17 | 2.5 cm | 133 | 0.26 | 3.8e4 |
| 40 | 1.4e18 | 1.25 cm | 2.1e3 | 1.0 | 2.4e3 |

A purely electrostatic column held by 1 MV at r=1 cm gives $n\le2.2\times10^{18}$ and about 5e3 W/m³, which is no better.
- The proposal's 2e-3 MW/m³ and 1 W/m are confirmed.
- Its claimed gap of "about 6 orders" (and 1e6 in C2) is wrong. Against a reactor power density the gap is **2.4e3-4e4** at 40-20 T. Against Kishimoto's assumed $10^{18}$-$10^{20}$ m⁻³ it is at most $(10^{20}/1.4\times10^{18})^2\approx5\times10^3$.
- A gap of 3-4 orders, in a geometry of about 1 cm radius that cannot be scaled up, still kills it.
- Hybrid neutralizers do not help. Negative-ion or dust neutralizers bring bound electrons, which restore electronic stopping.

**Q_eng ceiling.** If the target could exist, $R$=5-12 would give a beam-target $Q_{eng}$ of about 1.5-2.5 with the proposal's efficiencies [N]. The target cannot exist at useful density, so the reactor $Q_{eng}$ is effectively 0. Novelty: **known-variant**. Non-neutral plasma limits are textbook, and the electron-free target idea is Kishimoto's.

---

## C3. Garage D-D Penning stopping test

**Signal [N, `crit.py` §6].** $dE/dx=4\pi(e^2/4\pi\epsilon_0)^2n\ln\Lambda/(m_Dv^2)$ at $n_B(D,1\,T)=1.32\times10^{15}$ m⁻³ (confirmed), $\ln\Lambda$=20, over a 1 m column:

| $E$ (keV) | loss per pass (eV) | passes to reach a 1e-4 ESA resolution | slowing time |
|---|---|---|---|
| 20 | 1.7e-5 | 1.2e5 | 840 s |
| 30 | 1.2e-5 | 2.6e5 | 1.5e3 s |
| 50 | 6.9e-6 | 7.2e5 | 3.3e3 s |

Real Penning-Malmberg ion columns run at a fraction of $n_B$. At $0.1n_B$ every signal above is 10× smaller.

**Background [N/X].**
- Residual gas at 1e-9 Torr ($3.2\times10^{13}$ m⁻³ of D₂) gives electronic stopping of about $3\times10^{-5}$ eV/m. That is larger than the ion-ion signal. The electronic stopping cross-section of about 5e-19 eV m² per atom is a textbook value [X]; I did not open a stopping table.
- Charge-exchange loss is about 0.5 s⁻¹. A multi-pass recirculating scheme loses the beam long before the 1e3 s slowing time.
- The proposal's "compare against D₂ gas of the same areal density" therefore compares two signals that are both below 1e-3 eV.

**What it would test.** The ion-ion Coulomb drag in a cold ion target is standard binary-collision theory. Removing electrons removes electron drag by construction. The open question for C2 is whether such a target can exist at reactor density, and it cannot (C2). A 40-60 kCAD bench would measure a known number at 5-6 orders below its resolution.

**Garage rules.** The test is D-D only, so it is compliant. Novelty: **known-variant**.

### Verdict C3: **killed**

---

## Citation problems found

1. **Cook et al.** The opened arXiv v1 page (https://arxiv.org/html/2509.25506v1) shows no journal reference, so "Nucl. Fusion 66, 056044 (2026)" is unverified. The content is described correctly.
2. **Baylor et al. 2023.**
   - The doaj page returned 403, so I could not open it either.
   - Search results give the title "Conceptual design of DIII-D experiments to diagnose the lifetime of spin polarized fuel", Nucl. Fusion 63.
   - The snippets mention 65% polarized $^3$He in shell pellets and 70% D vector polarization in $^7$LiD. They do not support "minutes (LiD) to months (HD)".
   - The lifetime characterization is unverified, and it is not a measurement in plasma.
3. **Liu et al.** The proposal omits the reported $T_e\approx140$ keV net-gain regime.
4. **Ochs & Fisch.** This is listed as "search only", but the ar5iv page is openable and the proposal describes it correctly.
5. **"6 orders of magnitude" Brillouin shortfall.** Wrong: the gap is 3-4 orders in power density.
6. **Mirror $n\tau$ "Post scaling".** It has no citation and is about 2.5× pessimistic against BEAM (Forest 2024). The $Q_{pl}$ table is about 2.2× low as a result.
7. **Kulsrud 1982 "to verify".** It can be verified through Sandorfi et al. (arXiv:1703.06165, eq. 2).
8. **AIC range 0.7-0.95 "to cite".** GAMMA10 JPFRS Vol. 2 (1999) 314 gives 0.8-0.9.
9. **Rakitzis.** Densities of 1e19 cm⁻³ come with about 10 ns lifetimes, from a pulsed source. The proposal treats it as a CW injector feed.
10. **LZ rates.** The per-second rates are about 2× higher than the per-pass numbers imply for a 2 m mirror. This is minor.

## Sources opened
- https://arxiv.org/html/2601.09458v2 (Kishimoto 2026)
- https://arxiv.org/abs/2605.04104 (Kishimoto 2026, abstract)
- https://arxiv.org/html/2509.25506v1 (Cook et al. 2025)
- https://arxiv.org/abs/2405.13260 (Liu et al. 2024)
- https://ar5iv.labs.arxiv.org/html/2310.18508 (Ochs & Fisch)
- https://arxiv.org/pdf/1703.06165 (Sandorfi et al., polarized fusion at DIII-D, eq. 2)
- https://www.jspf.or.jp/JPFRS/PDF/Vol2/jpfrs1999_02-314.pdf (GAMMA10 AIC)
- https://cambridge.org/core/services/aop-cambridge-core/content/view/S0022377823001290 (Forest et al. 2024, BEAM)
- https://pos.sissa.it/182/048/pdf (Zelenski et al., RHIC OPPIS upgrade)
- https://arxiv.org/abs/1807.08796 (Rakitzis group, polarized H/D by photodissociation)

Seen in search results only, and not used for any number: the Baylor doaj page (403), USH446, Tran et al. arXiv:2412.04656, and the GAMMA10 core.ac.uk PDF (403).
