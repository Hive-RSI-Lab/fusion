# Fusor F1: physics and safety case

Rev B, 2026-12-14 (Rev A plus the fixes from an independent review). Fusion lab, garage D-D track. Written before any hardware is bought or built.

**Scope.** This covers the F1 fusor fixed in `INTERFACES.md`:

- D-D only, inertial electrostatic confinement.
- 6 in. ConFlat 6-way cross in 304 stainless; the cross is the grounded anode.
- Cathode grid at -40 kV, 10-20 mA, 5-20 mTorr D2.
- The supply can reach 50 kV at 20 mA (1 kW) and about 60 kV with no load (`pcb/HV-DESIGN.md`). **A hardware over-voltage trip holds the build to 44 kV** until the lead wrap and a resurvey (s.3.5).

The mechanical design is in `cad/`. The HV supply and boards belong to the electronics track, and the firmware to the software track. **There is no tritium on this track, ever.**

How to read the numbers:

- Every figure is either quoted from a source in the reference list (numbers in square brackets) or marked **DERIVED**, which means arithmetic on quoted figures; the method is given.
- Where a figure is our own judgement, the text says so.
- A design value is not a measurement. Section 9 lists what has to be measured before the design numbers can be trusted.

---

## 1. Summary

| Hazard | Size (worst case for this device) | Main controls |
|---|---|---|
| High voltage | 50 kV, 20 mA supply: lethal; capacitors and cables store energy after switch-off | Grounded chamber and cage, hardware interlock loop, automatic dump, grounding stick, single earth point (s.5) |
| X-rays | Through the 2.1 mm steel wall: up to about 20 µGy/h at 1 m (40 kV, 20 mA, all current as wall electrons). Through a plain glass viewport: about 0.7 Gy/h at 1 m in line. Through steel it rises roughly 40× at 50 kV | 2 mm Pb-eq lead glass over the viewport, lead collar on the feedthrough, lead band on the turbo, a hardware trip at 44 kV until the lead wrap and resurvey, survey meter (s.3) |
| Neutrons | Planning range 1e4 to 1e6 n/s. At 1e6 n/s: 11.9 µSv/h at 1 m, 1.3 µSv/h at 3 m | Distance (a marked 3 m line, operator outside it), runtime budget from the measured rate, bubble detectors (s.4) |
| D2 gas | Flammable (TDG class 2.1). A 10 L lecture bottle; up to about 2.4 L/h with the turbo unthrottled, about 0.24 L/h throttled | Delivered, not carried in a car; low-pressure regulator, relief valve vented outdoors, flow-limiting orifice, proportional valve behind a manual leak valve; pump exhaust outdoors; hydrogen leak detector (s.6) |
| Vacuum implosion | Viewport is the weak point (15 psi rating, direction-dependent) | Never pressurise; lead-glass cover doubles as a fragment shield (s.7) |
| Tritium from D-D | About 6 Bq per hour of running at 1e6 n/s | Negligible; it goes out the exhaust (s.6.3) |
| **Regulatory** | On a plain reading, an operating fusor can be **Class II prescribed equipment** under the NSCA | **Ask CNSC in writing before it is assembled into a working fusor** (s.8) |

Operator dose budget:

- **DERIVED**, worst case at the operator position (3 m, 1e6 n/s, 40 kV, 20 mA, all current as wall electrons): about 3.5 µSv/h. That allows about 285 hours of running a year inside the 1 mSv/y public limit, or about 230 h at the 80 % stop.
- At a more typical amateur rate (1e5 n/s, 10 % of the current as wall electrons) it is about 0.35 µSv/h.
- The budget actually used is set from the **measured** rate at the operator line, for each voltage run: hours a year = 800 µSv ÷ measured µSv/h (s.4).

---

## 2. Expected neutron rate

### 2.1 Published data

| Device and point | Rate | Source |
|---|---|---|
| University IEC, 34 kV, 30 mA, ~2 mTorr | 1.2e6 n/s | UWFDM-1278 [1], abstract and s.7.2.1.4 |
| University IEC, 30 kV, 30 mA, 1.0 mTorr | (7.2 ± 2.8)e4 n/s | Wisconsin PhD dissertation 2018 [3], Table 7-5 |
| Student fusor, 33 kV | 6.45e4 ± 7.0e3 n/s | [4], Results |
| Amateur fusor, 38 kV, 8 mA, 5.9 mTorr | "at least 750,000 per minute" (1.25e4 n/s) | fusor.net, archived [5] |
| Amateur 6 in. sphere, 25 kV, 10 mA | 5e4 n/s | fusor.net old board msg 326, archived [6] |
| Amateur fusor, 32 kV, 2.5 mA | 23,200 n/s | fusor.net, archived [7] |

On scaling, the University of Wisconsin reports that neutron production rates "scale almost linearly with both current and voltage" [2]. The 2018 dissertation says the rate "scales linearly with current" and in a "complex manner with voltage and pressure" [3].

### 2.2 Estimate for this device

- **DERIVED (upper style):** scaling the 1.2e6 n/s point [1] linearly to 40 kV and 10-20 mA gives **4.7e5 to 9.4e5 n/s**. University devices are better tuned than amateur ones.
- **Amateur reports** at 25-40 kV cluster at 1e4 to 1e5 n/s [5][6][7].
- **Planning range:** **1e4 to 1e6 n/s**. Every dose figure below uses **1e6 n/s** as the design case.

The two D-D branches are near 50:50; one paper gives relative probabilities of 0.51 and 0.49 [4]. Half the reactions make a 2.45 MeV neutron. The other half make tritium plus a proton, and that tritium is covered in s.6.3.

---

## 3. X-rays

### 3.1 Where they come from

Electrons leave the cathode, accelerate through the full potential, and strike the grounded wall. They make bremsstrahlung with an end-point energy equal to the voltage: 40 keV at 40 kV and 50 keV at 50 kV.

- **Efficiency.** It is about 9×10⁻¹⁰·Z·V [17]. **DERIVED:** for iron (Z = 26) at 40 kV that is 9.4×10⁻⁴, about 0.09 %. At 60 kV the same formula gives 0.14 %, the same order as the "~0.2 %" quoted for 60 keV electrons on iron [9].
- **Electron current.** The electron current reaching the wall is not known. It cannot exceed the supply current, so 100 % of 20 mA is a true upper bound. A dose index measured per µA of electron beam [9] must not be scaled to fusor mA without a measurement.

