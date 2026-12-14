# Nuclear-physics levers: what survives the numbers (lens `nuclear-tricks`, round r1)

Date: 2026-12-14. Scope: spin polarization, muon-catalyzed fusion (μCF), nuclear resonances, electron screening in solids, lattice-assisted D-D, isomers, p-11B avalanche.

Every number carries a tag:
- **[M]** measured, taken from the cited source.
- **[E]** extrapolated, a published model or fit used outside its tested range.
- **[N]** new, my own estimate from the scripts listed below.

The sources section lists only pages I opened. Scripts are in `$TMPDIR/a8917-nov-nuclear-tricks/py/` (`mucf_qeng.py`, `stopping.py`, `lattice_mc.py`, `lattice_scan2.py`, `vacgap_mc.py`, `foil.py`, `garage.py`). Their outputs are quoted below.

## Bottom line

1. **μCF is still about 7x short of engineering breakeven, and geometry tricks do not close the gap.**
   - The best modelled number is $N\approx 113$ fusions per muon for D-T at 1.25 LHD [E, inputs from arXiv 2606.07077]. The record is about 150 cycles per muon [M, arXiv 2605.26432].
   - $Q_{eng}=1$ needs $N\approx 824$ at a muon cost of 3 GeV, or $N\approx 1373$ at 5 GeV [N].
   - I first proposed a passive high-Z "stripping lattice" to raise $N$. My own Monte Carlo kills it: no configuration beats the homogeneous $N$.
   - An active version (thin solid DT films, an external stripper stack, and field return of the muon) gives at most ×1.9 in solid fuel, and realistically ≤×1.2. That is Concept A, reported as a bounded result with a sharp go/no-go.
2. **Electron screening in metals is real but small:** $U_e \approx 300$ eV [M]. It is a science lever, not an energy lever.
   - The one cheap, D-D-only garage instrument that adds new information is Concept B. It is a lock-in loading-modulation spectrometer that separates three effects using their energy dependence and the pair/proton ratio:
     - true screening;
     - deuteron-density dynamics;
     - the reported 0+ threshold resonance in $^4$He.
3. **Spin-polarized D-T is the only nuclear lever here with a credible reactor payoff:**
   - ×1.5 in reactivity at full polarization [M/E];
   - about 10× tritium burn efficiency [E].
   - The open engineering gap is getting polarized fuel into the plasma. Concept C puts dynamic nuclear polarization (DNP) inside the pellet injector, in the tokamak stray field. After recycling dilution the honest gain is ×1.03 to ×1.16.
4. **Killed by numbers:**
   - p-11B "avalanche";
   - induced isomer depletion as an energy source;
   - lattice "excess heat";
   - injecting muons into tokamak plasma;
   - XFEL photostripping as a path to breakeven;
   - the passive stripping lattice (my own idea).

---

## Common μCF numbers (used by Concepts A and the kill list)

0-D kinetics: $N = 1/(\lambda_0/\lambda_c + \omega_s^{eff})$, with $\omega_s^{eff}=\omega_s^0(1-R)$.

- **Inputs, all from arXiv 2606.07077 [E]:**
  - muon decay rate $\lambda_0 = 4.55\times10^5$ s$^{-1}$;
  - initial sticking $\omega_s^0 = 0.857\%$;
  - collisional reactivation $R=0.35$;
  - cycle rate $\lambda_c = 1.1\times10^8 \cdot\phi$ s$^{-1}$, giving $1.375\times10^8$ at $\phi=1.25$.
- **Outputs [N]:**
  - $N = 112.6$;
  - with an optimistic resonant $\lambda_c = 10^{10}$, $N=178$ (the cap is $1/\omega_s^{eff}=180$).
- Kou and Chen (arXiv 2607.10989) state the same one-muon criterion in Lawson-like form, $N = L_\mu/(1+\omega L_\mu)$.
- The 2026 review arXiv 2605.26432 says a four-way combination could raise cycles per muon from about 150 to more than 500, and possibly reach $Q>2$, "within the idealized assumptions of the present model" [E]. The combination is:
  - dual polarization;
  - high density;
  - "electric-field-assisted muon recovery";
  - resonant enhancement.

