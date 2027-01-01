# Fusor F1: build and commissioning guide

The order to build, test and first run the garage D-D fusor in `safety.md`, `cad/`, `pcb/` and `sw/`. A step starts only when the step before it has passed, and every pass mark is written in the run log with the date, the readings and who checked it. A missed pass mark sends you back to fix and repeat that step, never forward.

Where a pass mark comes from `safety.md` (or `sw/SAFETY-LOGIC.md`, `pcb/HV-DESIGN.md`), the section is named. Where it is our own judgement, it says **judgement**. Costs and the two totals are in s.10 and in the TOTAL rows of `BOM.csv`.

D-D only. **No tritium is ever bought or loaded** (`safety.md` s.6.3).

---

## 0. Before anything is bought or built

| Gate | Pass mark | Source |
|---|---|---|
| CNSC | A written CNSC answer to the enquiry in `safety.md` s.8.6 is on file. **No HV supply parts, cathode or D2 are bought, and nothing is assembled as a fusor, before it arrives.** If CNSC says a licence is needed, follow REGDOC-1.4.1 or stop at step 3 (no plasma). | `safety.md` s.8.5 items 1-2 |
| Electrical | The supply runs from an existing socket. Any new circuit or hard-wired supply has an electrical permit first. | `safety.md` s.5 (Mains), s.8.5 item 4 |
| Place | The 3 m radiation line can be marked on the floor all round the chamber, nobody can be in the room above during runs, and the pump exhaust and relief line can reach outdoors. | `safety.md` s.4, s.6.1 |
| Instruments | The X-ray survey meter (reads down to 30 keV), personal dosimeter, He-3 counter and bubble detectors are in hand before step 5. | `safety.md` s.9 item 1 |

Step 1 (vacuum only, no cathode, no HV) can go ahead while the CNSC answer is awaited: an empty vacuum chamber is not a fusor. **Decided:** that reading of s.8.5 lets vacuum work start early, and the gate stays in front of every HV, cathode and D2 purchase.

---

## 1. Vacuum

**Build** (parts and positions: `cad/`, `BOM.csv` vacuum rows):

1. Inspect the 2.75 CF viewport under a bright light. Reject it if it has any scratch, pit, nick or chip (`safety.md` s.7).
2. Assemble the 6.00 CF cross on its stand with new copper gaskets. Torque CF bolts in a star pattern until the flange faces meet evenly.
3. Fit the arms (`cad/` names):
   - +X viewport;
   - -X gauge tee with the two KF16 adapters;
   - +Y leak valve, blanked until step 4;
   - -Y 6.00 CF blank;
   - +Z feedthrough, blanked with a 2.75 CF blank until step 5;
   - -Z the 6.00 to 4.50 reducer, the DN63CF gate valve, then the turbo.
4. **Bolt the turbo with all its bolts**; nothing that holds it is sheet metal (`safety.md` s.7).
5. KF foreline from the turbo, through the KF25 isolation valve, to the rough pump. Run the rough-pump exhaust hose outdoors (`safety.md` s.6.1).
6. Fit the Pirani (VAC_P1) and capacitance gauge (VAC_P2) on the tee.
7. **Pump relay, in its own closed box at the pump.** No mains goes to the controller board: its `PUMP_ON` output (J_PUMP) only drives a 24 V coil (`INTERFACES.md`; `pcb/README.md`, controller outputs).
   - Relay: TE T92S7D22-24, as `pcb/controller/README.md` chooses it. It has two normally open 30 A contacts and a 24 V DC coil of 350 Ω (about 70 mA; it pulls in at 18 V), and its datasheet rates it 1 HP at 120 V AC. J_PUMP gives at most **0.4 A**, so any substitute needs a 24 V DC coil under 0.4 A and contacts with a **motor** rating of at least 1/2 HP at 120 V AC, not below the pump's nameplate current. A plain resistive amp rating is not enough.
   - Its terminals are bare quick-connect tabs: use fully insulated female quick-connects on the mains side, and put both contacts in series in the hot wire, so a welded contact alone cannot keep the pump running.
   - Mains side: a cord and plug in, a socket out, so the pump's own cord is not cut. The contact switches the hot wire only. Neutral and earth go straight through, and a metal box is bonded to that earth.
   - The coil pair enters through its own gland, with a barrier or a fixed gap between it and the mains wiring, and strain relief on every cable.
   - Work on the box only with its plug pulled out, and close its cover before plugging it in.
   - **Decided:** a box with a plug and a socket, so the pump stays a plug-in appliance on an existing socket (`safety.md` s.5, Mains).

**Test:**

1. Pump relay box, before the pump is plugged into it. Unplugged from the wall, check with a meter: no continuity from either coil wire to hot, neutral or earth; the box and the socket's earth pin both read through to the plug's earth pin; hot is open with the coil off and reads through with 24 V on the coil; the coil draws 60-80 mA. Close the cover. Then run the pump from it with the KF25 isolation valve closed: `pump on` and `pump off` switch it, and pulling the coil cable stops it. Until the controller is built, use a 24 V bench supply on the coil.
2. Rough down with the turbo off. Then start the turbo per its manual, and pump overnight. Close the KF25 isolation valve before the rough pump is ever switched off.
3. Gauge check (`sw/SAFETY-LOGIC.md` s.10 item 4): both gauges against their data sheets at atmosphere, at rough vacuum and at base.
4. Rate of rise: close the gate valve with the turbo running and watch VAC_P2 for 10 minutes.
5. Vent through the vent valve only, never from a gas bottle, and never above atmospheric (`safety.md` s.7).

**Pass marks:**

