# Novel concepts, round 1: pulsed power and magneto-inertial fusion

Lens: `pulsed-power`. Scope: cheap pulsed power and MIF (sheared-flow Z-pinch, MagLIF, plasma-jet MIF, FRC, liners) plus new pulsed-power hardware (LTD, SiC switching, superconducting stores). Goal: $Q_{eng}>1$, small and cheap, with a garage demonstrator that uses D-D only.

Number tags used throughout:
- **[M]** measured, from a source I opened (URL given);
- **[X]** extrapolated by the source (projection, design, simulation), not measured;
- **[N]** new: my own estimate, computed in the scratch scripts listed at the end.

## 0. The common thread, and why it matters

All three concepts work the same lever. A pulsed machine spends most of its drive energy on magnetic field (gun, feed, pinch inductance) and on capacitor ringing. It does not spend it on the fuel. Pulsed fusion has no steady magnet that stores energy for free, so whatever is not recovered is a per-shot loss. My accounting is:

$$Q_{eng}=\frac{\eta_{th}E_{heat}+E_{rec}+E_{dc}}{E_{drive}/\eta_{ch}+f_{aux}\,\eta_{th}E_{heat}},\qquad E_{heat}=M E_{n}+E_{\alpha}+E_{drive,dissipated}$$

with $\eta_{th}=0.4$, blanket multiplication $M=1.15$, charger efficiency $\eta_{ch}=0.9$, recovery round trip $\eta_{rt}=0.85$ and $f_{aux}=0.05$ (all [N] assumptions). $E_{rec}$ is magnetic or capacitive energy returned to the bank. $E_{dc}$ is alpha energy that reaches the circuit directly. Recovered energy counts as output; it is not subtracted from the input.

Two findings from the numbers shape everything below.

1. **Recovery helps most near break-even** [N]:
   - For a 2 MA SFS pinch it moves the burn time needed for $Q_{eng}=1$ from 1.30 to 0.81 μs.
   - For the 380 MJ AMPS-class shot it moves $Q_{eng}$ from 1.78 to about 2.0.
   - For the 109 MJ shot it moves $Q_{eng}$ from 0.57 to 0.81. That is not enough to cross 1.
2. **Solid-state switch cost per joule scales as $1/\tau_{pulse}$** [N]:
   - At 100 ns, SiC MOSFETs cost about \$900–2700 per joule of shot energy. Fast MIF (MagLIF, AMPS) must therefore stay on gas switches and capacitors.
   - At 20–50 μs, SiC costs about \$2–14/J. That suits sheared-flow Z-pinch guns and FRC formation.
   - This decides which concepts can use a superconducting store with SiC commutation, and which must recover energy passively, with diodes.

---

## Concept C1: Recuperative, Bennett-clamped sheared-flow Z-pinch

**One line:** run a sheared-flow-stabilised (SFS) Z-pinch from a constant-current inductive driver. The circuit holds the radius during the burn. At end of burn it lets the hot pinch expand against $I^2$, so the gun and pinch field energy plus part of the alpha heat go back into the store.

### Mechanism