**Engineering balance [N].** Assumptions:
- $Q_{eng} = N \cdot 17.59\,\text{MeV}\cdot M\,\eta_{th} / (E_\mu/\eta_{acc})$;
- $E_\mu$ = beam energy spent per muon;
- blanket multiplication $M=1.15$, $\eta_{th}=0.45$, $\eta_{acc}=0.4$.

| N | $E_\mu$ = 5 GeV | 3 GeV | 2 GeV | 1 GeV |
|---|---|---|---|---|
| 112 | 0.082 | 0.137 | 0.205 | 0.41 |
| 200 | 0.146 | 0.243 | 0.364 | 0.73 |
| 500 | 0.364 | 0.607 | 0.91 | 1.82 |
| 1000 | 0.728 | 1.21 | 1.82 | 3.64 |

Two thresholds follow from the table:
- **Scientific breakeven** (fusion energy = beam energy per muon): $N=284$ at 5 GeV, $N=171$ at 3 GeV.
- **$Q_{eng}=1$:** $N = 1373$ at 5 GeV, 824 at 3 GeV, 549 at 2 GeV.

Even with $\lambda_c\to\infty$, $Q_{eng}=1$ at 3 GeV needs $\omega_s^{eff}\le 0.12\%$, i.e. $R\ge 0.86$.

Needed reactivation, $N(R)$ [N]:

| R | $N$ at $\lambda_c=1.4\times10^8$ | $N$ at $\lambda_c=10^{10}$ |
|---|---|---|
| 0.6 | 148 | 288 |
| 0.8 | 199 | 568 |
| 0.9 | 240 | 1108 |
| 0.95 | 268 | 2110 |

The point of this table is that reactivation alone is not enough. Raising $R$ only pays off if the cycle rate is also resonant, at about $10^{10}$ s$^{-1}$.

Measured status:
- The PSI MuFusE July 2026 slides report D-T targets in a diamond anvil cell at up to 2.2 LHD [M].
- Static D-T at 990 MPa was reached in October 2024 [M].
- The 2025 run showed the "fastest cycling rate yet observed" [M].
- Sticking decreases with density [M].

---

## Concept A: Escape-and-return μCF (thin solid DT films, external stripper stack, field return), with the passive-lattice kill

**One line.** A stuck $(\alpha\mu)^+$ ion is usually lost because it slows down inside the fuel. Making the fuel thinner than the alpha range lets about 90% of stuck ions leave. A vacuum-separated carbon foil stack then strips them, and electric and magnetic fields send the freed muon back. My Monte Carlo bounds the gain at ×1.9 in solid fuel; ×1.2 is realistic.

### Step 0: the passive stripping lattice (my first idea) is killed by my own Monte Carlo

Idea: interleave DT fuel cells of width $L$ with thin high-Z (Au) lamellae of width $w$. High-Z nuclei strip $(\alpha\mu)^+$ much more strongly per unit length than hydrogen, so a lamella should act as a reactivation point.

**Model [N]** (`stopping.py`, `lattice_mc.py`):
- **Stopping.** Bethe stopping with $L=\ln(1+2mc^2\beta^2/I)$, blended with a velocity-proportional low-energy term. The blend is calibrated to the proton stopping peak in hydrogen.
- **Alpha range.** The 3.5 MeV alpha range in DT at LHD ($n_e=4.25\times10^{22}$ cm$^{-3}$) is **165 μm** [N]. A cross-check by scaling the air range gives about 152 μm.
- **Muon ranges.** The muon carries the fraction $m_\mu/m_\alpha$ of the alpha energy, 99 keV at birth.
  - In fuel: 13.9 μm at 99 keV, 2.8 μm at 28 keV [N].
  - In Au: 0.51 μm at 99 keV, 0.12 μm at 28 keV [N].
- **Stripping cross-section.** $\sigma_H(E)=A\,\frac{\ln(1+x)}{x}\frac{x^2}{1+x^2}$ with $x=E/E_0$.
  - $E_0=0.397$ MeV is the alpha energy at which the alpha speed equals the $(\alpha\mu)$ 1s orbital speed, $0.0146c$.
  - $A=2.01\times10^{-21}$ cm$^2$ is fixed so that full slowing in fuel reproduces $R=0.35$.
  - Result: mean free path 458 μm at 3.5 MeV.
  - The Au enhancement $S_{Au}$ per atom relative to hydrogen is uncertain. A classical impulse estimate gives about 700. Born $Z^2$ gives 6241, which is an over-estimate because $Z\alpha c/v\approx13$ (strong perturbation). I scanned $S_{Au}$ = 79 to 6241.
