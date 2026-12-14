# Novel concepts, round 1: cross-field lens

Lens key `cross-field`: mechanisms taken from accelerator physics, astrophysics, condensed matter / metamaterials and control theory, placed into a fusion core. The lab baseline (compact HTS tokamak, ARC lineage, D-T, FLiBe) is the reference I compare against, not the thing I propose.

Tags on every number:
- **[M]** measured, or a value stated in a cited source.
- **[E]** extrapolated from a cited source.
- **[N]** new, meaning my own estimate in this note.

Scripts (all re-runnable):
- `$TMPDIR/a8917-nov-cross-field/c1_esrcd.py`
- `c2_hotion.py`, `c2b.py`, `c2c.py`
- `c3_kills.py`
- Their outputs are the `*_out.txt` files in the same folder.

Scripts are copied to `scripts/cross-field/`; the ones needing scipy ran in a Python venv with numpy and scipy.

Summary of the three concepts:

| # | Concept | Transplanted from | Fuel | Headline number | Garage demo |
|---|---|---|---|---|---|
| 1 | Electron storage-ring current drive (ESR-CD) | storage rings: injection, stacking, radiation damping | any (ARC D-T as host) | current-drive efficiency $\gamma_{CD}\approx1.3\times10^{20}$ A/W/m$^2$ [N], against 0.3-0.5 for LHCD; ARC-like $Q_{eng}$ 1.8 to 3.1 [N] | injection physics only (keV electrons) |
| 2 | Compressive-cascade hot-ion drive (CCHI) | astrophysical turbulence heating partition (Kawazura 2019/2020) | D-He3, p-B11; D-D on the bench | D-He3: $Q$ +46% from the ion share alone, and $Q_{eng}$ about 3.5x over NBI when combined with actuator efficiency [N] | yes (H or D helicon, no fusion) |
| 3 | Metasurface ratchet wall for synchrotron current drive (MRW) | phase-gradient metasurfaces / inverse design | advanced fuel (D-He3, cat. D-D), $T_e\ge40$ keV | 5-8 MA of passive current at $T_e=60$ keV, $R_w=0.98$-0.99, asymmetry 0.1 [N] | yes (W-band grating, no plasma) |

A kills appendix at the end lists three cross-field transplants I checked and rejected, with their numbers.

---

## Concept 1. Electron storage-ring current drive (ESR-CD)

**One line.** Run the tokamak as a storage ring for 2-20 MeV electrons from CW industrial accelerators. Each injected electron then carries current for about 0.15 s while it slows on collisional drag. That gives a current-drive efficiency about 3-4x above LHCD, and the drag power heats the electrons.

### Mechanism

A runaway-regime electron with $v\approx c$ on a passing orbit adds $e c/(2\pi R)$ to the toroidal current. With no loop voltage ($E=0$, steady state) it loses energy at the Connor-Hastie critical-field rate:

$$\frac{dW}{dt}\simeq -e E_c c,\qquad E_c=\frac{n_e e^3\ln\Lambda}{4\pi\varepsilon_0^2 m_e c^2}$$

(formula [M], [S2]). Inject $\dot N$ electrons per second at energy $W_0$. In steady state the number stored is $N=\dot N\,W_0/(eE_c c)$. The driven current over the injected power is then independent of $W_0$:

$$\frac{I}{P}=\frac{N e c/(2\pi R)}{\dot N W_0}=\frac{1}{2\pi R\,E_c}.$$

This is the storage-ring idea of current amplification. The circulating current is $c\tau_s/(2\pi R)\approx2\times10^6$ times the injected beam current [N]. The beam supplies only the energy the electrons lose to drag; the plasma pays nothing for the current itself.

Further physics:
- **Pitch.** Synchrotron radiation damps the perpendicular momentum, which is the storage-ring "radiation damping". At $B=9.2$ T the damping time is 1.5-6 ms for $\gamma=21$-5 [N]. That is much shorter than the 0.15 s slowing time, so the stored electrons collapse to small pitch. Small pitch also keeps synchrotron loss low.
- **Avalanche.** With $E=0$ there is no avalanche or secondary-runaway growth: both thresholds, sustainment $E_0$ and avalanche $E_a$, are above zero [M, S3].
- **Earlier work.** Pulsed relativistic-electron-beam (REB) injection into tokamaks was tried in the 1980s: 0.1-1 MeV, 50-100 kA injectors [M, S5]. That work was pulsed and aimed at start-up or current rise.

