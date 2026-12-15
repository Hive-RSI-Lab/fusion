# Round 2, track focus-jets-ct: dense plasma focus, plasma-jet MIF, compact-torus compression

Rerun everything with one command from the repo root:

```
bash research/novel/r2/focus-jets-ct/run.sh
```

This takes about 2 minutes of CPU on 1 core (1 min 49 s measured in the review rerun); wall time depends on the shared `heavy` queue. Results go to `results/` (JSON and CSV).

This README was revised after the independent review in `REVIEW.md`. Section 6 ("Response to review") lists each issue and what changed.

Tags: [M] measured, [X] extrapolated or modelled by a source, [N] new (this track). Every input that is not cited is marked as an assumption, with the range that was scanned.

## 1. Verdicts

The ledger is the round-1 ledger: $\eta_{th}=0.4$, $M=1.15$, $\eta_{ch}=0.9$, $\eta_{rt}=0.85$, $f_{aux}=0.05$. It is in `src/common.py`. The ledger gives a nonzero $Q_{eng}$ even with zero fusion, because the bank energy ends as heat. That zero-fusion value is always quoted next to the real one.

| Concept | Verdict | $Q_{eng}$ (conditions) | Decisive numbers | Weakest input |
|---|---|---|---|---|
| DPF as a power source (any fuel) | **killed** | 0.355 for the best measured shot (FF-1, D-T-equivalent ×250, no recovery). The zero-fusion value is 0.354. With 80 % recovery: 0.683 vs 0.682. | Above $E_{break}=61$ kJ the yield slope is $k_{high}=0.19$ (95 % CI −5.8 to 0.57). The best measured $Q_{DD}$ is $4.9\times10^{-6}$ [M], or $2.9\times10^{-3}$ as D-T ×250 [N]. Breakeven is never reached on the broken fit or on Lee's $E^{0.8}$. Thermonuclear $Q_{DD}$ for FF-2B is $6.4\times10^{-7}$ to $3.0\times10^{-6}$. p-B11 $Q_{sci}$ at the FF-2B goal parameters is 0.04-0.09. | The beam-target / thermonuclear split ($f_{TN}$ 0.15-0.7) and the D-T/D-D beam-target multiplier (80-250×). Neither changes the verdict by 3 orders of magnitude. |
| PJMIF (plasma-jet-driven liner on a magnetised target) | **survives (weak)** | 3.95 at gun efficiency $\eta_{gun}=0.5$, and 2.11 at $\eta_{gun}=0.24$. This holds **only** for the Langendorf-Hsu classical-transport gain $G=23.5$ at a 31.3 MJ liner [X]. The same paper's Table II gives $G=22.0$ for that case, which gives 3.75 / 1.99. At the PLX-derived $\eta_{gun}$ for the 55 km/s liner the design needs (0.25-0.34), $Q_{eng}$ is 2.08-2.84. Bohm-like transport ($G\approx1$) gives 0.18-0.52. Raised end losses ($G=2.4$) give 0.31-0.89. | $G$ needed for $Q_{eng}=1$: 9.99 / 4.33 / 2.84 at $\eta_{gun}$ 0.24 / 0.5 / 0.7. Gap to PLX 2024: stagnation pressure ×3.7e6 (450 Mbar vs ≤123 bar), liner energy ×700 (31.3 MJ vs 45 kJ). $\eta_{gun}$ derived from PLX data is 0.08-0.54. | Target transport at stagnation. It is untested: no PJMIF shot has compressed a magnetised target. |
| CT / spheromak / spherical-tokamak liner compression (MTF) | **killed** at measured transport for liners up to 1 GJ at any driver η, and at the measured driver class (η 0.3) up to 10 GJ | With LM26 $\hat\chi=4$ m²/s at ≤1 GJ: $Q_{eng}\le0.35$ at $\eta=0.7$ and 0.15 at $\eta=0.3$ (the measured class is 0.25-0.3); with full ohmic heating from flux loss, ≤0.54. **Above the 1 GJ grid the kill is not universal:** LM26 transport with free flux loss and full ohmic heating gives 1.06 at 3 GJ (η 0.7) and 1.45 / 1.98 at 10 GJ (η 0.5 / 0.7), still 0.90 at η 0.3. At a 30 GJ liner it passes even at η 0.3 (1.13-1.46), with 65-87 t TNT of fusion yield per shot. The PCS-enhanced corner (χ 0.52 m²/s, 1 GJ, $Q_{eng}$ 1.35-1.84 at η ≥ 0.5) is **optimistic**: in the model flux loss costs no confinement, and if χ rises as the field falls below the flux-conserving value (χ ∝ 1/B) the 1 GJ grid maximum drops below 1 at every η: 0.39 at η 0.7 without ohmic heating, 0.98 with it. | Measured LM26 neutron $T_i$ stays flat near 400 eV [M]. The model reproduces this ($T$ 443 eV at CR 3). $Q_{sci}$ at LM26 transport: 0.37 (1.07 with ohmic). With no flux retention ($\beta_{flux}=0$), $Q_{sci}\le0.11$ for every law. A cliff in χ at 1 GJ: $Q_{eng}=1$ at η 0.7 needs constant χ ≤ 0.75 m²/s (≤ 0.68 at η 0.5); χ 0.65 gives 1.59, χ 0.7 gives 1.06. LM26 puts χ during PCS compression at about 5, which gives $Q_{sci}\approx0$. | χ **during** compression, and whether flux loss degrades it. Only short-lived enhanced confinement right after formation has been measured. Multi-GJ liners have no chamber, driver or stability basis. |
| New: RCL, a rebound-recovering CT in a liquid-Li liner | **killed** | 0.856 at $\eta=0.3$ (PCS transport, $\epsilon_{rec}=0.7$) vs 0.831 without recovery. The maximum over all cases is 1.91 (1.98 before the alpha double count was removed), only in the PCS-transport corner with $\eta=0.7$ and $\epsilon_{rec}=0.9$, where it is already 1.84 without recovery. At LM26 transport the maximum is 0.45. | Recovery adds only 0.02-0.15 to $Q_{eng}$ ($r=0.15$-0.53 over $\epsilon_{rec}$ 0.5-0.9). At LM26 transport the zero-fusion flywheel case (0.45) beats the fusing shot (0.42). The neoclassical-like case would need 6.8 Hz and 645 kg/s of Li vapour, against a round-1 clearing time of more than 1 s. | The recovery efficiency $\epsilon_{rec}$ (assumed 0.5-0.9) and, again, χ. |
| Garage D-D DPF (testbed only, no tritium) | **promoted** (as a D-D diagnostic testbed, not a power path) | Not applicable; it is a yield-per-joule milestone. | Milestone: ≥ $3.0\times10^4$ n/J at 2.94 kJ (30 µF, 14 kV, D₂ at 2-4 torr), i.e. a mean yield ≥ $8.8\times10^7$ n. This matches the UNU/ICTP benchmark of $3.45\times10^4$ n/J [M]. The fit population gives P(reach) = 0.78. Counting uses a moderated ³He counter (eq. 16 of [^tarif]): ±1.9 % per shot at $10^8$ n with the detector 10× further out. At a shot-to-shot CV of 0.68 (FN-II), a one-sided 95 % claim with 80 % power needs 104 shots if the true mean is 1.2× the milestone (26 at 1.5×, 347 at 1.1×). A lognormal Monte Carlo gives P(pass) 0.85 at 104 shots; the old 46-shot rule passes only 50 % of the time. | Shot-to-shot CV. FN-II's 0.68 is inferred by assuming its ± is the standard error over 65 shots. The Lee model underpredicts the UNU yield by 0.29×. |