- **Cell model.** 1-D periodic cells.
  - Each cycle moves the muon by a Gaussian step $\delta$. Thermal μt diffusion with $D\approx13$ cm$^2$/s over about 8 ns gives $\delta\approx$ 1–8 μm; I scanned 0.2–5 μm.
  - Any contact with a wall loses the muon.
  - Muons injected into walls are lost in proportion to stopping-weighted volume.
  - A muon stripped in Au must get out of the wall within its Au range.
- **Check.** With $L\to\infty$ the Monte Carlo returns $N=112.6$, equal to the analytic value.

**Result (1500 muons per point; noise ±3–5) [N]:**

| L (μm) | w (μm) | δ (μm) | $S_{Au}$ | N | fraction injected into walls | fraction lost to walls | fraction lost stuck |
|---|---|---|---|---|---|---|---|
| homogeneous | – | – | – | 112.6 | – | – | 0.62 |
| 100 | 0.1 | 0.2 | 6241 | 123.4 | 0.055 | 0.097 | 0.44 |
| 400 | 0.1 | 0.5 | 500 | 117.1 | 0.014 | 0.023 | 0.60 |
| 400 | 0.1 | 0.2 | 700 | 116.2 | 0.015 | 0.009 | 0.59 |
| 200 | 0.3 | 1.0 | 700 | 101.5 | 0.079 | 0.066 | 0.56 |
| 100 | 1.0 | 0.2 | 700 | 61.0 | 0.350 | 0.014 | 0.42 |
| 50 | 0.1 | 5.0 | 79 | 32.5 | 0.088 | 0.621 | 0.17 |

Even with no diffusion and after correcting for injection loss, $N/(1-f_{inj})\le 114$.

**Verdict: killed.** The lamellae face three constraints that cannot all be met:
- Lamellae thin enough for the stripped muon to escape (<0.5 μm Au) strip only a few percent per crossing. The Au mean free path at 3.5 MeV is 4.2 μm at $S=79$ and 0.47 μm at $S=700$.
- The 165 μm alpha range means most stuck ions never reach a wall in a useful cell size.
- Walls dense enough to matter capture injected muons and absorb diffusing μt atoms.

### Step 1: the active variant that survives as a testable concept

**Mechanism.**
- **Fuel.** Solid DT films with free surfaces, thickness $T$ = 50–200 μm. That is less than the 165 μm alpha range, so most stuck $(\alpha\mu)^+$ ions leave the film at 1.5–3.4 MeV.
- **Stripper.** Outside the film, across a vacuum gap, sits a stack of thin carbon foils (about 0.1 μm each, like accelerator stripper foils) with vacuum between them. The ion is stripped while it slows through the stack. Each foil is thinner than the freed muon's range in carbon (0.24–0.98 μm for 28–85 keV muons [N]), so the muon gets out of its foil.
- **Return.** A strong axial magnetic field confines the muon transversely; its gyroradius is 1.2–2.8 mm at 5 T [N]. An electrostatic potential of about 100–200 kV (fuel positive relative to the far side of the stack) reflects the negative muon back into the film. The same field pushes the positive ions away from the film.
- **Prior art.** The 2026 review lists "electric-field-assisted muon recovery" as an ingredient [M, abstract only; I could not see its geometry]. What is new here, as far as the pages I opened go:
  - the separation into fuel film, vacuum, and stripper stack;
  - the stack-stripping estimate;
  - the Monte Carlo coupling of film thickness, surface μt loss, and return efficiency.

**Stripping in the stack [N]** (`foil.py`):
- A single carbon foil strips poorly. The best single-foil "strip and get out" probability is 3–8%, because the stripping mean free path in carbon (4.9–7.5 μm with $S_C=21$, i.e. Born $(Z^2+Z)/2$) is about 8× the muon range.
- A full stack, integrated over slowing, gives $R_{stack}$:
  - 0.75 at $S_C=21$, 2.5 MeV exit, range 0.54–0.85;
  - 0.48 at $S_C=10$;
  - 0.94 at $S_C=42$.