### Numbers (`c1_esrcd.py`, ARC-like host: $R=3.3$ m, $a=1.13$ m, $\kappa=1.84$, $B=9.2$ T, $I_p=7.8$ MA, $f_{BS}=0.63$ [M, S1]; $n_e=1.3\times10^{20}$ [E])

| quantity | value | tag |
|---|---|---|
| $E_c$ ($\ln\Lambda=17$) at $n=1.0/1.3/2.0\times10^{20}$ | 0.087 / 0.113 / 0.173 V/m | N (from [S2] formula) |
| ideal $I/P=1/(2\pi R E_c)$ | 0.43 A/W | N |
| with $v<c$ tail and pitch scattering ($Z_{eff}=1.5$, crude) at $W_0$ = 1, 5, 20 MeV | 0.18, 0.31, 0.38 A/W | N |
| $\gamma_{CD}=n_{20}R\,I/P$ at 5 MeV | 1.34 $\times10^{20}$ A/W/m$^2$ | N |
| ARC LHCD implied: $(1-0.63)\times7.8$ MA / 25 MW | 0.115 A/W, $\gamma_{CD}\approx0.50$ | E from [S1] |
| beam power for the 2.9 MA non-inductive current | 9.3 MW (1.85 A at 5 MeV) against ARC's 25 MW of LHCD | N |
| slowing time at 5 MeV | 0.15 s | N |
| runaway density | $8\times10^{15}$ m$^{-3}$, $n_{RE}/n_e=6\times10^{-5}$ | N |
| stored electrons, kinetic energy | $1.25\times10^{18}$, 0.5 MJ | N |
| synchrotron loss per electron at pitch 0.05 / 0.1 / 0.2 rad | 2.4 / 9.6 / 38 MeV/s, against 34 MeV/s drag | N |
| orbit shift $\Delta=q p/(eB)$ at 5 MeV, $q=3.5$ | 7 mm | N |
| $d\Delta/dt=qE_c/B$ (same at any energy) | 43 mm/s | N |

**Wall-plug efficiency of the source.**
- Rhodotrons are quoted at "60-70% efficiency", with a TT1000 at about 600 kW of beam [M, S6].
- The 10 MeV TT200 reached 40% at full beam power [M, S7].
- Linacs reach 15-20% [M, S6].
- I use 0.55 [E].

**Plant 0-D (new; the same simple recirculating-power model for both cases):**
- Fusion power 525 MW, blanket gain 1.1, $\eta_{th}=0.4$.
- Recirculating power is $P_{aux}/\eta_{wp}$, plus 5% of gross, plus 25 MW fixed.
- ARC baseline (25 MW LHCD + 13.6 MW ICRF at $\eta_{wp}=0.4$): $P_{gross}=242$ MWe, $P_{recirc}=134$ MWe, $Q_{eng}=1.8$ [N].
- ESR-CD (9.3 MW at 0.55) + ICRF (13.6 MW at 0.6): $P_{recirc}=76$ MWe, $Q_{eng}=3.1$, $P_{net}=160$ MWe [N]. With a 0.40-efficient accelerator: $Q_{eng}=2.9$ [N].
- The gain grows when the bootstrap fraction is low. At $f_{BS}=0.3$ ESR-CD needs 17.5 MW, against 78 MW for LHCD at $\gamma=0.3$ [N].
- This lets a design run at lower $\beta_N$ and further from disruption limits.

### Prior art and what is new
- **Old:**
  - Pulsed REB injection for start-up and current rise [S5].
  - Runaway electrons studied as a disruption hazard, with sustainment and avalanche thresholds [S3].
  - DREAM models runaway generation and transport [S4].
