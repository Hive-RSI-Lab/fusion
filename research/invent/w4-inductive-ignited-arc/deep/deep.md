# W4 deep simulation: whole-pulse inductive ARC, sawteeth, NTM islands and ECCD

Question from the critique: does the inductive, near-ignited ARC (no steady current drive) still clear
Q_eng 2.0 once (a) the flux used from ramp-up through L-H and burn access, (b) the inductive bootstrap
fraction and (c) the time-averaged ECCD power that holds sawtooth-seeded 3/2 and 2/1 islands below the
locking width are computed rather than assumed? The refuter's corrected ledger put Q_eng between about 1.9
and 2.9 depending mostly on (c).

Outcome: **partly holds.** In the simulated pulse the flux budget, the inductive f_bs and the island
control all close with Q_eng above 2 in 25 of 26 burning cases, including continuous pre-emptive 2/1 ECCD.
Headline Q_eng 2.67 (nominal, continuous 5.3 MW ECCD on q = 2), 3.13 if on-demand island control works,
range 1.98-3.43 over the scan. But the result is **speculative**, not a win: it rests on H98 about 1.98 at
5 MW of auxiliary heating (never shown in any machine), on an L-H transition that only just happens at the
50 MW access power, on a reduced (not TORBEAM-class) ECCD model, and on a Rutherford equation calibrated on
one DIII-D discharge.

Everything is in `research/invent/w4-inductive-ignited-arc/deep/`. All paths below are relative to it.

## 1. What was run, and what could not be

| module asked for | what was done | status |
|---|---|---|
| 1.5-D whole-pulse transport + current diffusion (TORAX or numpy) | TORAX 2.0 config written (`torax_pulse.py`) but TORAX needs more than 1 GB, so it had to go through the `heavy` queue, which never started it inside the budget. A self-written numpy solver (`transport.py`) was used instead and validated (section 2). | done (own solver) |
| Sauter resistivity and bootstrap | Sauter, Angioni, Lin-Liu, PoP 6 2834 (1999) Eqs 13a-b, 18a-c (conductivity) and 12, 14-17 (bootstrap), coded and cross-read against the TORAX `sauter.py` source | done |
| ramp-up, L-H (Martin 2008), burn access | full pulse 0 -> 78 s ramp, L-H at 79.5 s, access to 133.5 s, flat-top to the end of the solenoid flux | done |
| Porcelli sawtooth trigger with fast-alpha term | Porcelli, Boucher, Rosenbluth PPCF 38 2163 (1996), Eq. 13 form, with Bussac ideal term and c_f eps^1.5 beta_p,alpha fast-particle term; Kadomtsev-type flattening to 1.4 rho_q1 | done, reduced form |
| modified Rutherford equations for 3/2 and 2/1 (bootstrap, polarisation, ECCD) seeded by crashes | `mre.py`, Nelson et al. Fusion Eng. Des. (2019) OSTI 1511826 Eqs 1-2 (La Haye PoP 13 055501 (2006) form), on the simulated flat-top profiles | done |
| ECCD width and efficiency from a TORBEAM-class beam tracer at 9.2 T, ~258 GHz | no beam tracer (TORBEAM, GRAY, TORAY) is installed and none could be built in budget. `eccd.py` is a reduced model: Gaussian-beam optics plus an invented absorption width, Luce 1999 efficiency | **not TORBEAM-class**, reduced |
| re-run the ledger with simulated numbers | `ledger_rerun.py` feeds the simulated f_bs, li, flux to burn access, flat-top loop voltage and P_fus into `refute.corrected()` | done |

Compute: 28 transport runs in 67 s wall (4 parallel), MRE and ledger in under a minute; all under 1 GB.

## 2. Transport solver (`transport.py`) and its validation

Model (all tags in the file header):
- elliptic-surface flux diffusion on 100 cells in rho, current source split S_I/f_q; edge q from the Uckan
  shape factor (ITER Physics Basis, NF 39 2175 (1999)) [measured formula, interpolation invented];
- one energy equation with T_e = T_i [invented], density prescribed (0.35 -> 0.85 -> 1.3e20 m^-3)
  [invented schedule];
- chi = chi0 + 0.02 + chi_stiff max(0, R/L_T - R/L_Tc) (critical-gradient form, Garbet et al. PPCF 46 1351
  (2004)) with chi_stiff 5 m^2/s, R/L_Tc 6 [extrapolated]; chi0 is solved each step so the stored energy follows
  H98 x IPB98(y,2) (ITER Physics Basis 1999) in H-mode or ITER89-P (Yushmanov et al. NF 30 1999 (1990)) in
  L-mode;