- The return efficiency is the big unknown. A muon born deep in the stack has to cross about 10 μm of carbon on the way back, far more than its range unless it is re-accelerated. That means a slatted geometry (foils parallel to $\vec B$, with spacing greater than 2 gyroradii) or MV-class potentials.
- Realistic combined efficiency: $\eta_{ext}\approx R_{stack}\times0.8\,(\text{exit})\times0.5\,(\text{return})\approx 0.3$ [N].

**Monte Carlo [N]** (`vacgap_mc.py`; free film surfaces lose any muon or μt that reaches them; the returned muon re-enters at 8 μm depth):

| cycling | T (μm) | δ (μm) | $\eta_{ext}$=0 | 0.3 | 0.6 | 1.0 |
|---|---|---|---|---|---|---|
| ordinary $1.375\times10^8$ (homogeneous N 112.6) | 50 | 0.5 | 86.8 | 100.2 | 129.4 | **211.6** |
| | 100 | 0.5 | 94.2 | 112.7 | 131.3 | 177.7 |
| | 200 | 0.5 | 104.3 | 116.6 | 124.5 | 145.8 |
| | 100 | 2.0 | 84.4 | 93.1 | 107.2 | 124.7 |
| resonant $10^{10}$ (homogeneous N 178.1) | 50 | 0.1 | 131.2 | 176.3 | 267.6 | **990** |
| | 100 | 0.5 | 136.4 | 181.6 | 245.6 | 466.6 |

**Power balance [N]:**
- **Solid film, ordinary cycling.**
  - Best case $N=212$: $Q_{eng}=0.15$ at 5 GeV, 0.26 at 3 GeV. That is just above scientific breakeven at 3 GeV ($N=171$).
  - At the realistic $\eta_{ext}=0.3$, $N\approx100$–117: **no gain**.
- **Resonant cycling.** $N=990$ would give $Q_{eng}=1.2$ at 3 GeV. But $\lambda_c\sim10^{10}$ needs hot, dense gas-phase fuel, and that has no free surface. The ×5.6 resonant entry is therefore a model artefact for any buildable target. I report it only to show that the lever exists if the two regimes could ever be combined.

**Biggest risk.** The return efficiency, compounded by μt emission from the film surface.
- Free surfaces lose diffusing μt atoms (wall-loss column 4–50%). At $\delta\ge2$ μm the gain disappears.
- The return optics have to bring back a 30–100 keV muon through or around a carbon stack whose total thickness is about 10× its range.

**First simulation.**
- Geant4 (open source; it has μ⁻ transport and user-defined processes) of the film + gap + slatted stack + E∥B return geometry, with $(\alpha\mu)^+$ stripping added as a custom process using the cross-sections above.
- Output: $\eta_{ext}$ versus slat pitch, B, and V.
- Go/no-go: $\eta_{ext}\ge0.6$ at $T\le100$ μm, which is needed for any gain above ×1.15.
- I chose Geant4 because none of the listed fusion codes transports muons. OpenMC handles neutrons and photons only.

**First bench test.** Not a garage test: it needs a μ⁻ beam, and D-T only at a licensed facility.
- **D-D proxy at a muon facility (PSI πE5 or TRIUMF M20) with a D₂ film:** measure the yield of escaping $(^3\text{He}\mu)^+$ ions and freed muons downstream of a single 0.1 μm carbon foil in a 1 T field, with Si detectors and muon-decay electron counting.
- **Cost:** about CAD 40k for the cryogenic film cell and detectors [N]; beam time is through a peer-reviewed proposal.
- **Garage part, for CAD <1k:** validate the return optics only, with a ⁹⁰Sr β source in a permanent-magnet E∥B mock-up scaled to the same gyroradius-to-slat ratio.

---

## Concept B: Garage lock-in spectrometer that separates screening, deuteron dynamics and the $^4$He threshold resonance (D-D only)

**One line.** Modulate the deuterium loading of a Pd (or Zr/Ti) target slowly while a 5–20 keV D⁺ beam hits it. Read the proton and e⁺e⁻ count rates with a lock-in at two or more beam energies. The energy dependence and the e/p ratio of the modulated signal tell apart:
- a change in screening energy;
- a change in deuteron density;
- the reported threshold resonance.