- **New (I found no proposal of these):**
  1. Steady-state, **CW-sustained, fully relativistic** current carrying the non-inductive fraction of a reactor.
  2. Treating injection as a **storage-ring injection problem**: septum, fast bump/kicker, stacking. Stacking uses the energy-independent drag drift $d\Delta/dt=qE_c/B$ in place of the radiation damping of a ring.
  3. Using synchrotron pitch damping deliberately, to keep the stored electrons cold in pitch.

### Biggest risk: injecting across closed flux surfaces (Liouville)
An electron launched from a septum at the plasma edge returns to the septum.
- A blade 10 mm across the surface is hit after a field-line length of about $4\pi^2Ra/h=1.5\times10^4$ m, which is **49 µs** [N].
- In that time the electron loses only about 1.7 keV, so the drag drift moves it about 2 µm [N].
- **Fix borrowed from storage rings:**
  1. Raise a local bump of the edge field by about the septum thickness.
  2. Inject.
  3. Let the bump decay in much less than 49 µs. By flux conservation the stored electrons then sit inside the septum.
- **Stacking** needs the previously injected electrons to drift inward by more than the septum thickness before the next bump. At 43 mm/s that sets the cycle: 0.5 mm septum, 11.7 ms period, duty $4\times10^{-3}$, **440 A peak** for 1.85 A average; 0.1 mm septum, 2.3 ms, 88 A peak [N].
- Those peak currents point to induction-linac or pulsed-RF sources, not CW Rhodotrons. Ways to relax the cycle, each to be tested in simulation:
  - several septa,
  - higher edge $q$ or lower edge $B$ to speed the drift,
  - an edge island where the injected electrons sit at the O-point.
- **Second risks:**
  - Kinetic instabilities of the runaway beam (anomalous Doppler / whistler) at $n_{RE}/n_e\sim10^{-4}$.
  - Disruptions with a 100% runaway current. Stored kinetic energy is about 0.5 MJ [N], but the magnetic energy coupled to it is much larger.
  - Photonuclear activation by wall-striking MeV electrons, which favours $W_0\lesssim5$ MeV.

### First simulation
- **0-D/1-D:** DREAM (open, [S4]) in fluid-plus-kinetic runaway mode, with an external source term $S(p,\xi)$ at 5 MeV, $E=0$, ARC profiles. Confirm $I/P$, the pitch distribution and the absence of avalanche.
- **Then:** full-orbit injection in a 2-D equilibrium with a time-dependent edge bump. Use KORC or a WarpX/particle pusher on a fixed field to get the trapping efficiency against bump decay time, septum geometry and edge $q$.
- **Decision rule:** trapping efficiency above 10% at duty above $10^{-2}$ keeps the concept alive.

### First bench test (garage, no fusion, keV electrons)
- **What:** a storage-ring injection demonstrator in a Penning-Malmberg-style trap, where electrons drift on closed $E\times B$ orbits. A 1-5 keV gun sits behind a thin septum. A pulsed bump electrode has about 1 µs fall time. A Faraday cup dump counts how many electrons are trapped against bump timing.
- **Why it maps:** it is the same closed-orbit Liouville problem at much lower energy, testing the bump and stacking logic.
- **Cost:** about **15,000 CAD**: used turbo pump and chamber 6k, solenoid and supply 4k, HV pulsers and gun 3k, diagnostics 2k [N].
- **Safety:** keep below 10 kV for X-ray safety.

---

## Concept 2. Compressive-cascade hot-ion drive (CCHI)

**One line.** Use the astrophysical result that a turbulent cascade's ion/electron heating split is set at the injection scale by the ratio of compressive to Alfvénic driving. Drive broadband compressive fluctuations with efficient coil power electronics, steered by a learned controller, to put more than 90% of the heating into ions. That gives a hot-ion mode ($T_i/T_e\approx1.4$-2) in a high-$\beta$ device.

### Mechanism and source physics
- **Kawazura et al. 2019 (gyrokinetic plus hybrid simulations)** fit the turbulent heating ratio as
  $Q_i/Q_e=35/[1+(\beta_i/15)^{-1.4}e^{-0.1\,T_e/T_i}]$ [M, S8].
  That gives about 0.035 at $\beta_i=0.1$, 0.85 at $\beta_i=1$ and 13.5 at $\beta_i=10$ [N, evaluated].
