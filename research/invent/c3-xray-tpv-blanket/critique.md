# Critique: c3-xray-tpv-blanket (wall C3, refuter's report)

**Verdict: killed.**

- **Corrected Q_eng:** **0.112** at nominal, range **0.023 to 0.257**. All three values assume the proposer's host Q_sci of 1, which is itself [invented] for a 1 m D-D device.
- **Q_sci:** 1 (assumed, as the proposer did). The best measured compact D-D device is far below that; see flaw 9.
- **Proposer's claim:** 0.436 (0.133 to 0.580).
- **Law broken:** the proposer's nominal and optimistic points violate the second law (the cavity limit, flaw 2).
- **No fix reaches 1:** at the corrected nominal Q_eng never reaches 1 at any host Q_sci. The proposer's model had Q_eng = 1 at host Q_sci 5.73.

Reproduce from the repo root:
`.envs/sys/bin/python research/invent/c3-xray-tpv-blanket/refute.py` (about 5 s). It imports the proposer's `model.py` and does not change it. Every number below is printed by that script.

## What the proposer claims

1. A tungsten shell of radius 0.5 m surrounds a 1 m D-D host at P_fus 5 MW.
2. The shell absorbs bremsstrahlung and charged-particle heat and glows at 2000 / 2400 / 2673 K.
3. Fins raise its radiating area by f_A = 1.00 / 2.54 / 4.35.
4. TPV cells convert the light at a system efficiency of about 0.32.
5. Heating is wall-plug 0.9, and the coil is a 0.3 m bore copper solenoid inside the shell.

## Flaws, each with its effect on Q_eng

Each correction is shown alone on the proposer's nominal, and cumulatively in the order listed.

| # | Correction | Q_eng, this correction alone | Q_eng, cumulative |
|---|---|---|---|
| 0 | Proposer's nominal | 0.436 | 0.436 |
| 1 | TPV efficiency data as measured | 0.429 | 0.429 |
| 2 | Cavity (Kirchhoff) limit ε·f_A ≤ 1 | 0.375 | 0.370 |
| 3 | Spectral flux cap on the cells | 0.231 | 0.229 |
| 4 | Emitter at 2100 K (W evaporation life) | 0.420 | 0.198 |
| 5 | Heating wall-plug 0.6 | 0.299 | 0.138 |
| 6 | Coil outside the shell | 0.374 | 0.124 |
| 7 | Neutron capture 20 % (no blanket) | 0.418 | 0.112 |
| 8 | Cell-loop fans 1.5 % of rejected heat | 0.430 | 0.112 |

### 1. Misquoted TPV data point. Effect: 0.436 to 0.429.

- **The misquote.** README line 107 reads "0.32 at 1728 K, Fan et al., Nature 586 (2020) 237". Fan et al. measured 32 % with a **1455 K** emitter (air-bridge InGaAs cell). The proposer's efficiency curve therefore runs about 270 K too cold at that end.
- **The corrected envelope** of best measured cell efficiencies against emitter temperature:

| Emitter temperature | Efficiency | Source | Tag |
|---|---|---|---|
| 1455 K | 0.32 | Fan 2020, Nature 586, 237 | [measured] |
| 2123 K | 0.388 | Tervo et al. 2022, Joule 6, 2566 | [measured] |
| 2400 K | 0.393 | LaPotin et al. 2022, Nature 604, 287 | [measured] |
| 2673 K | 0.411 | LaPotin et al. 2022, Nature 604, 287 | [measured] |

- Omair et al. 2019 (PNAS 116, 15356: 0.291 at 1480 K) falls below the envelope and is dropped. The small effect comes from the 2400 K value.

### 2. The finned shell emits more than a blackbody of its envelope. Second-law violation. Effect alone: 0.436 to 0.375.

- **The proposer's balance.** README step 1 uses P = ε σ A f_A T⁴. The fins multiply the radiating area by f_A with "no fin-to-fin view loss" (README line 116, tagged [invented], optimistic).
- **The limit.** Radiation leaving a convex envelope of area A cannot exceed that of a blackbody of area A at the same temperature. Fins and grooves are a cavity, and a cavity's effective emissivity is at most 1 (Kirchhoff, detailed balance).
- **Applied to the proposer's points:**

| Point | ε·f_A | Cavity limit 1 |
|---|---|---|
| Pessimistic | 0.35 | allowed |
| Nominal | **1.27** | violated |
| Optimistic | **3.48** | violated |

- **Consequence.** Capping ε·f_A at 1 means the shell cannot shed the nominal 8.32 MW at 2400 K. The TPV takes 5.91 MW, and the rest must be rejected another way.

### 3. Measured efficiency used with a full-spectrum flux. Inconsistent. Effect alone: 0.436 to 0.231. This is the main flaw.