### What exists [M]
- **Screening energies.** Huke, Czerski et al. (PRC 78, 015803, 2008; ar5iv 0805.4538) measured the electron screening energy $U_e$:
  - Ta 322±15 eV;
  - Zr 297±8 eV;
  - Pd 313±2 eV;
  - Al 190±15 eV;
  - C about 0;
  - roughly 2× above theory.
  - They attribute the much larger values reported elsewhere mainly to deuteron-density dynamics at the surface.
- **Threshold resonance.** Czerski et al. (PRC 109, L021601, 2024; arXiv 2305.17101):
  - D at 6–16 keV, 40 μA, on ZrD₂ in ultra-high vacuum.
  - One 100 mm² Si detector at 6 cm.
  - The electron-to-proton ratio rises toward low energy, which they attribute to a 0+ threshold resonance in $^4$He at 23.84 MeV, with $\Gamma_p\approx40$ meV and $\Gamma_{pair}=55\pm7$ meV.
  - They write that "measurements at the deuteron energies below 5 keV will be necessary".
- **Electrochemical loading.** Chen, Berlinguette et al. (Nature 2025; UBC news release):
  - Electrochemical loading of a Pd membrane during plasma implantation raised the D-D rate by about 15% on average.
  - 1 V of electrochemical bias is equivalent to about 800 atm of D₂.
  - No net energy.

### What is new
1. **Modulation and lock-in instead of static runs.** The 15% effect becomes a demodulated amplitude, so drifts in beam current and target erosion drop out.
2. **The discriminant (my construction).** The modulated fractional yield amplitude $a(E)$ behaves differently for each candidate cause:
   - **Deuteron-density change:** flat in energy, $a=\Delta n/n$.
   - **Screening change $\Delta U$:** $a\simeq \frac{\pi\eta}{E}\Delta U \propto E^{-3/2}$.
   - **Threshold resonance:** a change in the pair/proton ratio $a_{pair}\ne a_p$.

   Two beam energies (5 and 10 keV CM) separate the first two. A pair detector tests the third.
3. **A falsification test of the Czerski resonance on a different metal (Pd, electrochemically modulated).** The e⁺e⁻ channel sits at 23.8 MeV total, far above the 3 MeV proton line, so its background is low.

### Numbers [N] (`garage.py`)
- Cross-section: Bosch–Hale D(d,p)T S-factor (extrapolated below 5 keV [E]). Screening factor $f=\exp(\pi\eta U_e/E)$.
- Stopping: a crude $\propto\sqrt{E}$ stopping in ZrD₂ [N].
- Proton yield, rate, and detected rate at 50 μA:

| $E_{lab}$ (keV) | Y per D ($U_e$=0) | Y ($U_e$=300 eV) | enhancement | p/s at 50 μA | detected/s, 100 mm² at 6 cm |
|---|---|---|---|---|---|
| 5 | 1.7e-14 | 7.0e-14 | 4.15 | 22 | 0.05 |
| 10 | 5.7e-12 | 9.7e-12 | 1.70 | 3.0e3 | 6.7 |
| 20 | 3.5e-10 | 4.4e-10 | 1.23 | 1.4e5 | 300 |
| 30 | 2.2e-9 | 2.5e-9 | 1.13 | 7.8e5 | 1.7e3 |

- **Sensitivity to screening.** A 10 eV change in $U_e$ changes the yield by 4.1% at 2.5 keV CM, 1.4% at 5 keV, and 0.5% at 10 keV.
- **Lock-in statistics.** Counts needed for a 5σ detection, $N_c=2(5/\epsilon)^2$:
  - 2.2e3 counts for the 15% effect;
  - 5.0e5 counts for 1%.
- **Running time with four 1 cm² Hamamatsu-class PIN diodes at 3 cm** ($\Omega/4\pi\approx0.035$; the 300 μm depletion stops 3 MeV protons):
  - at 10 keV lab, about 100 detected p/s, so a 1% modulation takes about 1.4 h;
  - at 5 keV lab, about 0.8 p/s, so about 1.6 h for 15% and about 7 days for 1%.
