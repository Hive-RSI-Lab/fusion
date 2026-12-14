# Critique: `magnetic-geometry` round 1 (physics critic)

Target: `research/novel/r1/magnetic-geometry.md` (marked PARTIAL by the proposer).
Scratch calculations: `$TMPDIR/a8917-nov-mgcrit/crit.py`, `crit2.py` (Python 3, numpy).
I also re-ran the proposer's own script, `$TMPDIR/a8917-nov-magnetic-geometry/pb.py`, by hand.

Tags: **[measured]** means reported from an experiment. **[extrapolated]** means a published model or design point. **[new]** means computed here.

Summary of verdicts:

| Concept | Verdict | Q_eng ceiling | Novelty |
|---|---|---|---|
| 1. Spin-Mirror (NBI-torqued centrifugal mirror) | **killed** | 0.2 to 0.6 at the MCTrans++ point (electrode baseline 2.6) | new-combination |
| 2. Square-well QI chain | **killed as stated**. A salvage survives as a known variant. | not computable. The geometry as stated cannot be omnigenous. | known-variant |
| 3. HTS cusp / Polywell | **killed** (agrees with the proposer) | << 0.01 | known |

---

## Concept 1: Spin-Mirror

### 1.1 The reference point is a thin annulus, not a 25 cm solid column

The proposer takes 2a = 25 cm as a solid column and states that 0.5 MeV beams have "a long mean free path across 25 cm". MCTrans++ Tables 4 and 5 give a stored kinetic energy of 290 MJ and a thermal energy of 74 MJ. Divided by the listed pressure, that implies a plasma volume $V \approx 51\ \mathrm{m^3}$ over $L = 20$ m. That volume only fits an **annulus at $R \approx 1.5$ to $1.75$ m** with width 25 cm [extrapolated, derived from the published table]. The geometry changes both the beam chord and the torque arm.

Source opened: https://arxiv.org/html/2304.01496v3. The reference point is B 18/3 T, R_m 6, 5 MV, $Z_\mathrm{eff}=3$, $n = 6\times10^{19}$, M 4.5, T_i/T_e 45/56 keV, P_in 20 MW, Q 7. The angular-momentum losses are P_∥i 8.6 MW, P_CX 2.1 MW and P_visc 9.0 MW [extrapolated].

The table also has an internal inconsistency. $\dot Q_\alpha = 25$ MW implies $P_\mathrm{fus} \approx 125$ MW, but the listed neutron rate of $2.4\times10^{19}$/s implies only 68 MW. The proposer used 140 MW (that is, $Q\times P_\mathrm{in}$). I use 125 MW, which is generous.

### 1.2 Torque-per-watt is wrong by 2x, and fuelling caps the beam

The electrode delivers power $P = \mathcal{T}\Omega$, so torque per watt is $R/v_\mathrm{rot}$. A beam ion carries angular momentum $m v_b b$ and energy $\tfrac12 m v_b^2$, so its gross torque per watt is $2b/v_b$, not $b/v_b$. That alone would favour the beam by 2x.

The binding constraint is different, though. Every beam ion is also a fuel ion. In steady state the beam particle source cannot exceed the plasma's particle loss rate. I estimate that loss rate from the parallel loss channel, taking each lost ion to carry about $m v_\mathrm{rot}^2$:

$$\Gamma_\mathrm{loss} \approx \frac{P_{\parallel i}}{m\,v_\mathrm{rot}^2} \approx 4.7\times10^{19}\ \mathrm{s^{-1}}\quad\text{[new]}$$

Each deposited ion leaves co-rotating, so the net angular momentum it delivers is $m(v_b - v_\mathrm{rot})R$. The torque balance $\Gamma\, m (v_b - v_\mathrm{rot}) R = P_\mathrm{in} R / v_\mathrm{rot}$ then gives:

$$v_b - v_\mathrm{rot} = \frac{P_\mathrm{in}}{\Gamma\, m\, v_\mathrm{rot}} \;\Rightarrow\; v_b \approx 3.3\,v_\mathrm{rot}\ \text{(D-T mix)},\ 3.9\,v_\mathrm{rot}\ \text{(pure D)}$$

