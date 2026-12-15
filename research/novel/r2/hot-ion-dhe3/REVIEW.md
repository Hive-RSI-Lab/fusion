# REVIEW: hot-ion-dhe3 (round 2), independent verification

Reviewer files: this file and `review/recompute.py` (it writes `review/recompute_out.json`). I did not edit any of the track's own files.

Tags: [M] measured, [X] modelled by a source, [N] computed here.

## Bottom line

All six "killed" verdicts hold. The electron-cool D-He3 ST kill is the decisive one, and my own code reproduces it independently: Q_eng 0.5735 against the track's 0.5734, with f_ch 0.92 [N].

The "survives (conditional)" verdict for the Te ≈ Ti D-He3 ST holds only as a physics statement, and its conditions are stated too loosely. Three problems:
- The 1.05 at H 1.8 comes from a Te/Ti = 0.9 state that needs 31% of the 14.7 MeV proton power channelled to ions. It is not a Te = Ti state. Strict Te = Ti gives 0.79 at H 1.8 and 1.19 at H 2.0.
- One plant of this size (about 0.6-0.7 GW fusion) burns about 35 kg/yr of He-3. That is more than 5 times the track's own terrestrial supply.
- So even one plant depends on self-breeding (D-D, whose combined Q_eng is not computed) or on lunar He-3.

The thermal p-11B kill is the weakest kill, but it holds: even the published window ignores synchrotron and transport losses.

## 1. Rerun

`bash research/novel/r2/hot-ion-dhe3/run.sh` ran from a clean start with exit code 0.
- It took 3.9 s wall time. The README says "about 1 minute", which is harmless.
- All 8 files in `results/` are byte-identical to the originals I backed up before the run.
- Every console number I checked matches the README:
  - the verdict table;
  - the benchmark table;
  - the H_max table;
  - the minimum f_ch by Te/Ti;
  - He-3 supply: 53.8 kg/GW-yr, 6.3 kg/yr, 0.12 GW, 956 kg T, 16.6% / 5.6% / 399 kg, 57.6% / 38%;
  - laser p-B: 7.5e8 α/J, gap 3.2e4;
  - thermal p-B peak ratios: 0.85 and 0.95.

## 2. Independent recompute of the decisive number

`review/recompute.py` does not import any track module. These parts are my own code:
- Bosch-Hale D-He3 and D-D rates.
- Gauss-Legendre volume quadrature in u = sqrt(1-ρ²), which keeps the profiles smooth. The track uses a 201-point trapezoid in ρ.
- Ion-electron exchange in Wesson form: τ_e = 1.09e16 Te^1.5/(n_j Z_j² lnΛ) and P = 3(m_e/m_j) n_e (Ti-Te)/τ_e, using Wesson's lnΛ. The track uses the NRL rate and the NRL lnΛ.
- The Stix ion share as the closed-form integral, where the track interpolates numerically.
- Albajar coded from the paper formula in MW.
- IPB98(y,2), the ITER q95 current, and the closure.

The machine and closure assumptions are the same as the track's, so the two can be compared directly.

| Quantity | Track | Recompute [N] |
|---|---|---|
| I_p at q95 4 (MA) | 56.8 | 56.81 |
| Best electron-cool point (Ti0 60, Te/Ti 0.9, β 0.4, x 0.6, R_w 0.85): P_fus / P_br / P_ie / P_syn (MW) | 682 / 335 / 304 / 38.3 | 682.0 / 335.2 / 302.9 / 38.3 |
| same: P_CD / P_x (MW), I_sy (MA), τ_E (s) | 302 / 3.1 / 1.82 / 3.84 | 302.1 / 2.8 / 1.82 / 3.85 |
| same: f_ch / **Q_eng** | 0.928 / **0.573** | 0.924 (0.905 with the NRL lnΛ) / **0.5735** |
| Te = Ti best at H 1.5 (Ti0 60, R_w 0.99): Q_eng / f_ch | 0.455 / 0.17 | 0.4547 / 0.170 |
| Minimum f_ch at H 1.5 for Te/Ti 0.85 / 0.9 / 0.95 / 1.0 | 0.967 / 0.764 / 0.495 / 0 | 0.964 / 0.762 / 0.494 / 0 |
| Te/Ti ≤ 0.80 at H 1.5 | no feasible state (f_ch > 1) | no feasible state on the full grid |
| Best Q_eng at H 1.8: Te/Ti 0.9 with f_ch ≤ 0.35 / strict Te = Ti | 1.051 / 0.79 | 1.050 / 0.790 |
| Best Q_eng at H 2.0: any / f_ch ≤ 0.35 / Te = Ti | 3.03 / 1.905 / 1.195 | 3.025 / 1.903 / 1.194 |