| Check | Pass mark | Source |
|---|---|---|
| Viewport | No visible flaw | `safety.md` s.7 |
| Turbo mounting | Every bolt fitted and torqued | `safety.md` s.7 |
| Pump relay | Coil isolated from mains and earth; box earthed; the pump stops when the coil loses its 24 V | `INTERFACES.md`; the checks are a judgement |
| Base pressure after a night's pumping | VAC_P1 at the bottom of its range (≤ 1e-4 Torr) | judgement |
| Rate of rise, gate closed | ≤ 1 mTorr per minute on VAC_P2. With the ~4 L chamber that is about 7e-5 Torr·L/s of air, under 0.2 % of the D2 feed at 10 mTorr with the throttled turbo (`safety.md` s.6.1). | judgement |
| Gauges | Agree with their data sheets at the three points; each unplugged gauge reads as a fault | `sw/SAFETY-LOGIC.md` s.10 item 4 |
| Venting | Vent valve only; chamber never above atmospheric | `safety.md` s.7 |

If the rate of rise fails, find the leak by spraying isopropyl alcohol on one joint at a time and watching VAC_P1 jump. Remake that joint with a new gasket. **Judgement.**

---

## 2. HV supply into a dummy load

**Wait for the CNSC answer before this step** (s.0).

The supply is the home-built inverter and 3-stage Cockcroft-Walton in oil (`pcb/HV-DESIGN.md`). Every part of this step runs behind the interlock loop, with the cage shut, the key in and both E-stops wired, even on the bench (`pcb/HV-DESIGN.md` s.11, last line). The chamber is not connected.

**Dummy loads.** Both sit in an earthed steel pail of transformer oil inside the cage, on the end of the HV cable, so the cable and bushing are tested too:

- **L1, 10 MΩ** (10 × 1 MΩ Maxi-Mox in series): for the resonance search at a bus of 10 V or less, as `pcb/HV-DESIGN.md` s.11 step 2 asks. At about 12 kV it takes about 14 W.
- **L2, 100 MΩ** (10 × 10 MΩ Maxi-Mox in series): for the ramp to 40 kV and the trip test. At 44 kV it takes about 19 W, about 2 W and 4.4 kV per part.

**Decided:** use two loads, not one 10 MΩ load to full voltage. 10 MΩ at 44 kV dissipates about 194 W, far beyond the 2-5 W Maxi-Mox parts that can be bought, even in oil. The load is only there to calibrate the meter and prove the trips. The supply's current capability is proven later on the plasma (step 5), behind the ballast.

**Build:**

1. Leak-test the welded oil tank dry, with chalk wash outside the seams and kerosene inside. Look for dark spots after a few hours. Clean out the kerosene. **Never water.** (`safety.md` s.5, Oil.)
2. Set the tank in the steel spill tray, which must hold more than 110 % of the oil.
3. Measure each of the six bleeder boards before it goes on its capacitor: put 48 V across the board in series with a DMM on its DC volts range (10 MΩ input). 1 GΩ reads 0.475 V; pass is 0.45-0.50 V. An open bleeder leaves a charged capacitor inside the tank that HV_MON does not show and the stick may not reach. Then fit the boards in the tank to `cad/boards.md`:
   - every HV item stands at least 60 mm up on G10 or PTFE standoffs (1 mm/kV of creepage);
   - the T1 core sits on G10 and is never earthed;
   - the dump push rod runs at least 60 mm in oil;
   - the LV primary feedthrough (two studs, 30 A or more) and the 4-pin sense feedthrough (MON_HV, MON_I, EARTH, SHIELD, from J_OUT on the metering board to J_MON on the inverter) go through the wall at the T1 end;
   - the KSD301 oil-temperature switch is clamped to the outside face of the wall, below the oil line. Its leads never enter the tank.
4. Fill the oil outdoors to 215 mm (about 38.7 L; three 20 L drums, the third for the top-up after degassing, an oil test sample and spills). Pot the HV cable through the bushing with Sylgard 184. The cable end and the cut end of its shield must sit at least 50 mm below the oil surface.
5. Let it stand a full day before any HV, so the bubbles leave (`safety.md` s.5).
6. Earthing: bond the chamber, cage frame and every panel, the stand, oil tank, turbo and controller return to the **one star-point stud** on the tank (`safety.md` s.5; `pcb/HV-DESIGN.md` s.6). The stud takes metering EARTH, the dump contact, the HV cable shield and mains PE. It does not take the multiplier's COM, which reaches earth only through the 100 Ω metering shunt and its gas-discharge tube; a second COM-to-earth path would blind I_MON. Check with the meter that COM and the T1 core read open to the stud with the shunt lifted. Then refit the metering EARTH lead only, with the J_OUT cable still off, and check that COM reads 95 to 105 Ω to the stud. Then refit the J_OUT cable and check it again. No HV until both readings are right.

**Every time the cage is opened, from here to the end of this document:**

1. HV off, setpoint to 0, key out. The dump closes.
2. Wait 60 seconds by the clock. Do not go by the beacon: it is dark whenever the controller is unplugged or off.
3. Open the cage. Touch the stick to the HV cable end and the tank bushing (from step 5, the stalk terminal too), and **leave it hooked on** while anything is touched or changed.
4. Take the stick off last, then shut the cage.

**What drives the inverter in each test:**