- **Kawazura et al. 2020 (PRX)** add compressive driving. $Q_i/Q_e$ "is an increasing function of" $P_{compr}/P_{AW}$ and "approaches $\simeq P_{compr}/P_{AW}$" when compressive driving is strong. "the partition of heating is decided at the injection scales." Preferential electron heating needs "low $\beta_i$ and no, or weak, compressive driving" [M, S9].
- **The transplant:**
  - The split becomes an **actuator setting**, not a property of the device.
  - A toroidal array of compression coils is driven by H-bridges at 10-100 kHz with random phases, giving a broadband slow-mode spectrum.
  - A reinforcement-learning controller keeps $P_{compr}/P_{AW}$ at its target, using real-time $T_i$ and $T_e$ estimates. RL has already run all 19 TCV coils at 10 kHz [M, S16].
  - Power electronics drive a reactive coil load with energy recovery. I estimate $\eta_{wp}\approx0.85$ [N], against NBI at about 0.35 and RF at about 0.6 [N].

### Fuel and numbers (`c2b.py`, `c2c.py`)
**Model.** Zero-dimensional power balance, solving for self-consistent $T_e$:
- Ion and electron equations with Spitzer/NRL $P_{ie}$.
- Fusion-product split from Stix.
- Relativistic e-i plus e-e bremsstrahlung: the Svensson-type fits quoted in [S10] eqs. 27-28. Check: the non-relativistic limit reproduces $5.35\times10^{-37}$ W m$^3$ keV$^{-1/2}$.
- An ion heating share $h_i$ from the actuator.

*p-B11 (15% B, zero transport, bremsstrahlung only, $n_e=10^{20}$):*
- **Reactivity caveat.** I use a Nevins-Swain-type fit recalled from memory. Its non-resonant term peaks at $3.7\times10^{-22}$ m$^3$/s near 500 keV. Against it:
  - Wikipedia's tabulated value at 123 keV [M, S17] is 2.3x lower than my fit.
  - Tentori-Belloni find a higher reactivity than Nevins-Swain above 30 keV: +12% at 100 keV, +50% at 500 keV (as quoted in [S11]).
  - So I bracket with reactivity scales 1.0 and 0.43.
- **Results:**
  - $Q_{bound}$ = 3.1-3.6 at $T_i=300$ keV, $T_e\approx150$ keV (scale 1.0); 0.43-0.52 (scale 0.43) [N].
  - Moving the ion share from 0.5 to 1.0 raises $Q_{bound}$ by only about 18% [N]. In p-B11 the $T_e$ floor is set by $P_{ie}$ (0.27 MW/m$^3$) against bremsstrahlung, not by where the heating goes.
- **Consistency checks:**
  - [S11] finds a self-consistent-$T_e$ window of $T\simeq0.17$-0.38 MeV where fusion beats bremsstrahlung [M].
  - [S12] finds $T_i=300$ keV and $T_e\approx140$ keV, with recirculating power far above fusion power [M].
  - My optimum ($T_i=300$, $T_e=150$) matches both.
- **Verdict:** CCHI does not rescue p-B11. Ion-electron coupling dominates there.

*D-He3 50:50 ($T_i=70$ keV, $n_e=10^{20}$, electron confinement 3x worse than ions, typical of high-$\beta$ FRC-like devices):*

| $\tau_{Ei}$ (s) | $h_i=0.3$ (RF/NBI-like) | 0.5 | 0.9 | 0.97 (CCHI) |
|---|---|---|---|---|
| 1 | $Q$=0.09 | 0.11 | 0.15 | 0.15 |
| 3 | 0.26 | 0.32 | 0.40 | 0.41 |
| 10 | 1.26 ($T_e$=62) | 1.46 | 1.79 | 1.84 ($T_e$=51) |

All values [N]. With $\tau_{Ee}=\tau_{Ei}/3$, the ion share alone gives **+46% in $Q$**. Combine that with the actuator efficiency through $Q_{eng}\simeq\eta_{th}(Q+1)\eta_{aux}$ ($\eta_{th}=0.4$; other loads ignored):