### 3.2 Measured fusor X-rays

A small fusor ran with air at 26 kV and 2 mA [8]. It measured:

- more than 400 mR/h at 0.6 m through a Mylar window
- about 2.5 mR/h at 1.778 m
- less than 0.1 mR/h at the steel viewport shields

**DERIVED** unit note: 1 mR is about 8.7 µGy air kerma, roughly 10 µSv, so 400 mR/h is about 4 mSv/h. **A thin window is the main hazard; steel is not.**

### 3.3 Transmission of the walls and windows

These are narrow-beam values from NIST mass attenuation coefficients [10][11][12][13]. **DERIVED** as T = exp(−µ/ρ·ρ·x), monoenergetic, with no buildup:

| Barrier | T at 40 keV | T at 50 keV |
|---|---|---|
| Steel tube wall, 2.1 mm (0.083 in.) | 2.4e-3 | about 4e-2 |
| Borosilicate viewport glass (Kodial; Pyrex data used), 3.3 mm | 0.73 (0.56 at 30 keV, 0.18 at 20 keV, 0.004 at 10 keV) | about 0.8 |
| Lead glass, 2 mm Pb-equivalent [14] | effectively 0 | effectively 0 |
| Aluminium, 5 mm (turbo housing, thickness assumed) [19] | 0.46 | |
| Lead sheet, 1.6 mm | effectively 0 | effectively 0 |

NIST tabulates iron, not stainless. Stainless steel (about 70 % iron) attenuates about the same at these energies; that is a judgement.

### 3.4 Dose estimate

**DERIVED** method:

- X-ray power = efficiency [17] × V × I_e.
- Kramers thick-target spectrum, with intensity ∝ (E₀ − E) per unit energy.
- Each energy is attenuated by the barrier, using log-log interpolation of the NIST values at 10, 15, 20, 30, 40, 50 and 60 keV [10][12].
- Air kerma uses the NIST µen/ρ for air: 4.742 cm²/g at 10 keV, 1.334 at 15 keV, 0.5389 at 20 keV, 0.1537 at 30 keV, 0.06833 at 40 keV, 0.04098 at 50 keV [18].
- The source is an isotropic point. 1 Gy of air kerma is taken as about 1 Sv for photons; that is a judgement.
- The spectrum is integrated from 10 keV to the end point. Through 2 mm of steel everything below 30 keV is negligible (T < 1e-6); through glass the 10-30 keV part is not, and it is included.
- I_e = 20 mA, all of it electrons reaching the wall: the bound.

| Path | 0.3 m | 0.45 m (nearest cage panel) | 1 m | 3 m (operator) |
|---|---|---|---|---|
| 2.1 mm steel wall, 40 kV | 214 µGy/h | 95 µGy/h | 19 µGy/h | 2.1 µGy/h |
| 2.1 mm steel wall, 50 kV | 9.0 mGy/h | 4.0 mGy/h | 0.81 mGy/h | 90 µGy/h |
| Bare borosilicate viewport, in line, 40 kV (10-40 keV) | 8.1 Gy/h | 3.6 Gy/h | 0.73 Gy/h | 81 mGy/h |
| Bare borosilicate viewport, in line, 50 kV (10-50 keV) | 15 Gy/h | 6.6 Gy/h | 1.3 Gy/h | 0.15 Gy/h |

Counting only photons above 20 keV, the 40 kV viewport figure at 1 m is 0.51 Gy/h, so the soft part is not what makes it dangerous. At 0.35 m (30 cm from the arm) the steel wall gives 157 µGy/h at 40 kV and 6.6 mGy/h at 50 kV.

**Cross-check:**

- Scaling the measurement in [8] by current (×10) and roughly by V² (×2.4) gives about 95 mSv/h at 0.6 m, or about 34 mSv/h at 1 m, through a thin window.
- The bound for the bare viewport is about 20× above that. The measurement was at 2 mA, 26 kV and in air, where far fewer electrons reach the window, so the bound is loose but not absurd. Either way a bare window gives tens of mSv per hour within a metre: it must never be uncovered with HV on.
- The comparison suggests the electron fraction can be large. The design therefore uses 100 % (f = 1) until the survey measures it; the "10 % wall electrons" case quoted elsewhere is for comparison only.

### 3.5 Controls

Controls 1-3 are modelled in the CAD (`cad/`); 5 is a hardware requirement on the electronics track; 6 and 7 are procedure and instruments:

1. **Viewport.**
   - A **2 mm Pb-equivalent leaded-glass shield** (Accu-Glass LGS-150-275, for the 2.75 in. CF viewport) is bolted on the air side of the viewport.
   - It is rated "Air-Service Only" and is not a vacuum window [14][15].
   - A camera in a hood looks through it, and nobody looks through the viewport while HV is on.
   - **Never fit a Mylar, Kapton or bare-glass window with HV on.** The bare viewport gives about 0.7 Gy/h at 1 m (s.3.4); the 2 mm Pb-eq glass stops it, so the shield is a part of the vacuum system, not an accessory: no shield, no HV.