- **Why 30-41 % needs a filter.** The measured efficiencies need spectral control. The cell (back-surface reflector) or a filter sends sub-gap photons back to the emitter with R ≈ 0.95-0.98, and the README says so itself (line 17).
- **The resulting flux bound.** The net power the cell can take is then bounded by
  q_cap = σT⁴ [F_in(x) + (1 − R)(1 − F_in(x))], with x = E_g/kT.
  - This assumes a black emitter, view factor 1 and an ideal above-gap absorber, all generous.
  - Take x = 5 (F_in = 0.245) and R = 0.95.
- **The proposer's error.** It takes the full ε σ T⁴ balance for heat removal and pairs it with the filtered efficiency. The two cannot hold together: either the sub-gap light is reflected, and the shell cannot cool through it, or it is absorbed, and the efficiency is far below 0.3.
- **The cap is generous.** The measured net flux into the cell behind the record efficiencies is 3-14 times *below* it:
  - Tervo 2022 at 2123 K: 3.78 W/cm² electric / 0.388 = **9.7 W/cm²**, against a cap of 32.6 and a blackbody flux of 115.
  - LaPotin 2022 at 2673 K: 2.39 / 0.411 = **5.8 W/cm²**, against a cap of 82.0 and a blackbody flux of 289.
- **Effect at nominal.** The TPV takes 2.03 of 8.32 MW, against the proposer's 7.49. The rest goes to a 320 K reject loop with no recovery (dc_waste_to_turbine 0 in the proposer's model).

### 4. Tungsten evaporation sets the emitter temperature near 2100 K, not 2400-2673 K. Effect alone: 0.436 to 0.420. Cumulative: 0.229 to 0.198.

- **The rates.** Hertz-Knudsen evaporation uses the Szwarc, Plante and Diamond 1965 fit (J. Res. NBS 69A, 417): log10 P(atm) = 7.933 − 45087/T. The fit is measured over 2574-3183 K and [extrapolated] below that. The film it deposits on the cells and filters, per full-power year:

| Emitter temperature | W film per full-power year | Time to deposit 1 nm |
|---|---|---|
| 2000 K | 0.54 nm | |
| 2100 K | 6.2 nm | |
| 2200 K | 58 nm | |
| 2400 K | 2.8 µm | 3.1 h |
| 2673 K | 0.22 mm | 2.4 min |

- **Why the film matters.** A W film of about 10 nm absorbs about 20 % in the near IR [extrapolated from W optical constants]. A 5-10 nm/yr budget therefore puts the emitter at 2091-2120 K. The model uses **2100 K**.
- **Thermionic emission.** Richardson-Dushman with A_G 60 A/cm²K² and φ 4.54 eV (Herring and Nichols 1949, Rev. Mod. Phys. 21, 185) gives 34 A/m² at 2100 K and 1.2e4 A/m² at 2673 K. At the higher temperatures the electrons alter the sheath and add a load on the plasma side.
- **Effect at nominal.** At 2100 K and under the cap, the TPV takes 1.19 MW and delivers 366 kW electric, against the proposer's 2394 kW.

### 5. Heating wall-plug 0.9 is a best case for an unspecified host. Effect alone: 0.436 to 0.299.

- **The proposer's basis.** README line 120 tags η_heat 0.9 "DC or ohmic" [extrapolated].
- **What else a 1 m host might use.** Any RF (about 0.4-0.6 wall-plug) or neutral-beam (about 0.3-0.5) heating [extrapolated, ITER-class figures] is well below 0.9.
- **The correction.** Nominal 0.6, range 0.4 to 0.9. With the host's absorbed power equal to P_fus at Q_sci 1, the heater is the largest load (5 MW absorbed / 0.6 = 8.3 of 10.0 MW of recirculating power).

### 6. The coil cannot sit inside a 0.5 m, 2100 K shell. Effect alone: 0.436 to 0.374.

- **The proposer's coil.** A copper solenoid of bore 0.3 m (README line 38) sits inside a tungsten shell of radius 0.5 m that is glowing at more than 2000 K and that the cells face.
- **The correction.** A coil outside the shell and cell layer needs a bore of at least 0.65 m and a length of at least 1.3 m. The model includes a finite-length field factor.
- **Coil power.** Copper coil power goes from 237 kW to **1231 kW** at 1 T.

### 7. Neutron heat with no blanket. Effect alone: 0.436 to 0.418.

- The proposer sends all 2.45 MeV neutron energy to the ORC (M_n 1).
- A 1 m device with a thin W shell and no blanket deposits about 20 % of it [extrapolated, mean free path of 2.45 MeV neutrons in W or steel about 3-4 cm against a shell a few mm thick].
- The model uses M_n 0.2.

