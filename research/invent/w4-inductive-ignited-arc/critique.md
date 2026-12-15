# Critique: w4-inductive-ignited-arc (W4, round r1)

**Verdict: survives**, with a corrected Q_eng of **2.52 nominal, range 1.64-2.96**. This replaces the proposer's 3.24 (2.41-4.10).

The concept itself holds up:
- the flux budget, the loop voltage and the ledger are sound;
- the inductive H-mode is the measured operating mode of every tokamak and the ITER Q = 10 baseline.

The proposer's mistake is about the plasma it creates, not the bookkeeping. An inductive ARC plasma is sawtoothing and NTM-prone, and the model gives it no flat-top MHD actuator except 5 MW of ICRF, which cannot stabilise an NTM. Charging a modest flat-top ECCD system takes away about 45% of the claimed gain above the ARC bar. The concept still clears the bar unless flat-top ECCD exceeds **17 MW absorbed**.

Reproduce from the repo root (under a second):

```
.envs/sys/bin/python research/invent/w4-inductive-ignited-arc/refute.py
```

refute.py imports model.py and changes no proposer file. It reproduces the proposer's 3.24 / 2.41 / 4.10, then adds four channels the model does not charge.

## What I checked and found sound

**Loop voltage.** The Sauter-corrected resistance is 5.84 nΩ at R0 4.35 m, against about 5.6 nΩ from ITER-scaled resistivity. The flux at 16.8 mV is consistent.

**Flux budget.**
- Ejima 0.45 is the ITER design value for the current ramp.
- The CS flux formula for a uniform-current-density solenoid is right.
- The PF vertical-field flux of 29 Wb is the right size.

**Cross-check.** plant.py's pulsed ledger gives the same 3.24. It shares the same assumptions, so it is a consistency check, not an independent one.

**Size and confinement.** P_fus is held at 525 MW and the H98 requirement is evaluated at ARC geometry, although the plasma volume grows 1.32× with R0. Both choices are conservative. A real design at R0 4.4 m would either make more fusion power or need a lower H98. I give no credit for this.

**Small cost items.** CS/PF recharge (0.6 MW), thermal-store loss and pumps during dwell are all charged.

**No double counting.** I found none. Heating energy goes once to the wall and once to the electricity bill.

## Flaws, each with its effect on Q_eng

All effects are on the proposer's nominal case with the best CS radius re-found. They are computed in refute.py.

### 1. No flat-top MHD control actuator (main flaw): **3.24 → 2.55** alone

With LHCD gone, the q-profile is the relaxed inductive one:
- q0 < 1, so there are sawteeth;
- the sawteeth are lengthened by fast-alpha stabilisation;
- long sawteeth seed 3/2 and 2/1 NTMs.

ARC V0's LHCD profile has q0 > 1 and could itself be used against NTMs. The inductive plasma loses both.

The proposer's 5 MW of flat-top ICRF is labelled "burn control". ICRF can pace sawteeth through fast-ion tails, but it does not drive the localised current an NTM needs.

Both reactor inductive designs carry flat-top ECCD for this:
- **EU-DEMO** lists 30 MW for NTM control in flat-top (15 MW per mode, q = 3/2 and 2) on top of 50 MW for burn control. Source: EUROfusion DEMO HCD requirements (Franke et al., EUROfusion preprint WPPMICPR18_20208; abstract and search summary only, full text not opened). These are pre-concept numbers, not frozen.
- **ITER** has about 20 MW of EC, with the upper launcher dedicated to NTM and sawtooth control (ITER Physics Basis, Nucl. Fusion 47 (2007) S285, chapter on MHD; from memory, not opened).

**Sizing for this machine.** The stabilising current is I_cd ≈ 1-3% of Ip at the rational surfaces. The off-axis ECCD figure of merit is γ20 0.10-0.20 [extrapolated, ITER-class ECCD]. Then P = n20·R0·I_cd/γ = **2-13 MW**, with **7.5 MW** nominal. This is applied continuously in flat-top, as pre-emptive control (the DEMO plan).

**Wall-plug.** ECCD is charged at plant.py's ECRH wall-plug of 0.35. ICRF's 0.70 cannot be used, because ECCD is a gyrotron system. At B0 9.2 T the fundamental is about 258 GHz, above any CW MW gyrotron built so far, so 0.35 is not pessimistic.

- 7.5 MW absorbed costs 19 MWe cycle-averaged, giving **Q_eng 2.55**.
- Scan on the corrected nominal: 0 / 3 / 5 / 7.5 / 10 / 15 / 20 / 30 MW gives 3.20 / 2.89 / 2.71 / 2.52 / 2.36 / 2.09 / 1.88 / 1.57.
- **The bar is crossed at 17.0 MW of ECCD absorbed.**

### 2. Flux used heating to burn: **3.24 → 3.23** alone

After the current flat-top is reached, the plasma spends t_burn_access = 60 s at a few keV with little bootstrap current.
- V_loop starts at 0.21 V at 4 keV.
- Over the 60 s this uses **3.9 Wb**, 6.3 Wb in the pessimistic case.
- Ejima's coefficient covers only the current ramp.

This is a real omission, but a small one: about 4 minutes of flat-top.

### 3. H-mode access power: **3.24 → 3.22** alone

Martin et al., J. Phys. Conf. Ser. 123, 012033 (2008), Eq. 3, at R0 4.35 m, B 9.2 T and S 263 m² gives:
- **P_LH 49 MW** at n20 0.85;
- 66 MW at n20 1.3.

The model accesses burn with the 13.6 MW ICRF. Ohmic power at a few keV is about 2 MW. So the plasma cannot enter H-mode, and without H-mode it cannot reach burn.