2. **HV feedthrough.** Its alumina insulator stops little. A grounded aluminium collar lined with **3 mm lead** surrounds the air-side insulator (`cad/` part `ft_collar`).
3. **Turbo.** Electrons running straight down the -Z port hit the turbo inlet, and the aluminium housing transmits about half at 40 keV. A **1.6 mm lead band** goes around the rotor end of the housing (`turbo_band`). Its size is confirmed by the survey.
4. **Blank and reducer flanges.** These are 17-20 mm of stainless and need nothing.
5. **Voltage limit, in hardware.**
   - Above 40 kV the steel wall leaks roughly 40× more (s.3.4), so the 40 kV limit cannot rest on firmware or on the operator alone.
   - **The inverter's hardware over-voltage trip is set to 44 kV (HV_MON 2.159 V, R_OVP 3.48 kΩ) for the F1 build**, not the 55 kV in the first board design. It latches and opens HV_ENABLE with no microcontroller in the path. HV_MON reads 2 % low (scale 0.980, divider at the cathode node), and the 2.159 V already allows for that. The firmware keeps its own 40 kV setpoint cap and 43 kV trip (`sw/SAFETY-LOGIC.md` s.4) as a second layer. This is a requirement on the electronics track.
   - **Bounds on the output** (`pcb/HV-DESIGN.md` s.3, s.7):
     - One fault (HV_MON failing low) is caught by the load-compensated **bus OVP** (V_bus above 31.46 V + 0.278 V/mA), which latches at about 43-44 kV. The HV_MON OVP at 44.0 kV backs it the other way.
     - A double fault (HV_MON low and I_MON reading high) is capped by the 35.2 V buck ceiling at **48.6 kV** with no load, under the feedthrough's 50 kV.
     - At 20 mA the same ceiling allows about 41 kV, so -40 kV is reachable across 10-20 mA.
   - The same trip protects the HV feedthrough. The multiplier reaches about 60 kV with no load (`pcb/HV-DESIGN.md`), and the feedthrough is rated 50 kV.
   - **Going higher is a physical change, made only after two steps:** wrap the cross and its arms in 1.6 mm lead sheet, keeping the flanges and bolts reachable, then resurvey (s.9) at 40 kV and at each step up. Only then change the trip to 48 kV (R_OVP 1.37 kΩ, HV_MON 2.353 V, with R_BUSOVP 174 kΩ for the bus OVP), which keeps 2 kV under the feedthrough rating, and run at 45 kV or below. F1 never runs at 50 kV; the 50 kV rows in s.3.4 are the fault bound.
6. **Viewport heating.** Electrons that stream down the +X arm strike the viewport itself, heat it and make X-rays at the glass. The lead glass still covers those. After the first runs at each new power, read the viewport flange with an IR thermometer as soon as HV is off. If it has risen more than 10 °C, shorten runs, or fit a grounded 304 stainless mesh screen in the arm's gasket plane. That is a judgement.
7. **Monitoring.**
   - A Geiger area monitor (GM_PULSE in `INTERFACES.md`) logs every run.
   - Benchmark for "accessible point" readings: Ontario's X-ray regulation treats an X-ray source as regulated above **1.0 µGy/h air kerma at any accessible point outside its surface** [27]. It is an Ontario workplace rule, used here as the X-ray target at the operator line and in neighbouring spaces.

---

## 4. Neutron dose

The fluence-to-dose coefficient for 2.45 MeV neutrons is h*(10) ≈ **416 pSv·cm²**:

- It is **DERIVED** by linear interpolation of the ICRP-74 values tabulated in SAND2009-1144 [16], Appendix G: 0.15120 mrem/h per n/cm²/s at 2 MeV, which is 420 pSv·cm², and 0.14832 at 3 MeV, which is 412.
- The older NCRP-38 value is 347 pSv·cm² [16]. Using 416 is the more cautious choice.

**DERIVED** dose rates, isotropic point source, no shielding or scatter, H = S·h/(4πr²):

| Source rate | 0.3 m | 0.45 m (cage panel) | 1 m | 2 m | 3 m (operator) |
|---|---|---|---|---|---|
| 1e4 n/s | 1.3 µSv/h | 0.59 µSv/h | 0.12 µSv/h | 0.03 µSv/h | 0.013 µSv/h |
| 1e5 n/s | 13 µSv/h | 5.9 µSv/h | 1.2 µSv/h | 0.30 µSv/h | 0.13 µSv/h |
| 1e6 n/s | 132 µSv/h | 59 µSv/h | 11.9 µSv/h | 3.0 µSv/h | 1.3 µSv/h |

All columns are **DERIVED**: flux S/(4πr²) times 416 pSv·cm².

**Controls:**

- **Distance.** The operator works at **3 m or more** from the chamber, from a laptop on a **wired USB link** to the controller: up to 5 m of USB 2.0 cable, through a USB isolator (`sw/SAFETY-LOGIC.md` s.2). Only USB can arm, start or raise HV; Wi-Fi/TCP can only watch, `stop` and `off`. A wired operator station at the 3 m line carries the second E-stop in the interlock loop and the key switch.
- **People and the cage.** The cage is an access barrier against the HV, not a radiation boundary: its panels can read around 100 µSv/h of X-rays plus 59 µSv/h of neutrons in the design case. **The radiation boundary is a line marked on the floor 3 m from the chamber.** Nobody is inside that line while HV is on, and the door is interlocked.
- **Neighbouring spaces.** Neutrons go through garage walls and ceilings. Nobody is in a room above or directly beside the chamber during a run, and the survey (s.9) checks every occupied space within 5 m.
- **Shielding.** None is designed in at ≤1e6 n/s. If the measured rate is above 1e6 n/s, or yearly running would pass the budget below, add water or HDPE walls (at least 30 cm) on the operator's side. That is a judgement; size it from the measured rate.
- **Measuring the rate.** Measure it every run with the He-3 counter and confirm it with bubble detectors (two independent methods).

**DERIVED runtime budget.** The neutron and X-ray rates at 3 m add to about 3.5 µSv/h in the worst case at 40 kV. The 1 mSv/y limit for a person who is not a nuclear energy worker [22] then allows about **285 h of running a year**, 230 h at the 80 % stop.

The budget used is the **measured** one, set per voltage: hours a year = 800 µSv ÷ (measured µSv/h at the operator line, X-rays plus neutrons). Remeasure after any change of voltage, shielding or gas pressure. Keep a run log with kV, mA, n/s, operator-line reading and hours, and stop for the year when the logged dose reaches 800 µSv.

**Activation.** At these rates and a few hundred hours a year, induced activity in the steel is expected to be negligible. That is a judgement; check it with the survey meter on the chamber after the first long runs.

---

## 5. High voltage

The supply (electronics track) can deliver 50 kV at 20 mA, and about 60 kV with no load. That is a lethal source, and any one fault can put it where a person is.

**Stored energy.** DOE-HDBK-1092 counts work as energized work above 5 mA, or above 0.25 J at ≥400 V. Below 0.5 mA and 0.25 J needs no special precautions, even at high voltage [21] s.13.3.3.3.

**DERIVED:** with E = ½CV², 0.25 J at 40 kV is only **0.31 nF**. A 1 nF filter stores 0.8 J and 10 nF stores 8 J at 40 kV, and the Cockcroft-Walton stack holds more.