- L-H when loss power exceeds Martin 2008 (J. Phys. Conf. Ser. 123 012033, Eq. 3); H-L at 0.8 P_LH
  [invented]; pedestal T 6.5 keV at rho 0.92 built over 3 s [invented];
- alpha heating from Bosch-Hale D-T reactivity (Bosch & Hale NF 32 611 (1992)), bremsstrahlung (Stott form)
  and synchrotron loss (Albajar et al. NF 41 665 (2001)), from the shared `research/invent/common/physics.py`; Zeff 1.5;
- H98 is calibrated so the flat-top makes 525 MW with 5 MW of control heating (the proposer's
  near-ignited point).

Validation against known answers (`transport.py --validate`):
1. Plasma resistance, parabolic 14 keV, 1.3e20, same geometry: ours 5.657 nOhm (Sauter with collisionality),
   the proposer's `model.py` (collisionless Sauter) 5.875 nOhm, ratio 0.963. The 4 % gap is the nu* correction.
2. Current diffusion, uniform eta, slowest Bessel mode: numerical decay 0.14627 /s vs analytic D j_1,1^2 =
   0.14682 /s, error -0.38 %.
3. Bootstrap in the eps -> 0 banana limit (R0 = 2000 m): Sauter/Wesson (Tokamaks 3rd ed. Eq. 4.9.3) = 1.048.
   At eps ~ 0.03 the ratio is 1.425, which is the finite trapped-fraction correction Wesson's formula lacks,
   not an error.

Not validated: the transport closure itself (chi model, pedestal, H98 calibration) has no benchmark here.
TORAX would not have fixed that either: the confinement level is an input in both.

## 3. Whole-pulse result (`scan.py`, `out/scan.json`, `out/nominal_summary.json`)

Machine: refuter's corrected nominal, R0 4.40 m, a 1.13 m, kappa 1.64, B0 9.2 T, Ip 7.8 MA at 0.1 MA/s,
13.6 MW ohmic-phase heating in the ramp, 50 MW for burn access, 5 MW control heating in flat-top, flux budget
191.7 Wb (from `model.py` at R0 4.40).

Nominal pulse:

| phase | time | numbers |
|---|---|---|
| ramp-up (L-mode) | 0-78 s | flux used 89.4 Wb, li3 0.73 at ramp end, q0 1.07 |
| L-H | 79.5 s | P_LH (Martin) 49.3 MW at n 0.85e20 vs loss power just above it with 50 MW access heating |
| burn access | 79.5-133.5 s (55.5 s) | loop voltage near zero or negative (bootstrap 0.45-0.60 plus heating); flux at end of access 89.6 Wb; 2775 MJ of access heating |
| flat-top | 133.5-5544 s (1.503 h) | H98 1.976, P_fus 529 MW, beta_N 2.46, beta_p 1.51, f_bs = f_NI 0.538, li3 0.499, V_loop 19.2 mV, q0 min 0.86 early, relaxes to 1.16-1.36, no flat-top sawtooth crash |

Equivalent Ejima-type coefficient to the end of burn access (resistive part only):
C = 0.635, against C_ejima 0.45 plus the refuter's burn-access penalty in `refute.py`. The simulated f_bs
0.54 is lower than ARC's 0.63 [measured design value], but li3 0.50 is far lower than the assumed 0.8, so
the inductive flux is smaller; the two nearly cancel in flat-top length.

Scan (H98 re-calibrated to 525 MW whenever a transport knob changes):