The fix is at least 50 MW of installed ICRF during the 60 s access phase. This changes capital cost, not Q_eng, because the extra energy per 1.8 h pulse is small.

It is still a hard requirement the README does not state. The installed heating is **not** reduced from ARC V0's 38.6 MW. It goes **up**, to about 50-66 MW.

### 4. CS AC loss: **3.24 → 3.23** alone

The proposer's ac_frac = 1e-3 is [invented].

**My estimate** uses thin-strip REBCO hysteresis in a perpendicular field: Q per metre ≈ Ic·w·ΔB (Brandt & Indenbom, Phys. Rev. B 48, 12893 (1993), high-field limit; from memory, not opened). The inputs are:
- tape-metres from the ampere-turns;
- Ic/I_op = 2;
- a 4 mm tape;
- 20% of the winding in perpendicular field [invented 0.1-0.3].

The result is 10-37 MJ per cycle at 20 K, i.e. ac_frac 0.003-0.01, which costs **0.1-0.6 MWe**.

This is negligible for Q_eng. The 20 K cryoplant still has to absorb about 20-40 MJ during each 600 s recharge, which it can.

### 5. Not a Q_eng flaw, but real engineering risks

**Pulse count.** 1.4e5 full-swing cycles in 30 years. That is about 10× EU-DEMO's pulse count, and all of it at ±12.5 T on HTS. Fatigue applies to:
- the CS conductor and its jacket;
- the first wall and divertor (thermal cycling);
- the vacuum vessel.

No HTS CS has been cycled more than a few thousand times. *[I did not check the MIT/CFS CSMC test campaign's cycle count.]*

**Disruptions.** Every pulse has a ramp-down. At 1.4e5 pulses, the allowed disruption rate per pulse is below about 1e-4.

**Prior art.** The concept is the EU-DEMO pulsed logic applied to ARC. That is known prior art, not an invention.

## Corrected numbers (refute.py)

| Point | Inputs | Q_eng |
|---|---|---|
| proposer nominal / pess / opt | as model.py | 3.24 / 2.41 / 4.10 |
| **corrected nominal** | proposer nominal + ECCD 7.5 MW at 0.35, access 50 MW, flux to burn from 4 keV, AC loss f_perp 0.2 | **2.52** (R0 4.40 m, flat-top 1.63 h, recirc 88 MW) |
| corrected low | proposer pessimistic plasma + ECCD 15 MW at 0.30, access 66 MW, from 3 keV, f_perp 0.3 | **1.64** |
| low, on nominal plasma | as above, nominal f_bs, Zeff, dwell | 1.97 |
| corrected high | proposer nominal + ECCD 3 MW at 0.45 | **2.96** |

The corrected nominal is above the bar by 0.52. It holds under two conditions:
- the flat-top ECCD stays below 17 MW absorbed;
- the proposer's other nominal inputs hold: f_bs 0.63 with an inductive profile, Zeff 1.5, and 600 s dwell.

## Verdict

**Survives.** It clears the bar on measured physics plus one design-estimate number, the flat-top MHD-control power:
- inductive H-mode is measured;
- the Martin threshold is measured;
- Ejima is measured;
- neoclassical resistivity is measured.

The gain over ARC V0 is about +0.7 in Q_eng, not the +1.4 claimed. As the r1 lesson predicted, the claim was about 2× too high because one channel was omitted: the actuator that replaces what LHCD was doing for MHD stability.

## Decisive uncertainty

How much continuous ECCD (or other localised current drive) does an inductive, sawtoothing, alpha-heated plasma at q95 ≈ 5.5 and n20 1.3 need in flat-top to stay free of 3/2 and 2/1 NTMs?

- Below about 10 MW absorbed, Q_eng ≥ 2.4.
- Above 17 MW, the concept is at or below the bar.
- Second order: does f_bs stay near 0.6 with a monotonic q-profile? Sensitivity is mild: f_bs 0.3 costs 0.26.

## Cheapest experiment

**No new hardware.** Mine the existing database of long inductive H-modes with ECCD NTM control for the time-averaged ECCD power needed per MA of plasma current. Sources are DIII-D, ASDEX Upgrade and KSTAR, plus the ITER baseline demonstration discharges at q95 ≈ 3 and higher q95. Scale that power to n20·R0 of this machine. This is a desk study of a few weeks.

**Then one dedicated campaign** on a tokamak with ECCD and sawteeth lengthened by ICRF fast ions, to mimic alpha stabilisation (ASDEX Upgrade or DIII-D). Measure the minimum pre-emptive versus on-demand ECCD duty that keeps the plasma NTM-free for more than 100 sawtooth periods.

## Deeper simulation

**What to run.** A 1.5-D transport simulation of the whole pulse with:
- current diffusion (TORAX, JAX, runs on the 8 GB GPU; or a numpy flux-diffusion solver);
- a Porcelli sawtooth trigger with a fast-alpha stabilisation term;
- a modified Rutherford equation for the 3/2 and 2/1 islands, with bootstrap, polarisation and ECCD terms;
- ECCD deposition width and efficiency from a beam-tracing code (TORBEAM-class) at 9.2 T and 258 GHz.

**Size.** 100 radial cells and the full 1.8 h pulse at a 0.1-1 s step, with seed islands from each sawtooth crash. That is minutes of CPU per run and a scan of 20-50 runs well under 1 h. Memory is under 1 GB.

**What it resolves.**
- Flux consumption through ramp-up, L-H transition and burn access.
- The f_bs of the inductive profile.
- **The time-averaged ECCD power that keeps the islands below the locking width.** This is the number that sets Q_eng between 1.9 and 2.9.