**Rules adopted from [21]:**

- **Treat the HV cable as a capacitor** (s.13.5.1.1).
- **Automatic discharge.** Discharge to **50 V or less within 1 minute** (s.13.5.1.2.1). Above **10 J**, an automatic mechanical discharging device must operate when normal access ports are opened (s.13.5.1.2.1 item 4). Discharge equipment storing more than 5 J with the current limited (s.13.5.1.2.4).
- **Design** (the supply is specified in `pcb/HV-DESIGN.md` s.7). The cage door switch opens INTERLOCK_LOOP. That drops HV_ENABLE in hardware, drops the mains contactor feeding the supply, and releases a spring-closed dump contact in the oil that earths the cathode side of the ballast. The multiplier then empties through the 98.7 kΩ ballast in about 90 µs, and the HV cable is earthed with it. A 1 GΩ bleeder across each multiplier capacitor (τ = 2.7 s) takes a stage from 20 kV to **below 50 V in about 16 s** even if the dump fails (**DERIVED**: 2.7 s × ln(400)), well inside the 1-minute rule. None of these needs the microcontroller.
- **Warnings, as built** (`pcb/README.md`, controller outputs; `INTERFACES.md` GPIO map):
  - **HV-ON beacon**: a 24 V beacon at the cage door, switched in hardware with no microcontroller in the path. It is on while HV is asked for and while HV_MON still reads above about 2 kV, so it stays on while the output is charged. It then **holds for at least 30 s**, also in hardware. The hold is needed because opening the loop cuts the inverter's supply, and HV_MON goes dead with it while the output may still be charged. 30 s is longer than the about 16 s the bleeders need if the dump fails. **A dark beacon is not proof that the output is dead**: a blown lamp or a lost 24 V supply looks the same.
  - **"Reading invalid"**: HV_MON and I_MON mean something only while the inverter's 12 V is up. With the loop open that supply dies, HV_MON reads 0 and FAULT reads low, whatever the output is doing. The display must then say "reading invalid", never 0 kV. No kV reading is ever used to decide that it is safe to touch; only the grounding stick does that.
  - **Pre-ramp warning**: `HV_WARN` on GPIO12 drives a 24 V sounder. The firmware holds it on for at least 10 s after `start` before it enables HV (`sw/SAFETY-LOGIC.md` s.3). This one depends on the firmware; the beacon does not.
  - **Two E-stops** in series in INTERLOCK_LOOP: one on the controller lid at the cage door, one on the wired operator station at the 3 m line. Either opens the loop from its own side of the cage, as s.15(9) of [24] asks.
- **Grounding stick.** A commercial HV grounding stick (insulated handle, hook, flexible earth lead) hangs at the cage door. Before a hand goes in, the stick touches the stalk terminal, the HV cable end and the tank bushing. It is earthed to the single earth point by a flexible copper lead.

**Interlock loop** (`INTERFACES.md`):

- It is a 24 V series loop through the cage door switch, key switch, E-stops, oil temperature and vacuum-OK.
- It drops HV_ENABLE in hardware, and **firmware can drop HV but can never hold it on**.
- A hung controller drops HV through the watchdog monostable. Only the safety task's own code may kick it, never a timer peripheral that would keep running after a hang.
- Two switches in series, one on the loop side and one on the logic side, drive HV_ENABLE. A readback (EN_READBACK) shows if either has failed short, and a mismatch drops K1_PERMIT and HV_ENABLE and blocks arming, so one hidden fault cannot wait for a second.
- **K1 needs the loop and the firmware** (K1_PERMIT, GPIO14, `INTERFACES.md`). With the key in and the loop closed, the loop-side switch would otherwise be on all the time, and one shorted part in the logic-side chain (watchdog gate, FET, opto, FET) would enable HV as soon as the loop closed. So K1's coil return goes through a FET that GPIO14 drives, with a pull-down: K1 pulls in only with the loop closed **and** K1_PERMIT high. K1 stays off with the MCU in reset or removed. The firmware raises K1_PERMIT only when armed or arming, with HV_ENABLE low and the setpoint at zero. It drops it on any fault, on `off` and whenever it is not armed or arming. Dropping it opens K1, which removes the inverter enable's loop-side supply and the mains contactor feed, so firmware can take HV down even past a shorted logic-side switch.
- Single faults in the enable path, and what still holds HV off:

| Fault | What still holds HV off | How it is found |
|---|---|---|
| Logic-side switch shorted | K1_PERMIT stays low until `arm`, and the setpoint is still zero when it rises; K1 off removes the enable's supply and the contactor | EN_READBACK low with K1 on and HV_ENABLE low, within 100 ms of raising K1_PERMIT; the fault drops it again |
| K1 contact 1 welded, or the loop-side switch shorted | The logic-side switch, and the contactor, which runs through K1 contact 2 from the loop | EN_READBACK high with K1 off, in the 20-200 ms after K1 drops |
| K1_PERMIT FET shorted | The loop: opening it still drops K1. HV still needs HV_ENABLE through the logic side | EN_READBACK high with K1_PERMIT low and the loop closed (a mismatch, so arming is blocked); the contactor also pulls in before `arm` (`BUILD.md` step 3 item 10) |
| MCU hung | The watchdog monostable drops HV_ENABLE | It is a hardware gate; nothing to detect |

Dropping K1_PERMIT does **not** close the dump: the dump is fed from the loop and earths the output only when the loop opens. After a firmware stop the output decays through the bleeders, so a hand still goes in only after the loop is opened and the grounding stick is used.

**Earthing.**

- Chamber, cage frame and every panel, stand, oil tank, turbo and the controller return are all bonded to **one earth point**: a single star-point stud on the tank.
- The star point takes metering EARTH, the dump contact, the HV cable shield and mains PE. It does **not** take the multiplier's COM or the T1 core.
- COM reaches earth only through the metering shunt (100 Ω with its gas-discharge tube). A second path from COM to earth would bypass the shunt and blind I_MON, and with it the 28 mA trip.
- The T1 transformer core sits on G10 and is **never earthed**.
- The chamber is the anode. A failed earth bond would leave it floating at up to the supply voltage through the plasma, so check the bond with a meter before each session.

