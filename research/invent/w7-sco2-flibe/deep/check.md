# W7 sCO2 direct FLiBe heater: check of the deep simulation

Checker: a fresh reviewer, round r1. I read `README.md`, `critique.md` and `deep/deep.md`. Then I re-ran
`deep/validate.py` and `deep/run_deep.py` in a scratch copy (CoolProp 8.1.0, the repo `.envs/process`
Python). Run time was 3 min 16 s. I also ran two scratch scripts for the checks in section 3. No repo
files other than this one were changed.

## 1. Re-run: everything reproduces

| item | deep.md | re-run |
|---|---|---|
| validation suite (`validate.json`) | ALL PASS | ALL PASS, same digits [measured, this run] |
| calibrated dP fraction d | 0.00855 | 0.00855 |
| design eta, T4, P_low, x | 0.4744, 714.8 K, 7.60 MPa, 0.365 | same |
| heater: pairs, L, dP CO2 / salt | 3.5e6, 0.503 m, 15.7 / 25.8 kPa | same |
| cold-end wall margin | 34.5 K | 34.5 K (also checked by hand from the film resistances, about 34.5 K) |
| salt-pump trip, no isolation, tau 2/5/20 s: plug time | 25.3 / 28.9 / 42.8 s | 25.29 / 28.89 / 42.85 s |
| plasma loss, no isolation: plug time | 958 s | 958.2 s |
| ledger nom: no fix / recirc 40 / re-opt 40 / salt return 40 / loop | 2.100 / 2.098 / 1.957 / 2.070 / 1.957 | 2.1004 / 2.0979 / 1.9565 / 2.0697 / 1.9575 |
| ledger opt / pess (no fix) | 2.132 / 2.033 | 2.1317 / 2.0329 |

All numbers are model outputs [extrapolated from the cited correlations and properties].

## 2. Soundness checklist

- **Conservation.** First-law closure of the cycle is -1.8e-6. The transient heater energy balance closes to
  6e-12 at steady state. In the crust model the latent heat goes in on the salt side and comes out on the
  wall side consistently. The crust's own sensible heat is ignored, which is a small effect. No
  violation found.
- **Boundary conditions.** In the march and the transient, salt flow and inlet temperature are imposed
  and the CO2 inlet enthalpy is imposed. No BC injects energy. One BC is optimistic: in the no-isolation
  pump trip, the CO2 inlet enthalpy h4 is held at its design value. In a real trip the recuperator outlet
  would drift. That trip already plugs, so the choice does not change any conclusion.
- **Resolution.** The heater grid was checked: 200 vs 800 cells give 767.21 vs 766.67 K. The 200-cell
  model used for the transients is about 0.5-0.7 K warm, a small non-conservative bias on a 34.5 K
  margin. The transient model agrees with the steady march (767.21 vs 766.49 K).
- **Validation cases.** All were genuinely passed:
  - h(T) against CoolProp;
  - Dostal 45.3 % calibration;
  - off-design at load 1;
  - e-NTU;
  - Neumann against quasi-steady Stefan (ratios 0.98-0.93).

  One caveat: the Stefan check holds the liquid exactly at T_freeze. It therefore never tests the
  two-sided case that matters here, superheated salt over a growing crust.
- **Quantity read.** The freeze margin is read off the salt-side wall surface temperature (Tws minus
  732 K). That is the correct quantity, not the CO2 inlet temperature the README first used.
- **Ledger channels.** `run_deep.py` keeps all `arc_reference()` channels and adds seal make-up and the
  blower to `extra_recirc`. Nothing is dropped. Two weaknesses:
  - (a) CIT is fixed at 32 C in all three cases. The critique's pessimistic case used CIT 40 C, so the
    deep "pess" quietly drops that channel (see 3d).
  - (b) The headline range 2.03-2.13 leaves out the intermediate-loop case (1.96 nominal, 1.90
    pessimistic). That case may be forced by isolation of tritium and CO2 ingress, a cost the deep work
    did not price.
- **Part-load "inventory" control.** The low-side pressure hardly moves (7.6 to 6.7 MPa) while the high
  side falls from 20 to 11.8 MPa. So this is closer to high-pressure reduction than to classic
  constant-ratio inventory control, which explains the steep eta drop (0.297 at 30 % load). This does
  not touch the full-load ledger.

Verdict on the simulation: **sound for what it models**, with the gaps listed in section 4.

## 3. Extra checks (scratch scripts, using the deep code's own heater and cycle)

a. **Salt maldistribution in one channel** (salt inlet 900 K, nominal CO2 flow; the cold-end margin is
   for that channel) [extrapolated]:

| salt flow fraction | 1.0 | 0.9 | 0.8 | 0.7 | 0.6 | 0.5 |
|---|---|---|---|---|---|---|
| margin, K | 34.5 | 29.0 | 22.7 | 15.4 | 7.2 | -1.6 |
| channel dP / dP0 | 1.00 | 0.93 | 0.86 | 0.80 | 0.74 | 0.68 |

   - A channel freezes at steady state once it gets about 52 % of the mean salt flow.
   - With a nominal-Nu_T heater, a channel at 0.8 flow is left with a 17.3 K margin.
   - Channel dP still rises with flow, so the viscosity rise alone gives no Ledinegg-type runaway.
   - A crust narrows the channel and raises its resistance. That is a positive feedback (less flow, more
     crust) which the model cannot represent, because flow per channel is imposed rather than set by
     header dP.

b. **CO2 maldistribution** (more CO2 in one channel): at +10 / +20 / +30 % CO2 flow the margin is
   29.1 / 24.5 / 20.4 K [extrapolated].

c. **FLiBe conductivity.** k = 1.1 W/m-K is used. Lower values have been reported, and the deep work did
   not run them. With salt-film h scaled by 0.9 / 0.8 / 0.7, the margin of the as-built heater is
   32.9 / 31.2 / 29.1 K; re-sized, it is 32.3 / 29.9 / 27.0 K [extrapolated]. This is a mild effect.
   - The Sieder-Tate viscosity correction at the cold end is (mu_b/mu_w)^0.14 = 0.97, about -3 % on
     h_salt, which is minor.

d. **Warm cooler (CIT)**, re-optimised design cycle [extrapolated]:

| CIT | eta | P_low | T4 |
|---|---|---|---|
| 32 C | 0.4744 | 7.60 MPa | 714.8 K |
| 35 C | 0.4646 | 8.15 MPa | 723.8 K |
| 40 C | 0.4503 | 8.75 MPa | 736.8 K |

   - Scaling Q with eta gives about 2.06 nominal at 35 C and about 1.93 for the pessimistic case at
     40 C.
   - A warmer CIT raises T4, so it helps the freeze margin.

## 4. Problems (ranked)

1. **Freeze safety rests on active, fast CO2 isolation.**
   - Every un-isolated upset plugs a channel: the pump trip in 25-43 s, plasma loss in 958 s. Even with
     the recirculation fix (r = 0.097) the pump trip plugs in 37 s without isolation.
   - With tau 2 s, isolation at 2 s still leaves a crust.
   - These are model results for an imposed-flow, single-channel heater [extrapolated].
   - The case most likely to cool the heater's cold end (a turbine trip or HTR-bypass event that drives
     T4 up or down) was not run.
2. **No parallel-channel flow model.** A channel freezes at steady state at about 52 % of mean flow (3a),
   and crust/flow feedback is not modelled. PCHE salt-side maldistribution of 10-20 % is common, which
   would cut the 34.5 K margin to about 23-29 K before any transient.
3. **Pessimistic ledger drops a channel.** CIT is fixed at 32 C, and the intermediate-loop case is left
   out of the range. With both included, the low end is about 1.90, not 2.03.
4. **Tritium permeation and CO2 ingress into the blanket salt are not priced.** They are the usual
   reason designs add an intermediate loop, worth about -0.14 Q.
5. **Minor items:**
   - 2-D wall conduction (the local wall minimum sits below the perimeter average);
   - the 200-cell grid runs 0.5-0.7 K warm;
   - trace heating and heater standby heat loss are not in the ledger;
   - the Stefan validation does not cover superheated liquid.
6. **Fairness (from the critique).** This is a power-conversion swap that the bar holder could adopt too.
   It is not a better fusion plant.

## 5. Final call

- **Verdict: speculative.** The cycle side rests on measured CO2 properties and a cycle calibrated to
  Dostal, and gives eta 0.464 net. The direct FLiBe-to-sCO2 heater is the part that carries the gain
  over the intermediate-loop route (2.10 vs 1.96). It rests on unvalidated items:
  - a laminar salt film in 1 mm channels;
  - freeze behaviour in many parallel channels;
  - an isolation system that must act within seconds.
- **Q_eng = 2.10, range 1.90-2.13.**
  - Low end: the pessimistic case with the intermediate loop (1.90), or CIT 40 C (about 1.93).
  - High end: the optimistic mechanical losses (2.13).
  - All values [extrapolated].
- **Decisive uncertainty.** Can a direct FLiBe-to-sCO2 PCHE run with a 732 K freeze point and a 715 K
  CO2 inlet without plugging channels? This covers salt maldistribution and pump trip, and how fast
  isolation must act. It also covers whether tritium and CO2 ingress control still allow a direct heater
  at all. If they do not, the intermediate loop is forced and Q is about 1.96.
- **Cheapest experiment.**
  - A small multi-channel PCHE section, salt on one side and sCO2 at 20 MPa entering at about 715 K on
    the other. Use 1 mm channels, about 50 channels, and 0.5 m length.
  - The salt can be FLiNaK as a surrogate, with FLiBe for a final check.
  - Instrument the cold-end walls with thermocouples and measure per-channel flow.
  - Run steady operation, imposed maldistribution, and salt-pump trips with and without CO2 isolation.
  - Add D2 permeation coupons on the same wall alloy.