| $Q$ | NBI ($\eta=0.35$) | RF ($\eta=0.6$) | CCHI coils ($\eta=0.85$) |
|---|---|---|---|
| 3 | 0.56 | 0.96 | 1.36 |
| 5 | 0.84 | 1.44 | 2.04 |
| 10 | 1.54 | 2.64 | 3.74 |

All values [N]. At the $\tau_{Ei}=10$ s point, the hot-ion gain and the actuator gain multiply to about **3.5x** in $Q_{eng}$ over an NBI-heated equal-temperature design [N].

**Garage track (D-D only).** The bench runs in H or D with no fusion goal. At D-D fusion-relevant temperatures the same balance applies.

### Prior art and what is new
- **Old:**
  - Magnetic pumping and transit-time magnetic pumping (TTMP), a 1950s-70s stellarator and tokamak heating idea.
  - ICRF minority ion heating.
  - Hot-ion modes from NBI.
  - Compressional heating (adiabatic) in pulsed FRC concepts.
- **New:**
  1. Using the **injection-scale partition law** [S9] as the design rule. The ion fraction is chosen by the ratio of broadband compressive to Alfvénic drive, not by a resonance condition. So it should be robust to profile changes.
  2. Running it closed-loop with an RL policy on measured $T_i/T_e$ [S16].
  3. Counting the **wall-plug** gain of non-resonant power electronics, about 0.85 [N], against NBI or gyrotrons.
- **Honest rating:** moderate novelty. The physics claim is new to fusion use; the hardware is old.

### Biggest risk
[S8, S9] model collisionless, subsonic turbulence in a homogeneous plasma. In a bounded, collisional, sheared device:
- The driven compressive fluctuations may damp at the boundary (transit-time damping on electrons, which would heat electrons).
- They may become secondary instabilities.
- They may raise transport. Turbulence that heats also transports, so $\tau_E$ could fall by more than the ion share gains.

The gains above assume $\tau_E$ does not change.

### First simulation
- **Main:** Gkeyll (open) gyrokinetic or 5-D simulation of a mirror or straight-field slab, using the measured device profiles, with an external compressive antenna term. Measure $Q_i/Q_e$ against $P_{compr}/P_{AW}$ and check the $\simeq P_{compr}/P_{AW}$ law with boundaries and collisions included.
- **In parallel:** the 0-D scripts above, folded into a cfspopcon-style scan for FRC/mirror D-He3 with $h_i$ as a free parameter.

### First bench test (garage, H or D)
- **Setup:** a 10-15 cm diameter linear RF (helicon or inductive) plasma column at 0.05-0.1 T. Add 8 compression coils driven by a 2 kW H-bridge array at 10-100 kHz with randomised phases. Add a small Alfvénic (shear) antenna for the reference drive.
- **Diagnostics:** $T_e$ from a Langmuir probe; $T_i$ from a retarding-field energy analyser.
- **Measurement:** $\Delta T_i/\Delta T_e$ against the power ratio of the two antennas.
- **Limit:** $\beta_i\sim10^{-4}$, so only the compressive-driving branch of [S9] (the one that does not need high $\beta$) can be tested.
- **Cost:** about **25,000 CAD**: chamber and pumps 8k, RF source 6k, coil drivers 5k, RFEA and probes 4k, magnets 2k [N].

---

## Concept 3. Metasurface ratchet wall (MRW): passive synchrotron current drive

**One line.** Replace the 1982 "fish-scale" first wall with an inverse-designed THz phase-gradient metasurface. It reflects electron-cyclotron and synchrotron radiation with a chosen toroidal wavevector bias. In a hot-electron advanced-fuel tokamak that drives MA-level current, powered only by the plasma's own radiation.

### Mechanism
- **Dawson and Kaw (1982):** "A tokamak at fusion temperatures generates large amounts of synchrotron radiation." With a fish-scale wall that reflects one direction and absorbs the other, this radiation "can sustain the current" at 30-50 keV [M, S13].
- **Fidone, Giruzzi and Granata (2001)** reviewed it: loss is set by the direction-averaged reflectivity, and passive current drive by the **differential** reflectivity [M, S14].
- **The transplant:** a metasurface, a sub-wavelength phase-gradient or blazed array (metamaterials practice). It gives a designed differential reflectivity $A$ (the fraction of reflected power pushed into one sign of $N_\parallel$) while keeping the mean $R_w$ high.