**Clearances in the CAD:**

- The HV terminal sits more than 100 mm in air from anything earthed. This is a CAD test.
- The tank bushing has 280 mm of creepage, against a 250 mm floor in the test (about 7 mm/kV at 40 kV; 5.8 mm/kV at the 48 kV trip). This is also a CAD test.
- The stalk runs in an alumina sleeve to the grid, and the grid stays more than 20 mm from the chamber wall. This is a CAD test.

**Oil.**

- The multiplier is oil-immersed in an aluminium tank inside the cage, sized to the board layout in `cad/boards.md` (215 mm deep, about 39 L of Diala S4 ZX-I, a mineral transformer oil).
- An oil-temperature switch (KSD301, opens at 60 °C) is in the loop. It is clamped to the **outside face of the tank wall, below the oil line**; its leads never enter the tank.
- Every HV item in the tank stands **at least 60 mm up on G10 or PTFE standoffs** (1 mm/kV of creepage).
- The dump push rod runs at least 60 mm in oil.
- The HV cable end and the cut end of its shield sit **at least 50 mm below the oil surface**.
- The LV primary feedthrough (two studs, 30 A or more) and the 4-pin sense feedthrough (MON_HV, MON_I, EARTH, SHIELD, from J_OUT on the metering board to J_MON on the inverter) pass the tank wall at the T1 end (`cad/boards.md` s.5).
- The tank sits in a steel spill tray that holds more than the oil. Fill it outdoors, and let it stand a day before HV so air bubbles leave.
- **Leak test the welded tank dry, not with water** (water spoils transformer oil): chalk wash on the outside of the seams, kerosene on the inside, and look for dark spots after a few hours; or use dye penetrant. Clean the kerosene out before filling. That is ordinary shop practice; a judgement.
- The HV cable passes the bushing bore sealed with a degassed silicone potting compound (Sylgard 184 class), not a bead of building silicone, which traps air.

**Mains.** A supply on an existing household socket is ordinary use of a plug-in appliance. A new dedicated circuit or a hard-wired supply is an electrical installation and needs a permit [26]. See s.8.4.

**Features that copy what Class II rules require for licensed facilities [24] s.15** (adopted here whether or not a licence is needed):

- a key switch so only the operator can run it (s.15(12))
- E-stops at the cage door (controller lid) and at the operator position (s.15(8), (9))
- a readily visible HV-ON beacon at the cage door (s.15(5))
- a continuous audible warning before HV ramps, long enough to reach an E-stop (s.15(7))

---

## 6. Deuterium

### 6.1 Gas hazard

Deuterium is a flammable gas, TDG class 2.1 [25].

- **Supply.** A small lecture bottle (Sigma-Aldrich 361860 class, sold in 10, 25 and 45 L gas volumes) feeds the chamber. The gas train, in order:
  1. bottle valve;
  2. a lecture-bottle regulator with a low delivery range (0-15 or 0-30 psig), set to about 2 psig;
  3. a **relief valve cracking at about 5 psig** on the regulator outlet, its outlet piped outdoors with the pump exhaust, so a failed regulator cannot push bottle pressure at the viewport;
  4. a **flow-limiting orifice** (about 0.1 mm), so even a wide-open valve train passes only a few sccm;
  5. the **proportional solenoid valve** that firmware drives (D2_VALVE, 12 V PWM), closed when unpowered;
  6. the **manual all-metal leak valve**, set by hand as a ceiling on what the solenoid can pass.
  A trip closes the solenoid; the manual valve and the orifice bound the flow even if it sticks open.
- **Gas use, DERIVED.** At 10 mTorr with the turbo unthrottled (about 50 L/s at the chamber), the feed is Q = 0.01 Torr × 50 L/s = 0.5 Torr·L/s, about 40 sccm or **2.4 L/h** of gas at atmosphere. A manual gate valve between the reducer and the turbo throttles the pumping speed to about 5 L/s, which cuts that to about **0.24 L/h**. A 10 L bottle then lasts about 40 h of running instead of 4 h. Even 285 h unthrottled is about 680 L, about 120 g of D2 (1 L is about 0.18 g); throttled it is about 12 g.
- **Leak check.** Check every gas joint with a handheld hydrogen tracer detector when the line is first filled and after any change. Use it near the bottle during runs.
- **Between runs.** Close the bottle valve. Store the bottle upright and strapped, away from the HV tank and heat.
- **Exhaust.** The rough pump's exhaust goes outdoors through a hose, together with the relief valve outlet. A manual valve on the KF foreline lets the turbo be isolated from the rough pump when stopping. D2 and the trace tritium (s.6.3) leave by that route.
- **Ventilation.** Keep the garage ventilated while gas is connected. No open flame near the bottle or the exhaust.

### 6.2 Rules on having and moving D2

- **Possession.** Deuterium is a "nuclear substance" under the NSCA [20] s.2. Possessing it is exempt from licensing if the quantity is **less than 10 kg in any calendar year** [23] s.5(1)(d). A 10 L lecture bottle holds under 2 g, and the most this device can use in a year is about 120 g (s.6.1).
- **Import.** Importing deuterium at a D:H ratio above 1:5,000, **200 kg or less per shipment**, not for a reactor, is exempt from the import licence [28] s.4(1)(e.1). Export is not exempted, so do not send D2 abroad.
- **Transport.**
  - In the TDG Schedule 1 row for UN1957 DEUTERIUM, COMPRESSED, the column for passenger-carrying road vehicles reads **"Forbidden"** [25].
  - **Do not carry the bottle in a car.** Have the supplier deliver it, or use a non-passenger vehicle under the conditions of s.1.16.
  - The text of special provision 38 was not checked.

### 6.3 Tritium from D-D

About half of all D-D reactions make one tritium atom [4].

**DERIVED.** The two branches are about equal [4], so tritium atoms are made at about the neutron rate. λ = ln 2 / 12.32 y = 1.78e-9 /s [29]. One amateur report gives about 25,000 T atoms/s [6].

| Running time | At 25,000 T/s [6] | At the 1e6 n/s design case |
|---|---|---|
| 1 hour | about 0.16 Bq | about 6.4 Bq |
| 100 hours | about 16 Bq | about 640 Bq |