The kill reproduces independently. The scan covers 13 values of Ti0 × 13 of Te/Ti × 3 of β × 4 of x × 6 of R_w, all with base ash. Two of the track's results reproduce:
- At H ≤ 1.5 no state reaches Q_eng above 0.574.
- No state with Te/Ti ≤ 0.8 can hold its ion temperature.

Two extra checks I ran [N] show the result is not fragile to choices the track fixed:
- **Doubling the synchrotron loss** (see the Mitarai caveat in section 4) barely changes the answer. The best cool-point Q_eng goes from 0.574 to 0.566, and Te = Ti goes from 0.455 to 0.446.
- **Current, q95 and bootstrap fraction.** Holding the best state fixed:
  - (q95, f_bs) = (5, 0.85) gives Q_eng 0.32, and (6, 0.9) gives 0.25.
  - q95 3.5 gives 0.52, and q95 3.0 gives 0.47.
  - At q95 4, raising f_bs from 0.8 to 0.9 or 1.0 leaves Q_eng at 0.574.

  The reason is that the gain is limited by confinement, not by current drive. The current-drive power is about the same as the heating that IPB98 already demands at H 1.5. Cutting current-drive power only moves the same watts into P_x. Fixing I_p therefore does not bias the verdict against the concept.

## 3. Code and physics checks

These are correct in form and units:
- Bosch-Hale coefficients and θ/ξ form.
- Rider bremsstrahlung with the 5.172e-37 W prefactor. This equals Eq. 10 of arXiv 2601.00241, 5.172e-43 MW m³.
- Stott bremsstrahlung.
- Albajar with the 3.84e-2 W prefactor, i.e. 3.84e-8 MW, and its K and G factors.
- NRL exchange with masses in grams.
- Stix E_c and the ion share.
- IPB98(y,2), with κ equal to the volume elongation for this V.
- The q95 current.
- The ne0-from-β shape factor 1/(1+a_n+a_T).
- Quasineutrality in `dhe3_fractions`.
- The He-3 burn of 53.8 kg/GW_fusion-yr.
- The p-B requirement 3/(8.68 MeV) = 2.157e12 α/J per unit Q_eng/(η_L η_th).

The closure is algebraic and is applied identically to every state. I found no tuning: the closure parameters are the round-1 values, and each one has a one-at-a-time sensitivity row in the README.

Minor findings, none of which changes a verdict:
1. README line 109 writes $Q_{sci}=N_\alpha\,8.68\,\mathrm{MeV}/E_L$ without the 1/3 for three alphas per reaction. The code and the 2.157e12 threshold include the 1/3, so this is a documentation slip only.
2. Albajar is applied outside its fitted range: an aspect ratio of 1.6 and the very high β of an ST. The track says so.
3. IPB98(y,2) is extrapolated to a β_N 5.7, 57 MA spherical tokamak. This is the dominant uncertainty, and the README names H_98 as the weakest input.
4. Ash fractions are fixed by assumption, not computed from ash confinement. Low ash alone lifts the cool-ST best to 0.98, and the README reports this.
5. The extra heating P_x is deposited in electrons only. That is conservative for the electron-cool case, and it is the natural choice for ECH.

## 4. Benchmarks against the published sources

