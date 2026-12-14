# Critique of `nuclear-tricks` (round r1)

Critic date: 2026-12-14. Proposal: `research/novel/r1/nuclear-tricks.md`.

Tags used below:
- **[M]** measured, from a source I opened (URL given);
- **[E]** extrapolated, a published model or fit used outside its tested range;
- **[N]** new, my own estimate.

My scripts are in `$TMPDIR/a8917-nov-nuctricks-critic/py/` (`crit_A.py`, `crit_BC.py`). I also read the author's scripts in `$TMPDIR/a8917-nov-nuclear-tricks/py/` to check what their Monte Carlo actually does.

## Verdicts at a glance

| Concept | Verdict | Q_eng ceiling | Decisive number |
|---|---|---|---|
| A. Escape-and-return μCF | **killed** (as an energy route) | ≤0.37 at 3 GeV/muon even with zero sticking; about 0.11–0.13 for the proposed geometry | The author's Monte Carlo starts every muon inside the fuel. In a film + carbon-stack multilayer, only 27–60% of beam muons stop in fuel. The best case of 211.6 fusions per muon becomes about 91, which is below the homogeneous 112.6. |
| B. Lock-in loading-modulation spectrometer (D-D, garage) | **survives** (science instrument only) | about 1e-8; no route to Q_eng>1 | The Pd target gives 3–6× less yield than the ZrD₂ stopping the author used, and that stopping was itself about 5× too low. The 10 eV go/no-go at 10 keV lab still passes in 10–21 h. The 5 keV lab and pair-channel goals do not pass. |
| C. In-injector DNP of solid DT | **survives** (incremental reactor upgrade) | baseline × 1.04–1.16 | There is no 2–5 T "free" stray field at the injector (about 10–35 mT). The best demonstrated P_D is about 0.4. The Souers T₁ problem applies during DNP build-up, so co-location does not solve it. |

---

## Concept A: escape-and-return μCF

### A1. Independent power balance