The exemption quantity for H-3 is **1e9 Bq** [23] Schedule 1, six to eight orders of magnitude higher. The tritium leaves in the pump exhaust. No action is needed beyond venting outdoors. **No tritium is ever bought or loaded.**

---

## 7. Vacuum and implosion

- **The chamber.** The 6 in. cross has a 2.1 mm wall, 4 in. tube and 20 mm flanges, and is strong under one atmosphere. **The viewport is the weak point.**
- **Pressure limits** [15]:
  - Viewports are rated to a maximum **15 psi** differential, and the rating is **direction-dependent**.
  - Vacuum systems are "not intended for internal pressurization".
  - The page also warns about a "runaway gas back-fill".
- **Rules:**
  - **Never let the chamber go above atmospheric.** D2 enters only through the gas train in s.6.1: a regulator set to about 2 psig, a relief valve at about 5 psig, an orifice and the leak valve. Even the relief setting is well under the viewport's 15 psi rating. Venting is to air through a valve, never from a gas bottle.
  - Never fit a viewport that shows scratches, pits, nicks or chips [15].
  - Keep thermal changes on the viewport under **10 °C per minute** [15]. Do not aim a heat gun at it.
  - The leaded-glass shield and the camera hood cover the viewport and catch fragments if it fails.
  - The turbo must be stopped and vented the way its manual says. A turbo rotor seizing in air is a separate hazard, so the turbo is bolted to the reducer with all its bolts and nothing is sheet-metal-mounted.

---

## 8. Canadian rules: what applies and what the builder must do

This section is a plain reading of the texts, not legal advice. Where the reading is uncertain, it says so.

### 8.1 Federal: NSCA and the Class II question

The texts:

- **Fusion is nuclear energy.** The NSCA defines nuclear energy as "any form of energy released in the course of nuclear fission or nuclear fusion" [20] s.2.
- **A licence is required.** No person shall, except under a licence, "possess, transfer, import, export, use or abandon ... prescribed equipment", "produce or service prescribed equipment", or "construct, operate" a nuclear facility [20] s.26.
- **Class II prescribed equipment** includes "a particle accelerator that is capable of producing nuclear energy and has a beam energy of less than 50 MeV for beams of particles with a mass equal to or less than 4 atomic mass units" [24] s.1(d). A facility that includes Class II prescribed equipment is a Class II nuclear facility [24] s.1.
- **Both are prescribed** under the general regulations [30] s.19(c) and s.20(c). Those regulations also hold the general exemption provisions (s.10 and s.11).
- **CNSC's own page** says particle accelerators "can be categorized as either Class IB or Class II facilities" [31]. REGDOC-1.4.1 is the licence guide for Class II facilities, including neutron generators [32].

**Reading:**

- A D-D fusor accelerates deuterium ions (2 amu) at well under 50 MeV and produces fusion energy. On the plain text it fits Class II prescribed equipment (d).
- If so, building it ("produce") and running it ("use", "operate") need a licence unless an exemption applies.
- No CNSC statement about hobby or amateur fusors was found. The search terms were: CNSC fusor hobby neutron licence; CNSC fusor; Canadian Nuclear Safety Commission inertial electrostatic confinement amateur.
- **The vacuum chamber, pumps and gauges on their own are not prescribed equipment.** The question arises once the HV supply, cathode and D2 are put together.

**The room-interlock relief** in SOR/2000-205 s.15(14) is evidence of how CNSC frames low-output accelerators:

- If a licensed particle accelerator's dose rate at 30 cm is ≤ 200 µSv/h in a locked room, or ≤ 25 µSv/h anywhere, some room interlock rules are relaxed.
- **DERIVED**, at 30 cm from the arm tube (about 0.35 m from the centre), in the design case:
  - neutrons about 97 µSv/h at 1e6 n/s
  - X-rays through the steel at most about 157 µGy/h at 40 kV, and 6.6 mGy/h at 50 kV
  - so the bound at 40 kV is about **254 µSv/h, above the 200 µSv/h figure**, and at 50 kV far above it. Only measured rates, a lower electron fraction or the lead wrap bring it under.
- At a typical amateur 1e5 n/s with 10 % wall electrons at 40 kV, the total is about 26 µSv/h.
- These are figures for the CNSC letter, not a claim of exemption.

### 8.2 Dose limits used in this design

From the Radiation Protection Regulations [22]:

- **People who are not nuclear energy workers** (s.13): 1 mSv per calendar year effective dose.
- **Equivalent dose** for the same people (s.14): lens of the eye 15 mSv, skin 50 mSv, hands and feet 50 mSv.
- **Nuclear energy workers** (s.13): 50 mSv/y and 100 mSv over five years; 4 mSv for a pregnant worker for the rest of the pregnancy.

The builder is **not** a nuclear energy worker. **This design budgets the builder and everyone else at 1 mSv/y.**

### 8.3 Other federal acts

- **Radiation Emitting Devices Act** [33]:
  - It controls the **sale, lease and import** of radiation-emitting devices (s.4), not home construction.
  - It does not apply to a device "designed primarily for the production of nuclear energy" within the NSCA (s.3).
  - Reading: it does not cover building this fusor.
- **Nuclear Non-proliferation Import and Export Control Regulations** [28]: sealed-tube neutron generators of **3e9 n/s or more** are controlled equipment (Schedule B.2.7.1). This open-vacuum fusor at ≤1e6 n/s is well below that.

### 8.4 Provincial rules in general terms (BC worked through, two others for comparison)

- **Occupational rules (WorkSafeBC OHS Regulation Part 7)** [34]:
  - The radiation division applies to all ionizing radiation sources, **including those governed by the NSCA** (s.7.18(1)).
  - Worker limits are 20 mSv/y effective, 4 mSv for a pregnant worker, and ALARA (s.7.19). The action level is 1 mSv/y (s.7.17).
  - X-ray equipment must meet Health Canada Safety Codes, including Safety Code 27 and Safety Code 32 (s.7.23).
  - **Reading:** this binds employers and workers. A private hobby with no workers is probably outside it. If anyone is ever paid to help, or the work becomes a business, it applies in full. This design adopts the stricter 1 mSv/y public limit anyway.