**Model.** The net escaping power is $P_{syn}\propto(1-R_w)^{1/2}$ (formula [M, S10] eq. 30). The power striking the wall is $P_{inc}=P_{syn}/(1-R_w)$. The directed reflected power $A R_w P_{inc}$ drives current at an ECCD-like efficiency:

$$I\approx\frac{\gamma_{CD}}{n_{20}R}\,A\,R_w\,\frac{P_{syn}(R_w)}{1-R_w}$$

with $\gamma_{CD}=0.45$ at $T_e\ge40$ keV [N].

### Numbers (`c3_kills.py`; compact advanced-fuel tokamak $R=4$, $a=1.3$, $\kappa=1.8$, $B=10$ T, $n_{20}=1.5$, all [N])

| $T_e$ | $R_w$ | $P_{syn}$ net | $P_{inc}$ | $I$ ($A$=0.05) | $I$ ($A$=0.1) |
|---|---|---|---|---|---|
| 15 keV (D-T-like) | 0.99 | 0.3 MW | 27 MW | 0.1 MA | 0.1 MA |
| 40 keV | 0.98 | 5.0 MW | 249 MW | 0.9 MA | 1.8 MA |
| 60 keV | 0.98 | 14.9 MW | 744 MW | 2.7 MA | 5.5 MA |
| 60 keV | 0.99 | 10.5 MW | 1052 MW | 3.9 MA | 7.8 MA |

- **Wall reflectivity**, from Hagen-Rubens, $R\simeq1-2\sqrt{2\varepsilon_0\omega/\sigma}$ ([S15] describes the relation; the factor 2 is the standard form): at 1 THz, Cu 0.997, W at 300 K 0.995, W at about 800 K 0.990. At 3 THz, W at 800 K is 0.982 [N].
- **Where it fits:** the concept only works for $T_e\gtrsim40$ keV, so D-He3 or catalyzed D-D, not ARC D-T.
- **What it is worth:** at $T_e=60$ keV it could replace 5-8 MA of active current drive. At ESR-CD-like efficiency that is about 20 MW of beam; at ECCD efficiency, about 100 MW.

### Prior art and what is new
- **Old:** the whole idea of passive synchrotron current drive [S13, S14].
- **New:**
  1. Metasurface or inverse-designed (adjoint-optimised) surface relief that sets $A$ and $R_w$ separately across 0.3-3 THz and many harmonics. The old fish-scale was a single geometric facet angle.
  2. Re-evaluating it at HTS fields: $P_{syn}\propto B^{1.5}$ here, so the driven current grows with $B$.
  3. Pairing it with catalyzed D-D or D-He3 at $T_e=50$-70 keV.

  I found no 2024-25 metasurface first-wall work (search, no hit).

### Biggest risk
- **Mean reflectivity under real conditions:**
  - Neutron and plasma damage.
  - Redeposition.
  - Temperature above 800 K.
  - Structured surfaces add ohmic loss.

  Each 0.01 drop in $R_w$ near 0.99 cuts the current by about 30% [N].
- **Model limits.** The ECCD-like $\gamma_{CD}$ for multiply-reflected, broadband, high-harmonic absorption is not established. Neither is the overall second-law limit: the wall must be colder than $T_e$, and the drive is a heat engine.

### First simulation
- A ray-tracing or radiation-transport model of a multiply-reflecting cavity with an anisotropic wall reflection kernel, coupled to an EC emission/absorption code with relativistic Fokker-Planck current response.
- In the open stack: synchrotron emission from a cfspopcon-style 0-D, then DREAM's kinetic electron solver for the current response to a directed radiation source.
- Separately, FDTD in an open solver (MEEP) for the metasurface reflection kernel $R(\theta,\phi,f)$.