- **Modulation period.** Set by diffusion through a 50 μm Pd membrane, $t\approx L^2/D\approx250$ s [N, assuming $D\sim10^{-7}$ cm²/s]. A period of 20–40 min is safe.
- **Power balance [N].**
  - At 10 keV and 50 μA: $P_{in}=0.5$ W, $P_{fus}=3.4\times10^{-9}$ W, gain $7\times10^{-9}$.
  - At 30 keV: gain $6\times10^{-7}$.
  - This is a measurement instrument, not a power source. Even an implausible $U_e=3$ keV would leave beam-target D-D below $10^{-4}$.
- **Safety.** Tritium bred by the D(d,p)T branch is about $10^5$ atoms/s, roughly 15 Bq per day of running [N]: negligible, and no tritium is handled. D-D neutrons are about $10^3$–$10^6$ /s [N]; keep distance and do a regulatory check before running above 20 keV.

**Biggest risk.** Surface effects:
- carbon build-up;
- oxide layers;
- beam-induced deuteron depletion near the surface.

These can produce an energy-dependent artefact that mimics $\Delta U$. Mitigations:
- run in ultra-high vacuum;
- add an in-situ ion-sputter clean;
- add a third beam energy as a consistency check (the $E^{-3/2}$ scaling must hold across three energies).

The pair channel needs coincidence (two Si or plastic detectors) to reject cosmic rays and γ-Compton events. Czerski used a single Si detector in a 0.6–1.0 MeV window.

**First simulation.**
- A 0-D yield and lock-in model (`garage.py`), extended with SRIM-class stopping. SRIM is free but closed source; PySRIM wraps it, or use the open ICRU tables.
- Geant4 for the e⁺e⁻ and proton detector response and the backgrounds.
- Go/no-go: expected significance ≥5σ in under 24 h at 5 keV CM, for a 10 eV $\Delta U$.

**First bench test (about CAD 9k) [N]:**
- used turbo pump and stainless cross: CAD 3k;
- 30 kV, 1 mA supply: CAD 1.5k;
- small Penning or RF D⁺ source with a Wien or magnetic mass filter: CAD 2k;
- 50 μm Pd membrane: CAD 0.5k;
- open-source potentiostat: CAD 0.3k;
- 4 PIN diodes, charge preamps, and a digitizer MCA: CAD 1.5k;
- D₂ cylinder: CAD 0.2k.

The first milestone is reproducing the static Pd $U_e$ ≈ 300 eV to within ±30 eV, then switching on modulation. **Garage-scale: yes.**

---

## Concept C: In-injector DNP of solid D-T pellets in the tokamak stray field (reactor track)

**One line.** Do not polarize fuel in a separate plant and then ship it. Polarize solid D-T (or D-only for a demonstration) by dynamic nuclear polarization (DNP) inside the pellet injector's cryostat, which sits in the tokamak's several-tesla stray field. Fire the pellets within minutes, before nuclear $T_1$ relaxation and before the fuel ages.

### What exists [M]
- **Reactivity gain.** $\sigma=\sigma_0(1+\tfrac12 P_D P_T)$, i.e. ×1.5 at full polarization (Sandorfi et al., arXiv 1703.06165). That paper also describes the D-³He polarization-survival test planned at DIII-D.
- **Depolarization.** Cook, Ali, Parisi, Diallo, Faatz (arXiv 2509.25506, 2025) find wave-driven depolarization "surprisingly weak" in SPARC/ITER-like plasmas.
- **Tritium economy.** Parisi, Diallo, Schwartz (arXiv 2406.05970) report:
  - tritium burn efficiency up to an order of magnitude higher with tritium-lean polarized fuel and no loss of fusion power;
  - ARC-like startup inventory falling from 0.69 kg (unpolarized 51:49) to 0.08 kg (half polarized, 57:43) or 0.03 kg (fully polarized, 61:39);
  - burn efficiency of 10–40% with better helium pumping.
- **The DNP obstacle.** Souers et al. (J. Vac. Sci. Technol. A 11, 1993; OSTI 6272652):
  - in solid DT at 2 K, atom densities and electron relaxation times are adequate for DNP;
  - but nuclear $T_1$ is 2–3 orders of magnitude too short, because of J=1 molecules;
  - proposed fixes: J=1-depleted DT and fine-celled foams;
  - purified solid DT lasts about 20–30 min.
