# Critique of `pulsed-power.md` (lens `pulsed-power`, round 1)

Critic key: `ppcrit`. Scratch work and scripts are in `$TMPDIR/a8917-nov-ppcrit/` (`py/c1crit.py`, `py/c2crit.py`, `py/c3crit.py`, `py/bh.py` copied from the proposer; downloaded sources in `dl/`). Every number from my scripts is reproducible with `python3 -I py/<name>.py`.

Tags:
- **[M]** measured or published, from a source I opened;
- **[X]** extrapolation (mine or the source's);
- **[N]** new, from my scripts.

The WebSearch budget for this turn ran out before the prior-art searches. Two searches could not be run: (1) rotating or recapturing transmission-line pulsed reactors (RTPR-style energy recovery), and (2) direct conversion or field recovery in dense Z-pinch reactor studies. The prior-art sections below therefore rely on the sources the proposal cites (all opened) and on known literature I name without a fresh URL. Those items are marked "not re-opened".

## Summary

| Concept | Verdict | Decisive number |
|---|---|---|
| C1. Held-radius SFS Z-pinch with magnetic energy recovery | **survives** | If the radius is held during the burn, alpha heating forces $I\propto\sqrt T$. That ramps the field to 6.3 MJ (not 1.53 MJ) and needs 7.4 MJ of drive at 1 µs. Self-consistent $Q_{eng}$ is 0.52 / 0.80 / 0.83 at 0 / 80 / 90% recovery, against the claimed 0.85 / 1.09. Once synchrotron and end losses are included (they cap the alpha heating), $Q_{eng}=1$ needs $\tau\approx1.0$–1.4 µs at 80% recovery, not 0.75–0.81 µs [N]. |
| C2. HTS inductive store with SiC opening switch | **killed** | A 3.6e5-device SiC bank that carries 2 MA has $R_{on}$ = 109–182 µΩ. Conduction loss is 436–727 MW and the store's L/R is 66–110 ms. Holding the 24 MJ store between 10 Hz shots burns 18–30× the shot energy [N]. |
| C3. Recapture of AMPS feed energy with diode crowbars | **killed** | The field that can actually be recaptured is 4.5–10 MJ, not 19–32 MJ. That is worth +0.03–0.09 in $Q_{eng}$, or about \$0.4M/yr at 0.1 Hz. Diode silicon for 49,920 bricks costs \$0.9–14B, against a ~\$0.5B driver [N]. |

## 0. Checks of shared physics

- **$Q_{eng}$ formula.** The proposal uses $Q_{eng}=\eta_{th}(M P_{fus}\tau+\ldots)/(E_{drv}/\eta_{ch}-f_{rec}\eta_{rt}E_{rec})$ with an auxiliary fraction. I reproduced it with the proposer's constants ($\eta_{th}$ 0.4, $M$ 1.15, $\eta_{ch}$ 0.9, $\eta_{rt}$ 0.85, aux 0.05) and get the same numbers from the same inputs [N]. The formula is fine. The inputs are the problem (see C1).
- **Bennett and inductance.** $\mu_0 I^2/8\pi = 2NkT$ and $L=(\mu_0 l/2\pi)\ln(b/a)$ give 767 nH and $E_{mag}$ = 1.53 MJ at 2 MA, $a$ = 120 µm, $b$ = 2 cm, $l$ = 0.75 m. This matches the proposal [N].
- **Reactivity.** I used the proposer's `bh.py` (Bosch-Hale) and spot-checked D-T at 10 keV against 1.136e-22 m³/s. At 32 keV, $P_{fus}$ = 3.12 TW and $P_\alpha$ = 0.62 TW reproduce [N].
- **"The circuit gets twice the plasma work back".** At constant current, the source receives $I^2|dL|$ during expansion. Half of that is mechanical work done by the plasma. The other half is field energy $\tfrac12 I^2|dL|$ that the driver put in earlier. The proposal's statement is correct, but in places it is counted as fusion gain. Only the plasma-work half is new energy. The other half is recycled drive and pays $\eta_{rt}$ on the round trip [N].
- **Field energy per unit of alpha heat at a held radius.** With $a$ fixed, Bennett gives $I^2\propto T$. So $\Delta E_{mag}/\Delta E_{th} = (\mu_0 l/4\pi)\ln(b/a)\,\Delta I^2 / (3NkT\cdot\Delta T/T)$, which reduces to $\ln(b/a)/0.75\approx6.8$. Adding about 13% for gun and feed inductance gives **about 7.7 J of driver field for every joule of alpha heat that stays in the column** [N]. This is the core error in C1's accounting.

## C1. Held-radius sheared-flow Z-pinch with magnetic energy recovery

### Power balance, redone

Shared quantities at the proposer's point (2 MA, 32 keV, $a$ = 120 µm) [N]:
- $B(a)$ = 3333 T; $v_A$ = 2.21e6 m/s; $\omega_{pe}/\omega_{ce}$ = 2.0.
- Alpha Larmor radius at the edge is 81 µm. The current needed to confine a 3.5 MeV alpha in $a$ is 1.35 MA, and a 14.7 MeV proton (D-He3) needs 2.77 MA. Both match the proposal.
- $\ln\Lambda$ = 10.6. Alpha slowing time $\tau_s$ = 0.78 µs, so the energy e-folds in ~0.4 µs.
- $\tau_e$ = 430 ps. $T_e$–$T_i$ equilibration takes ~1 µs, so $T_e\approx T_i$ is reasonable only by the end of a 1 µs burn.
- Relativistic bremsstrahlung is 0.0229 TW. The proposal's non-relativistic 0.019 TW is about 20% low, which is minor.
- **Synchrotron is omitted from the proposal.** The optically thin Trubnikov form $6.2\times10^{-17}n_eB^2T_e$ gives 0.161 TW. A Rayleigh-Jeans bound up to harmonic $m$ = 10 gives 0.027 TW. Together that is 4–26% of $P_\alpha$. At $B$ = 3.3 kT this term is not negligible.
- Axial enthalpy loss at $0.1v_A$ is 0.111 TW (18% of $P_\alpha$), and the column refreshes every 3.4 µs. The proposal omits it.
- Fuel inventory is 20.6 MJ of fusion energy at full burn. The 3 µs case (9.35 MJ) is therefore 45% burnup, which the proposal's constant-$n$ model does not track. My model does.

**Consistent hold.** The proposal says it will "hold the radius during the burn by ramping I slowly", but its table keeps $E_{drive}$ at 2.36 MJ. I integrated a 0-D model in which $a$ is fixed, $I(t)$ follows Bennett $I\propto\sqrt T$, and $T(t)$ comes from $f_{dep}P_\alpha - P_{brem,rel} - P_{sync} - P_{end}$, with burnup. The driver must supply the peak field: $E_{drv}=1.1E_{mag,peak}+2E_{th,0}$. Results [N]:

| Case | $\tau$ | $f_{dep}$ | $T_{max}$ | $I_{peak}$ | $E_{drv}$ | $Q_{eng}$ at $f_{rec}$ 0 / 0.8 / 0.9 | Proposal |
|---|---|---|---|---|---|---|---|
| brem only (proposer's losses) | 1 µs | 1 | 116 keV | 3.81 MA | 7.38 MJ | 0.52 / 0.80 / 0.83 | 0.85 / 1.09 |
| brem only | 3 µs | 1 | – | – | – | 0.58 / 0.86 / 0.90 | 1.78 / 2.02 |
| brem only | 1 µs | 0.5 | – | – | – | 0.61 / 0.88 / 0.91 | – |
| brem only | 3 µs | 0.5 | – | – | – | 0.74 / 1.01 / 1.05 | – |
| + end + sync (RJ, low) | 1 µs | 1 | – | – | – | 0.64 / 0.90 / 0.94 | – |
| + end + sync (thin, high) | 1 µs | 1 | – | – | – | 0.72 / 0.97 / 1.00 | – |
| + end + sync (low–high) | 3 µs | 1 | – | – | – | 0.99–1.15 / 1.26–1.41 / 1.29–1.44 | – |

Burn time needed for $Q_{eng}$ = 1 [N]:
- Brem only, $f_{dep}$ = 1: >10 µs, >10 µs and 8.16 µs at $f_{rec}$ 0, 0.8 and 0.9. Holding the radius while keeping all alpha heat is self-defeating, because each joule of heat costs ~7.7 J of field.
- Brem only, $f_{dep}$ = 0.5: >10, 2.68 and 2.01 µs.
- With end and synchrotron losses: 1.04–1.44 µs (sync low) and 0.94–1.09 µs (sync high) at $f_{rec}$ = 0.8. At $f_{rec}$ = 0 it is 1.7–3.1 µs.
- The proposal's claim is 1.30 / 0.99 / 0.81 / 0.75 µs.

The counter-intuitive result is that losses raise $Q_{eng}$. Heat that radiates or leaves through the ends does not have to be confined by extra field. The best operating mode is therefore not "hold the radius". It is to let the column expand, or to hold $I$ rather than $a$ and accept a falling $B$. That is a different optimisation from the one the proposal ran.

Peak hold voltage is 0.1–2.3 MV across the cases, the high end being the 3.8 MA brem-only case [N]. A 2.3 MV hold over 1 µs on a 0.75 m column is a serious insulator and gun-feed problem, and the proposal does not address it.

**Conclusion.** Energy recovery is not a bonus that tips a near-breakeven point over 1. Without recovery, no self-consistent case reaches 1 below 1.7 µs. With 80–90% recovery, the required burn time is about 1.0–1.4 µs. That is 1.3–1.8× the proposal's 0.75–0.81 µs, and about 6–9× FuZE's ~5 µs neutron emission window measured at ~200 kA [M] ([Zhang 2019](https://arxiv.org/abs/1806.05894v4)).

**$Q_{eng}$ ceiling.** About 1.3–1.5 at a 3 µs burn with 80–90% recovery. Even at full burnup (20.6 MJ fuel against ~3 MJ net drive), it stays at or below ~3 [N/X].

### Limiting instability

- **Alpha confinement along the axis.** Radial Larmor confinement at 2 MA is fine (81 µm against 120 µm). But ∇B and curvature drift move alphas along the axis at 0.3–0.7 $v_\alpha$. That means 0.04–0.10 µs to reach an electrode, against $\tau_s$ = 0.78 µs [N]. So $f_{dep}$ could be far below 1 unless the column is much longer than 0.75 m or the alphas are mirror-trapped. This makes C1's physics uncertain in both directions: low $f_{dep}$ lowers fusion heating but also lowers the field-ramp cost.
- **Shear-flow stabilization at reactor parameters.** The scaling source itself lists "Under what conditions will shear-flow stabilization breakdown?" as an open question [M] ([Shumlak slides](https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf)). The $a$ = 120 µm, 32 keV point is an extrapolation from FuZE's $a\approx3$ mm and $T_e+T_i\approx1.8$ keV [M, same slides]. Lengthening the stable window from ~5 µs to more than 1 µs at 10× the current, while the current is ramped 1.9× and the radius held, has not been demonstrated anywhere.
- **Ramping $I$ during the burn.** Changing $I$ changes the magnetic pressure profile and can drive $m=0$ and $m=1$ modes, independent of whether the shear is sufficient. Datta, Meier and Shumlak 2024 is 2-D axisymmetric, so it cannot address $m=1$ [M] ([Datta 2024](https://www.arxiv.org/abs/2401.10366)).

### Engineering limit

- Electrode erosion at 2–3.8 MA and ~10 Hz. Zap's Century platform has run at 0.2 Hz and ≤500 kA, 57 kW average, for more than 10,000 shots, with a ~1,100 kg liquid-bismuth loop [M] ([Zap 2025](https://www.zapenergy.com/updates/2025/09/lightning-strikes-12-times-per-minute-on-zap-energys-century-platform)). A reactor needs 4–8× the current and 50× the rate.
- The LEX liquid-metal electrode paper shows large-scale motion settling in ~250 ms. Droplets reach the pinch volume between pulses with 4.5–4.6% probability per inter-pulse interval, and the usable window is ~100–120 ms [M] ([LEX 2025](https://arxiv.org/html/2505.09956v1)). That supports ~8–10 Hz by arithmetic, which the paper itself does not state as a rep rate. It was demonstrated up to 186 kA, not MA.
- Recovering 80–90% of 6–7 MJ in ~1 µs needs MV-class, MA-class bidirectional switching at Helion-like efficiency. Helion's ">95%" is a company projection, not a measurement [M] ([Helion FAQ](https://helionenergy.com/faq)).

### Bench test

The proposed garage bench is a 100 µF, 14 kV bank with diode-clamp recovery of ~450 J, at about 43k CAD. It tests circuit engineering only: diode clamp efficiency, ringing and recovery fraction on a dummy inductive load. That is useful but cannot change the C1 verdict, because the decisive questions are about plasma (stable hold time, $f_{dep}$, the field-ramp cost). By the $I^{11}$ scaling, D-D yields at the bench are ~1.5e3 neutrons per shot at 100 kA and 1.3e5 at 150 kA [X, proposal's numbers, reproduced]. At 100 kA that is barely detectable, even with He-3 tubes and many shots. Reaching 150 kA from a 467 kA short-circuit bank depends on the gun's inductance, which has not been measured. D-D only; no tritium.

A better cheap first step is computational: the 0-D hold-then-release optimisation below.

### Prior art

- SFS Z-pinch reactor scaling: 2 MA, 32 keV, 75 cm, 120 µm, $Q$ = 29, 3.1 TW, D-He3 $Q$ = 1 at 1.9 MA, 10 Hz, 190 MWth, and the $I^{11}$ yield scaling with 650 kA breakeven [M] ([Shumlak slides](https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf)).
- Magnetic energy recovery in pulsed fusion: Helion's FRC compression circuit [M] ([Helion RLC blog](https://www.helionenergy.com/blog/helions-fusion-system-is-basically-an-rlc-circuit)).
- Combining field recovery with an SFS Z-pinch reactor appears new as far as the cited sources show. I could not run the dense Z-pinch reactor direct-conversion search (budget exhausted), so "new-combination" is provisional.

### Verdict C1: **survives**

The concept is not killed, because a loss-capped regime with 80–90% recovery reaches $Q_{eng}\approx1$ at a 1.0–1.4 µs burn. The proposal's own accounting, however, understates the drive energy by about 3× for the held-radius mode it describes, and it omits synchrotron, axial end loss and alpha drift. Recovery is mandatory, not a margin.

## C2. HTS inductive store with SiC opening switch

### Power balance, redone

Store geometry at 10 T, $R$ = 1 m, 24 MJ [N]:
- volume 0.60 m³, height 0.19 m, so it is a pancake ($h/2R$ = 0.10);
- 1.53 MA-turns, which is 0.76 turns at 2 MA;
- $L_s$ = 12.0 µH;
- about 5000 tapes in parallel at the proposer's $I_c$ of 0.4 kA;
- a large perpendicular-field fraction on the tape is likely at this aspect ratio.

**Switch conduction loss, which decides it.** A SiC MOSFET at 100 A and 0.12 Ω drops 12 V. The blocking rating is 2.2 kV in a 3.3 kV device. The fraction of peak power lost in conduction is $V_{drop}/V_{block}$ = 0.55% at $R_{ds}$ 0.12 Ω and 0.9% at 0.2 Ω (hot) [N]. The proposer's bank is 20,000 parallel × 18 series = 3.6e5 devices, which matches. Results [N]:
- Bank resistance is $R_{sw}$ = 109–182 µΩ. At 2 MA the conduction loss is 436–727 MW.
- The store time constant through the switch is $L_s/R_{sw}$ = 66–110 ms. Energy leaks in about one shot interval at 10 Hz.
- Between shots at 10 Hz the switch dissipates 18–30× the 24 MW throughput, or 182–303× at 1 Hz.
- If the switch carries current only during a commutation window, the cost is 1.8–3.0% of the shot at 0.1 ms, 18–30% at 1 ms and 182–303% at 10 ms.
- The 0.1 ms case would need a cold persistent switch that carries 2 MA and toggles at 10 Hz. No such switch exists [N].

The proposal's "biggest risk" section names device count and failure rate but not conduction loss. Conduction loss is the decisive number.

Other losses [N]:
- Current leads: 0.12–0.6 MW wall-plug, assuming 2–5 W/kA at the cold end and 30–60 W/W refrigeration.
- AC loss: using $Q\approx I_c w\Delta B$, which is 2× the proposer's form, the loss per shot is 2.4–4.9% at a perpendicular fraction of 0.1, 7.3–14.7% at 0.3 and 24–49% at 1.0.
- Transfer efficiency: an inductive store with an opening switch delivers at most 50% into a matched inductive load. Capacitor-assisted commutation raises this to the claimed 0.83–0.91 only by adding a capacitor bank sized for the commutation, which brings back part of the capacitor cost C2 was meant to avoid.

Capital [N]:
- Switch capex is \$7.2–21.6M, or \$3–9 per joule per shot, doubled if the switch also handles recovery.
- This is no better than derated capacitors at \$2.7–9/J.
- AMPS notes that capacitors rated for 1e5 shots at 100 kV need about 9× derating (to 35 kV) for 1e9 shots [M] ([AMPS](https://arxiv.org/html/2504.10680)).

### Limiting instability

C2 has no plasma. The limit is quench and protection. With 5000 parallel tapes at 0.76 turns, current sharing is uneven, and a single-tape quench during a 2 MA dump is hard to detect and protect. HTS stores of this size at 10 Hz cycling have not been demonstrated anywhere I opened [X].

### Engineering limit

The decisive limit is switch $R_{on}$, given above. A secondary limit is tape length: 24 km at \$15–30/m now gives \$0.36–0.72M. Industry targets are \$50/kA·m in the short term and \$10–20/kA·m in the long term, with $I_c$ > 200 A per 4 mm at 20 K and 20 T [M] ([Energy Daily](https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html)). The \$150/kA·m figure in the proposal is self-flagged as unverified, and I could not verify it either.

### Bench test

The bench is 200 m of tape, 4 mH, 70 A, 10 J, at about 15k CAD. With one SiC device at 70 A, $P_{cond}$ is 588 W against 9.8 J stored, and $L/R$ is 33 ms [N]. The bench would show the conduction-loss problem in the first hour. That is worth knowing, but it is not a reason to build it first. If built, it must measure store decay through the closed switch and the fraction delivered to the load against the hold time. Shot-count reliability alone is not enough.

### Prior art

- HTS XRAM with 3 stages: 200 A charge, 600 A peak, 84 kJ discharged into 27 mΩ [M] ([Dedié et al.](https://manuscript.isc.ac/Inventory/49/1291147.htm)).
- SiC solid-state LTD stage [M] ([Kelp et al. 2025](https://www.mdpi.com/1996-1073/18/19/5129)).
- SMES with semiconductor opening switches and capacitor-assisted commutation is a standard pulsed-power topology (textbook, not re-opened). C2 is a known variant scaled up.

### Verdict C2: **killed**

C2 is killed as proposed. The SiC switch must carry the full store current while the store holds energy between shots, and its on-state resistance drains the store in 66–110 ms while dissipating 18–30× the throughput.

What would change it:
- a ≤0.1 ms, 2 MA, 10 Hz cold persistent switch;
- cryogenic SiC or GaN with $R_{on}$ well below room-temperature values (an untested hypothesis here);
- an XRAM topology that cuts the switch current by the stage count $n$ and the loss by $n^2$ at fixed silicon (worth a paper check).

## C3. Recapture of AMPS feed energy with diode crowbars

### Power balance, redone

- **Recapturable pool.** The AMPS feed inductance is 2.49 nH at a 60 MA ramp [M] ([AMPS](https://arxiv.org/html/2504.10680)). So the feed field is $\tfrac12 L I^2$ = 4.48 MJ, or a pool fraction of 0.07 of the 72 MJ stored [N]. Including the liner region gives about 10.1 MJ, a fraction of 0.16 [N]. The proposal's 19.1–31.9 MJ pool counts energy that is lost in the liner implosion, the load and the line, and that is not available as clean field at the diodes.
- **Inputs.** The proposal's 80/72/44/8.3 MJ breakdown is its own arithmetic on AMPS figures [X], not a number AMPS publishes.

$Q_{eng}$ with realistic pools, at recovery efficiency $\eta$ 0.6–0.85 [N]:

| Yield | Proposal (no recapture → with) | Critic (with realistic recapture) |
|---|---|---|
| 109 MJ | 0.57 → 0.81 | 0.60–0.66 |
| 380 MJ | 1.78 → 2.01 | 1.81–1.87 |
| 816 MJ | 3.44 → 3.64 | 3.46–3.52 |

The yield needed for $Q_{eng}$ = 1 is 181–195 MJ, against the proposal's 149–175 MJ and 201 MJ with no recapture [N]. Recapture shifts breakeven by about 5–10%, not 15–25%.

- **Timescale.** The proposal says the diodes see µs-scale pulses, not 100 ns. In an IMG architecture the reflected wave comes back on line-transit timescales (~100 ns), so the diodes see a 100 ns-class reverse pulse at full line current [N, plausible; not modelled in detail].
- **Heat accounting.** The proposal ignores driver dissipation in its heat accounting. That is conservative and acceptable.

### Limiting instability

C3 is a driver add-on, so the limit is the AMPS target physics itself (MagLIF-class liner implosion at 60 MA). MagLIF's best measured result is 1.1e13 DD neutrons at 16–20 MA, 10.4–15.9 T and 0.46–1.2 kJ preheat [M] ([MagLIF](https://en.wikipedia.org/wiki/Magnetized_liner_inertial_fusion)). That is many orders of magnitude short of 380 MJ. C3 does not change this.

### Engineering limit

Diode silicon, assuming 38 kA per brick at 200 kV across 49,920 bricks [N]:
- With 3.3 kV/1 kA dies: 92 in series × 39 in parallel = 3588 dies per brick, 1.79e8 dies in total, \$0.9–3.6B.
- With 1.7 kV/0.5 kA dies: 6.9e8 dies, \$3.4–13.8B.
- AMPS estimates about \$6/J, roughly \$0.5B for the whole driver [M] ([AMPS](https://arxiv.org/html/2504.10680)).

The crowbar silicon alone costs 2–28× the driver it is attached to.

Value [N]: at the proposer's pool size, recapture is worth \$0.31/shot, or \$1.0M/yr at 0.1 Hz (\$9.8M at 1 Hz). At the realistic pool it is worth \$0.38M/yr at 0.1 Hz (\$3.76M at 1 Hz). That does not pay for even the cheapest diode estimate. For scale, Z-IFE estimated \$0.70/shot for recyclable transmission lines, at >1 GJ yields and ~0.1 Hz [M] ([Olson](https://aries.pppl.gov/LIB/MEETINGS/0105-IAEA-IFE-CRP/PDF/Olson.pdf)).

### Bench test

The proposed C3 bench is one brick: two ~1 µF, 20–30 kV capacitors, a spark gap, a ~100 nH load and a ≥10 kV SiC diode string into a recovery capacitor, at about CAD 10k. It measures the recapture fraction, voltage reversal and diode survival over 1e4 shots. A brick-level test cannot see the decisive problems: the size of the recapturable pool in a 60 MA feed, and the cost of diodes rated for 38 kA per brick at 200 kV. Not recommended, though it would be a cheap add-on to the C1 bench recovery branch, which tests the same diode-clamp physics.

### Prior art

Energy-recovery and crowbar diodes are standard in pulsed power (not re-opened). AMPS itself says the energy "can be partially recaptured or used to enhance confinement late in time" [M quote] ([AMPS](https://arxiv.org/html/2504.10680)). C3 is a known variant.

### Verdict C3: **killed**

The realistic recapturable pool is 4.5–10 MJ, giving +0.03–0.09 in $Q_{eng}$. The silicon costs more than the driver, and the annual value is ~\$0.4–4M. The $Q_{eng}$ ceiling is the AMPS-class value itself: ~1.8 at 380 MJ and ~3.5 at 816 MJ [X].

## Revised ranking

1. **C1 survives.** It is the only concept here with a path to $Q_{eng}>1$, but only with mandatory recovery and with stable burns about 1.3–1.8× longer than the proposal assumed. The proposal's recommended operating mode (hold the radius) is the worst choice; expansion or a held current is better.
2. **C2 killed.** The bench is not recommended as a first build, unless it is reframed to measure conduction loss and store decay through the switch.
3. **C3 killed.**

## Citation problems found

1. **AMPS is an IMG, not an LTD.** The proposal calls AMPS bricks "LTD bricks". AMPS is an impedance-matched Marx generator: 156 modules × 32 stages × 10 bricks = 49,920 bricks at ±100 kV [M] ([AMPS](https://arxiv.org/html/2504.10680)). This changes the reverse-wave timescale argument in C3.
2. **"1/10 of Z's capital cost per joule" is wrong.** AMPS compares its cost to NIF, not Z [M] ([AMPS](https://arxiv.org/html/2504.10680)).
3. **TechCrunch 2026 is mis-stated.** The article says conventional preheat is 5–10% of total energy and that the new magnetization step takes "much less than 1%". It does not say that overall preheat falls to <1% from 5–10% [M] ([TechCrunch](https://techcrunch.com/2026/02/05/pacific-fusion-finds-a-cheaper-way-to-make-its-fusion-reactor-work)). Minor.
4. **Kelp 2025: the "1 kA" needs a caveat.** The paper says 1 kA into 25 Ω is "not explicitly shown". Its Table 5 gives 23.8 kV and 476 A into 50 Ω. The 120 mΩ figure comes from the title of its ref. 21 (the device), not from a measurement [M] ([Kelp 2025](https://www.mdpi.com/1996-1073/18/19/5129)).
5. **LEX "8–10 Hz" is arithmetic, not a stated result.** The paper gives a 100–120 ms window, 250 ms settling and a 4.5% (4.6% in the conclusions) chance of a droplet trajectory reaching the pinch volume between pulses. It does not state a rep rate. The current tested reached 186 kA in Methods (50–200 kA in the abstract) [M] ([LEX 2025](https://arxiv.org/html/2505.09956v1)).
6. **Datta 2024 is cited for stability but is 2-D axisymmetric,** so it cannot address $m=1$ [M] ([Datta 2024](https://www.arxiv.org/abs/2401.10366)). Minor.
7. **The 72 MJ AMPS stored energy** and the 80/72/44/8.3 MJ breakdown are the proposer's arithmetic. The proposal tags them [X], which is correct, but the C3 tables present them as source numbers.
8. **The \$150/kA·m REBCO figure** is self-flagged as unverified in the proposal. Still unverified.

Checked and correct: Zhang 2019, Levitt 2024, the Shumlak slides (all scaling numbers), Zap Century, the Helion FAQ (">95%" is a projection, as tagged), the AMPS recapture quote, the AMPS 9× capacitor derating, the AMPS 2.49 nH feed, Dedié XRAM, Energy Daily REBCO, the Sandia LTD ~10 Hz capacitor limit, Olson Z-IFE, and the MagLIF numbers.

## Sources opened

- Zhang et al. 2019, FuZE neutrons: https://arxiv.org/abs/1806.05894v4
- Levitt et al. 2024, elevated $T_e$: https://www.osti.gov/pages/biblio/2337575-elevated-electron-temperature-coincident-observed-fusion-reactions-sheared-flow-stabilized-pinch
- Shumlak, LLNL HEDS slides 2021 (PDF downloaded, text in `dl/shumlak.txt`): https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf
- Datta, Meier, Shumlak 2024: https://www.arxiv.org/abs/2401.10366
- Zap Energy Century 2025: https://www.zapenergy.com/updates/2025/09/lightning-strikes-12-times-per-minute-on-zap-energys-century-platform
- Helion FAQ: https://helionenergy.com/faq
- Helion RLC blog: https://www.helionenergy.com/blog/helions-fusion-system-is-basically-an-rlc-circuit
- Pacific Fusion AMPS 2025: https://arxiv.org/html/2504.10680
- TechCrunch 2026: https://techcrunch.com/2026/02/05/pacific-fusion-finds-a-cheaper-way-to-make-its-fusion-reactor-work
- Kelp et al. 2025: https://www.mdpi.com/1996-1073/18/19/5129
- Dedié et al., HTS XRAM: https://manuscript.isc.ac/Inventory/49/1291147.htm
- Energy Daily, REBCO: https://www.energy-daily.com/reports/Compact_fusion_boom_propels_PLD_REBCO_tape_production_while_spotlighting_cost_and_stability_hurdles_999.html
- Sandia LTD: https://www.sandia.gov/pulsed-power/advanced-pulsed-power-concepts/linear-transformer-driver/
- Olson, Z-IFE (PDF, text in `dl/olson.txt`): https://aries.pppl.gov/LIB/MEETINGS/0105-IAEA-IFE-CRP/PDF/Olson.pdf
- LEX liquid-metal electrodes 2025: https://arxiv.org/html/2505.09956v1
- MagLIF (Wikipedia): https://en.wikipedia.org/wiki/Magnetized_liner_inertial_fusion

Not re-opened:
- the Helion D-T measurement blog;
- LINUS (Wikipedia);
- the Bosch-Hale paper (coefficients spot-checked only).

Not done (WebSearch budget exhausted): prior-art searches for RTPR-style recovery and for dense Z-pinch reactor direct conversion. C1's "new-combination" label and C2's and C3's "known-variant" labels rest on the cited sources and general pulsed-power knowledge, not on a fresh search.