- **X-ray registration:** **no BC registration rule for non-medical X-ray sources was found** (Part 7 has no registration text).
- **Electrical (Technical Safety BC)** [26]:
  - A homeowner permit "is often required for electrical installations or alterations", including "connecting permanently-installed electrical equipment".
  - Owners in a strata, a duplex or a home business cannot get homeowner permits and must hire a licensed contractor.
  - **Reading:** plugging the supply into an existing socket needs no permit. A new 240 V or dedicated circuit for the lab does. The text of the BC Electrical Safety Regulation itself was not read.
- **Other provinces, for comparison:**
  - **Ontario** Reg. 861 covers any workplace X-ray source that can give more than 1.0 µGy/h at an accessible point, requires the employer to register it, and does not apply to sources licensable under the NSCA [27].
  - **Alberta** requires employers to register radiation equipment, including particle accelerators [35].
  - Both are workplace rules. A builder in another province should look up that province's rules the same way.

### 8.5 What the builder must do, in order

1. **Before buying the HV supply, cathode or D2:** write to CNSC asking whether this device needs a licence. Give CNSC:
   - the description: D-D IEC fusor, 40 kV nominal, a hardware trip at 44 kV (48 kV at most after added shielding), ≤20 mA, ≤1e6 n/s design
   - the private garage use, with no workers and no sale
   - this file's dose figures
   - and ask whether it is Class II prescribed equipment, and if so whether an exemption applies or what licence is required

   Keep the reply. **Do not assemble or run it as a fusor until CNSC has answered.** A draft is in s.8.6.
2. If CNSC says a licence is needed, follow REGDOC-1.4.1 [32] or stop at the vacuum and plasma stages without deuterium. A glow-discharge "demo" in air at low current is still an X-ray source, so the shielding and survey rules still apply.
3. Buy D2 under 10 kg per year (this device uses at most about 120 g), delivered, not carried in a car (s.6.2).
4. Get an electrical permit if any new circuit is added (s.8.4).
5. Keep every person, the builder included, under **1 mSv/y**. Keep a run log and stop at 80 % of the budget (s.4).
6. Survey before the first deuterium run and after any change to the chamber, shielding or voltage (s.9).

### 8.6 Draft enquiry to CNSC

The person sends this; it is not sent by any agent.

> Subject: Licensing question: small deuterium IEC fusor for private, non-commercial use
>
> I plan to build a small inertial electrostatic confinement (IEC) fusor for private study. It would be a 6 in. stainless vacuum chamber with a cathode at nominally -40 kV, held below -44 kV by a hardware trip (at most -48 kV after added shielding), 20 mA maximum, using between about 12 g and at most 120 g of deuterium gas a year. The expected neutron output is 1e4 to 1e6 n/s (2.45 MeV), and the X-ray end-point is 40-50 keV. Shielding, an interlocked earthed cage and a radiation survey keep any person below 1 mSv per year; the estimated dose rates are attached. There are no workers, no sale, and no tritium.
>
> Could you confirm whether this device is Class II prescribed equipment under the Class II Nuclear Facilities and Prescribed Equipment Regulations, s.1(d), and whether building or operating it requires a licence under s.26 of the NSCA, or whether an exemption applies? If a licence is required, which licence type and guidance apply?

---

## 9. Survey and commissioning plan

1. **Instruments.**
   - An X-ray survey meter that reads down to 30 keV: an ion chamber or energy-compensated GM. A bare GM tube under-reads low energies; that is a judgement.
   - A neutron counter (the He-3 board) and bubble detectors.
   - An electronic personal dosimeter on the operator.
2. **Without deuterium** (air or residual gas at the same current; this makes X-rays but no neutrons):
   - Ramp 10, 20, 30, 40 kV at 5 mA, then at 10 and 20 mA.
   - At each step, read the meter at the viewport shield, the feedthrough collar, the turbo band, the -Y blank, every cage panel and the operator position.
   - Hold each step until the reading is steady.
   - Also read above the feedthrough collar at the height of the ceiling, at the 3 m line all round, and in every occupied space within 5 m: the room above, the rooms beside, and outside the garage wall nearest the chamber.
3. **Pass marks** (our choice), at the voltage and current to be run:
   - **cage panels and arm shields:** no reading above twice the steel-wall figure of s.3.4 for that voltage (at 0.45 m and 40 kV, 20 mA: 190 µGy/h). A higher reading means an unshielded path: an insulator, a window or a gap.
   - **operator line (3 m):** X-rays at most 1 µGy/h, the target of [27], and X-rays plus neutrons at most 3.5 µSv/h, the figure the 285 h budget assumes. The measured total sets the year's hours (s.4).
   - **occupied neighbouring spaces:** at most 0.5 µSv/h total. Nobody is in the room above during runs whatever this reads.
   - **neutrons:** the He-3 rate and the bubble detectors agree within a factor of 2, and the measured n/s is at most 1e6. Above that, add HDPE or water on the operator side (s.4) and resurvey.
4. **If a pass mark is missed:** add lead (1.6 mm sheet), find the leak (usually an unshielded insulator or window), and resurvey.
5. **With deuterium:**
   - Repeat the steps.
   - Calibrate the neutron counter against the bubble detectors.
   - Check the runtime budget with the measured n/s.
6. **Records.** Record date, kV, mA, pressure, readings and hours in the run log and keep it.

---

## 10. Operating rules (one page, for the wall)

1. Key in, cage shut, everyone behind the 3 m line, nobody upstairs, warning sounded, beacon on: only then ramp HV, from the wired USB station.
2. The hardware trip stays at 44 kV until the lead wrap is on and the survey is redone. Never set it above 48 kV.
3. Nobody looks through the viewport; use the camera.
4. HV off: key out (this closes the dump), wait 60 seconds by the clock and see the beacon go out, open the cage, ground everything with the stick, then touch. A dark beacon, 0 kV or "reading invalid" does not mean it is dead; only the stick makes it safe.
5. Bottle closed between runs. Exhaust and relief go outdoors. Never pressurise the chamber. Leak-check new gas joints with the hydrogen detector.
6. Log every run's hours, kV, n/s and operator-line reading. Stop for the year at 800 µSv.
7. No lead-glass shield on the viewport, no HV.

---

## References