| run | H98 | flat-top h | V mV | f_bs | li3 | P_fus | flat-top crashes |
|---|---|---|---|---|---|---|---|
| nominal | 1.98 | 1.50 | 19.2 | 0.538 | 0.499 | 529 | 0 |
| T_ped 5.5 / 7.5 keV | 2.41 / 1.98 | 1.43 / 1.49 | 20.1 / 19.3 | 0.525 / 0.537 | 0.51 / 0.50 | 518 / 524 | 1 / 2 |
| chi_stiff 2 / 10 | 2.03 / 2.08 | 1.51 / 1.49 | 18.9 / 19.3 | 0.526 / 0.544 | 0.57 / 0.46 | 527 / 527 | 69 / 0 |
| R/L_Tc 5 / 7 | 1.98 / 1.99 | 1.54 / 1.52 | 18.7 / 18.8 | 0.546 / 0.540 | 0.48 / 0.51 | 534 / 533 | 0 / 44 |
| Zeff 1.3 / 1.8 / 2.1 | 1.96 / 2.03 / 2.03 | 1.67 / 1.37 / 1.11 | 17.5 / 20.5 / 24.5 | 0.54 / 0.55 / 0.53 | 0.50 / 0.49 / 0.51 | 524 / 547 / 534 | 0 / 12 / 28 |
| H98 fixed 1.85 / 2.10 | 1.85 / 2.10 | 1.09 / 1.98 | 26.2 / 14.6 | 0.46 / 0.61 | 0.54 / 0.47 | 444 / 592 | 2 / 0 |
| P_access 35 / 42 MW | - | - | - | - | - | - | **no L-H in 600 s, no burn** |
| P_access 66 MW | 1.98 | 1.51 | 19.2 | 0.537 | 0.50 | 528 | 2 |
| access 30 s / 110 s | 1.98 | 1.51 / 1.49 | 19.2 | 0.538 | 0.50 | 528 | 1 / 6 |
| dI/dt 0.05 / 0.2 MA/s | 1.98 | 1.22 / 1.65 | 19.1 / 19.2 | 0.538 | 0.50 | 529 / 528 | 90 / 0 |
| li start 0.8, C_E start 0.6 | 1.98 | 1.49 | 19.1 | 0.538 | 0.50 | 529 | 0 |
| Porcelli c_f 0, 0.5, 2; c_rho 0.5, 2; r_mix 1.2 | 1.98 | 1.50 | 19.2 | 0.538 | 0.50 | 529 | 0 |
| c_f 0 with pacing heating 3 / 6 MW | 1.98 | 1.50 | 19.2 | 0.538 | 0.50 | 528 | 27 / 33 |

Sawtooth findings:
- Flat-top crashes, where they occur, are all in the first <= 400 s after access; once the current profile
  relaxes (resistive time of the core ~ 10^3 s) q0 rises above 1 and the late flat-top is sawtooth-free. This
  is a property of the high-bootstrap, low-li flat-top and not of the Porcelli thresholds, which is why the
  c_f and c_rho variants are identical to nominal.
- Hence the fast-alpha stabilisation term (the refuter's worry: long sawtooth periods, big crashes seeding
  NTMs) does not matter in this model; the seeding window is the early flat-top.
- A weakness: q0 > 1 for most of the flat-top depends on the current-profile relaxation, which depends on
  the transport closure; stiffer or lower-threshold transport (chi_stiff 2, R/L_Tc 7) keeps q0 < 1 longer
  and gives 44-69 crashes.

## 4. Islands: modified Rutherford equation (`mre.py`, `out/mre.json`)

Equation (Nelson, La Haye, Austin, Welander, Kolemen, Fusion Eng. Des. 2019, OSTI 1511826, Eqs 1-2):

  1.22 (tau_R/r) dw/dt = Delta' r + eps^0.5 (L_q/L_p) beta_theta [ r w/(w^2 + w_d^2) - r w_pol^2/w^3
  - (8 q r delta_EC/(pi w^2)) eta j_EC/j_BS ],  eta = 0.4/(1 + 2 delta_EC^2/w^2) exp(-(5 dR/(3 delta_EC))^2).