- **Snyder, Herrmann and Fisch 1994**, Table II, from the opened PDF: CONFIRMED.
  - Case 1: Te 54.2, T_D 54.9 keV, n_D = n_He3 = 1.06e14 cm⁻³, P_f 2.21 W/cm³.
  - Case 3: Te 46.6, T_D 72.7, T_He3 75.2 keV, 1.12e14 cm⁻³, 4.24 W/cm³.
  - The model gives 2.26 and 4.25. One small point: for case 3 the model uses T_D for both ions, while the paper's T_He3 is 75.2.
- **Mitarai 2005** (the ARIES-library PDF): the HAT design table checks out.
  - Table values: R 7.5, a 3.2, I_p 40 MA, γ_HH 2.0, τ_E 7.2 s, f_ash 5.7%, f_Be 2%, Z_eff 1.7, D:He3 0.46:0.54, P_b 958, P_s 347, n(0) 3.4e20, Ti 100.
  - The proper case, improper case and density-limit inputs also match the paper.
  - **Caveat 1: synchrotron.** Mitarai writes synchrotron as two terms: "Ps=148.3+165 =313 MW" (proper case) and "Ps=325+112 MW" (improper case). Both terms appear in its electron balance. The benchmark compares only the first term, giving 1.05 and 1.03. Against the full sum the model gives 156/313 = 0.50 and 336/437 = 0.77. The README also notes the model runs 0.69-0.81 of the round-1 critic's synchrotron. So this model probably underestimates synchrotron loss by up to about 2×. My doubling test in section 2 shows this moves the decisive Q_eng by only 0.01, so it does not change a verdict.
  - **Caveat 2: fusion power.** In the improper case Mitarai's P_f is the charged power ("2323-60 MW(neutron) = 2263 MW"). The model's total P_fus is compared against it. This is a few-percent bookkeeping point.
- **arXiv 2601.00241**, the thermal p-B window: CONFIRMED that the paper places the window at "T≃0.17 and 0.38 MeV". The track honestly reports it as **not reproduced**: its peak ratio is 0.85 (Rider) and 0.95 (Stott). The paper's Table 1 S-factor coefficients match `physics.py`. The paper's ion-electron transfer cites its own reference with no prefactor given, so the gap is plausibly that coefficient, as the README says.

## 5. Citations opened

| Source | README use | Status |
|---|---|---|
| Mitarai 2005, https://aries.pppl.gov/LIB/MEETINGS/0501-USJ-PPS/Mitarai.pdf | HAT D-He3 benchmark, all four cases | Numbers confirmed. Synchrotron compared on one term of two (section 4). |
| Snyder et al. 1994, https://w3.pppl.gov/~fisch/fischpapers/1994/snyder_optimization94.pdf | D-He3 fusion-power benchmark, hot-ion channelling case | Confirmed (case 3 is "75% of fusion power diverted to 3He") |
| arXiv 2601.00241, https://arxiv.org/html/2601.00241v1 | Rider bremsstrahlung, S(E) fit, thermal p-B window | Confirmed |
| Wei et al. 2023, https://arxiv.org/abs/2308.10878 (PDF) | Best laser p-B yield per joule | Confirmed: (1.5 ± 0.4)e10 /sr from 120 J ps + 130 J ns = 250 J, which gives 7.5e8 α/J with 4π isotropy [N] |
| Belloni et al., https://arxiv.org/abs/2012.14533 | Avalanche multiplication about 1.01 | Confirmed: k∞ is "of the order of 10⁻² only" |
| Margarone et al. 2022, https://www.mdpi.com/2076-3417/12/3/1444 | LFEX shot | Confirmed: about 1.4 kJ and 1.2e10 /sr. The total of about 1.4e11 is the authors' estimate [X]. |
| CRS R41419, https://www.congress.gov/crs_external_products/R/PDF/R41419/R41419.8.pdf | He-3 supply | Confirmed: "approximately 8,000 liters" a year from US tritium decay, the OPG 130,000 L over 10 years, and Wittenberg's 700 kg |
| DOE Isotope Program, https://www.isotopes.gov/Supply-and-Demand-of-Helium-3 | Cited as the source of "8000 L/yr" (README line 224) | **Misattributed.** The page gives demand figures (up to about 70,000 L/yr in 2008, projected federal demand under 6,000 L/yr), not 8,000 L/yr. The 8,000 figure is in CRS R41419 (source 18). |

