# Novel-concept fusion swarm, round 1: synthesis

Written 2026-12-14 by the round-1 synthesis lead.

**Inputs.** 11 lens write-ups and their 11 critiques in this folder: loss-first, nonthermal, nuclear-tricks, pulsed-power, direct-conversion, small-scale, inertial, materials-frontier, cross-field, magnetic-geometry, contrarian, plus astra.

**Tags.**
- [M] means measured, quoted from a source.
- [X] means extrapolated or modelled by a source.
- [N] means new: computed by a critic or by me.

Unless a line says otherwise, every Q_eng below is the **critic's corrected value**, not the proposer's claim.

**Bottom line.** No concept survives with a defensible $Q_{eng}>3$. The two strongest are pulsed or steady magnetic systems whose gain depends on one engineering gate: MV-class insulation and switching. That gate is shared by:
- the sheared-flow-stabilized (SFS) Z-pinch with field recovery;
- the centrifugal mirror with an end-loss direct converter.

Everything else is one of these:
- a known variant;
- a multiplier of x1.04-1.5;
- an instrument.

---

## 1. Ranked survivors

The ranking weighs three things: the corrected Q_eng ceiling, how sure that ceiling is, and how cheaply round 2 can move it.

| # | Name | Lens | One line | Q_eng ceiling (corrected) | Novelty | Decisive open question | First simulation | First bench test, cost |
|---|---|---|---|---|---|---|---|---|
| 1 | **Long-column SFS Z-pinch with field recovery** (merges pulsed-power C1, direct-conversion RZP, the Astra C long variant and the small-scale micro-pinch) | pulsed-power, direct-conversion, astra, small-scale | An SFS D-T pinch at 2 MA whose $LI^2/2$ goes back to the bank by ring-back or a bidirectional stack. The column is 3-5 m long, so alphas and the flow stay in for the burn time. | **1.3-1.5** at a 3 us pulse with end and synchrotron losses (pulsed-power critic). **1.7** with no recovery and **3.4** at $r=0.8$ (direct-conversion critic, field fraction $f_B$ 0.86-0.90). **<=3** at full burnup [N] | new-combination | Is a recovery fraction $r\ge0.6$ reachable at 0.24-7 MV while the column stays stable during current ramp-down? | Numpy 0-D circuit and Bennett model over L = 0.75-5 m with free $I(t)$ and recovery; numpy alpha-orbit tracer; then 2-D WarpX hybrid-PIC or Gkeyll | 5-10 kJ ring-back bank on a small gas-puff pinch, CAD 8-14k. Full 100 uF / 14 kV D-D micro-pinch, about CAD 43k |
| 2 | **Centrifugal mirror with an end-loss direct converter** (merges the loss-first fusion dynamo, small-scale SpinBottle and Astra A without its plug) | loss-first, small-scale, astra | Electrode-driven rotating mirror (CMFX/MCTrans++ class) whose end loss feeds a direct converter. Heating is drive-limited, and alpha channeling is a lever on $T_e$. | **1.0-1.3 at <=3 MV; 1.8-2.2 at 5 MV** (Astra critic). 0.4-1.5 for a 3 m module (small-scale critic). 7.5-8.1 only if $Q_p=30$ holds, and the loss-first critic's corrections drop $Q_p$ to 7-30 | known-variant | Can about 5 MV DC stand across the end insulators under neutrons, with $Q_p\gtrsim10$ once $T_e$ is self-consistent? | MCTrans++ (ianabel/MCTrans): reproduce the reference point, add an ambipolar $\tau_\parallel$, drive-limited heating and a voltage scan | NdFeB 0.3 T mirror with a 2-3 kV rod, about CAD 10k. It is clamped by the critical ionization velocity (CIV), so it tests the clamp and the electrode physics, not fusion |
| 3 | **Electron-cool D-He3 spherical tokamak with synchrotron current drive** (merges loss-first hot-ion D-He3 and SyCD with cross-field MRW) | loss-first, cross-field | Hold $T_e/T_i\approx0.7$ at $T_i\approx100$ keV with 35-60% proton channeling. Reflected synchrotron light drives part of the current. | **0.7-2** (hot-ion). The SyCD host alone sits at Q 0.2-1.2 | known (Mitarai 2005, Snyder 1994, Dawson-Kaw, Kernbichler-Kasilov) | What is the minimum channeled fraction $f_{ch}$ that gives $\tau_E\le1.5\times$ IPB98? Cooling the electrons cuts synchrotron power from 155 to 57 MW, so it also shrinks the SyCD drive. Can both levers coexist? | 1.5-D two-temperature transport (TORAX, or numpy with prescribed profiles) with $f_{ch}$, $R_w$ and the passivity-bounded SyCD | 94 GHz blazed-grating total +/-theta absorptance asymmetry, CAD 4-6k. Not fusion |
| 4 | **LiquidLine** | inertial | Flowing liquid-metal transmission lines for a rep-rated MagLIF/AMPS-class driver | **2.1** (1-D, AMPS $Q_f$ 4.75 [X]); **1.3-2.0** after 2-D and auxiliary loads; 3.1 at 65 MA [N] | new-combination | Can the chamber return to vacuum after about 95 kg of metal vapour per shot? | Recondensation and pump-down model against rep rate; 1-D MHD of the liquid sheet | 10-50 kA discharge through a Galinstan curtain with B-dot probes and fast video, about CAD 6k |
| 5 | **UV fast ignition (UV-FI)** | inertial | KrF/ArF cone-free fast ignition, with plasma Brillouin compression of us pulses to ns | **0.6-3**, central ~1.4 [N] | new-combination | Coupling without a cone, and a 90 kJ UV Brillouin amplifier | 1-D rad-hydro plus a Brillouin amplifier efficiency model | Cryogenic D2 droplet generator, CAD 40-60k |
| 6 | **Ash-breathing QI stellarator** (Astra B), plus the magnetic-geometry square-well QI salvage | astra, magnetic-geometry | Switch between ion-root and electron-root ECRH to flush helium ash | Static $\rho$ = 2-3: 1.81-1.90. Breathing: <=1.56 (1.06-1.46 realistic). 0.6 at ISS04 $\tau_E$ 0.29-0.37 s | new-combination (a limit cycle between two published regimes) | Breathing scores lower than a good static $\rho$, so is the invention worth anything over plain QI? | Neoclassical root and ash solve (MONKES or DKES-class) on a published QI equilibrium | Campaign on an existing machine, about CAD 150k (proposer's figure). Not garage |
| 7 | **SteadyMag IFE** | materials-frontier | A steady HTS bore field magnetizes the target and handles magnetic intervention, with a Tm:YLF driver | **0.7-1.9** at G = 30; above 2 only if G >= 50 | known-variant | The magnet is undersized by about 10x. Gain is not shown at magnetized conditions | 1-D magnetized implosion gain model | Nd:YAG ablation plume in a 0.3-1 T NdFeB field (cost not given by the proposer) |
| 8 | **MagFuse** | inertial | Pulsed-power self-ignited spark igniter for a magnetized liner | **1.7** at L = 1 cm. 0.2-0.6 at 2-8 cm because dwell limits it. 2.6 only with perfect zippering | known-variant (Sandia already reports G > 100 for a stratified design) | Can stagnation be zippered along the axis? | 2-D liner implosion | 5-10 kJ Al liner implosion in a seed field, about CAD 20k |
| 9 | **PolAC** (add-on) | nonthermal | Polarized-NBI D-T sloshing-ion mirror | **x1.2-1.5** on the host. Q_eng 0.59->0.70 at $R_m$ = 10 and 0.72->0.90 at $R_m$ = 20 [N] | new-combination: the AIC/NMR clash at $0.857\,\Omega_{cD}$ is a new observation | A polarized source near 50 A (sources give mA), and $\delta B/B\le3\times10^{-5}$ at the D NMR line | 0-D mirror with polarization, then the AIC spectrum | None useful. Read $\tilde B_\perp$ at $0.857\,\Omega_{cD}$ from WHAM or GAMMA10 data, CAD 0 |
| 10 | **Garage micro-pinch ladder** (demonstrator) | small-scale | D-D SFS pinch at about 100 kA | Not a reactor | known | Yield exponent: the 370 kA shots were 100% D [M], so the exponent is 4.1-4.9 [N] | Scaling fit | 100-200 uF, 12-15 kV, 11-14 kJ bank. Expect 2e1-2e5 n/shot, or 0.006-6 counts/shot [N] |
| 11 | **Lock-in screening spectrometer** (instrument) | nuclear-tricks | Lock-in modulation of electrochemically loaded Pd with an energy discriminant | Instrument only | new-combination | Depth-profile and gas-load systematics, which need ERDA/NRA | Counting-statistics model: 10 eV go/no-go at 10 keV in 10-21 h; the 5 keV goals fail [N] | CAD 9-12k |
| 12 | **In-injector DNP** (add-on) | nuclear-tricks | DNP of D-T inside the injector cryostat | **x1.04-1.08** (optimistic 1.16) | known-variant | Best demonstrated $P_D\approx0.4$ [M]. The stray field is tens of mT, not the 2-5 T the proposer claimed | None needed | None |

Notes on the table:
- **The two SFS ceilings.** The pulsed-power critic's 1.3-1.5 includes end loss, synchrotron loss, and the cost of holding the radius: about 7.7 J of field per J of alpha heat. The direct-conversion critic's 3.4 does not include all of these. I take **1.3-3.4** as the honest range.
- **Q_eng = 1 needs** a pulse of about 1.0-1.4 us at 80% recovery [N].
- **Holding a fixed radius is the wrong control choice.** Letting $a$ grow, or holding $I$, scores better.
- **The centrifugal mirror reference point is inconsistent in its source.** The MCTrans++ reference point gives 68 MW from its neutron rate, 125 MW from its alpha power, and 140 MW from $Q\cdot P_{in}$ (magnetic-geometry critic). Round 2 must settle this before any ledger is trusted.

---

## 2. Merges

### 2a. The SFS pinch group: one concept, five write-ups

Five write-ups converge on one concept:
- pulsed-power C1: held-radius SFS with recovery;
- direct-conversion RZP: ring-back recovery;
- Astra C: SFS with recovery and enthalpy return;
- small-scale PolarPinch: polarized fuel plus recovery;
- small-scale micro-pinch: a garage-scale demonstrator.

What the critics agree on:
- Recovery is required. Without it, $Q_{eng}$ stays below about 1-1.7.
- Short columns fail. At L = 0.5-0.75 m the flow end-loss time is about 0.5-3.4 us, against the 40 us Astra assumed.
- Alphas drift out of a short column. The pulsed-power critic gives an axial transit of 0.04-0.10 us, against an alpha slowing time $\tau_s$ of 0.78 us.

**New synthesis numbers [N].** These come from numpy-free arithmetic at b/a = 400, 2 MA, $v_\alpha$ = 1.30e7 m/s, and end flow at $0.1v_A$ = 2.2e5 m/s.

| L (m) | Flow end-loss time (us) | Drift transit at 0.3-0.7 $v_\alpha$ (us) | Column inductance (nH) | $\tfrac12LI^2$ (MJ) | Ramp voltage over 1 us (MV) |
|---|---|---|---|---|---|
| 0.75 | 3.4 | 0.08-0.19 | 899 | 1.8 | 1.8 |
| 3 | 13.6 | 0.33-0.77 | 3595 | 7.2 | 7.2 |
| 5 | 22.6 | 0.55-1.28 | 5991 | 12.0 | 12.0 |

Drift transit equals $\tau_s$ = 0.78 us at L = 3.0, 5.1 and 7.1 m for drift speeds of 0.3, 0.5 and 0.7 $v_\alpha$. So **a 3-5 m column fixes both the flow end loss and the alpha axial loss**, which agrees with the Astra critic's L >= 3.1-5.3 m.

There is a cost:
- Stored field energy and ramp and recovery voltage grow linearly with L.
- A long column therefore needs **multi-MV switching and insulation**, the same gate the centrifugal mirror faces.
- Slowing the ramp to 3-10 us brings this down to about 0.7-2.4 MV at L = 3 m.

The direct-conversion critic separately puts ring-back at 0.24-1.2 MV over 2-10 us, with 1e4-1e5 semiconductor devices.

**The merged concept:**
- an SFS D-T column 3-5 m long at about 2 MA;
- current driven by the circuit, with the radius free (not held);
- bidirectional recovery with r = 0.6-0.8;
- polarization dropped, because the halogen-radiation kill of PolarPinch stands;
- the micro-pinch kept as the D-D bench.

### 2b. The centrifugal mirror group

Several write-ups describe the same machine: a centrifugal mirror (CMFX-class) with electrode drive and an end-loss direct converter:
- loss-first fusion dynamo;
- small-scale SpinBottle;
- Astra A;
- the killed AFC (direct-conversion), fusion homopolar (contrarian) and Spin-Mirror NBI (magnetic-geometry).

Shared findings:
- **Drive-limited heating.** Heating is capped at $P\le\Gamma m_iu^2$.
- **Alpha energy is easy to count twice.** AFC and the homopolar idea both did it, and both were killed for it.
- **The generator mode is marginal.** It adds at most 2.2% of $P_{fus}$ and changes $Q_{eng}$ by about 5% [N].
- **The insulator gate.** The machine needs about 5 MV DC across 1.7-5 m of insulator. The potential is about 4.96 MV whatever the length [N].
- **The CIV clamp.** Any neutral gas near an electrode clamps rotation near 36 km/s for D. That is about 13.5 eV of rotational energy per D [N].

The merged concept is the plain machine with no plug, no NBI torque and no generator claim. Alpha channeling stays as a lever on $T_e$.

### 2c. Hot-ion D-He3 and SyCD (MRW) conflict

SyCD (loss-first) and MRW (cross-field) are the same idea. Both use an asymmetric wall to turn the net synchrotron loss into current. The corrected passivity bound is $A\le2(1-R_w)$ with Trubnikov $B^{2.5}$ scaling. At 60 keV and 10 T this gives $P_{net}$ = 149 MW and $I\le$ 11-22 MA, about 5.6 MA in practice [N].

Hot-ion D-He3 works by **cooling** electrons, which cuts synchrotron power from 155 to 57 MW at $T_e/T_i$ = 0.7 [N]. That removes most of the SyCD drive. The two must be optimized together, which is why they form one round-2 track.

### 2d. Other groupings

- **Polarization is a multiplier, not a concept.** It appears in PolAC, DNP, PolarPinch and the SpinBottle add-on, and is worth x1.04-1.5. Only PolAC's x1.2-1.5 is worth carrying. Polarized fuel needs both species polarized, with gain factor $1+\tfrac12P_DP_T$.
- **LiquidLine and MagFuse** fit together as a rep-rated MagLIF/AMPS host with a liquid-metal transmission line and a zippered igniter. Neither clears 2 alone.
- **SteadyMag and UV-FI** are both laser IFE limited by target gain. They share the need for a 1-D magnetized gain model.
- **Astra B and the square-well QI salvage** form one QI track. Neither yet beats a static good-$\rho$ QI baseline.

---

## 3. Killed, and why

| Concept | Lens | Why killed (decisive number) | Shaky? |
|---|---|---|---|
| Brillouin-limited electron-free beam target | nonthermal | At the Brillouin limit, 40 T and a 1 MV well, power density is 2.1e3 W/m3, 3-4 orders below a reactor [N] | no |
| Garage D-D Penning stopping test | nonthermal | Signal of 1.2e-5 eV/m per pass, below residual-gas stopping and 5-6 orders below ESA resolution [N] | no |
| Escape-return muon-catalyzed fusion | nuclear-tricks | N_max = 302, so Q_eng <= 0.37; only 27-60% of muons stop in fuel [N] | no |
| HTS XRAM / SiC driver | pulsed-power | 436-727 MW of conduction loss [N] | no |
| LTD/AMPS energy recapture | pulsed-power | Only 4.5-10 MJ recoverable, with diodes at USD 0.9-14 B [N] | no |
| Spin-Mirror (NBI-torqued centrifugal mirror) | magnetic-geometry | Fueling caps the beam, v_b ~ 3.3-3.9 v_rot, 60x over-fuelling at 0.5 MeV; Q_eng 0.2-0.6 [N] | no |
| Square-well QI chain, as stated | magnetic-geometry | Fenchel's theorem: the bends cannot be omnigenous; a salvage survives (row 6) | partly |
| HTS cusp / Polywell | magnetic-geometry | Q_eng << 0.01 (critic agrees with the proposer) | no |
| LiHF (hot-edge Li-wall high-field tokamak) | materials-frontier | Current drive adds 35-58 MW, giving 1.0-1.2 at R = 2.0 m even at H98 = 2; no room for a central solenoid | **yes**: at R ~ 2.6-3 m it becomes "ARC plus a Li wall", with Q_eng 1.7-2.5 [N]. That is the baseline, not a new concept |
| RESMES-liner | materials-frontier | Thick-liner gain G 0.2-0.6, so Q_eng 0.3-0.6 [N] | no |
| DCRM direct conversion on a simple mirror | direct-conversion | A simple mirror gives Q_p 0.75-1.3 against the 1.76-4.6 needed; WHAM converter measured at 34% [M] | no |
| AFC (alpha-flow converter) | direct-conversion | Alpha power counted twice; L_min = 30 MW exceeds P_alpha | no |
| PolarPinch | small-scale | Halogen radiation is about 1e4x fusion power; ABS flux short by 1e5-1e6 [N] | the pinch survives inside row 1; only polarization is dead |
| ESR-CD (storage-ring runaway current drive) | cross-field | Current stays within 7-26 mm of the LCFS; j is 37x the mean [N] | no |
| CCHI (compressive-cascade hot-ion drive) | cross-field | tau_E 3-10 ms against 10 s assumed; its own best point gives 0.97 [N] | no |
| PBAT | contrarian | The TF inner leg and shield do not fit the 0.92 m bore; 0.8-1.3 [N] | no |
| Fusion homopolar | contrarian | Alpha double count; recovery under 0.1 MW | no (parent mirror survives as row 2) |
| Greenwald-free Li-wall pulsed tokamak | contrarian | Beta-limited at f_GW 0.36; build pushes R to 2.9-3.3 m, ARC size | no |
| Astra C at L = 0.5 m | astra | End-loss time 0.46-2 us, not 40 us, gives 0.33-0.65; needs L >= 3.1-5.3 m | **yes**: the long-column version is row 1 |
| Astra A static-ripple ponderomotive plug | astra | A ripple decays as exp(-kd): 4e-14 behind a 0.3 m gap [N]; the DC drive cannot supply the plug | no (the mirror survives as row 2) |

**Re-read shaky kills.**
- **LiHF** is not really a kill of an idea. It is a finding that the idea collapses to the ARC-class baseline.
- **Astra C and PolarPinch** live on inside the SFS merge.
- **No kill looks wrong.**

---

## 4. Top 3 for round-2 simulation

All three plans run on one workstation with open codes.

**scipy is not installed** on this machine. Two choices: write numpy-only integrators (RK4 is enough), or `pip install --user scipy` in a venv under scratch.

Anything above a few GB of RAM goes through `heavy --quick`.

### 4.1 Long-column SFS Z-pinch with field recovery

**Why it is first.**
- It has the highest corrected ceiling: 1.3-3.4.
- It is a new combination.
- It has an existing experimental base: FuZE and Zap Century at 12 shots/min [M].
- The quantity that decides it, the recovery fraction r, can be measured on a garage bench.

**Stage A, 0-D ledger (numpy, under 1 h of CPU).**
- *Code.* Write the circuit, Bennett and power-balance model fresh in $TMPDIR/a8917-nov-r2sfs/. The critics' scratch scripts are the template. The model has six parts:
  - Bank C, L_ext and the column inductance $L_p(t)=\frac{\mu_0 L}{2\pi}\ln(b/a(t))$.
  - Bennett pressure balance, with a(t) free.
  - D-T reactivity (Bosch-Hale).
  - Bremsstrahlung, plus synchrotron with a wall reflectivity.
  - Flow end loss with tau = L/(0.1 v_A).
  - Alpha deposition f_dep(L) from Stage B.
- *Recovery.* Model it as a bidirectional switch of efficiency r, applied to the remaining $\tfrac12L_pI^2$ and to the bank.
- *Inputs.*
  - Shumlak's reactor point: 2 MA, 32 keV, 120 um, Q 29 at 75 cm [X, IAEA 2020 poster].
  - b/a = 400; L = 0.75, 1.5, 3, 5 m.
  - Pulse 1-10 us; r = 0, 0.3, 0.6, 0.8, 0.9.
  - eta_th = 0.45; blanket gain 1.1.
- *Outputs.* Q_eng(L, r, tau) and the peak switch voltage.
- *Kill:* Q_eng < 1 for every L <= 5 m at r <= 0.8 and pulse <= 3 us, or every point with Q_eng >= 1 needs more than 5 MV.
- *Promote:* Q_eng >= 1.5 at r = 0.6 with a peak voltage of 3 MV or less.

**Stage B, alpha confinement (numpy Boris pusher, under 1 h).**
- *Setup.* Launch 3.5 MeV alphas isotropically in the Bennett field $B_\theta(r)$ of the 2 MA column. Include Spitzer slowing on electrons at 32 keV, and open ends at +/-L/2.
- *Output.* The fraction of alpha energy deposited before the alpha leaves, f_dep(L), which feeds back into Stage A.
- *Kill:* f_dep < 0.5 at L = 5 m.
- *Promote:* f_dep >= 0.8 at L <= 3 m. This settles the 0.3-0.7 v_alpha drift range used in section 2a.

**Stage C, stability during recovery.**
- *Code.* WarpX hybrid-PIC in 2-D r-z (https://github.com/BLAST-WarpX/warpx), or the Gkeyll 5-moment two-fluid solver (https://github.com/ammarhakim/gkeyll). A scaled column is enough: a = 1 mm, 100-200 kA, a few cm long, with periodic ends.
- *Question.* Does the m = 0 mode stay suppressed by a flow shear of >= 0.1 k v_A while I is ramped **down** at the recovery rate?
- *Kill:* growth over more than 3 e-folds within the ramp-down time at any shear the flow can supply.
- *Promote:* stability holds through a 50% current drop.

### 4.2 Centrifugal mirror with an end-loss direct converter, on MCTrans++

**Why it is second.**
- It is a steady-state machine with a published 0-D transport code.
- It has a measured base: CMFX gives 1.5e7 n/s [M] and T_i ~ 950 eV [X].
- Its corrected ceiling is 1.0-2.2.
- Several reference numbers disagree with each other, and that alone justifies the run.

**The code.** MCTrans++ at https://github.com/ianabel/MCTrans:
- BSD-3 licence, last push 2025-07-25.
- C++20; needs Boost, toml11, SUNDIALS >= 6 and NetCDF.
- The README says results "may be good to 50%".
- Build it in $TMPDIR/a8917-nov-r2cm/.

**Steps.**
1. Reproduce the reference reactor point of arXiv 2304.01496 (https://arxiv.org/html/2304.01496v3). Settle the 68 / 125 / 140 MW fusion-power mismatch by recomputing the neutron rate from the code's own n, T and volume.
2. Turn on, or add, the ambipolar parallel loss with Boltzmann electrons, so the barrier becomes W T_i/(T_i+Z T_e), and solve T_e self-consistently. The loss-first critic's hand estimate says tau_par falls by 2.55x and Q_p by up to 4x.
3. Cap the input power at the drive limit, $P\le\Gamma m_iu^2$.
4. Scan four parameters:
   - voltage 1-5 MV;
   - B_max 17-25 T;
   - mirror ratio 4-8;
   - Mach number 3-5.
5. Post-process a Q_eng ledger with direct-converter efficiency 0.34 (WHAM measured [M]) to 0.8, electrode drive eta = 0.9, and 5% auxiliary load.

**Kill and promote.**
- *Kill:* Q_eng < 1 at every point with V <= 3 MV and converter efficiency <= 0.6. Or Q_p < 4 at <= 3 MV once T_e is self-consistent.
- *Promote:* Q_eng >= 1.5 at <= 3 MV, which would beat the Astra critic's 1.08-1.28.

**Side check (numpy).** A 1-D neutral-penetration model at the electrode sheath, to ask whether neutral density at the insulator stays low enough to avoid the CIV clamp at reactor recycling.

### 4.3 Electron-cool D-He3 spherical tokamak with synchrotron current drive

**Why it is third.**
- It is the lever with the largest single effect: required tau_E drops from 16.7 s to 4.7 s at T_e/T_i = 0.7, close to IPB98's ~3 s [N].
- Two lenses landed on it, from opposite directions: cut synchrotron loss, or use it.
- It is aneutronic-leaning, a real strategic difference from rows 1 and 2.
- He3 supply is a separate, real caveat.

**The code.** TORAX (https://github.com/google-deepmind/torax; JAX, 1-D, separate T_i and T_e equations), or a numpy 1.5-D solve with prescribed profile shapes if TORAX's source API is too costly to extend.

**Sources to add.**
- D-He3 fusion power using the Bosch-Hale fit.
- Trubnikov synchrotron loss with wall reflectivity R_w.
- A channeling term that moves a fraction f_ch of charged-product power from electrons to ions.
- A collisional ion share f_coll ~ 0.2 [X, Parisi 2026].
- SyCD current capped at the passivity bound, directed power <= P_net,syn.
- Bootstrap current from TORAX's Sauter model.

**Inputs.**
- The loss-first critic's ST: B = 4.3 T, T_i0 = 100 keV, R_w = 0.9.
- T_e/T_i = 0.6-0.8; H = 1.0-1.5.

**Outputs.**
- The minimum f_ch for tau_E <= H*IPB98.
- The non-inductive current left after bootstrap and SyCD.
- Q_eng at eta_th = 0.45 and eta_CD = 0.4.

**Kill and promote.**
- *Kill:* minimum f_ch > 0.6 at H = 1.5, or Q_eng < 1 for every split between current-drive sources.
- *Promote:* f_ch <= 0.35 and Q_eng >= 1.5. After that, round 3 must find a wave that channels 14.7 MeV proton energy, which has never been shown.

**Runners-up, not chosen.**
- **LiquidLine (2.1 / 1.3-2.0).** It is the best inertial concept, but its decisive question is vacuum engineering, not plasma physics, and its host gain (AMPS Q_f 4.75) is itself only modelled.
- **The QI static-rho track.** Breathing scored below static.

---

## 5. Garage-scale D-D experiments for the top concepts

No tritium, ever.

**Licence check first.** Any D2 shot that can make neutrons should be checked with the CNSC before it is fired. I have not checked what licence class applies. Shielding and dosimetry must be planned with the count estimates below.

1. **SFS micro-pinch with a recovery stack (concept 1, CAD 8-14k for ring-back alone, about CAD 43k for the full bank).**
   - *Hardware.*
     - 100-200 uF at 12-15 kV (11-14 kJ).
     - An IGBT or SiC bidirectional stack.
     - A small gas-puff or coaxial-gun SFS pinch in D2 at about 100 kA.
   - *Measurements.*
     - Bank voltage before and after the pulse, which gives r with a real, resistive and moving pinch load, not a dummy inductor.
     - The field fraction f_B from B-dot and Rogowski data.
     - D-D neutrons with a He3 or BF3 counter. Expect only 0.006-6 counts/shot [N], so the main result is r and f_B, not yield.
   - *Gate.* r >= 0.6 on a real pinch promotes concept 1. r <~ 0.3, or f_B < 0.3, kills the recovery route (direct-conversion critic's criteria).

2. **CIV-clamped rotating mirror (concept 2, about CAD 10k).**
   - *Hardware.* An NdFeB 0.3 T ring mirror with a = 4 cm and a 2-3 kV biased rod, run in D2.
   - *Why it is clamped.* It runs at 4.6-6.9x the CIV speed, so rotation will clamp near 36 km/s, about 13.5 eV per D [N].
   - *Measurement.* Rotation (Doppler spectroscopy) against fill pressure and electrode conditioning, to test **whether and how the CIV clamp can be broken** by cutting neutral density. Every centrifugal-mirror startup has to get through this clamp.
   - No neutrons are expected.

3. **Not D-D but cheap (concept 3, CAD 4-6k).** Total +/-theta absorptance of a lossy blazed grating at 94 GHz. It tests the passivity bound on SyCD. Specular reflectance alone will show no asymmetry, because of reciprocity, so total absorptance must be measured.

---

## 6. How good were Astra's ideas

**Citations were good.**
- 30 URLs.
- 0 fabricated.
- 1 misattribution.
- 3 framing problems.
- 3 dead links.

**The arithmetic was exact.**

**The headline gains were inflated 2-4x** by one repeated pattern: Astra sets the parameter that makes the ledger close, then leaves out the energy channel the invention itself creates.

| Concept | Astra's claim | Corrected | What Astra left out |
|---|---|---|---|
| A | 3.17 | 1.0-1.3 at <=3 MV | the drive limit |
| B | 5.98 | 1.8-2.1, and 0.6 at ISS04 | the confinement cost of the electron root |
| C | 1.89 | 0.33-0.65 at its own L | the physical end-loss time |

**Two of three survived, but neither kept its invention.**
- A survives as a known variant once the plug is killed.
- B survives in downgraded form, and the breathing itself scores below a good static rho.
- C's long-column version is now the core of the top concept here.

**Overall:** Astra was useful for pointing at real loss channels and for finding recent literature that checked out. It did not produce a new mechanism that survives. Its write-ups need the same adversarial critique as any lens.

---

## 7. Sources

All were opened by the named critic and listed in its "sources opened" section, or opened by me in this synthesis.

**SFS pinch.**
- Shumlak IAEA 2020 poster: https://conferences.iaea.org/event/214/contributions/17405/attachments/10483/15006/iaea2020_shumlak_poster_P4-952.pdf
- Shumlak slides: https://heds-center.llnl.gov/sites/heds_center/files/2022-02/Slides%20-%20Uri%20Shumlak%20-%2009-23-21.pdf
- Zhang 2019: https://arxiv.org/abs/1806.05894v4
- Datta 2024: https://www.arxiv.org/abs/2401.10366
- Zap Century: https://www.zapenergy.com/updates/2025/09/lightning-strikes-12-times-per-minute-on-zap-energys-century-platform
- LEX: https://arxiv.org/html/2505.09956v1
- Pure-D shots: https://arxiv.org/pdf/2408.05171
- FST 2024 Z-pinch paper: https://wx1.ans.org/pubs/journals/fst/a_54919

**Centrifugal mirror.**
- MCTrans++ paper: https://arxiv.org/html/2304.01496v3
- CMFX yields: https://arxiv.org/abs/2505.23047 and https://arxiv.org/abs/2603.10134
- Fetterman and Fisch 2010: https://w3.pppl.gov/~fisch/fischpapers/2010/Fetterman.POP10.pdf

**D-He3.**
- Mitarai: https://aries.pppl.gov/LIB/MEETINGS/0501-USJ-PPS/Mitarai.pdf
- Snyder, Herrmann and Fisch 1994: https://w3.pppl.gov/~fisch/fischpapers/1994/snyder_optimization94.pdf
- Parisi et al. 2026: https://arxiv.org/pdf/2607.25313

**Polarization.** Sandorfi: https://arxiv.org/abs/1703.06165

**Inertial.**
- AMPS: https://arxiv.org/html/2504.10680
- Slutz 2000: https://www.osti.gov/servlets/purl/756403
- Sandia high-gain magnetized inertial fusion: https://www.sandia.gov/research/publications/details/high-gain-magnetized-inertial-fusion-2011-07-01/

**Open codes (opened by me, all HTTP 200).**
- https://github.com/ianabel/MCTrans
- https://github.com/google-deepmind/torax
- https://github.com/BLAST-WarpX/warpx
- https://github.com/ammarhakim/gkeyll
- https://github.com/cfs-energy/cfspopcon
- https://github.com/openmc-dev/openmc

**Scratch.** My synthesis arithmetic is in $TMPDIR/a8917-nov-synth/est.py.