### First bench test (garage)
- **Setup:** a metallised, 3D-printed blazed grating or phase-gradient tile, about 20 x 20 cm, scaled to W-band (75-110 GHz), with a frequency-multiplied source and a detector on a goniometer.
- **Measurement:** $R(+\theta)-R(-\theta)$ and the mean $R$. Pass if $A\ge0.1$ with mean $R\ge0.98$.
- **Cost:** about **4,000 CAD**: used W-band source and detector 2.5k, printing and plating 0.8k, mechanics 0.7k [N].

---

## Appendix: cross-field transplants killed (with numbers)

1. **Kapitza / Paul-trap (alternating-gradient) vertical stabilisation of a highly elongated plasma.**
   - Stiffness: $K\approx2\pi R I_p n B_v/R\approx5.9\times10^7$ N/m, against a plasma mass of about $6\times10^{-5}$ kg, so the growth rate is about $10^6$/s [N].
   - Kapitza averaging needs an oscillating stiffness of about 7K, which is a field gradient of 2.5 T/m at $f\gg160$ kHz (about 3 MHz).
   - That costs about $5\times10^7$ J of oscillating field energy, or **about $10^{15}$ VAR** of reactive power [N]. Killed.
   - The wall-limited regime is also first-order, so the averaging argument fails there.
2. **Colliding-beam fusion with electron cooling.**
   - Coulomb scattering beats fusion. [S12] (revisiting Rider) finds recirculating power far above fusion power at $T_i=300$ keV [M]. Killed.
3. **Stochastic cooling of a plasma.**
   - The cooling rate scales as bandwidth over particle number (van der Meer scaling, textbook; not opened here).
   - With $W=10^{12}$ Hz and $N=10^{22}$, the rate is about $5\times10^{-11}$/s [N]. Killed.
4. **In-situ Compton or gamma conversion to make runaway electrons inside the plasma.**
   - Absorption $n L\sigma_{KN}\approx2\times10^{-8}$ per pass [N]. Killed; this is why Concept 1 needs septum injection.

---

## Sources (opened)
- [S1] Sorbom et al., ARC: https://arxiv.org/abs/1409.3540
- [S2] Connor-Hastie critical field: https://en.wikipedia.org/wiki/Runaway_electrons
- [S3] Aleynikov & Breizman, PRL 114, 155001 (2015): https://link.aps.org/accepted/10.1103/PhysRevLett.114.155001
- [S4] DREAM code: https://github.com/chalmersplasmatheory/DREAM
- [S5] REB injection into tokamaks (1983): https://www.osti.gov/biblio/5574835
- [S6] Multirhodotron / Rhodotron efficiency: https://arxiv.org/pdf/1911.06887
- [S7] TT200 Rhodotron, EPAC 1994: https://proceedings.jacow.org/e94/PDF/EPAC1994_0527.PDF
- [S8] Kawazura et al., PNAS 2019: https://arxiv.org/abs/1807.07702v2 and https://ar5iv.labs.arxiv.org/html/1807.07702
- [S9] Kawazura et al., PRX 2020: https://arxiv.org/abs/2004.04922v1
- [S10] p-B11 tokamak system code (radiation formulas): https://arxiv.org/pdf/2201.12818
- [S11] Revisiting p-B11 (2026): https://arxiv.org/html/2601.00241v1
- [S12] Rider revisited (2024): https://arxiv.org/abs/2405.13260
- [S13] Dawson & Kaw, PRL 48, 1730 (1982): https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.48.1730
- [S14] Fidone, Giruzzi, Granata, FST 39 (2001): https://www.ans.org/pubs/journals/fst/article-149/
- [S15] Hagen-Rubens relation: https://en.wikipedia.org/wiki/Hagen%E2%80%93Rubens_relation
- [S16] Degrave et al., Nature 602, 414 (2022): https://pmc.ncbi.nlm.nih.gov/articles/PMC8850200
- [S17] Aneutronic fusion (reactivity table): https://en.wikipedia.org/wiki/Aneutronic_fusion

Not opened, named only: KORC, Gkeyll, MEEP, cfspopcon (code names); the Tentori-Belloni and Nevins-Swain reactivities, known here only through [S11]; Putvinski 2019.