I re-derived the kinetics with $N = 1/(\lambda_0/\lambda_c + \omega_s^0(1-R))$, using $\lambda_0=4.55\times10^5$ s⁻¹, $\omega_s^0=0.857\%$ and $R=0.35$ [M, https://arxiv.org/html/2606.07077]. With $\lambda_c=1.375\times10^8$ s⁻¹ this gives $N=112.6$ [N], which matches the proposal.

$$Q_{eng}=\frac{N\cdot 17.59\,\text{MeV}\cdot M\,\eta_{th}}{E_\mu/\eta_{acc}},\qquad M=1.15,\ \eta_{th}=0.45,\ \eta_{acc}=0.4 .$$

- $Q_{eng}=1$ needs $N$ = 1373 / 824 / 549 / 275 at $E_\mu$ = 5 / 3 / 2 / 1 GeV [N]. This agrees with the proposal.
- **Hard ceiling for any reactivation trick at ordinary cycling.** With perfect extraction ($\omega_s^{eff}\to0$), $N\le\lambda_c/\lambda_0$ [N]:

| $\lambda_c$ (s⁻¹) | $N_{max}$ | $Q_{eng}$ at 5 GeV | 3 GeV | 2 GeV |
|---|---|---|---|---|
| 1.375e8 (solid, the proposal's case) | 302 | 0.22 | 0.37 | 0.55 |
| 2e8 | 440 | 0.32 | 0.53 | 0.80 |
| 4e8 | 879 | 0.64 | 1.07 | 1.60 |

Escape-and-return can only attack the sticking term. In solid fuel at the cycling rate the proposal assumes, even a perfect version cannot pass $Q_{eng}\approx0.37$ at 3 GeV. The proposal says this in substance: its own resonant entry is a gas-phase regime that has no free surface. So the energy route rests entirely on $\lambda_c$, and Concept A does not touch $\lambda_c$.

### A2. The decisive problem: where the beam muons stop

The author's `vacgap_mc.py` births every muon uniformly inside the fuel film (`x=rng.uniform(0,T)`). No beam muon is ever stopped in the carbon stack. A real muon beam has a cm-scale spot and a range straggle of many mg/cm². A target made of 50–200 μm films interleaved with stripper stacks therefore stops muons roughly in proportion to stopping-weighted areal density. A μ⁻ that stops in carbon forms μC and is lost to catalysis.

Numbers [N]:
- The stack has to slow the escaping $(\alpha\mu)^+$ from up to about 2.5 MeV. With Bethe in carbon at 2.0 g/cm³ that takes about 1.4 mg/cm², roughly 7 μm. The 3.4 MeV alpha range in carbon is 11 μm (2.2 mg/cm²). The proposal's own figure for the stack is "about 10 μm of carbon".
- For a few-MeV muon, the mass stopping power of DT is 0.98× that of carbon, so mg/cm² is a fair proxy.
- Solid DT at 1.25 LHD is about 0.22 g/cm³. A 50 μm film is 1.10 mg/cm²; a 100 μm film is 2.21 mg/cm².

Fraction of beam muons that stop in fuel:

| T (μm) | one stack per film | two stacks per film (both faces) |
|---|---|---|
| 50 | 0.43 | 0.27 |
| 100 | 0.60 | 0.43 |
| 200 | 0.75 | 0.60 |

Fusions per *injected* muon in the best case ($\eta_{ext}=1$, one stack per film) [N]:
- T = 50 μm: 211.6 × 0.43 ≈ **91**;
- T = 100 μm: 177.7 × 0.60 ≈ **107**;
- T = 200 μm: 145.8 × 0.75 ≈ **109**.

All three are **below the thick homogeneous target (112.6)**, so $Q_{eng}\approx0.11$–0.13 at 3 GeV. Even the perfect-extraction case loses to doing nothing. An edge-on geometry, with the beam travelling in the film plane, would avoid the carbon, but it needs a beam spot smaller than 50–100 μm held over mm-scale stopping lengths. That is not available from any surface or cloud μ⁻ beam.

### A3. Other limits checked

- **Alpha range.** The proposal uses 165 μm at 1 LHD. My Bethe estimate is 94 μm at 1 LHD and 75 μm at 1.25 LHD [N]. Bethe without shell corrections overestimates low-energy stopping, so the truth is probably 100–130 μm at LHD. A scaled proton-range cross-check gives about 120 μm [N]. A shorter range forces thinner films, which raises surface μt loss: the author's own wall-loss column is 4–50%.
- **μt diffusion.** The author's own estimate is $\delta\approx1$–8 μm per cycle, and their table shows that at δ = 2 μm even $\eta_{ext}=1$ only reaches 124.7. Their headline 211.6 uses δ = 0.5 μm, which is below their own physical estimate.
- **Return optics.** A freed 30–85 keV muon loses about 11 / 8 / 6 keV per 0.1 μm of carbon at 30 / 50 / 85 keV, and its Bethe range is 0.3–1.0 μm [N]. Bringing it back through roughly 10 μm of stack needs either re-acceleration of order 10 keV per foil gap, held across ~100 gaps, or a slatted geometry. The gyroradius is 1.7 mm at 30 keV and 3.1 mm at 100 keV in 5 T [N]. The stuck $(\alpha\mu)^+$ ion (about 150 MeV/c at 3 MeV) has a gyroradius of about 10 cm at 5 T [N], so the "magnetic confinement" in the proposal only applies to the freed muon.
- **D-D proxy.** The $(^3\text{He}\mu)^+$ ion is born at about 0.8 MeV. Its range in solid D₂ is about 30 μm by Bethe at z = 1 [N]. The proxy film therefore has to be thinner than about 30 μm, which is a different surface-to-volume regime from the D-T case it stands in for.

### A4. Prior art and citations

- **arXiv 2606.07077** (opened, https://arxiv.org/html/2606.07077). It confirms $\lambda_0$, $\omega_s^0=0.857\%$, $R=0.35$, φ = 1.25, N 112.6 → 156.5 with XFEL, and the 3×10²² photons/cm² at 15 keV [M].
  - It does **not** give $\lambda_c=1.1\times10^8\phi$ as a number; that value is back-solved from its N. This is a citation problem.
  - The paper already defines an external reactivation channel, $R_X=f_X P_X\eta_X$, with a "recycling probability" $\eta_X$. Concept A's $\eta_{ext}$ is the same kind of term with a different stripper (foils instead of photons).
- **arXiv 2605.26432** (opened, https://arxiv.org/abs/2605.26432). It confirms "electric-field-assisted muon recovery", the ~150 → >500 cycles, and Q > 2 "within the idealized assumptions" [M].
- **arXiv 2607.10989** (opened, https://arxiv.org/abs/2607.10989). It confirms $N=L_\mu/(1+\omega L_\mu)$ [M].
- **PSI slides** (opened, https://indico.ph.liv.ac.uk/event/2421/contributions/10930/attachments/5293/7469/Status%20of%20muon%20catalyzed%20fusion%20experiments%20at%20PSI%20July%202026%20presentation.pptx.pdf). They confirm 2.2 LHD in the DAC, 990 MPa in Oct 2024, sticking falling with density, and the fastest cycling in an equilibrated isotopologue mixture [M].
  - They also list "wall losses due to muonic alphas" as a next step. The surface-loss physics behind Concept A is therefore already on PSI's agenda.
- I did not re-open PRA 35, 1419. It is not used as evidence here.
- **Novelty.** The combination of film, vacuum gap, foil stack and field return is a new combination. The physics lever (external reactivation with a recycling probability) is published.

### A5. Verdict: **killed**

- The best case, once beam muons stopping in the stack are counted, is below the unmodified target.
- The absolute ceiling with zero sticking is $Q_{eng}\le0.37$ at 3 GeV.

**What would change it:**
- a measured cycling rate in solid or dense fuel above about 4×10⁸ s⁻¹ (needed before any sticking trick can matter);
- a geometry that stops more than 90% of beam muons in fuel while keeping free surfaces.

---

## Concept B: lock-in loading-modulation spectrometer (D-D only)

### B1. Power balance

The instrument gain is about 10⁻⁸ [N], which agrees with the proposal. There is no route to $Q_{eng}>1$:
- The D-D Gamow peak at kT = 10 / 20 / 50 keV is 29 / 46 / 85 keV CM.
- A 300 eV screening term changes the rate there by only ×1.031 / 1.015 / 1.006 [N].
- A plasma has no metal lattice in any case.

### B2. The proposal's rates are too high, by roughly 5–30×

- **Stopping.** The author's `garage.py` uses $\epsilon=1.5\times10^{-15}$ eV cm² per atom at 10 keV, with Zr + 2D counted as 3 atoms. That is 4.5×10⁻¹⁵ per ZrD₂ formula unit.
  - Typical low-velocity electronic stopping (Zr about 17×10⁻¹⁵ plus 2 × H about 3.5×10⁻¹⁵, at about 5 keV/u) gives about 2.4×10⁻¹⁴ [N]. That anchor is mine and not from an opened table; I would trust it to ±50%.
- **Target.** The proposal computes yields for ZrD₂ but builds the bench around a Pd membrane. Per D atom, PdDₓ is worse because the metal stopping is shared among fewer deuterons:

$$Y\propto\int\frac{\sigma(E)\,dE}{\epsilon_{M}/x+\epsilon_D}.$$

- ZrD₂ / PdD₀.₇ / PdD₀.₃ yields are in the ratio 1 : 1/2.8 : 1/6.1 [N]. Huke et al. report D/M ≈ 0.3 for their Pd target [M, https://ar5iv.labs.arxiv.org/html/0805.4538].

Absolute rates with my stopping, screened ($U_e$ = 310 eV), 50 μA, four 1 cm² PINs at 3 cm ($\Omega/4\pi=0.035$) [N]:

| E_lab | target | detected p/s | 5σ for 1% | 5σ for 15% |
|---|---|---|---|---|
| 5 keV | PdD₀.₃ | 0.025 | 233 d | 25 h |
| 5 keV | PdD₀.₇ | 0.054 | 106 d | 11 h |
| 10 keV | PdD₀.₃ | 3.4 | 1.7 d | 0.2 h |
| 10 keV | PdD₀.₇ | 7.4 | 0.8 d | 0.1 h |

- The proposal's own go/no-go is 5σ for ΔU = 10 eV at 5 keV CM (10 keV lab), which is a 1.4% effect needing 2.6×10⁵ counts. That takes **10–21 h**, so it still **passes**, just barely.
- The 1% run at 5 keV lab (the proposal says about 7 days) actually takes **3–8 months**.
- The pair channel at 5 keV lab is hopeless. Czerski's e/p ratio is of order 0.1–1 (my reading of their log-scale figure, which I did not digitise), and a two-detector coincidence adds a further factor of about 0.035. That leaves of order 10⁻⁴ pairs/s.

### B3. Systematics that break the discriminant

- **Depth sampling.** With my stopping, half the yield comes from the first ~3 nm at 5 keV, ~6 nm at 10 keV and ~12 nm at 20 keV [N]. A loading modulation that changes the D concentration non-uniformly over the top 10 nm gives an energy-dependent $a(E)$ with no change in screening.
  - That is exactly what a permeating, desorbing front surface does: its concentration is set by recombination kinetics, not by the bulk.
  - So "density change is flat in E" does not hold for this target. The $E^{-3/2}$ test needs an independent depth profile (for example ERDA or NRA) at each modulation phase.
  - Huke et al. also note that a ~15 nm contamination layer can remove the enhancement altogether [M, https://ar5iv.labs.arxiv.org/html/0805.4538].
- **Gas load from the membrane.** Back-side electrochemical loading drives D through 50 μm of Pd into the vacuum.
  - At x = 0.7 and D = 1–3×10⁻⁷ cm²/s, the flux is J ≈ 1–3×10¹⁸ D/cm²/s. That is 0.02–0.06 mbar·L/s per cm², or 0.7–2×10⁻⁴ mbar with a 300 L/s turbo [N].
  - That is not UHV, which contradicts the "run in UHV" mitigation. It also re-deposits carbon and oxygen through the higher background gas.
  - The gas-target yield itself is small (Y_gas/Y_thick ≈ 10⁻³ at 10⁻⁴ mbar over 10 cm [N]). But it is modulated in phase with the loading, which matters for the 1% channel.
- **Pair detection.** In 300 μm Si a minimum-ionising electron deposits about 84 keV most-probable [N]. That is below Czerski's 0.6–1.0 MeV window, which they used with 1–2 mm Si [M, https://arxiv.org/pdf/2305.17101]. The pair channel needs thick Si or scintillator telescopes, not the PIN diodes in the budget.
- **Neutron dose.** At 30 keV on ZrD₂, about 8×10⁵ n/s gives about 9 μSv/h at 1 m [N]. That reaches 1 mSv in about 110 h. Shielding or a licence check is needed at 30 keV, not only "above 20 keV".

### B4. Citations

- **Czerski** (opened, https://arxiv.org/abs/2305.17101, https://arxiv.org/pdf/2305.17101). The details are correct: ZrD₂, 6–16 keV, 40 μA, one 100 mm² Si detector at 6 cm, Γ_p ≈ 40 meV, Γ_pair = 55±7 meV, and "measurements ... below 5 keV will be necessary" [M].
- **Huke** (opened). The values Ta 322±15, Zr 297±8, Pd 313±2, Al 190±15 and C ≈ 0, ×2 over theory, and the density-dynamics explanation are all correct [M].
- **UBC** (opened, https://science.ubc.ca/news/2025-08/researchers-use-electrochemistry-boost-nuclear-fusion-rates). The 15%, 1 V ≈ 800 atm and "no net energy" figures are correct [M]. The release describes a palladium metal target loaded from both sides; I could not confirm the word "membrane" or its thickness from the release. This is a minor issue.
- **Novelty.** Lock-in modulation combined with an energy discriminant and the pair/proton ratio on electrochemically modulated Pd is a new combination. Each ingredient exists.

### B5. Verdict: **survives** (science value only, about CAD 9–12k)

**Next step:**
- redo `garage.py` with tabulated stopping for PdDₓ;
- add Si thickness for the pair channel;
- first run static Pd at 10 keV lab, before any modulation.

**What would kill it:** if the depth-profile modulation cannot be measured or bounded, the discriminant is not interpretable.

---

## Concept C: in-injector DNP of solid D-T pellets

### C1. Power balance

The reactivity gain is $1+\tfrac12 P_D P_T (1-f_r)^2$ [M for the ×1.5 at full polarization, https://arxiv.org/abs/1703.06165; dilution model N]. The proposal sets $P_D=P_T=P_0$; deuterons and tritons polarize very differently.

| $P_D$, $P_T$ | $f_r$=0 | 0.3 | 0.5 |
|---|---|---|---|
| 0.8, 0.8 (proposal) | 1.320 | 1.157 | 1.080 |
| 0.4, 0.8 | 1.160 | 1.078 | 1.040 |
| 0.2, 0.6 | 1.060 | 1.029 | 1.015 |

- Sandorfi's best route (HD at 12 mK and 15 T with RF transfer) reaches $P_D\approx40\%$ [M, https://arxiv.org/abs/1703.06165, full text]. Thermal equilibrium at 5 T and 2 K is $P_D=0.0005$, $P_T=0.003$ [N], so every percent has to come from DNP.
- $P_D=0.8$ at 2 K in irradiated DT is not supported by any source the proposal cites. A realistic plant gain is **×1.04–1.08**, with ×1.16 as an optimistic bound.
- $Q_{eng}$ scales by about the same factor as the fusion power, since recirculating power is nearly unchanged. Concept C is a multiplier on whatever $Q_{eng}$ the host plant already has. It does not create one.

### C2. Errors and engineering limits

- **"Free 2–5 T stray field" is wrong.**
  - By Ampère's law the toroidal field is confined inside the TF winding; outside it there is only ripple.
  - The stray field there comes mainly from the CS and PF coils. As a dipole estimate, a 12 T CS (0.6 m radius, 4 m long) gives about 35 mT at 5 m and 8 mT at 8 m. An ITER-scale CS gives about 20 mT at 15 m [N].
  - The field is also pulsed, and DNP needs a stable field.
  - So the polarizer needs its own 5 T superconducting magnet, which is standard in polarized-target practice. It works against a background of tens of mT, so the magnet also needs force and shielding design. The "Paschen-Back protection during ablation" point is fine, because that happens inside the plasma, at 5–12 T.
- **The T₁ problem is not solved by co-location.**
  - Souers et al. find nuclear T₁ 2–3 orders too short at 2 K because tritium decay creates J=1 molecules [M, https://www.osti.gov/biblio/6272652]. That shortness acts *during* DNP build-up: it sets the leakage factor, and with it the steady-state P.
  - Shortening the time between polarizer and plasma only protects polarization that already exists.
  - Purified DT lasts about 20–30 min [M, same source]. Deuteron DNP build-up times in solids are typically tens of minutes [E, general polarized-target practice; no source opened]. The 10–20 min dwell is therefore probably below one build-up time.
- **Holding field in flight.** Sandorfi's DIII-D plan already uses a guiding field "typically less than a kilo-gauss" along the flight path [M]. The proposal does not budget for one. Near zero field, the Zeeman energy mixes with the dipolar reservoir and the polarization is lost.
- **Tritium hold-up and 2 K heat load** [N]. The ARC-class plant at 482 MW burns 1.7×10²⁰ T/s, about 74 g/day.

| TBE | T feed | T held at 10–20 min dwell | decay heat at 2 K |
|---|---|---|---|
| 0.5% | 171 mg/s | 103–206 g | 33–67 W |
| 2% | 43 mg/s | 26–51 g | 8–17 W |
| 10% | 8.6 mg/s | 5–10 g | 1.7–3.3 W |
| 30% | 2.9 mg/s | 1.7–3.4 g | 0.6–1.1 W |

  - At 2 K, every watt costs of order 1 kW of refrigerator electricity [E].
  - More important: Parisi et al. sell polarized fuel on a startup inventory of 0.03–0.08 kg [M, https://arxiv.org/abs/2406.05970]. A polarizer holding 5–50 g of T eats a large part of that saving unless the TBE gain arrives first. The concept is circular here: high TBE needs polarization, and a small polarizer inventory needs high TBE.

### C3. Prior art and citations

- **Sandorfi 1703.06165** (opened, full text). It already describes:
  - HD polarized off-site;
  - a polarizer "on site at the tokamak" for ³He;
  - a cryogenic pellet injector at 2 K;
  - a guiding field.
  "Polarizer next to the injector" is therefore prior art. What is new is only doing DNP of DT inside the injector cryostat, so the novelty is **known-variant**. Note that WebSearch was exhausted during my check, so I could not run a wider prior-art search for in-injector DNP.
- **Souers** (opened). The proposal's citation is correct.
- **Cook et al. 2509.25506** (opened). "Surprisingly weak" depolarization is correct [M].
- **Parisi 2406.05970** (opened). The ≥10× TBE, 0.69 / 0.08 / 0.03 kg and 10–40% figures are correct [M].
- I did not re-open Milner (2508.06561) or the ENN slides. They are not needed for this verdict.

### C4. Verdict: **survives** (incremental, not a new route)

- **Next step:** the D-only garage NMR/DNP bench (HD or D₂ with TEMPO) is D-D compliant and worth running. It should measure deuteron build-up time against T₁ at 1–2 K in a real 2.5–5 T field, not in a Halbach array at 1–3 T, because DNP at 140 GHz needs 5 T.
- **What would raise it:** a measured $P_D\ge0.5$ with build-up under 10 min in a radiation-damaged hydrogen solid.
- **What would kill it:** T₁ under radiolysis staying below the build-up time after J=1 depletion.

---

## Citation problems (summary)

1. $\lambda_c=1.1\times10^8\phi$ is attributed to arXiv 2606.07077, but the paper gives no such number; it is back-solved.
2. The UBC release calls the target a palladium target. The "50 μm membrane" geometry is the proposal's design, not the cited work's.
3. The "tokamak stray field 2–5 T" claim has no source, and it is physically wrong (tens of mT).
4. "D at 2 K reaching P_0 = 0.8" has no source. The best opened figure is P_D ≈ 0.4 (Sandorfi, at 12 mK and 15 T).
5. The proposal underplays prior art. arXiv 2606.07077 already has an external reactivation term with a recycling probability, and Sandorfi already has an on-site polarizer feeding a 2 K pellet injector with a guiding field.