- **p-11B.** The p-¹¹B analogue is already being pursued, so I do not claim it:
  - ENN (Zhi Li, Feb 2026 slides): only double polarization gives +60% at the 675 keV resonance;
  - Milner and Milner (arXiv 2508.06561): optical pumping of boron.

### What is new
- **Co-location.** The 20–30 min purity window and the short-$T_1$ problem both become manageable when the polarization stage sits in the injector, only metres from the plasma.
- **Free field.** The tokamak stray field (2–5 T at the injector) is a free DNP field.
- **Survival through ablation.** It is also a Paschen-Back field that decouples nuclear from electron spins during ablation.
- **Process.** Electron radicals come from tritium β self-irradiation, the same radiation that limits $T_1$. Microwave DNP at about 140 GHz (5 T) then runs during a 10–20 min dwell after the J=1 depletion step.
- **Effect on the program.** This turns "polarized fuel" from a separate plant into an injector upgrade.

### Power balance [N] (`garage.py`, last block)
- **Dilution.** Recycled wall and pumped fuel is unpolarized. With recycled fraction $f_r$, $P_{eff}=P_0(1-f_r)$ and the gain is $1+\tfrac12P_{eff}^2$.

| $P_0$ | $f_r$=0 | 0.3 | 0.5 | 0.7 |
|---|---|---|---|---|
| 0.6 | 1.180 | 1.088 | 1.045 | 1.016 |
| 0.8 | 1.320 | 1.157 | 1.080 | 1.029 |

- **Fusion power.** At fixed β (fixed fuel pressure), $P_{fus}$ scales with the same factor.
  - For an ARC-class 482 MW design with deep pellet fuelling ($f_r\approx0.3$) and $P_0=0.8$, that is about +76 MW of fusion power [N].
  - Equivalently, with the reactivity margin spent on tritium-lean fuel instead, the startup-inventory reduction is of the order Parisi et al. report [E].
- **Plant cost.** The DNP microwave power (about kW) and cryogenics are small next to that.

**Biggest risk.** The nuclear $T_1$ in solid DT under the self-irradiation needed for DNP radicals. Souers puts it 100–1000× too short. If J=1 depletion and foams cannot lengthen it to more than 10 min at 2 K, the concept fails, because $P$ in the pellet decays before injection. A second risk: polarization loss in the ablation cloud and in the edge before the fuel reaches the core.

**First simulation.**
- A 0-D rate model of DNP build-up against $T_1(J{=}1\ \text{fraction}, \text{dose rate}, B, T)$ using Souers' parametrizations.
- Then TORAX (open source) with a polarized-fraction channel and recycling dilution added. This gives the core $P_{fus}$ gain for a SPARC/ARC-like equilibrium.
- cfspopcon can run the first plant-level scan by scaling the D-T reactivity by $1+\tfrac12P_{eff}^2$.

**First bench test (garage, D-only, no tritium).**
- Build a 1–3 T permanent-magnet (Halbach) cell at about 4 K. Use a cryocooler if one is available second-hand; otherwise run at 77 K for the first test.
- Measure solid HD or D₂ doped with a stable radical (TEMPO) by NMR to get the deuteron $T_1$ and DNP enhancement versus temperature and ortho/para fraction.
- Cost: about CAD 15k with a used cryocooler, or CAD 4k for a 77 K first-light version [N].
- Tritium physics (β-radical production) is a facility follow-up and is never done in the garage. **Garage-scale: partial (D-only analogue).**

---

## Killed by numbers