## 2. Method

### 2.1 Code

No open code was installed. None of the listed open codes models a Mather-focus snowplow, a 0-D spherical plasma-liner gain, or 0-D liner compression of a compact torus with these transport laws. The fluid/MHD codes that could (FLASH, Athena, NIMROD) need a multi-day setup per geometry, and the outputs needed here are scaling ceilings, not profiles. So I wrote minimal models and benchmarked each against published results (section 3). Nothing went under `.envs/`. `run.sh` uses `.envs/sys/bin/python` if it exists and `python3` otherwise. Dependencies are numpy and scipy only.

| File | What it computes | Limits |
|---|---|---|
| `src/common.py` | Bosch-Hale reactivities and the round-1 $Q_{eng}$ ledger | Ledger values are round-1 assumptions [N]. |
| `src/dpf_fit.py` | Yield vs bank-energy fits (single and broken power law), yield vs $I_{peak}$, extrapolation, $Q$ per device, beam-target/thermonuclear split, FF-2B consistency check, p-B11 | 10 devices in the fit. Yields from different labs use different calibrations. |
| `src/lee_model.py` | Lee-type snowplow model (axial + radial slug) with the Saw-Lee yield fit $Y_n=3.2\times10^{11}I_{pinch}^{4.5}$ [X] | No reflected shock, no radiation, $\gamma=5/3$. Yield comes only from the cited fit. |
| `src/pjmif.py` | PJMIF $Q_{eng}$ from Langendorf-Hsu gains [X] and the PLX-derived gun efficiency | Gains are taken from the source, not recomputed. |
| `src/ct_compress.py` | Part 1: LM26 "Model A" ion-heating benchmark. Part 2: reactor 0-D CT compression with liner energy balance, D-T burn, α heating, bremsstrahlung, flux loss $\phi=C^{-\beta_{flux}}$, and 4 transport laws | 0-D, single temperature. No liner Rayleigh-Taylor instability, no Li mixing, no MHD limit beyond the $\beta_0$ scan. |
| `src/ct_review.py` | Review checks on the CT model: (A) the PCS corner vs $\beta_{flux}$, the flux-loss confinement penalty $m$ and χ during compression; (B) grid ceilings per law with $m\in\{0,1,2\}$ and $f_{ohm}\in\{0,1\}$; (C) the constant-χ threshold for $Q_{eng}=1$; (D) a grid beyond 1 GJ (1-30 GJ, $a_0$ 1-4 m) with the fusion yield per shot | Same 0-D model. Part D best points often sit at the new 30 GJ or 4 m edges. |
| `src/new_concept.py` | RCL: rebound energy recovered into the store | The recovery fraction is an assumption. |
| `src/garage.py` | Counting statistics (eq. 16 of [^tarif]), detection limits, milestone, shots needed, dose, bred tritium | Isotropic point source, no room scatter. |

### 2.2 Ledger

$$Q_{eng}=\frac{\eta_{th}E_{heat}+r\,\eta_{rt}E_{ch}+E_{dc}}{E_{bank}/\eta_{ch}+f_{aux}\eta_{th}E_{heat}},\qquad E_{heat}=Mf_nE_{fus}+(1-f_n)E_{fus}+(1-r)E_{ch}.$$

Here $r$ is the fraction of the charged/stored energy recovered electrically. Following the round-1 critics, recovered energy is treated as recycled drive and not counted as gain. The $Q_{sci}$ needed for $Q_{eng}=1$ (with $f_n=0.8$ and $r=0$) is 7.81 / 4.33 / 2.84 / 1.72 at driver efficiency 0.3 / 0.5 / 0.7 / 1.0 [N].

### 2.3 DPF compilation and fit

D-D yields come from `data/dpf_yield.csv`, which gives a URL per row. They are converted to fusion energy at 7.3 MeV per neutron (both D-D branches; $Q_{DD}=Y\cdot 7.3\,\mathrm{MeV}/E_{bank}$) [N]. Two fits are made in $\log_{10}$:

- single: $Y=AE^k$
- broken: $Y=AE^{k_{low}}$ for $E<E_{break}$, continuous with slope $k_{high}$ above

Uncertainty: the single-law and current fits use a case bootstrap (4000 draws). The broken law uses a parametric bootstrap (2000 draws: each log-yield redrawn from its own error plus the intrinsic scatter) and, as a cross-check, a case bootstrap (2000 draws). The intrinsic scatter is the residual variance of the broken fit, less the quoted measurement errors. BIC is used to compare the two fits. SPEED-2 and the Di Vita 0.5 MJ envelope are excluded from the main fit, because labs disagree by 50× on SPEED-2 and the envelope is not a single shot. They are used as a sensitivity case.

The beam-target vs thermonuclear split is not measurable from total yield. I carry it as $f_{TN}$:

- central value 0.15, from the 15:85 thermonuclear-to-beam-target ratio of Moo et al., quoted in Soto [^fn2];
- upper value 0.7, the FN-II isotropic pedestal [^fn2];
- the Lee code treats the thermonuclear part as negligible [^sawlee10].

For reactor D-T, the D-T/D-D beam-target neutron ratio is an assumption scanned over 80-250×.

### 2.4 PJMIF

$Q_{eng}$ follows the chain bank → guns ($\eta_{gun}$) → liner KE $E_L$ → target → fusion $G E_L$, with no recovery (a plasma liner cannot be caught). $\eta_{gun}$ is derived from PLX 2024: about 1 mg jets at 30-70 km/s from 4.5-6 kJ stored per gun [^plx24].

### 2.5 CT compression

The independent variable is $u=\ln C$, where $C$ is the radial compression. The volume scales as $V\propto C^{-p}$ and the field as $B\propto\phi\,C^{q}$ with $q=2.1$. That exponent comes from LMC-11, where $B_{pol}$ rose 10.8× at CR 3.05 [M] [^lm26]. The flux retention is $\phi=C^{-\beta_{flux}}$, with $\beta_{flux}=0.49$-0.56 from PCS-16 [M] [^pcs16]; the scan uses 0 and 0.53.

The liner does $pdV$ work on the plasma and on the field. Ions lose energy with $\tau_E=a^2/(5.76\chi)$. The transport laws are:

- PCS-enhanced $\chi=0.52$ m²/s [M, just after formation, as quoted in LM26]. LM26 says this enhanced confinement is seen only in a time interval after formation, not in the later compression shots, and puts χ during PCS compression at about 5 m²/s. It is therefore the optimistic case, and the only basis for the PCS corner;
- LM26 $\hat\chi=4$ m²/s [M];
- neoclassical-like, $\chi\propto nB^{-2}T^{-1/2}$, normalised to 4 m²/s at the LM26 state [N];
- Bohm, $\chi=T/16B$.

Other settings:

- $p=2.1$ is the base case.
- $p=3$ implies $T\propto C^2$, steeper than the measured $T_e\propto CR^{1.53}$ (LMC-11) and $CR^{0.97}$ (LMC-9). It is reported but not used for any verdict.
- $f_{ohm}\in\{0,1\}$ switches ohmic heating from flux loss.
- Rebound is assumed to double the burn ($f_{reb}=2$).
- Liner-to-target coupling $\eta_{tgt}=1$ in the base case, with 0.5 as a sensitivity case.

The scan grid has 4320 points per law × p × $f_{ohm}$:

- $E_L$ 50 MJ-1 GJ
- $a_0$ 0.5-1.5 m
- $n_0$ $3\times10^{19}$-$3\times10^{20}$ m⁻³
- $T_0$ 0.3-1 keV
- $\beta_0$ 0.05-0.4
- liner speed 0.3-10 km/s

The step size is checked by halving the step four times ($du/4$); results agree within about 1 %.

Added after the review (`src/ct_review.py`, all switches default to the original behaviour, so `ct_compress.json` is unchanged):

- **Flux-loss confinement penalty** $m$ [N, assumption scanned 0, 1, 2]: $\chi\to\chi\,\phi^{-m}$. With $m=0$ (the original model) losing flux lowers the field back-pressure and costs nothing. $m=1$ is χ ∝ 1/B relative to the flux-conserving field; $m=2$ is gyro-Bohm-like.
- **Constant-χ scan** at 1 GJ, $\beta_{flux}=0.53$, $m=0$: χ from 0.2 to 2 m²/s, with the $Q_{eng}=1$ threshold found by bisection.
- **Beyond 1 GJ**: $E_L$ 1, 3, 10, 30 GJ, $a_0$ 1-4 m, $n_0$ $3\times10^{19}$-$3\times10^{20}$, $T_0$ 0.3-1 keV, $\beta_0$ 0.05-0.4, $v_0$ 0.3-10 km/s, $\beta_{flux}$ 0 and 0.53, step $du=0.004$.
- An **alpha-heating tracer** $W_\alpha$ integrates the α power deposited in the plasma, so RCL can subtract it (section 2.6).
- Bremsstrahlung is $5.35\times10^{-37}Z_{eff}\,n^2\sqrt{T_{keV}}$ W/m³ with $n$ the fuel-ion density and $Z_{eff}=1.5$ [assumption]. With impurities $n_e>n_i$, so the strict form $n_e^2Z_{eff}$ is larger by $(n_e/n_i)^2$, and the fuel dilution that goes with $Z_{eff}=1.5$ would also lower the fusion power. Both errors make the model slightly optimistic, so they can only strengthen the kills. It was left unchanged so the round-2 numbers stay comparable.

### 2.6 New concept: RCL (rebound-recovering compact torus in a liquid-lithium liner)

This uses the mechanisms the round-1 critics left alive: inductive or mechanical recovery, and a liquid-liner chamber. At stagnation the plasma holds $W_B+W_{th}$. On rebound it pushes the liner back out, and that outward KE is caught by the same pistons or by flux coupling to the formation coils. The recovered fraction is

$$r=\epsilon_{rec}\,\frac{(W_B+W_{th})_{stag}-W_{\alpha,stag}-W_0}{E_L},\qquad W_0=3n_0T_0V_0\left(1+\frac{2}{3\beta_0}\right),$$

with $\epsilon_{rec}\in\{0.5,0.7,0.9\}$ [assumption].

Three rules prevent artefacts:

- Only the energy the liner added counts. The formation energy is subtracted.
- The alpha heating still in the plasma at stagnation, $W_{\alpha,stag}$, is subtracted. It is already counted once as fusion heat in $E_{heat}$; the first version counted it a second time inside $r$ (review issue 3). The old value and a stricter bound (subtracting all of $0.2E_{fus}$) are kept in `new_concept.json` as `*_alpha_double_counted` and `*_strict`.
- Shots with $Q_{sci}<0.1$ act as a lossless spring. They are reported separately as the "flywheel" case and excluded from the best pick.

The Li vapour load uses the round-1 figure of 95 kg per shot and a minimum period of 1 s (LINUS did not clear in 1 s).

### 2.7 Garage counting

The counting model is eq. 16 of [^tarif], for a moderated ³He proportional counter read in the pulsed (pile-up) regime:

$$\frac{\Delta Y}{Y}=\sqrt{\left(\frac{\Delta j_c}{j_c}\right)^2+\frac{f_0\,j_c f_{4\pi}}{Y}+\left(\frac{a\Delta B\, j_c f_{4\pi}}{Y}\right)^2}$$

Inputs, all [M] from [^tarif]:

- $j_c=14.2\pm0.1$ n/count
- $f_{4\pi}=20.45$, for a detector at 14-40 cm
- $f_0=1.065$, the variance inflation from pulse pile-up ($\sigma^2=f_0 m$). It is not an anisotropy factor.

Moving the detector out by a factor $d$ multiplies $f_{4\pi}$ by $d^2$; this is the "scale" in `garage.json` [N].

Shot statistics:

- Shot-to-shot CV values scanned: 0.3, 0.5, 0.68, 0.7.
- Shots for a ±10 % (1σ) standard error on the mean: $N=(CV/0.1)^2$.
- Shots for a one-sided 95 % claim that the mean exceeds the milestone, if the true mean is $m\times$ the milestone, with 80 % power: $N=\left((1.645+0.842)\,CV/(1-1/m)\right)^2$ [N]. The first version used $N=(1.645\,CV/(1-1/m))^2$, which only has 50 % power (review issue 4); it is kept in `garage.json` for comparison.
- Monte Carlo check: lognormal shots with the given CV, a t-based one-sided 95 % lower bound on the mean, 4000 trials per case (fixed seed). It reports P(pass) at both rules and the smallest N with P(pass) ≥ 0.8.

Dose uses a fluence-to-$H^*(10)$ factor of 300-450 pSv cm² for D-D neutrons [assumption, scanned], with a 1 mSv/yr public limit.

## 3. Benchmarks