Every source was opened on 2026-12-14. Federal statute text was read from the official Justice Canada XML mirror (github.com/justicecanada/laws-lois-xml); the cited URLs are the official pages. fusor.net threads were read through the Wayback Machine at the URLs given.

1. UWFDM-1278, University of Wisconsin IEC report. https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1278.pdf
2. UWFDM-1392. https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1392.pdf
3. University of Wisconsin PhD dissertation (2018), IEC neutron source. https://asset.library.wisc.edu/1711.dl/LBXKEW6AQMUS58H/R/file-e8048.pdf
4. Fusor paper (student project). https://charliea0.github.io/assets/fusor_paper.pdf
5. fusor.net thread p=78764 (archived). http://web.archive.org/web/20210116084650/https://fusor.net/board/viewtopic.php?p=78764
6. fusor.net old-board message 326 (archived). http://web.archive.org/web/20160413223852/http://www.fusor.net/old-boards/songs.com/msgs/msg-326.html
7. fusor.net thread p=81404 (archived). http://web.archive.org/web/20190824032429/http://www.fusor.net/board/viewtopic.php?p=81404
8. Houghton College BS thesis, "Construction and Characterization of a Farnsworth-Hirsch Fusor", Table 4-1, Fig. 4.4. https://dspace.houghton.edu/bitstreams/78f0a4ff-cee0-486a-af1a-06fd3e9c0cb3/download
9. arXiv:1607.01389, X-ray hazard from high-voltage vacuum devices. https://arxiv.org/pdf/1607.01389
10. NIST X-Ray Mass Attenuation Coefficients, iron (Z = 26). https://physics.nist.gov/PhysRefData/XrayMassCoef/ElemTab/z26.html
11. NIST, lead (Z = 82). https://physics.nist.gov/PhysRefData/XrayMassCoef/ElemTab/z82.html
12. NIST, glass, Pyrex. https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/pyrex.html
13. NIST, glass, lead. https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/glass.html
14. Accu-Glass Products, Lead Glass Viewport series ("2mm Lead Equivalence", LGS-150-275 for 2.75 CF) and the 6.0 CF shield page ("rated with a 2mm lead-shielding equivalence", "Air-Service Only"). https://www.accuglassproducts.com/vacuum-viewports/lead-glass-viewport and https://www.accuglassproducts.com/leaded-glass-shield-60-cf-flange
15. Accu-Glass Products, Vacuum Viewport Safety Information. https://www.accuglassproducts.com/vacuum-viewports/safety-information
16. SAND2009-1144, Impact of switching to the ICRP-74 neutron flux-to-dose conversion factors, Appendix G. https://www.osti.gov/servlets/purl/983697
17. US Patent 6580940B2, X-ray efficiency 9×10⁻¹⁰·Z·V. https://patents.google.com/patent/US6580940B2/en
18. NIST, air (dry, near sea level). https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/air.html
19. NIST, aluminium (Z = 13), µ/ρ 0.5685 cm²/g at 40 keV. https://physics.nist.gov/PhysRefData/XrayMassCoef/ElemTab/z13.html
20. Nuclear Safety and Control Act, S.C. 1997, c. 9, ss.2, 26. https://laws-lois.justice.gc.ca/eng/acts/N-28.3/
21. DOE-HDBK-1092-2013, DOE Handbook: Electrical Safety, ss.13.3.3.3, 13.5.1.1, 13.5.1.2.1, 13.5.1.2.4. https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1092-2013.pdf
22. Radiation Protection Regulations, SOR/2000-203, ss.13, 14. https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-203/
23. Nuclear Substances and Radiation Devices Regulations, SOR/2000-207, s.5(1)(d), Schedule 1. https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-207/
24. Class II Nuclear Facilities and Prescribed Equipment Regulations, SOR/2000-205, ss.1, 15. https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-205/
25. Transportation of Dangerous Goods Regulations, SOR/2001-286, Schedule 1 (UN1957), s.1.16. https://laws-lois.justice.gc.ca/eng/regulations/SOR-2001-286/
26. Technical Safety BC, Homeowner Electrical Permits. https://www.technicalsafetybc.ca/apply-for/permits/homeowner-permits/electrical
27. Ontario R.R.O. 1990, Reg. 861, X-Ray Safety, ss.1-3. https://www.ontario.ca/laws/regulation/900861
28. Nuclear Non-proliferation Import and Export Control Regulations, SOR/2000-210, s.4(1)(e.1), Schedule A.1.3, B.2.7.1. https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-210/
29. NNDC NuDat 3, H-3 decay data (half-life 12.32 y). https://www.nndc.bnl.gov/nudat3/decaysearchdirect.jsp?nuc=3H&unc=NDS
30. General Nuclear Safety and Control Regulations, SOR/2000-202, ss.10, 11, 19(c), 20(c). https://laws-lois.justice.gc.ca/eng/regulations/SOR-2000-202/
31. CNSC, Particle accelerator facilities. https://cnsc-ccsn.gc.ca/eng/nuclear-substances/particle-accelerator-facilities
32. CNSC REGDOC-1.4.1, Class II Nuclear Facilities and Prescribed Equipment licence guide. https://cnsc-ccsn.gc.ca/eng/acts-and-regulations/regulatory-documents/published/html/regdoc1-4-1
33. Radiation Emitting Devices Act, R.S.C. 1985, c. R-1, ss.2-4. https://laws-lois.justice.gc.ca/eng/acts/R-1/
34. WorkSafeBC, OHS Regulation Part 7, Division 3 (Radiation), ss.7.17-7.19, 7.23. https://www.worksafebc.com/en/law-policy/occupational-health-safety/searchable-ohs-regulation/ohs-regulation/part-07-noise-vibration-radiation-and-temperature
35. Government of Alberta, Register radiation equipment. https://www.alberta.ca/register-radiation-equipment

**Not found** (each was searched for):

- a CNSC statement on amateur fusors
- an ICRP h*(10) value read directly at 2.5 MeV (the 416 pSv·cm² figure is interpolated)
- NIST data for soda-lime glass
- the kVp at which the leaded glass's 2 mm Pb equivalence is rated
- a BC registration rule for non-medical X-ray sources
- the text of the BC Electrical Safety Regulation
- TDG special provision 38
- NFPA 70E capacitor thresholds