Further citation notes:
- **The 26,000 L/yr figure.** README line 230 counts this "US natural gas separation" in the "terrestrial annual supply now". CRS presents it as what could be available if helium were separated from domestic gas, not as current output.
- **Without the 26,000 L/yr**, supply is 2.8 kg/yr, enough for 0.05 GW_fusion [N]. That strengthens the He-3 kill.
- **The 0.1346 g/L conversion** is the correct ideal-gas STP value. CRS's own "700 kg ≈ 5.7 million liters" implies 0.123 g/L, but that inconsistency is in the source, not the track.
- **Not opened:** Giuffrida, Bonvalet, Istokskaia, Krus, Wang, Ochs, Fancher, Becerra, Orbitron, the NASA lunar miner, CIM, LPPFusion, Liu and Rider. Verdicts that lean on these, such as the "others fall short by 1.1e5 to 7e6" laser shots and the IEC record, are unverified by me. None of them is decisive, because the best confirmed shot (Wei) already sets the kill margin at 3.2e4.

## 6. Verdict by verdict

| Verdict | Holds? | Why |
|---|---|---|
| Electron-cool D-He3 ST with SyCD: killed | **Holds** | Reproduced independently (Q_eng 0.5735, f_ch 0.92 at H 1.5; no feasible Te/Ti ≤ 0.8). It is robust to doubling synchrotron, to q95 3-6 and to f_bs 0.7-1.0. It is conditional on H_98 ≤ 1.5, which the README states. |
| D-He3 ST with Te ≈ Ti and external CD: survives (conditional) | **Holds only as physics, overstated as written** | The row's "1.05 at H 1.8" is a Te/Ti 0.9 state with f_ch 0.31, i.e. it still needs proton-to-ion channelling, which has never been shown. Strict Te = Ti needs H ≈ 1.95-2.0 for Q_eng ≥ 1 (0.79 at H 1.8, 1.19 at H 2.0). At about 0.65 GW fusion, one plant burns about 35 kg/yr of He-3 [N], more than 5 times the track's own 6.3 kg/yr supply. Over 30 years it would use more than the whole 700 kg reserve. The conditions should read: H_98 ≥ 1.8 with f_ch ≈ 0.3, or H_98 ≈ 2 at Te = Ti; *and* self-breeding (Q_eng not computed) or lunar He-3, even for one plant. |
| Catalysed D-D: killed | Holds | It runs on the same verified closure. Q_eng 0.43 at H 1.5 and 0.71 at H 2.0, against a need of H ≥ 2.3. |
| He-3 supply beyond about 0.1 GW: killed | Holds, and is stronger than stated | The burn arithmetic is right. The supply total includes a potential source (26,000 L/yr). Dropping it gives about 0.05 GW. One source citation is misattributed (DOE versus CRS). |
| Laser p-11B: killed | Holds | Wei's yield and laser energy are confirmed from the paper. The gap is 3.2e4 against 2.4e13 α/J. Belloni's multiplication is "of order 10⁻²". |
| Electrostatic p-11B: killed | Holds | The Coulomb-scattering ceiling and the space-charge arithmetic are internally consistent. The neutralised beam-target Q_eng ≤ 0.34 assumes beam-energy recovery and is generous. I did not open the IEC sources. |
| Thermal p-11B: killed in this model | Holds, weakest | The published window was not reproduced, and the result hinges on the exchange coefficient. The track discloses this. Even the paper's window has P_fus only slightly above P_br, before synchrotron, transport or CD, so Q_eng < 1 is still the likely outcome. |