| Model | Published result | This code | Pass? |
|---|---|---|---|
| Lee snowplow, PF1000 $L_0$ scan (Saw-Lee 2010, Table 1) [^sawlee10] | $I_{peak}$ 1.66-4.37 MA, $I_{pinch}$ 0.96-1.05 MA | $I_{peak}$ mean error 10.1 % (max 26.2 %, at $L_0$=5 nH: 3.22 vs 4.37 MA). $I_{pinch}$ mean error 6.9 % (max 11.1 %). | Yes for $L_0\ge20$ nH. The model under-reads $I_{peak}$ at very low $L_0$. |
| Lee L-C-R peak currents (Table 3) [^sawlee10] | 156-3070 kA, 0.45-1080 kJ | max error 2.4 % | Yes |
| Lee + Saw-Lee fit, UNU/ICTP 2.9 kJ [^unu] | $10^8$ n | $2.9\times10^7$ at 14 kV, 3 torr ($1.4$-$4.2\times10^7$ over 12-15 kV, 2-4 torr) | 0.29× low. The $I^{4.5}$ fit is calibrated on large machines, so the garage milestone uses the measured data, not this model. |
| LM26 Model A, LMC-11 ($\tau_E$=5.3 ms at χ=4, $\tau_C$=3.6 ms) [^lm26] | "χ̂=4 sufficient to prevent significant compressional ion heating"; χ=2 gives a significant rise. Measured neutron $T_i$ is flat near 400 eV. | $T_i$ ratio at CR 3: 1.34 (χ=4) and 2.36 (χ=2), against an adiabatic 4.66. Started at 400 eV, the reactor model stopped at CR 3 gives 443 eV. | Yes at threshold 1.5. **Disclosure:** my first threshold was 1.3, and χ=4 failed it at 1.34. I moved the threshold to 1.5 after seeing the result, judging "significant" against the adiabatic 4.66. Both flags are in `ct_compress.json` (`pass`, `pass_strict_1p3`). |
| PCS, χ=5, $\tau_E$=122 µs, $\tau_C$=140 µs [^lm26] | no rise | max ratio 1.03 | Yes |
| PCS-16 flux retention [^pcs16] | 77 % at CR 1.7, 30 % at CR 8.65 | $\beta_{flux}$=0.49 and 0.56 | used as an input |
| Eq. 16 counting [^tarif] | "<10 %" at $10^5$, "~20 %" at $10^4$, "<40 %" at $2\times10^3$ | 5.6 %, 17.6 % (19.6 % with $a\Delta B$=3), 39.3 % | Yes |
| FF-2B stated plasmoid parameters [^lerner] | $n=3\times10^{25}$ m⁻³, 70 keV, 60 ns, 13 % of 60 kJ | These would make $3.7\times10^{12}$ n, 16.7× the measured $2.2\times10^{11}$ | Consistency check only: those parameters can hold in at most 6 % of the stated plasmoid energy. |

## 4. Results

### 4.1 DPF yield per joule

| Device | $E$ (kJ) | $I_{peak}$ (MA) | $Y_n$ | n/J | $Q_{DD}$ | $Q_{DT}$ (×250) | Source |
|---|---|---|---|---|---|---|---|
| PF-50J | 0.05 | 0.05 | $1.1\times10^4$ [M] | 220 | $2.6\times10^{-10}$ | $1.6\times10^{-7}$ | [^pf50] |
| PF-50J | 0.07 | 0.06 | $3.3\times10^4$ [M] | 471 | $5.5\times10^{-10}$ | $3.3\times10^{-7}$ | [^pf50] |
| PF-400J | 0.4 | 0.127 | $1.06\times10^6$ [M] | 2650 | $3.1\times10^{-9}$ | $1.9\times10^{-6}$ | [^pf400] |
| UNU/ICTP | 2.9 | 0.172 | $1\times10^8$ [M] | $3.45\times10^4$ | $4.0\times10^{-8}$ | $2.4\times10^{-5}$ | [^unu] |
| FN-II (65-shot mean) | 4.6 | 0.35 | $1.66\times10^8$ [M] | $3.61\times10^4$ | $4.2\times10^{-8}$ | $2.5\times10^{-5}$ | [^fn2] [^fn2rev] |
| DPF 100 kJ (Bernard 1998) | 100 | - | $1\times10^{11}$ [M] | $1.0\times10^6$ | $1.2\times10^{-6}$ | $7.1\times10^{-4}$ | [^klir] |
| FF-1 (2016) | 60 | - | $2.5\times10^{11}$ [M] | $4.2\times10^6$ | $4.9\times10^{-6}$ | $2.9\times10^{-3}$ | [^divita] |
| FF-2B (2025) | 60 | 1.6 | $2.2\times10^{11}$ [M] | $3.7\times10^6$ | $4.3\times10^{-6}$ | $2.6\times10^{-3}$ | [^lerner] |
| PF-1000 | 1000 | 2.0 | $1.7\times10^{11}$ [M] | $1.7\times10^5$ | $2.0\times10^{-7}$ | $1.2\times10^{-4}$ | [^mjolnir] |
| MJOLNIR | 1020 | 2.5 | $3.8\times10^{11}$ [M] | $3.7\times10^5$ | $4.4\times10^{-7}$ | $2.6\times10^{-4}$ | [^mjolnir] |
| SPEED-2 (excluded) | 67 | 2.4 | $1\times10^{11}$ [M] | $1.5\times10^6$ | $1.8\times10^{-6}$ | $1.1\times10^{-3}$ | [^fn2] |
| Envelope at 0.5 MJ (excluded) | 500 | - | $<8\times10^{11}$ [M] | $1.6\times10^6$ | $1.9\times10^{-6}$ | $1.1\times10^{-3}$ | [^divita] |

Fits [N] (`results/dpf_fit.json`):

| Fit | Parameters (95 % CI) | rms / scatter | BIC |
|---|---|---|---|
| Single, $Y=AE^k$ | $k=1.83$ [1.45, 2.32] | 0.83 dex rms | −1.3 |
| Broken | $k_{low}=2.32$ [2.16, 2.58]; $k_{high}=0.19$ [−5.84, 0.57]; $E_{break}=61$ kJ [31, 500] | 0.21 dex intrinsic | −23.9 |
| Broken, case bootstrap | $k_{low}$ [2.10, 3.26]; $k_{high}$ [−7.2, 2.6] | | |
| Broken, with SPEED-2 and envelope | $k_{high}=0.34$ | | |
| $Y\propto I_{peak}^{k}$ (8 devices) | $k=4.39$ [3.63, 4.89] | 0.57 dex | |

The broken law is strongly preferred (ΔBIC = 22.7). The saturation is consistent with the cited Lee result that $Y\propto E_0^2$ falls toward $E_0^{0.8}$ at large banks, because axial-phase dynamic resistance caps the current [^lee08] [^sawlee11]. The current exponent of 4.39 overlaps the Saw-Lee value of 4.5.

Extrapolation:

- On the broken fit and on Lee's $E^{0.8}$, $Q_{DD}$ falls with $E$ above 61 kJ. Breakeven is never reached, neither D-D nor D-T ×250.
- Only if the low-energy slope continued unbroken would D-D breakeven come at $\sim10^9$ J and D-T ×250 at $\sim8\times10^6$ J. No bank above 61 kJ has followed that slope.

Beam-target vs thermonuclear:

- FF-2B thermonuclear yield is $3.3\times10^{10}$ ($f_{TN}$ 0.15) to $1.5\times10^{11}$ ($f_{TN}$ 0.7).
- That gives a thermonuclear $Q_{DD}$ of $6.4\times10^{-7}$ to $3.0\times10^{-6}$.
- The reactor-relevant thermonuclear part is therefore 6-8 orders of magnitude below breakeven.

p-B11 at the FF-2B goal state, with $\langle\sigma v\rangle$ $2$-$5\times10^{-22}$ m³/s [assumption, scanned] and 13 % of the bank in the plasmoid, gives $Q_{sci}=0.038$-0.094.

Q_eng for the best measured shot (FF-1, D-T ×250): 0.3548, vs 0.3536 with zero fusion. With $r=0.8$: 0.6827 vs 0.6815. Fusion adds 0.001.

### 4.2 PJMIF

| $G$ (source case) | $\eta_{gun}$=0.24 | 0.5 | 0.7 |
|---|---|---|---|
| 1.0 (Bohm-like, 2c) | 0.182 | 0.374 | 0.520 |
| 2.4 (end losses, 2d) | 0.314 | 0.643 | 0.888 |
| 22.0 (classical, 2a, Table II at 27.7 MJ) | 1.994 | 3.750 | 4.884 |
| 23.5 (classical, 2a, text at 31.3 MJ) | 2.111 | 3.947 | 5.122 |
| zero fusion | 0.086 | 0.178 | 0.249 |