| Case | Minimum $v_b$ | $E_b$ per ion | Absorbed beam power |
|---|---|---|---|
| D-T mixed beam | $2.2\times10^7$ m/s | **6.3 MeV** | 48 MW |
| Pure D beam | $2.6\times10^7$ m/s | **6.9 MeV** | 52 MW |
| Looser loss model ($\Gamma$ from $\tfrac12 m v^2 + e\Phi$) | | ~3 MeV | ~25 MW |

All rows are [new]. The electrode case needs 20 MW.

The proposer's 0.5 MeV point has $v_b - v_\mathrm{rot} = 3\times10^5$ m/s. To supply the torque it would need $2.8\times10^{21}$ ions/s, which is about **60x the natural loss rate** [new]. That plasma would be over-fuelled and the density could not be held. The table entry "P_beam/P_electrode = 1.05 at 0.5 MeV" is not a steady-state operating point.

The gap in hardware is large. No negative-ion NBI system exists above 1 MeV: the ITER NBI design is 1 MeV D⁻, and its wall-plug efficiency is about 0.3 [extrapolated, from the ITER design]. Beams of 3 to 7 MeV are an unbuilt technology.

### 1.3 Shine-through

Electron-impact and charge-exchange stopping are negligible at MeV energies. Proton-impact ionisation dominates, scaled with Bethe's formula. I anchored the hydrogen-target cross-section at about $1.4\times10^{-20}\ \mathrm{m^2}$ at 100 keV. At 1.2 MeV/u, with $Z_\mathrm{eff}=3$ (×2.3) and multistep enhancement (×1.5), $\sigma_s \approx 6\times10^{-21}\ \mathrm{m^2}$ [new, about ±50%].

The tangential chord through the annulus is 1.3 m at the mid-radius and 1.8 m at the inner edge [new].

| E (MeV/u) | $\lambda$ (m) | $f_\mathrm{abs}$ |
|---|---|---|
| 1.2 | 2.8 | 0.37 to 0.48 |
| 1.5 | 3.3 | 0.32 to 0.42 |
| 2.5 | 5.1 | 0.22 to 0.30 |
| 3.0 | 5.9 | 0.20 to 0.26 |

All rows are [new].

Tilting the beam to lengthen the chord does not help much. The parallel energy must stay below the roughly 0.47 MeV centrifugal barrier, or the beam ions are lost at the ends. That limits the pitch to about 21° and the path gain to about 7% [new].

The orbit width is also a problem. A beam ion's Larmor radius in the rotating frame is about 7 cm at 3 T, against an annulus half-width of 12.5 cm [new]. Deposition would be broad, and some first-orbit losses are likely.

### 1.4 Q_eng

I take $Q_\mathrm{eng} = \eta_\mathrm{th}(P_\mathrm{fus} + P_\mathrm{inj}) / (P_\mathrm{inj}/\eta_\mathrm{NBI})$ with $\eta_\mathrm{th}=0.4$, $P_\mathrm{fus} = 125$ MW, and no cryo or auxiliary load (which is generous).

| P_abs | η_NBI | f_abs 0.25 | 0.4 | 0.6 | 0.9 |
|---|---|---|---|---|---|
| 25 MW | 0.3 | 0.27 | 0.36 | 0.48 | 0.66 |
| 25 MW | 0.4 | 0.36 | 0.48 | 0.64 | 0.88 |
| 25 MW | 0.6 | 0.54 | 0.72 | 0.96 | 1.32 |
| 48 MW | 0.4 | 0.26 | 0.33 | 0.41 | 0.54 |
| 48 MW | 0.6 | 0.40 | 0.49 | 0.61 | 0.80 |

All rows are [new]. The electrode baseline is 20 MW at 0.9 supply efficiency, which gives **Q_eng = 2.6** [new].