**Check on a known case (DIII-D 149388, q = 3/2, same paper).** The paper gives Delta' r, L_p, beta_theta vs w,
w_sat ~ 8 cm without ECCD, ~ 6 cm at j_EC/j_BS = 0.72, and 1.5 predicted for full suppression. The geometric
group K = eps^0.5 L_q r is not given, so it was fitted to w_sat = 8 cm (K 0.070-0.075 m), then delta_EC was
fitted to w_sat = 6 cm (0.72-1.11 cm FWHM). Prediction for full suppression: j_EC/j_BS = 0.88-1.19 over
w_d 0.5-1 cm and w_pol 0.3-1 cm (1.08 at w_d 1 cm, w_pol 0.5 cm) vs the paper's 1.5. So **our MRE
under-predicts the ECCD needed by a factor 1.26-1.7**. All ARC ECCD powers are therefore multiplied by a
calibration factor cal = 1.5/1.08 = 1.39 [calibrated on one discharge], scanned 1.0-1.7. The misalignment
factor for dR/delta = 0.3 (x1.28 vs the paper's ~1.3) follows directly from the exponential in eta and is not
an independent test.

ARC inputs at each rational surface come from the simulated flat-top profile (r, L_q, L_p, beta_theta,
j_bs, T, n, tau_R = mu0 r^2/eta_neo). Tagged inputs: Delta' r = -m [extrapolated, La Haye 2006], w_d 1.5 cm
[extrapolated], w_pol = eps^0.5 rho_theta_i (Wilson et al. PoP 3 248 (1996)) [extrapolated], locking width
0.05 a = 5.6 cm [invented; no NBI torque, low rotation], misalignment dR/delta 0.15 [invented], detection
width 2 cm [invented], on-demand power margin 1.3 [invented], seed rate 1 per hour after the early window
[invented], hold time 30 s after shrink [invented].

ECCD (`eccd.py`, reduced): f_ce at 9.2 T = 257.5 GHz (fundamental O-mode, cold resonance through the axis;
O-cutoff 8.3e20 m^-3, far above ARC density). Width: Gaussian-beam waist from a 5 cm mirror beam (Goldsmith,
Quasioptical Systems 1998, Ch. 2) [launcher numbers invented], projected at 20 deg, plus a 2 cm absorption
width in quadrature [invented]: FWHM 3.06 cm. Efficiency: Luce et al. PRL 83 4550 (1999) zeta 0.20
[extrapolated from DIII-D 0.15-0.30, Prater PoP 11 2349 (2004)], giving 22.5 kA/MW at q = 2 (T 23.9 keV,
n 1.48e20). Relativistic and trapping corrections at 24 keV are not modelled.

Nominal ARC flat-top:

| | q = 3/2 | q = 2 |
|---|---|---|
| location | rho 0.098 (r 11 cm), inside the flattened core | rho 0.274 (r 31 cm) |
| L_q, L_p | -, 5.9 m (flat pressure) | 0.755 m, 0.941 m |
| beta_theta, j_bs/j | 64.8, 0.05 | 12.4, 0.29 |
| bootstrap drive K_b | 0.098 m | 0.821 m |
| tau_R | - | 209 s |
| w_pol, marginal w | - | 1.44 cm, 1.91 cm |
| saturated w without ECCD | 0 (NTM stable) | > 40 cm (no saturation; locks) |
| time from seed (1.5 w_marg) to lock at 5.6 cm | - | 1.8 s |
| ECCD j_EC/j_BS per MW (incl. cal) | - | 0.340 |
| ratio for full suppression | - | 1.79 -> **5.29 MW** |

So the 3/2 mode is not a threat in the nominal flat-top (flat core pressure, weak bootstrap drive), and the
2/1 mode is metastable: any seed above ~2 cm grows to locking in about 2 s.

Control strategies, time-averaged ECCD power on the 2/1 surface (nominal):
- continuous pre-emptive full suppression for the whole flat-top: **5.29 MW** (installed 5.29 MW);
- on-demand: full suppression during the early crash window (277 s, the longest over the scan) plus 6.87 MW
  for 30 s per detected island at 1 per hour: **0.33 MW** average, 6.87 MW installed. This needs detection
  and steering inside ~1-2 s of the seed reaching 2 cm, which is **speculative**: ITER-class NTM control
  aims at a few seconds and the 2/1 here locks in 1.4-5.5 s across the scan.

One-at-a-time sensitivity (MW; on-demand / continuous full):
Delta' r factor 0.5 / 1.5 / 2.0: 0.64 / 10.39, 0.23 / 3.63, 0.18 / 2.84 (at 0.5 the 3/2 also saturates at 5 cm);
zeta 0.10 / 0.15 / 0.30: continuous 10.57 / 7.05 / 3.52; misalignment 0 / 0.3 / 0.5: 4.97 / 6.38 / 9.94;
cal 1.0 / 1.7: 3.80 / 6.46; w_d 0.5 / 3 cm: 5.34 / 5.11; w_pol x0.5 / x2: 5.33 / 5.12; delta_abs 1 / 3 cm:
5.21 / 5.42; mirror beam 3 / 8 cm: 5.55 / 5.20; locking fraction: no effect on the power (sets only the
time to lock); seed rate 0.25 / 4 per h: on-demand 0.28 / 0.50; hold 10 / 120 s: on-demand 0.29 / 0.50;
on-demand margin 1 / 2: installed 5.29 / 10.57.

Spread over the 20 distinct burning scan runs (each with its own profile and crash window):
on-demand 0.01 / 0.11 / 1.06 MW (min / median / max); continuous full 0.94 / 5.23 / 17.18 MW; installed
1.22 / 4.09 / 18.83 MW. The worst cases are the stiff-transport runs (chi_stiff 2: 17.2 MW; R/L_Tc 7:
12.2 MW), where j_bs/j at q = 2 is 0.43. The q = 3/2 results are noisy because that surface sits at rho
0.03-0.21, near or inside the sawtooth mixing radius (<= 0.127), where the local gradients are ill-defined;
they add 0-3.1 MW.

## 5. Ledger re-run (`ledger_rerun.py`, `out/ledger_rerun.json`)

`refute.corrected()` is called with the simulated numbers replacing the assumed ones: f_bs 0.538, li 0.499,
C_ejima 0.635 (flux to end of burn access 89.6 Wb, so the refuter's separate burn-access flux is set to 0 to
avoid double counting), burn-access time 55.5 s, P_fus 529 MW, and the plasma resistance scaled by 0.904 so the
flat-top loop voltage matches the simulated 19.15 mV. Other refuter corrections kept: P_access 50 MW, ECCD
wall-plug 0.35, CS AC-loss f_perp 0.2. Best R0 4.45 m, flat-top 1.56 h, duty 0.889.

| case | ECCD MW | Q_eng |
|---|---|---|
| no flat-top ECCD | 0 | 3.17 |
| on-demand, nominal (277 s window) | 0.33 | 3.13 |
| **continuous full 2/1 suppression, nominal** | **5.29** | **2.67** |
| refuter's 7.5 MW | 7.5 | 2.51 |
| continuous, scan median | 5.23 | 2.68 |
| continuous, scan max (chi_stiff 2) | 17.18 | 1.99 |
| ECCD at which the nominal hits 2.0 | 16.9 | 2.00 |
| wall-plug 0.30: on-demand / continuous | | 3.13 / 2.60 |
| wall-plug 0.45: on-demand / continuous | | 3.14 / 2.77 |

Per scan run with its own profile, flux and ECCD need: on-demand Q_eng 2.78 / 3.15 / 3.43 (min / median /
max), continuous 1.98 / 2.71 / 3.06. Low end: chi_stiff 2 (1.98), R/L_Tc 7 (2.23), H98 1.85 (2.30, P_fus
444 MW). P_access 35 and 42 MW give no burn at all.

## 6. Verdict

- Flux budget through burn access: resolved. 89.6 Wb to end of access out of 191.7 Wb; flat-top 1.50 h in the
  transport model, 1.56 h in the ledger at its best R0. Burn access costs almost no flux (loop voltage ~0)
  because bootstrap and heating carry the current while T rises.
- Inductive f_bs: 0.54 (0.46-0.61 over H98 1.85-2.10), below ARC's 0.63, offset by li3 0.50.
- ECCD to hold islands below locking: 5.3 MW continuous (0.9-17 MW over the scan), 0.3 MW if on-demand
  control works. This puts the nominal Q_eng at 2.67 (continuous) to 3.13 (on-demand), above the refuter's
  2.52; only the stiffest-transport case touches 2.0.

Why only "partly" and why speculative:
1. **H98 1.98 at 5 MW aux** [extrapolated far beyond data]: the near-ignited 525 MW point needs confinement
   about twice IPB98 with the plasma almost self-heated (ARC 2015 assumed 38.6 MW of aux). At H98 1.85
   P_fus drops to 444 MW and Q_eng to 2.30 (continuous).
2. **L-H access is marginal**: Martin P_LH is 49.3 MW at the ramp-end density and the scheduled access power
   is 50 MW; 42 MW fails. The Martin scaling has roughly +/-30 % scatter, so access may need well over
   50 MW or a lower density at the transition.
3. **Island control**: Rutherford equation calibrated on one DIII-D discharge (our raw model under-predicts by
   1.26-1.7); ECCD from a reduced model, not a TORBEAM-class tracer; Delta', locking width, misalignment and
   detection numbers invented. On-demand control needs 1-2 s response, which is not demonstrated.
4. **Own transport solver**: TORAX could not run. The solver passes three numerical checks, but its
   closure (chi model, pedestal, sawtooth flattening) is unbenchmarked, and the sawtooth-free late
   flat-top depends on it.

## 7. How to re-run (from the repo root)

    .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/transport.py --validate
    .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/transport.py --out research/invent/w4-inductive-ignited-arc/deep/out/nominal
    .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/scan.py           # 28 runs -> out/scan.json
    .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/eccd.py           # beam width, kA/MW
    .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/mre.py            # -> out/mre.json
    .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/ledger_rerun.py   # -> out/ledger_rerun.json
    # TORAX (needs > 1 GB, not run here):
    heavy timeout 3000 .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/deep/torax_pulse.py