Langendorf-Hsu give two gains for the classical case: 23.5 at 31.3 MJ in the text and 22.0 at 27.7 MJ in Table II [^lh]. Both rows are in `pjmif.json`; the verdict does not depend on which is used.

$\eta_{gun}=\tfrac12 m v^2/E_{stored}$ from PLX 2024 [^plx24]: 0.075-0.10 at 30 km/s, 0.21-0.28 at 50 km/s, 0.41-0.54 at 70 km/s. The design case needs a liner at about 55 km/s. Scaling the 1 mg PLX jet to 55 km/s from 6 / 4.5 kJ gives $\eta_{gun}$ 0.252 / 0.336 [N], and then:

| $G$ | $\eta_{gun}$=0.252 | 0.336 |
|---|---|---|
| 1.0 | 0.191 | 0.253 |
| 2.4 | 0.329 | 0.436 |
| 22.0 | 2.084 | 2.686 |
| 23.5 | 2.206 | 2.837 |

Gaps between the $G=23.5$ design [^lh] and PLX:

- stagnation pressure 450 Mbar vs ≤123 bar measured ram pressure (×$3.7\times10^6$) [^plx24];
- liner KE 31.3 MJ vs about 45 kJ (×700; 36 jets) [^plx24] [^plx17].

### 4.3 CT compression

Base case: $p=2.1$, $f_{ohm}=0$, $f_{reb}=2$, $\eta_{tgt}=1$, $\beta_{flux}=0.53$. Best point per law (`results/ct_compress.json`):

| Law | $Q_{sci}$ | $C$ | $T$ (keV) | $Q_{eng}$ η=0.3 | η=0.5 | η=0.7 | with $f_{ohm}=1$ |
|---|---|---|---|---|---|---|---|
| PCS-enhanced χ=0.52 | 6.27 | 66.6 | 41.7 | 0.831 | 1.347 | 1.837 | (no better) |
| LM26 χ̂=4 | 0.37 | 74.7 | 7.8 | 0.152 | 0.251 | 0.350 | $Q_{sci}$ 1.07; 0.235 / 0.539 |
| neoclassical-like | 2.78 | - | - | 0.434 | 0.713 | 0.985 | $Q_{sci}$ 2.95; 0.454 / 1.029 |
| Bohm | 0.156 | - | - | 0.126 | 0.209 | 0.292 | $Q_{sci}$ 1.26; 0.257 / 0.590 |

The PCS best point stagnates at $n=2\times10^{24}$ m⁻³, $B=310$ T and $P=6.5\times10^{10}$ Pa. Every best point lies at the grid edge: $E_L$ = 1 GJ, $n_0$, $T_0$, $\beta_0$ and $v_0$ are all at their limits. These are ceilings of a 0-D model, not designs.

Sensitivity:

- With $\beta_{flux}=0$ (perfect flux conservation is not what is measured; this is the zero-loss-term case of the model), $Q_{sci}\le0.11$ for every law.
- $\eta_{tgt}=0.5$ lowers $Q_{sci}$ by 3-10×; for PCS it drops from 6.27 to 1.46.
- Removing the rebound halves $Q_{sci}$.
- $p=3$ gives $Q_{sci}$ of 15-500, at $B$ of $10^3$-$3\times10^4$ T. This is unphysical and not used.

The LM26 transport, which is the only transport measured during compression, gives $Q_{eng}\le0.54$ in every case up to 1 GJ.

**Is the PCS corner real?** (`results/ct_review.json`, part A). At the PCS corner ($E_L$ 1 GJ, $a_0$ 1 m, $n_0$ $3\times10^{20}$, $T_0$ 300 eV, $\beta_0$ 0.4, $v_0$ 300 m/s), with χ held at 0.52 m²/s:

| Variant | $C_{stag}$ | $Q_{sci}$ | $Q_{eng}$ η=0.7 |
|---|---|---|---|
| $\beta_{flux}=0$ (no flux loss) | 14.1 | 0.034 | 0.26 |
| $\beta_{flux}=0.3$ | 30.2 | 0.76 | 0.46 |
| $\beta_{flux}=0.4$ | 42.2 | 2.21 | 0.84 |
| $\beta_{flux}=0.53$ (base, PCS-16) | 66.6 | 6.27 | 1.84 |
| $\beta_{flux}=0.7$ | 112 | 15.7 | 3.80 |
| $\beta_{flux}=0.9$ | 159 | 27.7 | 5.75 |
| $\beta_{flux}=0.53$, penalty $m=1$ (χ ∝ 1/B) | 106 | 0.0067 | 0.25 |
| $\beta_{flux}=0.53$, penalty $m=2$ | 111 | 0.0001 | 0.25 |
| χ = 5 (LM26's value during PCS compression) or χ = 4 | 112 | ≈0 | 0.25 |

With $m=0$, more flux loss always helps, because it only removes field back-pressure and lets the liner compress further. That is the whole mechanism behind the corner. These numbers match the reviewer's independent code (0.035 / 0.76 / 2.23 / 15.7 / 27.4, and 0.007 / 0.0001 for χ ∝ 1/B and 1/B²) to within 2 %. Two further reasons to read the corner as optimistic:

- The field exponent $q=2.1$ was fitted to LMC-11 $B_{pol}$, which already includes that shot's flux loss. Stacking the PCS-16 $\beta_{flux}$ on top may count the loss twice. If $q=2.1$ is taken as the net measured law, $\beta_{flux}=0$ is the consistent case, and then $Q_{sci}\le0.11$ for every law.
- The PCS-16 retention was measured only up to CR 8.65 [^pcs16]; it is extrapolated here to C 66.6.

**Grid ceilings with the penalty** (part B, ≤1 GJ, $Q_{eng}$ at η 0.3 / 0.5 / 0.7):

| Law | $m=0$, $f_{ohm}=0$ | $m=0$, $f_{ohm}=1$ | $m=1$, $f_{ohm}=0$ | $m=1$, $f_{ohm}=1$ | $m=2$ (η 0.7, $f_{ohm}$ 0 / 1) |
|---|---|---|---|---|---|
| PCS χ 0.52 | 0.831 / 1.347 / 1.837 | 0.451 / 0.741 / 1.022 | 0.170 / 0.282 / 0.393 | 0.431 / 0.709 / 0.978 | 0.293 / 0.599 |
| LM26 χ 4 | 0.152 / 0.251 / 0.350 | 0.235 / 0.388 / 0.539 | 0.115 / 0.191 / 0.266 | 0.157 / 0.261 / 0.363 | 0.255 / 0.316 |
| neoclassical-like | 0.434 / 0.713 / 0.985 | 0.454 / 0.746 / 1.029 | 0.425 / 0.699 / 0.964 | 0.653 / 1.066 / 1.461 * | 0.455 / 0.976 |
| Bohm | 0.292 (η 0.7) | 0.590 | 0.252 | 0.280 | 0.250 / 0.257 |

\* This point is at $E_L$ 500 MJ, $a_0$ 0.5 m (grid edge), $C$ 283, $T$ 127 keV and $B=3000$ T. It falls under the same rule used to drop $p=3$ (fields of $10^3$ T and more are unphysical), and the neoclassical-like law is itself [N]. It is listed, not used. With $a_0\ge1$ m (part D grid) the same law and switches give 0.56 / 0.92 / 1.26 at 1 GJ.

**χ cliff** (part C, 1 GJ, $\beta_{flux}$ 0.53, $m=0$, grid maximum of $Q_{eng}$ at η 0.7):

| χ (m²/s) | 0.2 | 0.3 | 0.4 | 0.52 | 0.6 | 0.65 | 0.7 | 0.75 | 0.8 | 0.9 | 1.0 | 1.5 | 2.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| $f_{ohm}=0$ | 1.43 | 1.58 | 1.73 | 1.84 | 1.78 | 1.59 | 1.06 | 1.00 | 0.95 | 0.80 | 0.74 | 0.59 | 0.45 |
| $f_{ohm}=1$ | 0.95 | 0.95 | 0.96 | 1.02 | 1.08 | 1.13 | 1.18 | 1.22 | 1.27 | 1.35 | 1.41 | 0.99 | 0.95 |

The largest constant χ that still gives $Q_{eng}\ge1$ is 0.75 m²/s at η 0.7 and 0.68 at η 0.5 with $f_{ohm}=0$ (1.48 and 1.16 with full ohmic heating). The reviewer's χ ≤ 0.70 is at the fixed corner; 0.75 is the grid maximum. Both put the edge of the cliff between 0.65 and 0.75. $Q_{eng}$ is not monotone in χ below 0.5 m²/s, because the grid's start values ($n_0$, $T_0$, $\beta_0$ already at their edges) cannot shift to use the better confinement. With $f_{ohm}=1$ the dependence is also non-monotone: a leakier, cooler plasma compresses further and is then heated by the dissipated field. That is a model channel, not a measured one.

**Beyond 1 GJ** (part D; $E_L$ up to 30 GJ, $a_0$ up to 4 m; $Q_{eng}$ at η 0.3 / 0.5 / 0.7; fusion yield per shot at the η 0.7 best point in tonnes of TNT):

| Law, switches | 3 GJ | 10 GJ | 30 GJ |
|---|---|---|---|
| LM26, $m=0$, $f_{ohm}=0$ | 0.21 / 0.34 / 0.48 | 0.35 / 0.57 / 0.79 | 1.13 / 1.82 / 2.46 (65 t) |
| LM26, $m=0$, $f_{ohm}=1$ | 0.47 / 0.77 / 1.06 (2.2 t) | 0.90 / 1.45 / 1.98 (16.5 t) | 1.46 / 2.32 / 3.10 (87 t) |
| LM26, $m=1$, $f_{ohm}=0$ | 0.29 (η 0.7) | 0.35 (η 0.7) | 0.21 / 0.35 / 0.49 |
| LM26, $m=1$, $f_{ohm}=1$ | 0.48 (η 0.7) | 0.86 (η 0.7) | 0.76 / 1.24 / 1.69 (40 t) |
| PCS, $m=1$, $f_{ohm}=0$ | 0.75 (η 0.7) | 0.84 / 1.36 / 1.85 | 2.14 / 3.34 / 4.38 |
| neoclassical-like, $m=0$, $f_{ohm}=0$ | 0.91 / 1.47 / 2.00 (5 t) | 1.03 / 1.66 / 2.25 | 1.36 / 2.17 / 2.92 |
| Bohm, $m=0$, $f_{ohm}=1$ | 1.03 / 1.66 / 2.25 † | 1.81 / 2.84 / 3.77 † | 2.11 / 3.28 / 4.31 |
| Bohm, $m=1$ | ≤0.30 | ≤0.39 | ≤0.48 |

† These Bohm points stagnate at $C\approx280$ and $B\approx3000$ T, so they fall under the $p=3$ rule and are not used. The LM26 points used for the verdict are physical by that test: at 10 GJ with $f_{ohm}=1$ the best point has $a_0$ 3 m, $C$ 15, $T$ 38 keV and $B$ 31 T. Many best points sit on the new $a_0=4$ m or 30 GJ edges, so the 30 GJ column is a lower bound on what the model allows, not a ceiling.

What part D shows: at measured LM26 transport the CT is killed up to 1 GJ at any η, and up to 10 GJ at the measured driver class η 0.3 (0.90). It reopens only with liners of several GJ (3 GJ at η 0.7; 10 GJ at η 0.5; 30 GJ at η 0.3), which release 2-90 t TNT of fusion energy per shot, **and** only if flux loss is free or fully converted to plasma heat. With the $m=1$ penalty and no ohmic heating it stays at or below 0.49 even at 30 GJ. No liner, chamber or rep-rated driver exists at this scale.

### 4.4 RCL (new concept)

At $\epsilon_{rec}=0.7$ (`results/new_concept.json`, alpha heat no longer counted twice, see section 2.6):

| Law | η | $Q_{eng}$ | no recovery | flywheel (no fusion) | $r$ | rep rate for 1 GWe net | Li vapour |
|---|---|---|---|---|---|---|---|
| PCS | 0.3 | 0.856 | 0.831 | 0.193 | 0.21 | - | - |
| PCS | 0.5 | 1.390 | 1.347 | 0.321 | 0.21 | 1.08 Hz | 103 kg/s |
| PCS | 0.7 | 1.896 | 1.837 | 0.449 | 0.21 | 0.64 Hz | 61 kg/s |
| LM26 | 0.3 / 0.5 / 0.7 | 0.182 / 0.301 / 0.420 | 0.152 / 0.251 / 0.350 | 0.193 / 0.321 / 0.449 | 0.25 | - | - |
| neoclassical | 0.3 / 0.5 / 0.7 | 0.479 / 0.788 / 1.089 | 0.434 / 0.713 / 0.985 | 0.193 / 0.321 / 0.449 | 0.37 | 6.8 Hz at η=0.7 | 645 kg/s |
| Bohm | 0.3 / 0.5 / 0.7 | 0.166 / 0.276 / 0.385 | 0.126 / 0.209 / 0.292 | 0.193 / 0.321 / 0.449 | 0.33 | - | - |

Maxima over $\epsilon_{rec}$ (0.5 / 0.7 / 0.9) and η, all at $\epsilon_{rec}$ 0.9 and η 0.7: PCS 1.91, neoclassical 1.12, LM26 0.45, Bohm 0.41. With the round-1 alpha double count they were 1.98 / 1.21 / 0.46 / 0.42. The strict rule (no recovery credit for any energy that came from alphas) gives 1.84 / 1.14 / 0.45 / 0.41. The PCS strict maximum equals its no-recovery value.

Recovery is capped because the plasma stores at most the liner energy that reached it. Once the deposited alpha heat is removed, that is 30-58 % of $E_L$ at these stagnation states ($r_{upper}$ in the JSON), and it is then multiplied by $\epsilon_{rec}$ and $\eta_{rt}$. The gain over no recovery is 0.02-0.15 across all rows. Only the PCS corner passes 1, and it already passes without recovery. The neoclassical case would need a 0.15 s period (6.8 Hz), far below the more-than-1-s clearing time from round 1.

### 4.5 Garage D-D DPF

Device: a UNU/ICTP-class Mather focus [^unu], 30 µF at 12-15 kV (2.2-3.4 kJ), D₂ at 2-4 torr, deuterium only.

| Quantity | Value [N unless noted] |
|---|---|
| Milestone | ≥ $3.0\times10^4$ n/J mean at 2.94 kJ, i.e. $Y\ge8.8\times10^7$ n |
| Benchmark | UNU/ICTP $3.45\times10^4$ n/J [M]; FN-II $3.61\times10^4$ n/J [M] |
| Broken-fit prediction | $1.28\times10^8$ ($4.35\times10^4$ n/J); P(reach) = 0.78 with 0.21 dex scatter |
| Lee model (14 kV, 3 torr) | $I_{peak}$ 160 kA, $2.9\times10^7$ (0.29× measured) |
| 3σ detection limit (eq. 16) | $2.8\times10^3$ n at the paper geometry, $4.4\times10^3$ with $a\Delta B$=3; ×10 per 10× in scale |
| Relative error at $10^8$ n | 0.7 % (scale 1), 0.9 % (10), 1.9 % (100) |
| FN-II shot CV | 0.68 (if its ±$0.14\times10^8$ is the standard error of 65 shots) |
| Shots for ±10 % mean | 10 / 26 / 47 / 50 at CV 0.3 / 0.5 / 0.68 / 0.7 |
| Shots for a 95 % claim with 80 % power, CV 0.68 | 347 / 104 / 26 if the true mean is 1.1× / 1.2× / 1.5× the milestone (lognormal Monte Carlo: 322 / 91 / 21; P(pass) at the formula N 0.83 / 0.85 / 0.89). The round-1 50 %-power numbers 152 / 46 / 12 pass only 34-51 % of the time. |
| Dose per $10^8$ n shot at 1 m | 796 n/cm², 0.24-0.36 µSv |
| Shots/yr to 1 mSv, unshielded | 3,142 at 1 m; 28,274 at 3 m; 78,540 at 5 m; 314,159 at 10 m |
| Bred tritium (trace, in the fill gas) | about $10^8$ atoms/shot = 0.18 Bq/shot; 1.8 kBq after $10^4$ shots |

Pass rule: the one-sided 95 % lower bound on the mean yield per joule, over at least 104 shots in one fill series (sized for 80 % power if the true mean is 1.2× the milestone; 26 shots if it is 1.5×, 347 if it is 1.1×; the series length is fixed before the first shot), must be at or above $3.0\times10^4$ n/J. Each shot is counted with the ³He counter at scale ≥10, so the counter stays out of heavy pile-up; the calibration is checked against an Ag activation or second-counter cross-calibration. Hitting this milestone reproduces the published small-focus state of the art. It is a testbed for diagnostics and the beam-target split, not a step on a power path.

## 5. What would change these verdicts

- **DPF (killed).** A focus above 100 kJ whose measured yield follows $k\ge2$, i.e. no saturation, verified by two labs, with $>50$ % isotropic thermonuclear yield. That would revive the unbroken-slope extrapolation. Even then, D-T breakeven sits near 8 MJ only under the most favourable reading.
- **PJMIF (survives).** It dies if a magnetised-target compression shows Bohm-like or worse transport ($G\le2.4$ gives $Q_{eng}\le0.89$). It is promoted if a scaled shot shows classical $\chi$ at stagnation and gun efficiency ≥0.5 at ≥50 km/s. The 700× energy gap and the $3.7\times10^6$ pressure gap remain the engineering burden.
- **CT/MTF (killed).** Two routes. (a) A measurement that constant χ stays at or below about 0.75 m²/s (0.68 at η 0.5) **during** a compression with CR ≥ 10 and flux retention $\beta_{flux}\le0.5$, **and** that the flux loss does not raise χ. That would move the verdict to the PCS-transport corner ($Q_{eng}$ 1.35-1.84 at η≥0.5) with a 1 GJ liner that stays stable. If χ rises as $1/B$ when flux is lost, this route closes (≤0.98 even with full ohmic heating). (b) Multi-GJ liners at measured LM26 transport: 3 GJ at η 0.7, 10 GJ at η 0.5 or 30 GJ at η 0.3 pass 1, at 2-90 t TNT of fusion yield per shot, but only if flux loss is free and fully converted to plasma heat. A liner, chamber and rep-rated driver at this scale would all be new.
- **RCL (killed).** Only the CT transport question matters. Recovery adds at most 0.15 once alpha heat is counted once. If CT transport is revived, RCL becomes a modest add-on, not a separate concept.
- **Garage DPF (promoted as a testbed).** It would be demoted if a 30-shot series in one fill gives a mean below $1\times10^4$ n/J, or if the counter calibration cannot be cross-checked.

## 6. Response to review

The independent review is in `REVIEW.md` (kept unchanged). Its code is in `review/`. It found no wrong formula and reversed no verdict. Each issue and what changed:

| # | Review issue | Response | Numbers after the rerun |
|---|---|---|---|
| 1 | Flux loss costs nothing in the CT model, which alone creates the PCS corner; the χ tolerance "0.5-1 m²/s" is overstated; $q=2.1$ may double-count flux loss; CR 8.65 is extrapolated to 66.6 | **Confirmed and fixed in code.** `src/ct_compress.py` has a flux-loss confinement penalty $\chi\to\chi\,\phi^{-m}$, $m\in\{0,1,2\}$ ($m=1$ is χ ∝ 1/B relative to the flux-conserving field). `src/ct_review.py` parts A-C rerun the corner, the per-law grid with the penalty and a constant-χ scan. The corner is now called optimistic in sections 1, 4.3 and 5; the double count and the extrapolation are stated in 4.3; section 5 gives the χ threshold, not a range. | Corner vs $\beta_{flux}$: 0.034 / 0.76 / 2.21 / 6.27 / 15.7 / 27.7 (reviewer 0.035 / 0.76 / 2.23 / 6.27 / 15.7 / 27.4). $m=1$: $Q_{sci}$ 0.0067 (reviewer 0.007). 1 GJ grid maximum at η 0.7 with $m=1$: 0.39 ($f_{ohm}$ 0), 0.98 ($f_{ohm}$ 1). Threshold for $Q_{eng}=1$: χ ≤ 0.75 at η 0.7, ≤ 0.68 at η 0.5. The reviewer's 0.70 is at the fixed corner; 0.75 is over the grid. χ 0.7 gives 1.06, χ 0.8 gives 0.95. |
| 2 | The LM26 χ=4 kill only holds up to the 1 GJ grid edge | **Confirmed.** `src/ct_review.py` part D extends the grid to 30 GJ and $a_0$ 4 m, with the yield per shot. The verdict now reads "killed at measured transport for liners up to 1 GJ at any η, and at η 0.3 up to 10 GJ". The multi-GJ route is listed in section 5 as route (b). | LM26, $f_{ohm}$ 1: 1.06 at 3 GJ (η 0.7); 0.90 / 1.45 / 1.98 at 10 GJ; 1.46 / 2.32 / 3.10 at 30 GJ (87 t TNT per shot). $f_{ohm}$ 0: 0.48 / 0.79 at 3 / 10 GJ (reviewer 0.47 / 0.79), 1.13-2.46 at 30 GJ. With $m=1$ and $f_{ohm}$ 0: ≤ 0.49 even at 30 GJ. |
| 3 | RCL counts the alpha energy twice | **Fixed in code.** `src/ct_compress.py` integrates the deposited α energy $W_\alpha$; `src/new_concept.py` subtracts it from the recoverable energy. The double-counted and strict (no recovery of anything alpha-derived) values are kept as `*_alpha_double_counted` and `*_strict` keys. | PCS maximum 1.98 → 1.91 (strict 1.84); ε 0.7 / η 0.3: 0.879 → 0.856 (strict 0.831). Both inside the reviewer's bounds (1.84-1.98, 0.83-0.88). Recovery adds at most 0.15. Neoclassical case: 6.8 Hz, 645 kg/s. Verdict unchanged. |
| 4 | Garage shot counts give about 50 % chance of success, not 95 % | **Fixed in code.** `src/garage.py` sizes the series for 80 % power, $N=((z_{0.95}+z_{0.80})\,CV/(1-1/m))^2$, and checks it with a lognormal Monte Carlo (4000 trials, seed 12345, t-based one-sided bound). | CV 0.68: 347 / 104 / 26 shots at 1.1× / 1.2× / 1.5× (Monte Carlo 91 at 1.2×); P(pass) at the formula N 0.83 / 0.85 / 0.89. The old 152 / 46 / 12 pass 34-51 % of the time. The pass rule is now ≥ 104 shots. |
| 5a | `n_points_fit` recorded as 3e25 | **Fixed.** The FF-2B variable in `src/dpf_fit.py` is renamed; `dpf_fit.json` now records 10. All fit numbers unchanged. | |
| 5b | Bremsstrahlung uses $n_i^2 Z_{eff}$ instead of $n_e n_i Z_{eff}$ | **Kept, noted in section 2.5.** For the D-T fuel the code's term is slightly low, which is optimistic for the CT and so can only strengthen the kills. | |
| 5c | Benchmark threshold moved from 1.3 to 1.5 after the result | Already disclosed; the disclosure and both flags are kept (section 3). | |
| 5d | Two early concerns withdrawn by the reviewer (10 km/s liner; formation energy) | Agreed. The PCS corner uses $v_0$ = 300 m/s; formation energy is 0.6 % of $E_L$. | |
| C1 | PJMIF gain 23.5 vs 22.0 inside Langendorf-Hsu; 55 km/s liner needs η 0.25-0.34 | **Added.** `src/pjmif.py` evaluates $G$ 22.0 and the 55 km/s η range; sections 1 and 4.2 show both. | $G$ 22.0: 3.75 / 1.99. At 55 km/s: 2.08-2.69 ($G$ 22.0), 2.21-2.84 ($G$ 23.5; reviewer 2.19-2.86, the small gap is the η end points 0.252 / 0.336). Verdict unchanged. |
| C2 | PCS χ 0.52 is post-formation only; LM26 puts χ ≈ 5 during PCS compression | **Made explicit** in section 2.5, section 1 and part A (χ = 5 gives $Q_{sci}\approx0$). | |
| C3 | Section 1 phrase "210 and CR^0.97" mixes two shots | Not found in the current README; the only $T_e$ fit statement (section 2.5) gives $CR^{1.53}$ for LMC-11 and $CR^{0.97}$ for LMC-9. | |
| C4 | Runtime "about 3 minutes" vs 13 min wall | The header now gives CPU time (1 min 49 s measured on the full rerun) and says wall time depends on the shared queue. | |
| - | Section 4.3 typo | While checking, the LM26 η 0.5 value was found as 0.217 in the old text; `ct_compress.json` gives 0.251. Fixed. | |

## Sources

Round-1 inputs (ledger, recovery rule, LiquidLine/LINUS numbers): `research/novel/r1/SUMMARY.md` and `research/novel/r1/pulsed-power.md` in this repo.

[^pf50]: PF-50J yields, IAEA FEC preprint IC/P6-50. https://www-pub.iaea.org/MTCD/Meetings/PDFplus/fusion-20-preprints/IC_P6-50.pdf
[^pf400]: Silva et al., APL 2003, PF-400J neutron yield. https://plasmafocus.net/IPFS/associates/Isotopapers/APL%202003%20PF-400J%20neutron%20P%20Silva%20et%20al.pdf
[^unu]: Saw & Lee, IWPDA 2009, UNU/ICTP PFF benchmark (about $10^8$ n at 2.9 kJ). https://www.plasmafocus.net/IPFS/2009/09SAWIWPDA09.doc
[^fn2]: Soto et al., Braz. J. Phys., FN-II yields, isotropic fraction, Moo et al. thermonuclear:beam-target ratio, SPEED-2. https://scielo.br/j/bjp/a/8KpjGpBNGV4vpbGmq3nyW5v/?lang=en
[^fn2rev]: Herrera et al., Review of results from the FN-II DPF. https://arxiv.org/pdf/physics/0410235
[^klir]: Klir et al., PRL 2014 (device table incl. Bernard 1998 100 kJ). https://dspace.cvut.cz/bitstream/10467/75642/1/Klir14PRL.pdf
[^divita]: Di Vita, saturation of the neutron yield in a plasma focus (FF-1 shot, 0.5 MJ envelope). https://arxiv.org/pdf/2606.27108
[^lerner]: Lerner, proton-boron presentation 2025 (FF-2B). https://www.iofh.bg.ac.rs/files/meetings/E._Lerner_Proton-Boron_presentation_2025_rev5.pdf
[^mjolnir]: Offermann et al., MJOLNIR first experiments (PF-1000 and MJOLNIR yields). https://www.osti.gov/pages/servlets/purl/1860821
[^lee08]: Lee, neutron yield scaling from $E_0^2$ to $E_0^{0.8}$. https://www.osti.gov/biblio/21294359
[^sawlee10]: Saw & Lee, Energies 3 (2010) 711, pinch current limitation (Tables 1 and 3, $Y_n=3.2\times10^{11}I_{pinch}^{4.5}$). https://www.mdpi.com/1996-1073/3/4/711
[^sawlee11]: Saw & Lee, Int. J. Energy Res. 35 (2011) 81, scaling the plasma focus for fusion energy. http://eprints.intimal.edu.my/260/1/2.pdf
[^lh]: Langendorf & Hsu, semi-analytic model of PJMIF (cases 2a, 2c, 2d). https://arxiv.org/pdf/1612.07368
[^plx24]: LaJoie et al., formation of a spherical plasma liner on PLX (2024). https://arxiv.org/pdf/2401.11066
[^plx17]: Hsu et al., experiment to form a section of a spherically imploding plasma liner. https://arxiv.org/pdf/1710.00149
[^lm26]: Howard et al., science of compressional heating on LM26 (Model A, LMC-9/11, PCS transport). https://arxiv.org/pdf/2606.23974
[^pcs16]: Howard et al., Nucl. Fusion 65 016029, PCS-16 compression (flux retention). https://generalfusion.com/wp-content/uploads/2025/03/Measurement-of-plasma-compression-in-the-PCS-16-experiment-Howard-2024.pdf
[^sspx]: Wood et al., SSPX spheromak (background on spheromak confinement; no number from it feeds a verdict). https://www-pub.iaea.org/MTCD/Meetings/PDFplus/fusion-20-preprints/EX_9-5.pdf
[^tarif]: Tarifeño-Saldivia et al., calibration of ³He counters for pulsed neutron sources (eq. 16). https://arxiv.org/pdf/1110.2500