$Q_\mathrm{eng}=1$ needs $\eta_\mathrm{NBI} f_\mathrm{abs} \gtrsim 0.38$ at 25 MW absorbed, and $\gtrsim 0.73$ at 48 MW. At the shine-through figures above, with a realistic NBI efficiency, the **ceiling is about 0.2 to 0.6** [new]. The proposer's 1.18 and 1.85 come from the factor-2 error, the solid-column chord, and ignoring the fuelling limit. A direct-energy converter on the end loss does not change this ranking. It applies equally to the electrode baseline.

### 1.5 The "floating ring" end is not free

1. **A floating electrode carries zero net current, so it converts zero power.** Direct conversion needs collectors that are biased and separate electrons from ions (a standard Post-style DEC). That is known technology, not new.
2. **Line-tying is not removed.** Each conducting ring is an equipotential across its own radial span. With 5 MV across 25 cm, any ring a few mm wide shorts tens of kV of $E_r$ through the sheath, which means drag. To avoid that, the rings must be finer than the potential step they sit on, at MV-class holdoff between neighbouring rings.
3. **Holdoff does not go away.** The flux surfaces still map 5 MV radially onto the end. Kolmes et al. note that a shaped endplate can see a reduced field (https://arxiv.org/html/2310.18489v2, opened). That holds for any drive, so removing the drive electrode does not remove the insulator problem the concept set out to solve.

### 1.6 D-D only (garage track)

This concept rests on a D-T reactor point. On the D-D track, the fusion power at the same pressure drops by about 100x, and the beam cost stays the same. So $Q_\mathrm{eng} \ll 0.1$ [new].

The garage bench test (a 20 keV D beam into $n \sim 10^{18}$ over a few cm) absorbs about 0.5% of the beam [new]. Torque from the beam would be unmeasurable next to the 5 to 10 kV electrode baseline. The bench test as written would not discriminate.

### 1.7 Verdict: killed

The deciding numbers are the fuelling-limited beam energy (3 to 7 MeV, against ITER's 1 MeV), $f_\mathrm{abs} \approx 0.2$ to 0.45, and a Q_eng ceiling of 0.2 to 0.6. Electrode drive gives 2.6 at the same point.

Novelty: **new-combination**. NBI torque for centrifugal mirrors is named by Kolmes et al. but not designed, and DEC ends are known.

What would change the verdict:
- MeV NBI with $\eta \gtrsim 0.6$, combined with an absorption path above about 3 m, for example a much denser or wider annulus.
- A particle-confinement time much shorter than the momentum confinement time, which would raise $\Gamma$ and lower the required $v_b$.
- A drive that adds angular momentum without adding particles: RF or wave drive (the OSTI 1010972 lineage), which is already prior art.

---

## Concept 2: Square-well QI chain

### 2.1 The core geometric claim is inverted

The proposer writes that "bends happen only inside the B_max plateaus ... This also satisfies the near-axis rule that axis curvature vanishes at the B extrema."

Plunk and Rodríguez (2025) state that QI axis curves have "flattening points (points of zero curvature) at extrema of the magnetic field strength along the axis; this flattening is necessary for poloidal closure of the contours of constant field strength |B|" (https://arxiv.org/abs/2508.12820, opened). A plateau is an extremum along its whole length. The rule therefore requires **zero curvature throughout the B_max plateau**. That is exactly where the proposer puts all the bends. The rule forbids bends there; it does not satisfy them.

### 2.2 Bends anywhere in the B_min sections spoil the square well

In vacuum, $\nabla_\perp \ln B = \boldsymbol\kappa$. So across a bend of curvature $\kappa$, $|B|$ varies over the cross-section by $\delta \approx a\kappa$.

Fenchel's theorem says a closed axis must have $\oint\kappa\,ds \ge 2\pi$. If bends occupy a fraction $f_p$ of the axis length $2\pi R$, the mean bend curvature is $\bar\kappa = 1/(f_p R)$, and so:

$$\delta \approx \frac{a}{f_p R}$$

| a (m) | R (m) | $f_p$ | $\delta$ |
|---|---|---|---|
| 1.6 | 8 | 0.3 | **0.67** |
| 1.6 | 8 | 0.5 | 0.40 |
| 1.6 | 16 | 0.3 | 0.33 |
| 0.5 | 8 | 0.3 | 0.21 |

All rows are [new].

At $R_m = 2.5$ the trapping window is $1-1/R_m = 0.60$. The proposer's own point ($a=1.6$, $R=8$) has $\delta$ comparable to or larger than the whole well depth. Bends in the plateau therefore turn into reflection points for a large share of trapped particles. The isotropic fraction of trapped particles whose turning point lies in the bend-modulated band is about 0.4 at $\delta=0.1$ and about 0.7 at $\delta=0.4$ [new]. Those particles drift radially at the full $\nabla B$ rate.

Getting $\delta \le 0.1$ needs $R/a \approx 33$. That is a CIEMAT-pw1-like aspect ratio (A ≈ 12.7 at R = 18.5 m, https://arxiv.org/html/2601.14886v1, opened) or larger, not $R/a = 5$.

### 2.3 MHD

Each axisymmetric cell, with its throat flaring, is a simple-mirror cell with a magnetic hill. That is the EBT and bumpy-torus problem, and EBT never found a robust fix. The proposer names it as the biggest risk. I agree, and add that the 0-D table assumes $\iota = 0.9$ from axis torsion alone in a polygon of 4 to 6 cells. That has not been shown.

### 2.4 Power balance check

I re-ran ISS04 at the proposer's point. The R8/a1.6/B6 row is internally consistent: $\beta \approx 4.8\%$, about 1.4 GW in the high-n row, and a neutron wall load of about 2.5 MW/m² [new]. The real issue is that ISS04 at a "length-weighted B" for a field with $R_m = 2.5$ has no basis. ISS04 assumes small $\epsilon_\mathrm{eff}$. Section 2.2 shows that $\epsilon_\mathrm{eff}$ is not small at this aspect ratio. The Q column is unfounded, so I give no Q_eng.

Engineering: a 15 T throat solenoid with a bore of about 2.2 m stores about 1 GJ per 3 m of length [new]. That is not "WHAM-class" (WHAM's bore is 55 mm, https://meetings-archive.aps.org/dpp/2024/zi03/1/, opened).

### 2.5 Salvage and prior art

The consistent version puts **straight solenoid throats at B_max** (zero curvature, as the rule requires) and **bends on the flanks**, accepting some well distortion at large aspect ratio. This is the known QI or piecewise-omnigenity direction:

- Spong and Harris, QP/QI configurations with straight sections, R/a 8 to 20 (https://www.nifs.ac.jp/itc/itc19/abstracts/itc19_P2-14.pdf, opened).
- Camacho Mata, Plunk and Jorge 2022, direct near-axis QI construction (https://arxiv.org/abs/2206.08417, opened).
- Velasco et al. 2024, the piecewise-omnigenity square-well limit, and CIEMAT-pw1 (2601.14886).

The "equal field-line length" condition is the $J = 2mv_\parallel L$ statement of the square-well pwO limit. It is not new.

### 2.6 Verdict: killed as stated

Novelty: **known-variant**.

What would change the verdict: a near-axis or DESC equilibrium with straight B_max throats, $R/a \gtrsim 15$, $\epsilon_\mathrm{eff} \lesssim 1\%$ and positive Mercier stability at β above 3%, built from identical solenoids plus trims. That would be a magnet-manufacturing variant of pwO, and worth a small study for its coil cost, not its physics.

---

## Concept 3: HTS cusp / Polywell

### 3.1 Ion leak

I reproduced the proposer's numbers ($n = 10^{20}$, T = 15 keV, B = 1.1 T, hybrid hole width $w \approx 5.8$ mm):

$$n\tau_i = 1.35\times10^{17}\ (R=2\ \mathrm m),\quad 8.4\times10^{17}\ (R=5\ \mathrm m)\quad\text{[new]}$$

That is a factor of 200 to 1000 short of D-T Lawson. On the D-D track the shortfall is about 30x larger again.

### 3.2 Electron leak

The proposer did not quantify this step. With the same cusp areas, electrons leaving at $\bar v_e$ give $\tau_e \approx 20$ to 170 µs, depending on whether the hole is hybrid or $2\rho_e$. The electron energy flux is then **70 to 540 GW** at R = 2 m [new]. The D-D fusion power of the same sphere is about 0.3 MW ($\langle\sigma v\rangle_{DD} \approx 3\times10^{-24}\ \mathrm{m^3/s}$ at 15 keV) [new].

The Polywell argument is that the electrostatic well recirculates electrons. But recirculation still requires electron injection power at least equal to the cusp loss, unless the electrons are reflected with near-unity efficiency, which no one has demonstrated. That is Rider's 1995 objection in quantitative form. Park et al. 2015 show improved confinement of high-energy electrons at β ~ 1, qualitatively and over sub-ms durations (https://arxiv.org/pdf/1406.0133, opened) [measured]. Nothing measured approaches a reflection efficiency of $1 - 10^{-6}$.

### 3.3 Verdict: killed

Q_eng ceiling << 0.01. Novelty: **known**. I agree with the proposer.

---

## Citation audit

| Claim in proposal | Source (opened) | Problem |
|---|---|---|
| "Moiseenko/Ågren SFLM stellarator-mirror hybrid" | https://wx1.ans.org/pubs/journals/fst/a_9494 | **Wrong.** This is Ågren, Moiseenko, Noack and Hagnestål 2010, the Straight Field Line Mirror fusion-fission hybrid (Q ≈ 0.15). It is a quadrupolar mirror, not a stellarator-mirror hybrid. |
| "hBN beats SiC" as insulator | https://arxiv.org/abs/2506.14847 | **Overstated.** The paper reports that erosion was "more apparent in SiC than hBN". That is an erosion observation, not an insulator ranking. |
| CMFX "85 kV ... >1700 km/s ... T ~1 keV" | https://arxiv.org/html/2505.23047v1 | **Not in this source.** Ball et al. 2025 give about 62.5 kV steady (arcing near 100 kV), rotation up to about 1500 km/s, $n \approx 2.8\times10^{18}$, $T_i \approx 720$ eV, and peak $8.4\times10^6$ n/s [measured]. The higher figures may come from APS 2025 jo05/5. I could open only part of that page, so they are unverified. |
| WHAM "400 kW ECH, >5% beta, CX limited fast ions" | https://meetings-archive.aps.org/dpp/2024/zi03/1/ ; https://ans.org/news/article-6242/... | **Unverified.** The pages I could open confirm 17 T HTS and a 55 mm bore. The ANS article is paywalled and dated 2024-07-25. The ECH power, beta and CX statements did not appear. |
| Stoltzfus-Dueck and Parra 2025 | https://archive.aps.org/dpp/2025/gp13/127 | **Dead link.** It returns 404. The meetings-archive mirror at the same id is a different abstract (Morrissey, CMFX CR-39 neutronics). The OSTI record https://www.osti.gov/biblio/2588121 (PPCF 67(9), 2025) is correct and supports the claim. |
| Near-axis QI flattening rule | https://arxiv.org/pdf/2206.08417 ; ADS link to Plunk et al. 2019 | The source is fine. The rule is **misapplied** in the proposal (see 2.1). I could not open the ADS link (it redirects to scixplorer). |
| MCTrans++ reactor point | https://arxiv.org/html/2304.01496v3 | Correct, but the proposer misread 2a = 25 cm as a solid column (it is an annulus at R ≈ 1.6 m). P_fus taken as 140 MW, while the table's alpha power implies about 125 MW. |
| Kolmes et al. NBI/RF quote | https://arxiv.org/html/2310.18489v2 | Correct. |
| Wave-driven rotation | https://www.osti.gov/biblio/1010972 | Correct. |
| Piecewise omnigenity / CIEMAT-pw1 | https://arxiv.org/html/2601.14886v1 | Correct. |
| Helios | https://arxiv.org/html/2512.08027v3 | Correct. |
| Park et al. PRX 2015 | https://arxiv.org/pdf/1406.0133 | Correct as summarised. |