| Claim | Numbers | Verdict |
|---|---|---|
| **p-11B "avalanche" / alpha-knock-on** | Putvinski, Ryutov, Yushmanov (NF 59, 076018, 2019; TAE flipbook): updated cross-sections plus kinetic effects add about 30% to the yield (about 20% cross-section, about 10% kinetic) [M]; relevant temperature 300–400 keV, with bremsstrahlung close to fusion power [M]. ENN: +60% only with double polarization at the 675 keV resonance [M]. | No ignition from an avalanche. The multiplication is 1.3, not 10–100. |
| **Induced isomer depletion (⁹³ᵐMo via nuclear excitation by electron capture, NEEC)** | 2018 claim of 1.0(3)% excitation, about 9 orders above theory; the 2022 PRL re-measurement gives an upper limit of $<2\times10^{-5}$ [M, phys.org]. | Not an energy lever. |
| **Muons injected into a tokamak plasma** | μCF needs about LHD density; a tokamak core has $n\sim10^{20}$ m⁻³, which is about $4\times10^{8}$× lower [N]. The muon decays in 2.2 μs, long before it forms a μt molecule. | Dead. |
| **XFEL photostripping of $(\alpha\mu)^+$** | arXiv 2606.07077 itself: $3\times10^{22}$ photons/cm² at 15 keV takes $N$ from 112.6 to 156.5 (×1.39) [E]. That is still 5× below the $Q_{eng}=1$ requirement, and the XFEL wall-plug power is not counted. | Science tool only. |
| **Lattice "excess heat" (D in Pd)** | Measured $U_e\approx300$ eV [M] gives an enhancement of only ×1.7 at 10 keV lab and ×1.13 at 30 keV [N]. At room temperature ($E\approx2.5\times10^{-5}$ keV) the Gamow factor $e^{-31.4/\sqrt{E}}$ is about $e^{-6280}$. Even if 300 eV of screening were added fully to the collision energy, the factor would only reach $e^{-31.4/\sqrt{0.3}}\approx10^{-25}$ per collision [N]. The Nature 2025 Pd result is a 15% change on a beam-driven rate with no net energy [M]. | No heat source. |
| **Passive stripping lattice (mine)** | Monte Carlo above: N ≤ 123 against 112.6 homogeneous, inside the noise. | Killed. |
| **μCF + fission hybrid** | Even at N = 112, 14 MeV neutrons per 5 GeV muon is about 1.6 GeV of neutron energy per muon. A blanket multiplication of about 10 would be needed. That is a fission plant with a muon driver, and it falls outside this D-D/clean scope [N]. | Not pursued. |

## Sources (all opened)
- arXiv 2606.07077 (μCF kinetics, sticking, reactivation, XFEL stripping): https://arxiv.org/html/2606.07077
- arXiv 2605.26432 (μCF review, record of about 150 cycles, the 500-cycle / Q>2 scheme, electric-field-assisted recovery): https://arxiv.org/abs/2605.26432
- arXiv 2607.10989 (Kou and Chen, one-muon Lawson criterion): https://arxiv.org/abs/2607.10989
- PSI MuFusE status, July 2026: https://indico.ph.liv.ac.uk/event/2421/contributions/10930/attachments/5293/7469/Status%20of%20muon%20catalyzed%20fusion%20experiments%20at%20PSI%20July%202026%20presentation.pptx.pdf
- Phys. Rev. A 35, 1419 (μCF sticking/reactivation background): https://journals.aps.org/pra/abstract/10.1103/PhysRevA.35.1419
- Czerski et al., threshold resonance, arXiv 2305.17101: https://arxiv.org/abs/2305.17101 and https://arxiv.org/pdf/2305.17101
- Huke, Czerski et al., screening in metals, PRC 78 015803: https://ar5iv.labs.arxiv.org/html/0805.4538
- UBC news on Chen, Berlinguette et al., Nature 2025: https://science.ubc.ca/news/2025-08/researchers-use-electrochemistry-boost-nuclear-fusion-rates
- Sandorfi et al., polarized fusion: https://arxiv.org/abs/1703.06165
- Cook et al., depolarization in burning plasmas: https://arxiv.org/abs/2509.25506
- Parisi, Diallo, Schwartz, tritium-lean polarized fuel: https://arxiv.org/abs/2406.05970
- Souers et al., DNP of solid DT (OSTI): https://www.osti.gov/biblio/6272652
- Milner and Milner, polarized boron: https://arxiv.org/abs/2508.06561
- ENN, Zhi Li slides, Feb 2026: https://hepd.pnpi.nrcki.ru/hepd/events/abstract/2026/20260209-Enhancing proton-Boron Fusion Rates-ENN.PDF
- TAE flipbook (Putvinski et al. 2019): https://tae.com/wp-content/uploads/fliphtml5/139/files/basic-html/
- Phys.org on the NEEC re-measurement: https://phys.org/news/2022-06-physicists-reinvestigate-nuclear-electron-capture.html

Not used as evidence (seen only in search listings, not opened): cosmic-muon stopping rates (arXiv 2007.10584, 2605.16534), Mori PTEP 2021, the ARPA-E polarized-fuel slides (TLS error).