### 8. Fans on the cell loop. Effect: about 0.

- 1.5 % of the rejected heat [invented]. It is included for completeness.

### 9. Unquantified flaws. Each makes things worse.

- **Host Q_sci 1 is [invented].** For a 1 m D-D device at 5 MW of fusion it is far beyond anything measured. For example, the measured compact D-D device CMFX gives P_fus 1.75e-5 W (arXiv:2603.10134, quoted in the proposer's README line 35). The entire ledger is a multiplier on a host that does not exist.
- **Uneven heat load.** Charged-particle heat in a magnetized host lands on strike points, not uniformly. The average wall loading is already 2.38 MW/m², against the 0.38 MW/m² the shell can radiate within the cap.
- **Tungsten back in the plasma.** W evaporated toward the plasma raises high-Z impurity radiation, the very bremsstrahlung-class loss this wall is about.
- **Shell structure.** Tungsten is brittle below its ductile-brittle transition, recrystallises and creeps at 2100 K, and has to carry its own weight and the fin loads.
- **Cell damage.** Neutrons damage the III-V cells (the proposer's own point, README line 39).

## Geometry check

- **Cell area needed.** At the cap and at 2100 K, the nominal non-neutron power needs **24 m²** of cells, a sphere of radius 1.38 m. The proposer has 3.8 m² at 0.55 m. At Tervo's measured flux it needs **80 m²**.
- **Size.** So the 1 m device either becomes a 3 m device or loses most of the conversion.
- **A route not proposed.** Interleaved emitter and cell plates fed by heat pipes would need MW of conduction at about 2100 K. That is beyond lithium heat pipes (about 1500 K service). The proposer did not put it forward, and it is not credited here.

## Corrected points

All three assume host Q_sci 1 [invented].

| Point | Assumptions | Q_eng | η_sys | TPV share of non-neutron power | Host Q_sci for Q_eng = 1 |
|---|---|---|---|---|---|
| Low | Proposer's pessimistic point, measured Tervo flux, 2000 K, η_heat 0.4 | **0.023** | 0.225 | 0.35 | never |
| Nominal | All corrections, 2100 K | **0.112** | 0.309 | 0.14 | never |
| High | Proposer's optimistic point, 2200 K, R 0.98, η_heat 0.9, proposer's coil, M_n 1, no fans | **0.257** | 0.370 | 0.04 | 10.7 |

Q_eng against host Q_sci at the corrected nominal, at fixed P_fus 5 MW:

| Host Q_sci | 0.001 | 0.1 | 1 | 3 | 10 | 100 | 1e4 |
|---|---|---|---|---|---|---|---|
| Q_eng | 0.059 | 0.065 | 0.112 | 0.182 | 0.290 | 0.407 | 0.427 |

- **Why it saturates.** At high Q_sci the 1.2 MW coil and the cap on TPV throughput dominate, so Q_eng approaches 0.43.
- **Why it is not zero at low Q_sci.** That floor is heater power returned through the shell, with no fusion in it.

## The aneutronic aside (p-B11), corrected

- **Ceiling with perfect transport and no synchrotron:** Q_sci 6.76, and Q_eng ceiling η_heat · η_sys · (1 + Q_sci) of 2.16, 1.44 and 0.96 at η_heat 0.9, 0.6 and 0.4.
- **With the proposer's own synchrotron estimate.** It gives P_syn/P_br of 5.6-23 for a 1 m torus. Then Q_sci is 0.04-0.15 and the Q_eng ceiling is 0.13-0.32.
- **Conclusion.** No speculative path to Q_eng 1 opens here.

## Corrected nominal and range

**Q_eng = 0.112 (range 0.023 to 0.257)**, at host Q_sci 1 [invented].

- Verdict: **killed**.
- Q_eng stays well below 1 at about 1 m.
- The proposer's own nominal and optimistic points also break the second law (ε·f_A > 1).

## Decisive uncertainty

The **net radiative flux a high-efficiency TPV cell can accept** from a W emitter at about 2100 K, measured together with the efficiency. The record devices take 6-10 W/cm² net. The proposer's nominal needs about 200 W/cm² (7.49 MW over 3.8 m²). Beside that sits the host Q_sci, which is invented.

## Cheapest experiment

1. Put a resistively heated W ribbon at 2100 K in vacuum in front of a 1 cm² InGaAs cell with a back-surface reflector.
2. Measure electric output and cell heat load calorimetrically at gaps that push the net flux above 10, 30 and 100 W/cm².
3. Weigh a witness coupon for W deposition over 100 h.

This needs bench parts and a few thousand dollars. It decides whether flux above about 10 W/cm² at an efficiency of 0.3 or more exists at all.

## Deep simulation

None, because the mechanism is killed.