- **Items 1-4 and 6: bench sources**, with the controller's J_HV cable unplugged from the inverter's J_CTRL. The enable is 12 V through 1 kΩ (about 10 mA) into pin 11, returned from pin 12; never without the resistor. The setpoint (pin 7) and the current limit (pin 8) are PWM inputs, so each needs a 0-5 V, 1 kHz pulse source, returned to pin 1. V_SP is the duty × 2.5 V, so 80 % asks for 40 kV. I_SP is the duty × 2.0 V: hold it at 10 % (2 mA). An unplugged pin 8 means 0 mA, and the supply then makes no voltage at all.
- **Items 5, 7 and 8, and step 3 items 6 and 9: the normal firmware.** It refuses `start` without good gauges, the pressure at its setpoint and GM pulses, so have the step 1 chamber pumped, the manual leak valve and D2_VALVE fitted on it with room air (**not D2**) at the inlet, and the GM monitor running. The HV cable stays on the dummy load. Never fake a gauge or the vacuum-OK switch to get past a refusal.
- In every item that makes HV, the interlock loop, K1 and the dump are in circuit, so opening the door removes the 48 V and earths the output.
- Bench gear (current-limited supplies, a two-channel pulse generator, a DMM and an oscilloscope) is assumed to be on hand; it is not in `BOM.csv`.

**Test, in this order** (`pcb/HV-DESIGN.md` s.11, steps 1-4):

1. **Inverter alone** on a current-limited 48 V bench supply with a dummy primary load. Check the SG3525A dead time and the FET gate waveforms.
2. **Trip comparators, with the primary leads off J_PRI and the divider cable off J_MON.** The trip latch is held clear whenever the enable is low, so a trip can only be seen with the enable on:
   - 48 V on, V_SP at 0 V, enable on;
   - **HV_MON OVP:** feed a negative bench source through 150 kΩ into J_MON pin 1 (MON_HV), returned to pin 3 (EARTH). Raise it slowly from zero to about -2.2 V. It must latch at **2.159 ± 0.01 V** on HV_MON (44.0 kV true; HV_MON reads 2 % low);
   - turn the enable off: FAULT_n must go high again (`sw/SAFETY-LOGIC.md` s.10 item 10). Set the source back to zero;
   - **over-current:** enable on again, then raise a positive source on J_MON pin 2 (MON_I). It must latch at 2.80 V on I_MON.