- **Plasma confinement:**
  - A coaxial gun injects a pinch column with axial sheared flow. In FuZE the shear held the pinch stable for many Alfvén times.
  - FuZE emitted neutrons for about 5 μs inside a ~16 μs quiescent period [M] ([Zhang 2019](https://arxiv.org/abs/1806.05894v4)).
- **The Bennett relation sets the temperature:**
  - $\mu_0 I^2/(8\pi)=2NkT$, so at fixed current $I$ and line density $N$, the temperature $T$ is fixed whatever the radius.
  - Any heating at constant $I$, such as alpha deposition, must therefore expand the pinch.
  - During expansion the plasma does work $\tfrac12 I^2|dL|$, and a constant-current source receives $I^2|dL|$, i.e. the plasma work plus an equal flux term [N, standard circuit result].
  - This turns the pinch into a direct converter: alpha heat becomes current in the circuit without a thermal cycle.
- **Burn control law (my derivation, [N]):**
  - At fixed $I$ with the burn sustained, the radius grows as $e^{2x}=1+2P_{c0}t/W'$, where $x=\ln(a/a_0)$ and $W'=\mu_0 I^2\ell/(4\pi)$.
  - As the pinch grows, its density falls as $1/a^2$, so fusion power falls too.
  - This is a passive thermostat: the pinch cannot run away, but it also gives up yield.
- **Chosen operating sequence:**
  1. Ramp up from a cheap bank.
  2. Hold the radius during the burn by ramping $I$ slowly, which actively balances the alpha pressure.
  3. Open the hold at end of burn, letting the column expand adiabatically.
  4. Clamp the voltage with an energy-recovering capacitor so the flux returns to the store.

  The adiabatic recovery fraction is $1-(a_0/a_1)^{4/3}$ for $\gamma=5/3$ [N].
- **Hardware:** a superconducting or cold-copper inductive store with SiC commutation (C2) suits this, because the pulse is 10–50 μs.

### Fuel

- **Reactor:** D-T.
  - A 2 MA pinch confines the 3.5 MeV alpha: the minimum current for Larmor radius < $a$ is 1.35 MA [N].
  - A D-He3 variant is listed as an option. Its 14.7 MeV proton needs 2.77 MA [N].
- **Garage:** H2 and He first, then D-D only, at 100–200 kA. No tritium, ever.

### Prior art and exactly what is new

- **SFS Z-pinch (FuZE / Zap):**
  - Measured:
    - 1.25e5 neutrons per shot at about 200 kA with 20% D2 fill [M] ([Zhang 2019](https://arxiv.org/abs/1806.05894v4));
    - $T_e$ of 1–3 keV coinciding with neutron emission [M] ([Levitt 2024](https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch));
    - $a\approx3$ mm, $B\approx10$ T and $T_e+T_i\approx1.8$ keV in FuZE [M] ([Shumlak slides](https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf)).
  - Projections in the same slides [X]: yield scales as about $I^{11}$; break-even at about 650 kA; a 2 MA point at 32 keV, $\ell=75$ cm, $a=120$ μm, "Q = 29"; D-He3 $Q=1$ at 1.9 MA; a 10 Hz, 190 MWth core.
  - Zap's Century platform has run at 0.2 Hz, ≤500 kA and 57 kW average, for more than 10,000 shots, with a ~1,100 kg liquid-bismuth loop [M] ([Zap 2025](https://www.zapenergy.com/updates/2025/09/lightning-strikes-12-times-per-minute-on-zap-energys-century-platform)).
- **Energy recovery in pulsed fusion:** Helion recovers magnetic energy in an FRC compression circuit. Its ">95%" recovery is a company projection [X] ([Helion FAQ](https://helionenergy.com/faq); [Helion RLC blog](https://www.helionenergy.com/blog/helions-fusion-system-is-basically-an-rlc-circuit)).
- **What is new here:**
  1. Applying inductive energy recovery to a Z-pinch. I found no published recovering SFS driver: FuZE and Century use capacitor banks that dissipate the gun and pinch magnetic energy.
  2. Using the Bennett constant-current law as a direct converter: alpha heat becomes expansion work, and the circuit receives twice that work.
  3. The thermostat/burn-law analysis above, which shows that a pure constant-current clamp gives up yield. A $t=3$ μs clamped burn yields 1.95 MJ, against 9.4 MJ at fixed radius. So the right sequence is hold, then release.

### Power balance (D-T, 2 MA, Shumlak's projected point) — all [N] unless tagged

Anchor point (Shumlak [X]): $I=2$ MA, $T=32$ keV, $a=120$ μm, $\ell=0.75$ m. My model gives:

| quantity | value |
|---|---|
| line density $N=\mu_0 I^2/(16\pi kT)$ | 1.95e19 m⁻¹ |
| density $n$ | 4.31e26 m⁻³ |
| $P_{fus}$ (Bosch-Hale, 50:50 DT) | 3.12 TW |
| $P_\alpha$ | 0.62 TW |
| $P_{brem}$ | 0.019 TW |
| pinch inductance (wall $b=2$ cm) | 767 nH |
| pinch field energy | 1.53 MJ |
| plasma thermal energy | 0.225 MJ |
| total drive (gun $L=0.10$ μH, $E_{kin}=E_{th}$, 10% resistive) | 2.36 MJ |

$Q_{eng}$ against burn time $\tau$:

| $\tau$ (μs) | $E_{fus}$ (MJ) | $Q_{sci}=E_{fus}/E_{drive}$ | $Q_{eng}$, no recovery | $Q_{eng}$, 80% magnetic recovery | + 50% alpha clamp |
|---|---|---|---|---|---|
| 0.1 | 0.31 | 0.13 | 0.40 | 0.65 | 0.65 |
| 0.3 | 0.94 | 0.40 | 0.51 | 0.75 | 0.76 |
| 1 | 3.12 | 1.32 | 0.85 | 1.09 | 1.15 |
| 2 | 6.24 | 2.64 | 1.33 | 1.57 | 1.68 |
| 3 | 9.35 | 3.97 | 1.78 | 2.02 | 2.18 |

**Burn time needed for $Q_{eng}=1$:**

| magnetic recovery | 0 | 0.5 | 0.8 | 0.9 |
|---|---|---|---|---|
| burn time (μs) | 1.30 | 0.99 | 0.81 | 0.75 |

**Pure Bennett clamp at constant $I$** ($W'=3.0\times10^5$ J):

| $t$ (μs) | $a/a_0$ | $E_{fus}$ (MJ) | $E_{fus}$ at fixed $a$ (MJ) | alpha work (MJ) | to circuit (MJ) |
|---|---|---|---|---|---|
| 1 | 2.27 | 1.23 | 3.1 | 0.25 | 0.49 |
| 3 | 3.67 | 1.95 | 9.4 | 0.39 | 0.78 |
| 10 | 6.52 | 2.81 | 31.2 | 0.56 | 1.13 |

**End-of-burn adiabatic recovery of thermal energy:**

| expansion ratio $a_1/a_0$ | 2 | 3 | 5 | 10 |
|---|---|---|---|---|
| fraction recovered | 0.60 | 0.77 | 0.88 | 0.95 |

**Reading the numbers:**
- At 2 MA, $a/c_s=77$ ps. So a 1 μs burn is about 1.3e4 sound-transit times, against roughly 1600 in FuZE's 5 μs.
- The burn time is not set by the sound speed. It is set by how long sheared flow and the gun's plasma supply last. This is the whole physics question.
- Recovery buys a factor of about 1.6 in the burn time needed (1.30 to 0.81 μs). That is worth about 40% of the margin.

**Other fuels at the same Bennett point** (no burn-up) [N]:
- D-D gives $1.6$–$2\times10^{10}$ W, about equal to bremsstrahlung. It is not a reactor fuel at 2 MA.
- D-He3 gives $0.8$–$1.05\times10^{11}$ W, against $0.3$–$2\times10^{10}$ W of bremsstrahlung at $Z=1$. It is marginal, and only if the proton is confined (needs > 2.8 MA).

### Biggest risk

The burn may not last ~1 μs at 2 MA:
- Sheared-flow stability at high current and small radius, with large alpha heating, is unproven.
- FuZE's stable period was ~16 μs at ~200 kA [M]. But stability and burn duration at 2 MA, 120 μm are projections only [X].
- The second risk is the electrode: a 2 MA gun at 10 Hz means extreme erosion. Zap's liquid-metal loop is the stated answer [M, Zap 2025], but it is unproven at that current.

### First simulation

- **Step 1, 0-D circuit + Bennett model** (built: `c1_pinch.py`). Next, add $dI/dt$ control to it and run a hold-then-release sequence against an RLC driver with a clamp. Target: the energy returned per shot.
- **Step 2, stability:** WarpX in hybrid-PIC mode (kinetic ions, fluid electrons), or Gkeyll 5-moment two-fluid. Check the expanding SFS column for $m=0$ and $m=1$ modes at fixed shear, while $I(t)$ is held and then released. Related SFS modelling: [Datta, Meier, Shumlak 2024](https://www.arxiv.org/abs/2401.10366).

### First bench test (garage, H2 then D-D)

- **Driver:**
  - 100 μF at 14 kV (9.8 kJ) with about 90 nH: short-circuit peak 467 kA, quarter period 4.7 μs [N].
  - The aim is 100–150 kA in the pinch.
  - The gun's magnetic energy is about 450 J at 150 kA in 40 nH [N]. That is the energy to recover.
- **New element:** a SiC-diode plus clamp-capacitor recovery branch across the gun. Measure the fraction of gun magnetic energy recovered, with Rogowski coils and capacitor voltage, against a plain crowbar.
- **Expected D-D yields** (pure D, scaled from FuZE by $I^{11}$) [N]:

  | current (kA) | 50 | 100 | 150 | 200 |
  |---|---|---|---|---|
  | neutrons per shot | ~1 | 1.5e3 | 1.3e5 | 3e6 |

  These are low but detectable with bubble detectors or He-3 tubes.
- **Approximate cost (CAD):**

  | item | cost |
  |---|---|
  | used capacitors | 10k |
  | switch (triggered spark gap) | 3k |
  | vacuum chamber, pump and gas valves | 12k |
  | SiC recovery branch | 3k |
  | diagnostics (B-dot, Rogowski, scope, neutron detector) | 15k |
  | **total** | **~43k** |

- **Run plan:** H2 shots first. Check the Canadian Nuclear Safety Commission (CNSC) rules for neutron-producing devices before any D2 shot (not verified here).

---

## Concept C2: Superconducting XRAM inductive store with SiC commutation and an energy-recovering clamp

**One line:** replace the capacitor bank of a 10–50 μs MIF driver with an REBCO inductive store, discharged through a SiC opening switch into the load and recharged by the clamp. Store lifetime does not depend on shot count. Capacitor lifetime does.

### Mechanism

- A superconducting coil at 20 K is charged slowly to $E_s$, about 10× the per-shot energy $E_p$, so the swing is small: $\Delta I/I=5\%$ [N].
- A SiC switch bank opens and commutates current into the load.
- A plain opening switch is limited to **50%** transfer: the switch absorbs $\tfrac12 L_l I^2$, the same energy as the load [N, standard result].
- A clamp capacitor on the switch catches that energy and returns it through a DC-DC stage. This raises transfer to 0.83 at 80% clamp recovery and 0.91 at 90% [N].
- After the shot, the load flux (gun and pinch field from C1) commutates back into the store.
- Stage counts could be raised with an XRAM topology, which charges coils in series and discharges them in parallel. An HTS XRAM with 3 stages has been demonstrated: 200 A charge, 600 A out [M] ([Dedié HTS XRAM](https://manuscript.isc.ac/Inventory/49/1291147.htm)).

### Fuel

This is a driver concept. It serves C1 (D-T reactor; D-D garage) and FRC formation drivers. No fusion on the C2 bench itself.

### Prior art and exactly what is new

- Superconducting magnetic energy storage (SMES) and XRAM inductive storage exist, including the HTS XRAM above [M].
- SiC solid-state LTD stages reach 24 kV and 1 kA with ~10 ns rise, using 3.3 kV/100 A pulsed devices (G2R120MT33J), and can burst at about 2 kHz [M] ([Kelp et al. 2025](https://www.mdpi.com/1996-1073/18/19/5129)).
- Capacitor lifetime is a real driver cost. AMPS notes that capacitors rated for 1e5 shots at 100 kV need about 9× derating (35 kV) for 1e9 shots [M/X] ([Pacific Fusion AMPS](https://arxiv.org/html/2504.10680)).
- **What is new:**
  1. Sizing a superconducting store for rep-rated MIF (rather than 1-shot XRAM experiments), with AC loss counted in wall-plug terms.
  2. The pulse-length rule: SiC is affordable only at ≥20 μs (table below). So this store fits SFS and FRC pulses, but **not** 100 ns liner drivers.
  3. The energy-recovering clamp that lifts the 50% opening-switch limit, which is what makes inductive storage viable for repetitive shots.

### Power balance and cost (all [N] unless tagged)

**Energy density:** $B^2/2\mu_0$ = 10, 40, 90 and 159 MJ/m³ at 5, 10, 15 and 20 T.

**Conductor per joule** (long solenoid: $E/(I\cdot len)=BR/4$):

| B, R | J/(kA·m) | \$/J at \$50/kA·m | \$/J at \$150/kA·m |
|---|---|---|---|
| 5 T, 0.5 m | 625 | 0.080 | 0.24 |
| 10 T, 1 m | 2500 | 0.020 | 0.060 |
| 20 T, 1.5 m | 7500 | 0.007 | 0.020 |

Tape-price inputs:
- \$15–30/m now, with industry targets of \$50/kA·m and later \$10–20/kA·m [M/X] ([Energy Daily, REBCO](https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html)).
- ~\$150/kA·m is a search-snippet figure (unverified).

**Structure (virial minimum):**
- Steel: 11.3 kg/MJ ideal, ~23 kg/MJ for a solenoid, about \$0.0002/J.
- So structure is negligible next to the conductor.

**Store sized for C1** ($E_p=2.4$ MJ, $E_s=24$ MJ, 10 T, $R=1$ m):
- Conductor: 9600 kA·m, i.e. 24 km of 4 mm tape at $I_c$ = 0.4 kA.
  - $I_c$ is an assumption from ">200 A at 20 K, 20 T" [M, Energy Daily] scaled to 10 T [N].
- Tape cost: \$0.36–0.72 M. That is \$0.015–0.030 per joule stored, or **\$0.15–0.30 per joule per shot**.
- Swing per shot: $\Delta I/I=0.051$, $\Delta B=0.51$ T.

**AC loss per shot** (hysteresis $Q\approx I_c w\Delta B/2$ per metre):

| perpendicular-field fraction | loss at 20 K | wall-plug, as share of per-shot energy (30–60 W/W) |
|---|---|---|
| 0.02 | 0.2 kJ | 0.3–0.5% |
| 0.1 | 1.0 kJ | 1.2–2.5% |
| 0.3 | 3.0 kJ | 3.7–7.4% |

- Eddy-loss bound: ≤ 1.0 kJ at 20 K for the whole coil, all perpendicular; about 60 kJ wall-plug.
- **Verdict:** with field-aligned winding, AC loss costs a few percent of each shot.

**Switch cost per joule of per-shot energy** (3.3 kV/100 A pulsed device at 2.2 kV [M, Kelp]; \$20–60 per device [N]):

| pulse $\tau$ | J per device-shot | \$/J at \$20/device | \$/J at \$60/device |
|---|---|---|---|
| 0.1 μs | 0.02 | 909 | 2727 |
| 1 μs | 0.22 | 91 | 273 |
| 5 μs | 1.1 | 18 | 55 |
| 20 μs | 4.4 | 4.5 | 13.6 |
| 50 μs | 11 | 1.8 | 5.5 |

Double these figures for a recovery path. A 2 MA, 40 kV, 30 μs gun needs 20,000 parallel × 18 series = 3.6e5 devices (7.3e5 with recovery).

**Comparison with capacitors:**
- Derated for 1e9 shots: \$0.3–1.0/J rated becomes **\$2.7–9.0/J** [N from the AMPS 9× figure].
- A 30-year life is 9.5e7 shots at 0.1 Hz, 9.5e8 at 1 Hz and 9.5e9 at 10 Hz.
- Sandia LTD rep rate is usually limited by the capacitors, at about 10 Hz [M] ([Sandia LTD](https://www.sandia.gov/pulsed-power/advanced-pulsed-power-concepts/linear-transformer-driver/)).
- For 20–50 μs pulses at ≥1 Hz, the HTS store (\$0.15–0.30/J per shot) plus SiC (\$2–14/J) is comparable to or cheaper than derated capacitors. It also gives recovery almost for free.

### Biggest risk

**The SiC switch count and its failure rate**, not the magnet:
- About 3.6e5 devices in series and parallel must share current to within a few percent at kA/μs.
- One short-circuit failure in a series string at 40 kV takes out the string.
- Second risk: a quench during a fault dump of 24 MJ. This is a standard SMES protection problem but not cheap.

### First simulation

- A 0-D circuit model in ngspice: store, SiC switch with device model, clamp, and load $L(t)$ from the C1 pinch model. Measure round-trip efficiency against clamp size.
- Add an AC-loss estimate per turn, from a field map (an analytic Biot-Savart script; no listed code fits better).
- Monte Carlo over device $R_{ds,on}$ and threshold spread to size current-sharing margins.

### First bench test (garage, no neutrons)

- **Coil:** an LN2-cooled REBCO pancake coil.
  - 200 m tape, ~4 mH, 70 A, 10 J stored; tape about CAD 8.3k.
  - Or 500 m tape, ~25 mH, 61 J; about CAD 20.7k [N].
- **Circuit:** discharge through a 3.3 kV SiC MOSFET string into a ~10 μH resistive-inductive dummy load, with a film-capacitor clamp and a buck converter returning clamp energy to the supply.
- **Measurements:**
  - transfer efficiency, aiming to beat 50% and approach 80%+;
  - round-trip energy;
  - AC loss per cycle, by LN2 boil-off calorimetry at 1–10 Hz.
- **Cost:** about **CAD 15k** (200 m version: tape 8.3k, SiC and drivers 2k, power supply and DAQ 3k, dewar and LN2 1.5k). No radiation, so it is the safest first build.

---

## Concept C3: Diode-steered recapture LTD (reversible LTD) for high-yield pulser MIF

**One line:** add a SiC diode and a recovery capacitor to each LTD brick. After peak current they catch the feed and load magnetic energy and the post-peak ring, without reversing the main capacitors (which helps their life). A DC-DC stage returns that energy to the main capacitors before the next shot.

### Mechanism

- In an LTD-driven liner shot (AMPS-class), a large part of the pulse energy is still in the feed (MITL and stack) and in the capacitors at stagnation.
- AMPS energy budget:
  - 80 MJ stored, about 90% transferred into the pulse, about 44 MJ to the stack, about 8.3 MJ into the target liner [X].
  - The design paper itself notes: "In principle, this energy can be partially recaptured or used to enhance confinement late in time" [M quote] ([Pacific Fusion AMPS](https://arxiv.org/html/2504.10680)).
- In each brick, a reverse-biased SiC diode string with a small recovery capacitor conducts only when brick voltage reverses (after peak current).
- This steers the remaining flux and ringing energy into the recovery capacitor rather than the main capacitor or the switch.
- The main capacitor's voltage reversal is clamped, which is known to extend capacitor life.
- Between shots (seconds at 0.1–1 Hz), a slow DC-DC stage pumps the recovery capacitor back into the main capacitors.
- **Recapture model:** the pool $f_{pool}(E_{pulse}-E_{tgt})$ is recovered at round-trip $\eta_r$.
- The diodes see the slow, post-peak part of the waveform at μs scale, not the 100 ns rise. So the 100 ns SiC cost penalty above does not apply to them.

### Fuel

D-T reactor (AMPS-class, DT-ice liner targets). No garage fusion: the bench is circuit-only.

### Prior art and exactly what is new

- **LTD:** Sandia, rep rate usually ~10 Hz [M].
- **SiC LTD:** [Kelp 2025](https://www.mdpi.com/1996-1073/18/19/5129) [M].
- **AMPS design:** [Pacific Fusion 2025](https://arxiv.org/html/2504.10680) [X]:
  - 56 MA peak and 8.3 MJ into the liner;
  - yields of 109 MJ (Be liner) and 380 MJ (Al liner, $Q_f=4.75$), and 816 MJ at 65 MA;
  - 6 mm-tall targets with 300 μm DT-ice liners;
  - about 100 ns rise.
- **Relevant cost and target context:**
  - AMPS claims ~\$6/J and 1/10 of Z's capital cost per joule [X].
  - A later report says preheat energy is cut to <1% from 5–10% [M, press report] ([TechCrunch 2026](https://techcrunch.com/2026/02/05/pacific-fusion-finds-a-cheaper-way-to-make-its-fusion-reactor-work)).
  - Recyclable transmission lines (RTL) for Z-IFE were estimated at \$0.70/shot; the Z-IFE design needed >1 GJ yields at ~0.1 Hz [X] ([Olson, Z-IFE](https://aries.pppl.gov/LIB/MEETINGS/0105-IAEA-IFE-CRP/PDF/Olson.pdf)).
- **What is new:**
  1. A per-brick passive diode recapture path, quantified against a Q_eng budget.
  2. The finding that it matters only in a narrow yield band: it lowers the yield needed for $Q_{eng}=1$ from 201 MJ to 149–175 MJ, which can decide whether a Be-liner-class or Al-liner-class target is enough.
  3. An explicit check that flux-compression recapture of the liner region is small (below).

### Power balance (AMPS-like budget; all [N] except tagged design inputs)

Inputs [X, AMPS]: $E_s=80$ MJ, $E_{pulse}=72$ MJ, $E_{stack}=44$ MJ, $E_{tgt}=8.3$ MJ.

$Q_{eng}$ by yield and recapture setting:

| yield (MJ) | no recapture | $f_{pool}=0.3$, $\eta_r=0.6$ | $f_{pool}=0.5$, $\eta_r=0.7$ | $f_{pool}=0.6$, $\eta_r=0.85$ |
|---|---|---|---|---|
| 109 (Be) | 0.57 | 0.70 | 0.81 | 0.93 |
| 380 (Al) | 1.78 | 1.90 | 2.01 | 2.11 |
| 816 (65 MA) | 3.44 | 3.54 | 3.64 | 3.74 |

**Yield needed for $Q_{eng}=1$:**

| recapture ($f_{pool}$, $\eta_r$) | none | 0.3, 0.6 | 0.5, 0.7 |
|---|---|---|---|
| yield (MJ) | 201 | 175 | 149 |

**Net value per shot** (at \$0.05/kWh):

| yield | recapture | net value | net power at 0.1 Hz |
|---|---|---|---|
| 380 MJ | none | \$0.96/shot | 6.9 MWe |
| 380 MJ | (0.5, 0.7) | \$1.24/shot | 9.0 MWe |
| 816 MJ | none | \$3.01/shot | 21.7 MWe |

Compare the \$0.70/shot RTL cost [X, Olson]: at 380 MJ, the RTL takes most of the margin. So recapture (+\$0.28/shot) is worth about 40% of the post-RTL profit.

**Flux-compression knob** (capture the liner-region field after stagnation):
- At 56 MA, from $r$ = 1 mm to 2 cm over $h$ = 6 mm: $L=3.6$ nH, $E=5.6$ MJ, $B$ = 11,200 T at 1 mm.
- But only about 5% of it is plausibly recoverable. It adds just 0.01–0.05 to $Q_{eng}$, so I dropped it.

### Biggest risk

After stagnation the load becomes a vaporised, exploding mess:
- MITL and convolute current loss or arcing can short the feed, dissipating the magnetic energy in arcs before the diodes take it.
- If the load opens instead, the induced voltage spike could fail the diodes.
- Whether the pool fraction reaches $f_{pool}\geq0.3$ depends entirely on post-stagnation feed behaviour, which no published shot measures.

### First simulation

- Circuit model (ngspice) of an AMPS-like LTD module with a recapture branch per brick.
- Load: a 0-D liner implosion model (thin-shell, $L(t)$) to stagnation, then two cases:
  - (a) a resistive short at the convolute;
  - (b) an opened load.
- Sweep diode count and recovery capacitor size; report $f_{pool}$ and diode peak voltage.
- Later, replace the load with a 1-D MHD liner code (GORGON/HYDRA-class codes are not open; a simple 1-D Lagrangian resistive-MHD script would do for the first pass).

### First bench test (garage, circuit-only)

- **Setup:** one LTD-like brick:
  - two ~1 μF, 20–30 kV film capacitors;
  - one triggered spark gap;
  - a ~100 nH single-turn inductive load with a crowbar option;
  - a SiC diode string (≥10 kV total) into a recovery capacitor, plus a small DC-DC charger back to the main capacitors.
- **Measurements:**
  - recaptured energy fraction as a function of load behaviour (shorted, open, resistive);
  - main-capacitor voltage reversal, with and without the diodes;
  - diode survival over 1e4 shots.
- **Cost:** about **CAD 10k**:

  | item | cost (CAD) |
  |---|---|
  | capacitors | 3k |
  | spark gap and trigger | 2k |
  | SiC diodes | 1k |
  | HV supply | 2k |
  | probes and DAQ | 2k |

---

## Killed or demoted ideas (with numbers, [N] unless tagged)

| idea | why it fails | number |
|---|---|---|
| Liquid-metal jet as MagLIF liner (rep-rate, no solid target) | gas fill vs surface tension | D2 at 0.7–1 mg/cc, 300 K is 4.3–6.2 bar, against $4\sigma/R\approx880$ Pa for a 2.5 mm tin sheet (σ assumed 0.55 N/m): about 230–700× too weak. It also conflicts with the 300 μm DT-ice liner targets of high-gain designs [X, AMPS] |
| Isochoric neutron heating of a liquid liner as a direct converter | elastic work fraction $\Gamma^2\rho e/(2K)$ | 1–13% for heavy liquid metals |
| kHz micro-pinches | yield $\propto I^{11}$ | 100 kA gives about 1.5e3 n/shot, so $Q\sim10^{-12}$ |
| p-B11 in a Bennett pinch | bremsstrahlung exceeds fusion at reachable $T$ | not pursued |
| SiC switching for 100 ns (MagLIF/LTD fast stage) | \$/J scales as $1/\tau$ | \$900–2700/J at 100 ns, against about \$6/J for a whole AMPS-class driver [X] |
| Flux-compression recapture after liner stagnation | little field is recoverable | +0.01–0.05 Q_eng |

The remaining comparison points for the liquid-liner idea come from prior art:
- The LINUS rotating liquid liner (NRL, 1971–79) reached about 10:1 compression but had Rayleigh-Taylor and end-loss problems. Vaporised liner material was not cleared in 1 s [M] ([LINUS](https://en.wikipedia.org/wiki/Linus_(fusion_experiment))).
- Modern liquid-metal electrode work uses Sn-Bi eutectic at 433 K and 50–200 kA:
  - about 4.5% of shots have a droplet in the next pinch volume;
  - settling takes about 250 ms;
  - the usable window is 100–120 ms, allowing 8–10 Hz [M] ([LEX liquid metal 2025](https://arxiv.org/html/2505.09956v1)).
- MagLIF's measured best is 1.1e13 DD neutrons at 16–20 MA with 10.4–15.9 T and 0.46–1.2 kJ preheat [M] ([MagLIF](https://en.wikipedia.org/wiki/Magnetized_liner_inertial_fusion)).

## Ranking for the lab

1. **C2 first on the bench.** It is cheapest (~CAD 15k), has no radiation, and directly tests the one new hardware claim that both C1 and FRC drivers need: >80% transfer with an energy-recovering clamp, at a few-percent AC loss.
2. **C1 is the reactor concept for this lens.** It has a garage D-D path (CAD ~43k).
   - Its open physics question is a 1 μs burn at 2 MA.
   - Recovery cuts the burn time needed by about 40%, from 1.30 to 0.81 μs.
3. **C3 is a cheap add-on for the big-pulser players.** It is worth +0.1–0.25 Q_eng, which matters only near the 150–200 MJ yield band.

## Sources (opened)

- Zhang et al., PRL 2019, FuZE neutrons: https://arxiv.org/abs/1806.05894v4
- Levitt et al. 2024, elevated $T_e$ in SFS pinch: https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch
- Shumlak, LLNL HEDS slides 2021: https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf
- Datta, Meier, Shumlak 2024: https://www.arxiv.org/abs/2401.10366
- Zap Energy, Century platform 2025: https://www.zapenergy.com/updates/2025/09/lightning-strikes-12-times-per-minute-on-zap-energys-century-platform
- Pacific Fusion AMPS 2025: https://arxiv.org/html/2504.10680
- TechCrunch 2026, Pacific Fusion preheat: https://techcrunch.com/2026/02/05/pacific-fusion-finds-a-cheaper-way-to-make-its-fusion-reactor-work
- Helion D-T measurement blog: https://www.helionenergy.com/blog/how-we-conducted-and-measured-d-t-fusion
- Helion FAQ: https://helionenergy.com/faq
- Helion RLC blog: https://www.helionenergy.com/blog/helions-fusion-system-is-basically-an-rlc-circuit
- Sandia LTD page: https://www.sandia.gov/pulsed-power/advanced-pulsed-power-concepts/linear-transformer-driver/
- Kelp et al. 2025, SiC solid-state LTD: https://www.mdpi.com/1996-1073/18/19/5129
- Dedié et al., HTS XRAM: https://manuscript.isc.ac/Inventory/49/1291147.htm
- Energy Daily, REBCO production and cost: https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html
- Olson, Z-IFE (IAEA CRP 2001): https://aries.pppl.gov/LIB/MEETINGS/0105-IAEA-IFE-CRP/PDF/Olson.pdf
- LEX liquid-metal electrodes 2025: https://arxiv.org/html/2505.09956v1
- LINUS: https://en.wikipedia.org/wiki/Linus_(fusion_experiment)
- MagLIF: https://en.wikipedia.org/wiki/Magnetized_liner_inertial_fusion
- Bosch-Hale reactivity fit, doi 10.1088/0029-5515/32/4/I07. The coefficients were not taken from an opened copy of the paper; I checked them against DT 1.136e-22 m³/s at 10 keV. The fit is named at https://alessmor.github.io/fusdb/knowledge_base/plasma_physics/0-fusion_plasmas/cross_sections_reactivities

Unverified (search snippet only, not used for any conclusion):
- the Zap DOE milestone;
- the Uptime \$150/kA·m REBCO price;
- Sandia LTD \$11/J and \$30/J;
- tin droplet generators at about 50 kHz (EUV patents).

## Scratch models

All in `$TMPDIR/a8917-nov-pulsed-power/py/` (the agent scratch directory; copied to `scripts/pulsed-power/`), using numpy only:
- `bh.py` (Bosch-Hale);
- `c1_pinch.py` → `../c1.out`;
- `c2_store.py` → `../c2.out`;
- `c3_recap.py` → `../c3.out`;
- `killed.py` → `../killed.out`.