3. **Setpoint polarity, before the transformer is connected:** 10 % PWM on HV_SETPOINT must give 0.25 V at V_SP, not 2.25 V. Check I_LIMIT the same way (`sw/SAFETY-LOGIC.md` s.10 item 9).
4. **Resonance:** take off the item 2 sources and refit the primary leads and the divider cable. Transformer in oil, CW, load L1, with the bus capped at 10 V by the jumper on Vc. Find the resonance, then set the bridge frequency just below it (`pcb/HV-DESIGN.md` s.11 step 2).
5. **Calibrate HV_MON:** open the cage as above, stick on. Take off the bench sources, refit J_HV, take the jumper off Vc, and change to load L2, with the 1000:1 HV probe across it into a DMM. Stick off, cage shut. Ask for 5 kV first and check that HV_MON follows the probe. Then raise the setpoint through 10, 20, 30 and 36 kV and read HV_MON against the probe at each step. **Decided:** the probe tops out at 36 kV, 90 % of its 40 kV rating, so it is never at its limit; 40 kV is read on HV_MON alone, through the factor. Store the factor as `HV_MON_CAL_PERMILLE` in `sw/firmware/main/hal_pins.h` (probe kV ÷ (DMM volts on HV_MON, J_CTRL pin 3, × 20) × 1000, not the displayed kV, which already has the stored factor in it; about 1020 as designed; the build refuses anything outside 1000-1025. The hardware latch reads HV_MON raw and trips at 43.2 kV times the factor, so a larger error means fixing the divider or R_OVP, not the factor, and then repeating item 2). It corrects both the reading and the setpoint. **Decided:** take the factor from the 20 and 30 kV points, where the probe is at its best, ±2 % (±4 % at 40 kV, on its seller's page, `BOM.csv`). If it falls outside 1000-1025, check the HV_MON chain by injection (item 2) before changing a part, because the probe alone can be that far out. Rebuild, flash, and repeat the 36 kV point (`pcb/HV-DESIGN.md` s.6; `sw/SAFETY-LOGIC.md` s.10 item 5).
6. **Real over-voltage trips, hardware latches alone.** No firmware build can drive the output to 43 or 44 kV: the setpoint cap is 40 kV, no command asks for more than 42 kV, and there is no build with the OV trip off (`sw/SAFETY-LOGIC.md` s.10 item 11). So:
   - open the cage as above, stick on. Take the probe off (it is rated to 40 kV), unplug J_HV from the inverter and connect the bench sources. Stick off, cage shut;
   - with L2 only, raise V_SP slowly from 2.00 V (40 kV) until a latch trips. The **bus OVP** should latch first, at about 42.6-43.4 kV on the calibrated HV_MON reading; **pass is a latch between 42 and 44.5 kV**. If nothing has latched at 44.5 kV, turn the enable off and find out why;
   - read the trip point on a DMM at HV_MON through the stored factor, and note the no-load kV per bus volt. If it is above 1.38 kV/V, both voltages (bus trip and bus ceiling) must come down by f = 1.38 ÷ the measured value. Do not scale the resistors by f. In kΩ: R_BUSOVP (R53) = 169 × f − 11, and R_CEIL (R36) = 1 ÷ (0.2899 × f − 0.1466) (`pcb/HV-DESIGN.md` s.3). Round R53 down and R36 up, and repeat;
   - the HV_MON OVP is not reached here. Item 2 proved it by injection, before there was any HV; repeat item 2 if R_OVP, the divider or the HV_MON circuit is ever changed.
   **Decided** (this replaces a bench firmware build with its trip disabled: the firmware has no such build).
   Then the **firmware trip, with HV off**: set V_SP to 0, open the cage as above, unplug the 48 V supply from the wall, and leave the J_HV cable unplugged from the inverter. The controller's HV side normally runs from the inverter's 12 V, so feed J_HV from the bench: 12 V on pin 2 (current limit 100 mA), ground on pin 1, and the test voltage on HV_MON, pin 3. Link pin 11 to pin 12 to stand in for the inverter's enable opto, or the firmware faults on `en_readback` first. Keep the interlock loop closed, or the reading counts as invalid. Send `reset` with the test voltage at 0, then take it to 2.2 V within 5 seconds (held above 5 kV for 10 s with HV off, it trips `hv_stuck` instead). It must latch `overvolt` above 43 kV (2.11 V with the factor at 1020; `sw/SAFETY-LOGIC.md` s.10 item 11).
   **Put everything back before item 7,** stick on: take off every bench source and the pin 11-12 link, refit J_HV, check the primary leads and the divider cable, connect the probe across L2, plug the 48 V supply in. Stick off, cage shut. Ask for 5 kV first and check that HV_MON follows the probe.
7. **Arc test through the dump** (`pcb/HV-DESIGN.md` s.11 step 4): at 20 kV on L2, open the cage door a hand's width and **do not reach in**. The dump earths the cathode node and K1 drops.
   - Watch the output on the 1000:1 probe across L2, **not on HV_MON**. Opening the loop cuts the inverter's supply, so HV_MON then reads 0 and FAULT reads low whatever the output is doing (`INTERFACES.md`). The display must say "reading invalid", never 0 kV.
   - Close the door again. FAULT must clear once the inverter's 12 V is back, and HV must stay off until it is armed and started again.
8. **Discharge timing** (`sw/SAFETY-LOGIC.md` s.10 item 8). The two cases need different instruments:
   - **Loop opened** (dump working): on the probe across L2, from 36 kV or less. A DMM cannot follow a 90 µs dump; it must read below 1 kV within 1 second.
   - **Bleeders alone:** open the cage as above, stick on, then take L2 and the probe off the cable end and leave that end under the oil. Both are loads (100 MΩ and 1000 MΩ) and would make the bleeders look faster than they are. Raise to 20 kV, send `stop` and **leave the loop closed**: the dump stays open and the inverter's 12 V stays up, so HV_MON is valid. Log it from 20 kV to below 1 kV. A good set takes about 4 s (time constant 1.35 s: the 0.9 nF output column into its own 3 GΩ of bleeders and the 3 GΩ divider in parallel). **Pass is 5 s or less.** With one bleeder open it takes about 9 s. Do not judge by a time constant fitted to the first part of the fall: one open bleeder still reaches 1/e in 1.72 s. This checks the output column only; the other three bleeders are checked by the measurement in Build item 3. Then open the cage as above.

**This step never goes to -50 kV** (`pcb/HV-DESIGN.md` s.11 step 3 says the same): the trips sit at 43-44 kV and the feedthrough is rated 50 kV (`safety.md` s.3.5 item 5). The ramp stops at 40 kV (probe to 36 kV), then goes once into the bus OVP latch, driven from the bench with the controller unplugged; the HV_MON OVP is proved by injection with no transformer connected (item 2). The CW's no-load capability is not tested above the trips, because nothing in F1 needs it. If both HV_MON and I_MON fail together, the 35.2 V buck ceiling still caps the output at 48.6 kV with no load (`pcb/HV-DESIGN.md` s.3).

**Pass marks:**

| Check | Pass mark | Source |
|---|---|---|
| Oil tank | No dark spots after the chalk and kerosene test; the tray holds more than 110 % of the oil; HV items ≥ 60 mm up on G10/PTFE; cable end and shield cut ≥ 50 mm under the oil; KSD301 outside the wall; filled outdoors and stood one day | `safety.md` s.5 |
| Earth | Every bonded part reads ≤ 0.5 Ω to the star-point stud on a DMM after the leads are zeroed; COM and the T1 core read open to it with the shunt lifted | `safety.md` s.5 asks for a meter check; the figure is a judgement |
| Comparators | With the enable on, the latch trips at 2.159 ± 0.01 V on HV_MON and 2.80 V on I_MON; FAULT_n clears when the enable goes low | `pcb/HV-DESIGN.md` s.3; `sw/SAFETY-LOGIC.md` s.10 item 10 |
| Setpoint polarity | 0.25 V at V_SP for 10 % PWM | `sw/SAFETY-LOGIC.md` s.10 item 9 |
| HV_MON | Agrees with the probe within ±2 % at each step, 10-36 kV, after the stored factor; factor between 1000 and 1025 | judgement (the CRHV2512 string is ±1 %, the probe ±2 % from 20 to 30 kV and about ±3 % at 36 kV) |
| Hardware OVP | Bus OVP latches between 42 and 44.5 kV with the controller unplugged (bench sources on J_CTRL); HV_MON OVP proved in item 2; the normal firmware latches `overvolt` with HV_MON above 2.11 V (factor 1020) from a bench source, HV off | `safety.md` s.3.5 item 5; `sw/SAFETY-LOGIC.md` s.4 and s.10 item 11 |
| Dump and K1 | Opening the door earths the output (read on the probe, below 1 kV within 1 second) and drops K1 and the mains contactor; the display says "reading invalid" | `safety.md` s.5; `pcb/HV-DESIGN.md` s.7 |
| Discharge | Every bleeder board 0.45-0.50 V on the meter before it is fitted. 20 to 1 kV in 5 s or less on HV_MON after `stop`, with the loop closed and L2 and the probe off. With the dump failed, each stage is then below 50 V in about 16 s, inside the 1 minute allowed | `safety.md` s.5; the 5 s is a judgement |
| HV feedthrough | Never more than 48 kV, ever; 44 kV in F1 | `safety.md` s.3.5 item 5, s.10 rule 2 |

---

## 3. Interlocks and warnings, on the whole system

With the supply proven on the dummy load, wire the full loop on the chamber stand:

- 24 V series loop: cage door switch, key switch, the E-stop on the controller lid, the E-stop on the operator station at the 3 m line, the oil-temperature switch and the vacuum-OK switch (`safety.md` s.5);
- K1;
- the dump solenoid;
- the mains contactor;
- the HV-ON beacon at the cage door;
- the HV_WARN sounder;
- the GM area monitor;
- the wired USB station at the 3 m line, through the USB isolator.

The HV cable still ends in the dummy load, not on the chamber.

**Test** (`sw/SAFETY-LOGIC.md` s.10):

1. With no transformer drive, open each loop element in turn: K1 drops, the dump closes, INTERLOCK_SENSE reads open (item 1), and the display says "reading invalid", not 0 kV.
2. Hold the ESP32 in reset with the loop closed: HV_ENABLE must be off, and K1 must stay off (J6 reads 0 V, the mains contactor stays open). Separately, lift the watchdog kick (GPIO11): HV_ENABLE must be off again (item 2).
3. Sounder and beacon: hear and see them from the operator position and at the door (item 3). Then time the beacon's hold with a stopwatch at the 5 kV run of item 6, once after `stop` and once after opening the door: it must stay lit at least 30 s each time.
4. Unplug HV_MON with the inverter on a current-limited bench supply: the output is removed (`hv_monitor`, item 5).
5. Measure the GM background for an hour, then set the GM trip from it (item 6).
6. Low-voltage run on L2 at 5 kV: `stop`, `off`, a pulled USB cable and an open door must each remove HV (item 7).
7. Over Wi-Fi/TCP, try `arm`, `start` and a setpoint change: each must be refused. `stop` and `off` must work (`safety.md` s.4; `sw/SAFETY-LOGIC.md` s.2).
8. With the vacuum vented, the vacuum-OK element holds the loop open, so HV cannot be enabled.
9. Enable readback (EN_READBACK, GPIO13, `INTERFACES.md`), HV off:
   - on a meter, GPIO13 reads high with the loop closed and K1 pulled in (`arm` accepted, K1_PERMIT high), and low with the loop closed before `arm`. Open the loop, wait a second and close it again: no `en_readback` fault may appear. This is the only test of the loop-side switch, and the firmware runs it itself: with J_HV plugged in and the loop closed, `arm` raises K1_PERMIT, waits for the readback to read high, drops K1_PERMIT and checks that the readback goes low within 20 to 200 ms and stays low, then raises K1_PERMIT again (about 2 s in all). `start` is refused with "arming: K1 self-test running" until it has passed since the controller's last restart, so no manual step is needed (opening the interlock loop by hand passes it too; step 8);
   - with the vacuum ready and `arm` accepted, send `stop` and unplug J_HV with the loop closed: the fault must be `en_readback`, K1 must drop (J6 to 0 V, the contactor opens), and `reset` must be refused with "enable readback mismatch". A refused `arm` alone proves nothing, because it is refused for many other reasons.
10. K1_PERMIT (GPIO14, `INTERFACES.md`; `safety.md` s.5), HV off, J_HV plugged in, a meter on J6:
   - loop closed, not armed: K1 and the mains contactor stay off and J6 reads 0 V. If the contactor pulls in as soon as the loop closes, the K1_PERMIT FET is shorted: stop and repair the board;
   - `arm`: K1 pulls in, J6 reads about 24 V and GPIO13 goes high within 100 ms; during the self-test of item 9 (about 2 s) K1, J6 and the mains contactor drop once and pull in again, which is expected. `off` must drop K1 and J6 again (item 9 checks that a fault drops it too).

**Pass marks:**

| Check | Pass mark | Source |
|---|---|---|
| Each loop element | Drops K1, closes the dump, reads open | `safety.md` s.5; `sw/SAFETY-LOGIC.md` s.10 item 1 |
| Controller failure | HV_ENABLE off with the MCU in reset, and off with the watchdog kick lifted | `safety.md` s.5; `sw/SAFETY-LOGIC.md` s.10 item 2 |
| Beacon | On in hardware while HV is asked for and above about 2 kV on HV_MON, then for at least 30 s more, also when the loop opens | `safety.md` s.5; `INTERFACES.md` |
| Reading | "Reading invalid" whenever the loop is open; never 0 kV | `safety.md` s.5; `INTERFACES.md` |
| Enable readback | No fault when the loop opens and closes; `en_readback` with J_HV unplugged, K1 dropped and `reset` refused | `INTERFACES.md`; `sw/SAFETY-LOGIC.md` s.3 |
| K1_PERMIT | K1 off with the loop closed until `arm`, and off in reset; on within 100 ms of `arm`; off on `off` and on a fault | `safety.md` s.5; `INTERFACES.md` |
| Warning | Sounder on at least 10 s before HV enables; heard at the operator position and the door | `safety.md` s.5; `sw/SAFETY-LOGIC.md` s.3 |
| E-stops | Two, in series, one on each side of the cage | `safety.md` s.5 |
| Commands | Only the wired USB link can arm, start or raise HV | `safety.md` s.4, s.10 rule 1 |
| Grounding stick | Hangs at the cage door on a flexible copper lead to the earth stud | `safety.md` s.5 |

---

## 4. D2 train (built and leak-checked; the bottle stays shut)

**Build, in order** (`safety.md` s.6.1):

1. Bottle, strapped upright and away from the HV tank and heat.
2. Lecture-bottle regulator, set to about 2 psig.
3. Relief valve cracking at about 5 psig. Pipe its outlet outdoors with the pump exhaust.
4. The 0.1 mm orifice.
5. The Clippard proportional valve (D2_VALVE), normally closed.
6. The manual leak valve on the +Y arm.

The D2 bottle is delivered by the supplier, **never carried in a car** (`safety.md` s.6.2).

**Test:**

1. Pump the line through the leak valve with the bottle closed. Check that VAC_P2 does not rise with the leak valve shut.
2. Prove the relief: feed regulated air or nitrogen from a separate cylinder, never the D2 bottle, and raise the regulator until the relief lifts.
3. Leak-check every gas joint with the hydrogen tracer detector:
   - with a 5 % H2 in N2 test gas, or with the D2 itself at the first fill;
   - again after any change.
4. With power off, D2_VALVE must stay shut. A `gas_feed` trip must close it (`sw/SAFETY-LOGIC.md` s.6).

**Pass marks:**

| Check | Pass mark | Source |
|---|---|---|
| Relief | Lifts at about 5 psig, well under the viewport's 15 psi; the outlet goes outdoors | `safety.md` s.6.1, s.7 |
| Joints | No tracer response at any joint | `safety.md` s.6.1 |
| Valve | Shut unpowered; shut on a trip | `safety.md` s.6.1 |
| Chamber | Never above atmospheric | `safety.md` s.7 |
| Storage | Bottle closed between runs, upright and strapped | `safety.md` s.6.1, s.10 rule 5 |

The bottle valve is not opened to the chamber until step 7.

---

## 5. First plasma (no deuterium)

**Build:**

1. Fit the cathode:
   - first the 304 SS practice grid, then the tantalum grid;
   - on the stalk in its alumina sleeve, on the HV feedthrough at +Z.
   - The grid sits more than 20 mm from the wall, and the HV terminal more than 100 mm in air from anything earthed. Measure both on the real part, as the CAD tests do (`safety.md` s.5).
2. Fit the shielding, which is part of the vacuum system: **no shield, no HV** (`safety.md` s.3.5, s.10 rule 7):
   - the 2 mm Pb-eq lead-glass shield on the viewport, with the camera hood;
   - the 3 mm lead `ft_collar` round the feedthrough;
   - the 1.6 mm lead `turbo_band`.
3. Move the HV cable from the dummy load to the feedthrough. Close the cage and mark the 3 m line on the floor.

**Run:**

1. Pump to base. Throttle the gate valve, then let air in through the vent valve to about 10-20 mTorr. This is residual gas, not D2.
2. Ramp from the wired USB station to 10 kV at 5 mA or less. The operator wears the dosimeter, and the survey meter reads at the operator position from the first second.
3. Watch the glow on the camera only (`safety.md` s.10 rule 3).
4. Test the pressure trip: open the vent a little until P2 rises past 40 mTorr. The `pressure` trip must drop HV (`sw/SAFETY-LOGIC.md` s.6).
5. HV off and key out, which closes the dump. Wait 60 seconds by the clock and see the beacon go out, open the cage, and touch the stick to the stalk terminal, the HV cable end and the tank bushing before any hand goes in (step 2, "Every time the cage is opened"; `safety.md` s.5, s.10 rule 4). Leave it hooked on.
6. Read the viewport flange with the IR thermometer as soon as the stick is on, and log the minutes since HV off: the peak may already have passed (`safety.md` s.3.5 item 6).

**Pass marks:**

| Check | Pass mark | Source |
|---|---|---|
| Shields | Lead glass, collar and band all fitted before HV | `safety.md` s.3.5, s.10 rule 7 |
| Clearances | Grid more than 20 mm from the wall; HV terminal more than 100 mm from earth | `safety.md` s.5 |
| Operator line at 10 kV | X-ray 1 µGy/h or less | `safety.md` s.9 item 3 |
| Pressure trip | HV off when P2 > 40 mTorr | `sw/SAFETY-LOGIC.md` s.6 |
| Viewport | Rise of 10 °C or less after the run, and never faster than 10 °C per minute | `safety.md` s.3.5 item 6, s.7 |
| After HV | Dump, stick, then touch, every time | `safety.md` s.5, s.10 rule 4 |

---

## 6. Radiation survey (no deuterium)

This is `safety.md` s.9 item 2, done in full before any D2.

**Run:**

1. Ramp 10, 20, 30 and 40 kV at 5 mA, then repeat at 10 mA and 20 mA. Hold each step until the reading is steady.
2. At each step, read the X-ray survey meter at:
   - the viewport shield, the feedthrough collar, the turbo band and the -Y blank;
   - every cage panel and the operator position;
   - above the feedthrough collar at ceiling height;
   - the 3 m line all round;
   - every occupied space within 5 m: the room above, the rooms beside, and outside the garage wall nearest the chamber.
3. Log the date, kV, mA, pressure, every reading and the hours (`safety.md` s.9 item 6).

**Pass marks** (`safety.md` s.9 item 3), at the voltage and current to be run:

| Where | Pass mark |
|---|---|
| Cage panels and arm shields | No reading above twice the steel-wall figure of s.3.4 (190 µGy/h at 0.45 m, 40 kV, 20 mA) |
| Operator line, 3 m | X-ray 1 µGy/h or less |
| Occupied neighbouring spaces | 0.5 µSv/h or less in total; nobody is in the room above during runs whatever this reads |
| Viewport | Rise of 10 °C or less (`safety.md` s.3.5 item 6); otherwise shorten runs or fit the stainless mesh screen |

If a pass mark is missed:

1. Find the unshielded path (usually an insulator, a window or a gap).
2. Add 1.6 mm lead sheet over it.
3. Resurvey (`safety.md` s.9 item 4).

The hardware trip stays at 44 kV. It moves to 48 kV only after the cross and arms are wrapped in 1.6 mm lead and this whole survey passes again at 40 kV and at each step up (`safety.md` s.3.5 item 5, s.10 rule 2).

---

## 7. Deuterium and neutron counting

**Run:**

1. Survey passed (step 6) and the D2 train leak-checked (step 4).
2. Open the bottle, and check the joints near the bottle with the tracer.
3. Set the manual leak valve as a ceiling. Let the firmware hold 5-20 mTorr on D2_VALVE with the gate valve throttled.
4. Repeat the step 6 ramp. The He-3 counter logs n/s every run, and a pair of bubble detectors sits at a measured distance for a timed run at 40 kV.
5. Calibrate the He-3 counter against the bubble detectors (`safety.md` s.9 item 5).
6. Read the operator line again. This time it is X-rays plus neutrons; the neutron dose is from the measured n/s through the s.4 table, or from the bubble detector at that point.
7. Set the year's run budget: **hours = 800 µSv ÷ the measured µSv/h at the operator line** (`safety.md` s.4).
8. After the first long runs, read the chamber steel with the survey meter for activation (`safety.md` s.4).
9. Close the bottle at the end of the run.

**Pass marks:**

| Check | Pass mark | Source |
|---|---|---|
| Neutron rate | He-3 and bubble detectors agree within a factor of 2; measured rate 1e6 n/s or less. Above that, add 30 cm of HDPE or water on the operator side and resurvey. | `safety.md` s.4, s.9 item 3 |
| Operator line | X-rays plus neutrons 3.5 µSv/h or less | `safety.md` s.9 item 3 |
| Neighbouring spaces | 0.5 µSv/h or less total | `safety.md` s.9 item 3 |
| Budget | Hours set from the measured rate and logged; stop for the year at 800 µSv | `safety.md` s.4, s.10 rule 6 |
| Bottle | Closed after the run | `safety.md` s.6.1 |

---

## 8. Every session after commissioning

The wall page is `safety.md` s.10. Before HV each time:

- earth bond checked with the meter;
- after every power-up of the controller, `arm` and wait about 2 s: no `en_readback` fault, `start` is refused with "arming: K1 self-test running" for that time and accepted after it; with a loop-side switch shorted, `arm` ends in `en_readback` instead (step 3 item 9);
- key in, cage shut;
- everyone behind the 3 m line and nobody upstairs;
- warning sounded and beacon on;
- HV from the wired USB station only.

After HV each time: key out (dump), 60 seconds by the clock, beacon out, stick, touch. A dark beacon or a 0 kV display never replaces the stick.

**Resurvey (step 6, and step 7 with D2) after any change to:**

- the chamber, the shielding or the voltage (`safety.md` s.8.5 item 6);
- the gas pressure, which changes the neutron budget (`safety.md` s.4).

---

## 9. Order at a glance

```mermaid
flowchart TD
  G[0 CNSC answer, permit if a new circuit] --> V[1 Vacuum: base and rate of rise]
  V --> H[2 HV into dummy loads: calibrate, 44 kV latch, dump, discharge]
  H --> I[3 Interlocks and warnings on the whole system]
  I --> D[4 D2 train built and leak-checked, bottle shut]
  D --> P[5 First plasma in residual air, shields on]
  P --> S[6 Radiation survey 10-40 kV, no D2]
  S --> N[7 D2, neutron counting, run budget]
  S -- pass mark missed --> L[add 1.6 mm lead, resurvey] --> S
```

---

## 10. Cost

All figures are in CAD and come from `BOM.csv`, which carries the link and the date for every price. USD prices are converted at 1 USD = 1.4428 CAD (Bank of Canada, 2026-12-14). Nothing has been ordered.

**Two totals, delivered in Canada:**

| | Parts | Delivered, mid case | Delivered, range by province |
|---|---|---|---|
| New parts | 47,381 | **57,313** | 53,731 (GST only) to 58,848 (15 % HST) |
| Cost-down | 41,761 | **50,514** | 47,356 to 51,867 |

- **Opened prices only:** 29,417 of the new-parts figure comes from pages that were opened. The other 17,964 comes from labelled estimates in the `est unit CAD` column: the 6-way cross, the gauges, the He-3 counter, the X-ray meter, the grounding stick, tantalum, alumina and aluminium plate. Four rows still have no figure: the orifice, the bubble detectors, the spill tray and the oil pail. The earthing, cage mesh and gasket-sheet rows are part-priced.
- **Delivered** means parts, plus 8 % for shipping and the customs broker, plus 12 % sales tax (GST 5 % plus a provincial share, the mid case). US-made goods enter duty-free under CUSMA. German-, UK- and Chinese-made goods may pay MFN duty, mostly 0 % for pumps and instruments; it is not added. Hazmat freight for the D2 bottle is extra.
- **Decided:** estimates sit in their own column and are never mixed with opened prices.
- **Decided:** the delivered figure uses general Canadian rates, not a ship-to address.

**The CAD 3,000 target is not reachable without cutting safety.**
- Even after the cost-down, four vacuum parts come to about 15,000: the turbo (7,063), the 6-way cross (2,954, an estimate), the gate valve (2,864) and the leak valve (2,092).
- Four instruments the safety case requires come to about 11,800: the He-3 neutron counter (5,627), the grounding stick (2,995), the CDG that reads the D2 pressure for the interlock (2,275) and the X-ray meter (885).

What would reach the target is used parts bought by eye: a turbo from a classified listing and surplus CF. Those prices can't be opened from here, and nobody could check the parts before buying. The cheaper route is to spend in stages, as the build order allows. Step 1 (vacuum) needs only the vacuum rows. The He-3 counter, bubble detectors and D2 rows wait until steps 6 and 7 are close.

**Cost-down options** (F5 item 2):

| Item | Price | Risk | Change in CAD or `safety.md` | In the cost-down total? |
|---|---|---|---|---|
| Turbo: remanufactured Pfeiffer TPU 050, DN63CF inlet, KF16 outlet, 50 L/s H2 | USD 3,650 (5,266), 12-month warranty. Drive: remanufactured TCP 120, USD 1,245 (1,796), 3-month warranty. Together 7,063 against 10,179 new | Older pump with an oil-lubricated backing bearing that needs servicing. The drive match must be confirmed with the seller. Any used turbo can have a crash or bearing history: ask for the run-up time and the bearing record; on arrival, spin it up behind an inlet screen and listen before it goes on the cross | Same DN63CF inlet, so the -Z arm, reducer and gate valve stay as they are. The lead band `turbo_band` takes its inside diameter from the pump's housing; `catalog.TURBO` keeps the HiPace 80 figure (97 mm) until the pump is in hand, then `build.sh` is rerun. No `safety.md` change: pump speed is not a safety function, and the interlock reads pressure | Yes |
| Turbo, cheaper: Pfeiffer TMH 071 P with TC600 and TPS 100, refurbished | USD 3,450 (4,978) complete | 60-day warranty only. Inlet flange not shown on the listing | Only if the inlet is confirmed DN63CF; otherwise the arm and reducer change | No, until the flange is confirmed |
| Turbo: TMU 071 with TC 100, DN40CF | USD 5,350 (7,719) | Remanufactured, 12 months | DN40CF inlet: new reducer, gate valve and arm, and a lower conductance | No: dearer than the TPU 050 route, and the CAD changes |
| Diffusion pump with an LN2 cold trap | Pump: no price could be opened (listing pages refused). Rebuilt Varian 316-4 trap USD 500 (721); 704 oil USD 26.21 per 100 cc | Fusors run at 5-20 mTorr with D2 flowing, so the pump runs throttled near its upper inlet limit. Overload sends oil back up the line, and oil on a -40 kV cathode turns to carbon and arcs. The cold trap needs LN2 every session. Brings new hazards: LN2 displacing oxygen in a closed garage, cold burns, and a hot oil heater near HV | `safety.md` would need a cryogen and hot-oil section, and the -Z arm, foreline and controller would all change | No. **Decided:** turbo kept. The saving is unproven and the hazards are new |
| Used CF hardware | No used listings could be opened (eBay refuses automated reads). New from Duniway instead: four 6.00→2.75 reducers at USD 142 against 304, saving 935; 2.75 tee at USD 145 against 172 | Used flanges can hide knife-edge damage. Check every edge under a loupe and always fit new gaskets | Duniway's reducers have the same bores (6.00→2.75 is 1.50 in.; 6.00→4.50 is 2.50 in.). `catalog.REDUCER` now names them, with the 6.00→4.50 bore set to 2.50 in.; `build.sh` was rerun and 15/15 checks pass | Yes (new Duniway) |
| HV route | Home-built 3-stage CW (`pcb/HV-DESIGN.md`) stays the cheapest. Bus supply cost-down: Mean Well SE-600-48 at USD 93.50 (135) against the SE-1000-48 (391) | The SE-600-48 gives about 480 W out, near 12 mA at 40 kV, so fewer neutrons | None. The 44 kV OVP, the load-compensated bus OVP and the 28 mA hardware current trip (I_MON > 2.8 V, latched) all sit on the inverter board, not in the bus supply; the 25 mA / 50 ms firmware trip sits under it | Yes |
| HV, rejected | Used Glassman ER 50 kV 6 mA: USD 3,775 (5,447). AliExpress CX-600A "50 kV" module: CAD 158.99 | The Glassman costs more and limits the current to 6 mA. The CX-600A's polarity and current aren't shown, and it has no OVP or enable input | Either would still need the inverter board's OVP and interlocks in front of it | No |
| Grid: 304 SS practice grid only, no tantalum | 0 (from stock) against about 436 | Lower temperature limit, so fewer neutrons | None | Yes |
| HDPE moderator: two 12 × 24 in. sheets | USD 48.36 each (out of stock when checked) | Stock | None, same thickness | Yes |

**Kept on purpose:**
- No cut to any instrument `safety.md` relies on: the He-3 counter, X-ray meter, dosimeter, grounding stick, CDG, Pirani, HV-ON beacon and E-stop chain. The only change there is one of order: the He-3 counter can be bought last.
- The gate valve and the all-metal leak valve stay new. If a used leak valve turns up, Duniway rebuilds them for USD 550.
- The lead-glass viewport shield stays with Accu-Glass, because it is fitted to their viewport.

**Gauge substitutes:**
- The ATO VG-PRN10 Pirani (USD 670.22) is cheaper than an Inficon PSG500, but its output curve is different. Using it means changing the firmware gauge table (`sw`).
- **Decided:** it is listed as an estimate only, not as a cost-down.
