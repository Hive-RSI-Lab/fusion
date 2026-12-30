# Fusor F1 electronics (rung F3)

The boards, built with the `pcb-flow` module. Each `pcb/<board>/` folder holds the KiCad project, the DRC report (0 errors), the fab zip, a README, and its ngspice sims where the board has analog circuits.
- The HV supply's calculations are in `HV-DESIGN.md`.
- The signals follow `../INTERFACES.md`.
- Parts and prices are in `../BOM.csv`. Outlines and holes for the mechanical design are in `../cad/boards.md`.

Status: reviewed once by Opus agents that did not build it (see "Review" at the end of `HV-DESIGN.md`, open items included). The revised boards have not been reviewed again. Nothing is built or ordered.

## Boards

| Board | Where | Does |
|---|---|---|
| `controller/` | PETG box, in air | ESP32-S3, isolated HV signals, hardware interlock, gauges, valve, pump, pulse inputs, USB-C |
| `hv-inverter/` | earthed metal HV box, in air, next to the oil tank | 48 V buck pre-regulator, 30 kHz full bridge, HV control loops, trips, HV_MON TIA |
| `hv-metering/` | in oil | 3 GΩ divider (HV_MON), 100 Ω return shunt (I_MON), GDT + TVS protection |
| `hv-ballast/` | in oil | 98.7 kΩ ballast, 210 × 470 Ω 3 W MOF |
| `cw-bleeder/` | in oil, 6 copies | 1 GΩ bleeder across each CW capacitor |
| `neutron/` | in air at the chamber | He-3/BF3 bias 1-2 kV, charge preamp, shaper, discriminator (NEUTRON_PULSE); Geiger bias and input (GM_PULSE) |

The CW multiplier itself (6 doorknob capacitors and 6 HV diodes) is built point-to-point on G10 rods, not on a PCB. Its layout and envelope are in `../cad/boards.md`.

## Grounds and isolation
- **Earth**: one stud on the oil tank. These all bond there:
  - the HV return (COM, through the shunt);
  - the tank;
  - the HV cable shield;
  - the chamber;
  - the 48 V PSU's PE;
  - GND_F on the hv-inverter.
- **Controller logic ground (GND)**: the MCU, USB, gauges, valve, pump, interlock and neutron board. Tied to earth at the controller's PE lug only.
- **Controller field ground (GND_F)**: the part of the controller that faces the HV box, reached through the J_HV cable. It is galvanically isolated from GND on the controller:
  - analog through AMC1311;
  - PWM and FAULT through a digital isolator;
  - HV_ENABLE through two optos on the controller, one for each side of the inverter's opto LED.

  The measured creepage across the barrier is in `controller/README.md`. The point is that an arc's earth-bounce on the long HV-box cable never reaches the USB host.

## Interconnect

**J_HV (controller) ↔ J_CTRL (hv-inverter)**: 2×10 IDC, 2.54 mm, shielded ribbon or twisted-pair cable, ≤ 3 m.

| Pin | Net | Dir (from controller) | Notes |
|---|---|---|---|
| 1 | GND_F | — | |
| 2 | +12V_F | in | from the inverter's aux 12 V, ≤ 100 mA, feeds the controller's field-side 5 V LDO |
| 3 | HV_MON | in | 0-3.0 V = 0-60 kV |
| 4 | GND_F | — | |
| 5 | I_MON | in | 0-3.0 V = 0-30 mA |
| 6 | GND_F | — | |
| 7 | HV_SETPOINT | out | 5 V logic PWM, 1 kHz, field side of the isolator |
| 8 | I_LIMIT | out | 5 V logic PWM, 1 kHz |
| 9 | FAULT_n | in | open drain on the inverter, pulled up on the controller field side, low = fault |
| 10 | GND_F | — | |
| 11 | EN_LED_A | out | anode of the inverter's HV_ENABLE opto LED: about 10 mA from +12V_F through 1 kΩ and the loop-side opto |
| 12 | EN_LED_K | in | cathode return, to the logic-side FET on the controller's field side; also the readback point |
| 13-20 | GND_F | — | spare / shield |

**J_MON (hv-inverter) ↔ J_OUT (hv-metering)**: 4-pin, shielded twin cable through a tank gland, ≤ 2 m.

| Pin | Net | Notes |
|---|---|---|
| 1 | MON_HV | divider current out (0-20 µA into the TIA virtual ground); idles at ≤ 2 V on the metering board's 100 kΩ if unplugged |
| 2 | MON_I | shunt voltage, 0-3.0 V = 0-30 mA (COM positive) |
| 3 | EARTH | |
| 4 | SHIELD | at the tank end only |

**J_NEU (controller) ↔ J_CTL (neutron)**: 4-pin, shielded, ≤ 5 m.
- Pins: +12 V (≤ 200 mA, PTC fused), GND, NEUTRON_PULSE (3.3 V, 50 Ω back-terminated), GM_PULSE (3.3 V).
- Pulses enter the controller through 1 kΩ plus BAT54S clamps into a Schmitt buffer.

**Other controller connectors** (pluggable screw terminals, 5.08 mm):
- J_LOOP: LOOP_OUT (+24 V, PTC fused) and LOOP_IN, through door/cage, key, E-stop, oil-temp switch, vacuum-OK.
- J_DUMP: the dump solenoid, fed from the closed loop. The maximum coil current is in `controller/README.md`.
- J_CONT: K1's second contact, for the 24 V coil of the mains contactor feeding the 48 V PSU. It is fed from LOOP_IN, so a welded K1 cannot hold the contactor.
- J_P1, J_P2: +24 V (PTC), GND and signal for each gauge.
- J_VALVE: +12 V and the low side, PWM.
- J_PUMP: 24 V coil output for an off-board relay in the pump's own mains box. No mains enters this board.
- J_24V: 24 V in plus the PE lug.

**hv-inverter power**:
- J_48V: 48 V in, M5 lugs or 2× 6.3 mm Faston per pole.
- J_PRI: transformer primary, M5 lugs, ≤ 0.3 m of twisted pair into the tank through an LV gland.

**In oil, wiring by ring lug or soldered lead to eyelet pads:**
- transformer secondary → CW;
- CW top (B3) → hv-ballast IN and hv-metering HV_IN;
- hv-ballast OUT → bushing;
- CW COM → hv-metering COM;
- hv-metering EARTH → earth stud.
- cw-bleeder A/B → each capacitor's terminals.

## Board specs (what each board must do)

### controller (100 × 80 mm, 4× M3 holes 4 mm in from the corners; fits a8fb1's PETG box)

**Supply**
- 24 V in, reverse-protected and TVS-clamped.
- 24 → 12 V buck (valve, neutron board) and 24 → 3.3 V buck (MCU).

**MCU and USB**
- ESP32-S3-WROOM-1-N8R2. GPIO per INTERFACES.md: the pull-downs and pull-ups listed there, plus BOOT and EN buttons.
- USB-C (device): 5.1 kΩ CC pull-downs, USBLC6-2 ESD.

**HV_MON and I_MON**
- Field side: 3.0 V scaled to 2.0 V, into AMC1311 (2 V input range), each powered from the field 5 V LDO.
- Logic side: ×1.5 gain on an op amp, which gives 0-3.0 V at GPIO1/2.

**HV_SETPOINT, I_LIMIT, FAULT**
- A digital isolator: 2 channels logic → field, 2 channels field → logic (FAULT and EN_READBACK).
- FAULT gets a pull-up to 3.3 V on GPIO10.

**Interlock**
- LOOP_OUT → external chain → LOOP_IN.
- LOOP_IN drives:
  - the coil of K1 (a 24 V relay with 2 NO contacts);
  - the INTERLOCK_SENSE opto (GPIO6);
  - the dump solenoid terminal.
- K1 contact 1 is in series in the HV_ENABLE opto loop. K1 contact 2 goes to J_CONT.

**HV_ENABLE**
- Current path, all on the field side: +12V_F → 1 kΩ → loop-side opto → EN_LED_A → inverter opto → EN_LED_K → field N-FET → GND_F.
- The loop-side opto's LED runs straight from K1's contact, with no logic in it. One shorted part on either side cannot enable HV with the loop open.
- The field N-FET is driven by a second opto, also fed from K1's contact, whose LED current passes a logic N-FET.
- EN_READBACK (GPIO13) reads EN_LED_K through the isolator, to find a shorted switch (test rules in INTERFACES.md).
- Logic FET gate = 74LVC1G08 AND of:
  - GPIO7 (pull-down);
  - the output of a 74LVC1G123 retriggerable monostable (≈ 100 ms) clocked by GPIO11.
- So HV runs only with the loop closed, K1 energised, the firmware asking, and the firmware alive. Removing the MCU leaves GPIO7 low.

**Gauges** (VAC_P1, VAC_P2):
- 70 kΩ / 30 kΩ divider (×0.300).
- 124 kΩ pull-up to +24 V, so an open wire reads about 3.2 V.
- 10 kΩ series plus a BAT54S clamp to 3.3 V/GND at the pin.

**Outputs**
- D2_VALVE: logic-level N-FET low side at 1 kHz PWM, flyback diode, 12 V, ≤ 1 A.
- PUMP_ON: GPIO18 → N-FET → J_PUMP, a 24 V coil output with a PTC and flyback diode.
- HV_WARN: GPIO12 (10 kΩ pull-down) → N-FET → 24 V buzzer, ≤ 50 mA, flyback diode. Firmware holds it on ≥ 10 s before enabling HV (`safety.md` pre-ramp warning).
- HV-ON beacon: 24 V beacon at the cage door, ≤ 200 mA, low-side N-FET driven in hardware with no MCU in the path. Gate = OR of the HV_ENABLE gate (the AND output that drives the inverter opto) and a comparator on the field-side HV_MON above about 0.1 V (about 2 kV). So the beacon is on while HV is asked for and while the output is still charged, even if the MCU hangs. It then holds for at least 30 s, because HV_MON goes dead when the loop opens and the inverter loses its supply.

**Pulse inputs and indicators**
- NEUTRON_PULSE and GM_PULSE: 1 kΩ plus BAT54S plus a 74LVC1G17 Schmitt buffer, with pull-downs.
- LEDs: 3.3 V on, LOOP OK, HV ENABLE, FAULT.

### hv-inverter (190 × 120 mm, 2 oz copper, 4× M4 holes)
Per `HV-DESIGN.md` §3. The board covers:
- LM5116 synchronous buck, 48 → 0-35.2 V (ceiling set by R_CEIL in the FB network). L2 10 µH with Isat 65 A; 2 mΩ sense, cycle limit about 36-52 A peak (about 29 A peak needed at 40 kV / 20 mA).
- SG3525A, 2× IR2110, and a 4-FET full bridge at 30 kHz with a 100 µF DC-block bank (2 × 50 µF 600 V polypropylene, C59 + C73).
- 2 mΩ bridge shunt and LM393 OCP.
- The 2.5 V reference.
- The setpoint buffers (74LVC1G17, non-inverting, on the 2.5 V reference) and their 2-pole RC filters.
- kV and mA integrators, diode min-select, the FB injection, and the integrator reset FETs.
- OVP (HV_MON > 2.16 V, R_OVP 3.48 kΩ: 44 kV true, since HV_MON reads about 2 % low from the 100 k DIV_LO leg; 1.37 kΩ gives 48 kV once the lead wrap is on), hard over-current (I_MON > 2.8 V), load-compensated bus OVP (V_bus > 31.5 V + 0.278 V/mA × I_MON, R_BUSOVP 158 k with 22.1 k from REF and 100 k from I_MON; its own divider and comparator, so it bounds the output to about 43.4 kV if the HV divider or TIA fails low), aux UVLO. LM5116 ceiling 35.2 V (R_CEIL): the double-fault bound, about 48 kV.
- The 74LVC1G74 fault latch, cleared by HV_ENABLE going low. It drives SG3525A SHDN, LM5116 EN/SS and FAULT_n (2N7002 open drain), and through Q12 a second channel that pulls the IR2110 SD pins off.
- Two HV_ENABLE optos (U4, U22) with their LEDs in series on the J_CTRL LED pins: one enables the buck and SG3525A, the other the IR2110s.
- HV_MON TIA (RRIO op amp, Rf 150 kΩ, 1 kΩ in series plus BAT54S at the input). I_MON buffer.
- 48 → 12 V buck → 5 V LDO.
- The 12 V goes out on J_CTRL pin 2 as +12V_F.

Sims: the control loop (ideal-switch average model of the buck and bridge plus the CW), the TIA, and the trip thresholds.

### hv-metering (about 300 × 40 mm, 2 layers, 1.6 mm FR4, in oil)
- HV_IN eyelet → 30 × 100 MΩ CRHV2512 in a straight chain → MON_HV.
  - Routed slots between the chain and every other copper.
  - ≥ 250 mm from HV_IN to the low end.
  - No copper within 40 mm of HV_IN except the chain.
- MON_HV → 100 kΩ to EARTH; → 90 V GDT to EARTH; → 1 kΩ → SMBJ5.0CA → J_OUT pin 1.
- COM eyelet → 2 × 200 Ω 1 W in parallel → EARTH eyelet. Across them a 90 V GDT. Then 1 kΩ → SMBJ5.0CA → J_OUT pin 2.
- Mounting: 2 holes at the low end only, M4; the HV end is held by a G10 standoff from the CW top (B3).

### hv-ballast (in oil; one or two boards, each ≤ 220 × 160 mm)
- 210 × 470 Ω 3 W MOF in series in a serpentine from IN to OUT.
  - Rows separated by routed slots: ≥ 8 mm creepage between adjacent rows.
  - ≥ 52 mm along any surface path from IN to OUT.
- IN and OUT are eyelets (M4).
- No ground plane, no other copper.

### cw-bleeder (about 100 × 15 mm, 6 copies, in oil)
- 10 × 100 MΩ CRHV2512 in series between two M4 eyelet pads.
- The board is soldered or screwed directly across one CW capacitor.

### neutron (≤ 120 × 80 mm, in a die-cast Al box at the chamber)

**Bias**
- 12 V in. A small flyback (or Cockcroft-Walton from a 12 V driver), feedback divider ≥ 1 GΩ.
- He-3/BF3 bias adjustable 1-2 kV by a 10-turn pot. Ripple filter 2-stage RC (≥ 10 MΩ, 2 nF 3 kV). Current-limited to ≤ 10 µA. Bleeder.
- SHV connector to the tube; the signal comes off through a 1 nF 3 kV coupling capacitor.

**He-3/BF3 channel**
- Charge-sensitive preamp: JFET-input op amp, Cf ≈ 10 pF, Rf 100 MΩ.
- CR-RC shaper about 1-2 µs, plus gain.
- Comparator with a threshold pot.
- 74LVC1G123 stretcher to ≥ 1 µs at 3.3 V into a 50 Ω back-terminated driver → NEUTRON_PULSE.

**GM channel**
- 350-550 V bias (pot) from a separate tap or a second regulator.
- 4.7 MΩ anode resistor, 10 pF pick-off, comparator, stretcher → GM_PULSE.

**Layout and sims**
- ≥ 10 mm creepage, with slots, around every node above 500 V. (The bias is in air: ≤ 2 kV, ≤ 10 µA, ≤ 3 mJ stored.)
- Sims: CSA plus shaper (the 764 keV He-3(n,p) event frees about 21 000 ion pairs = 3.4 fC; times a gas gain of 10-1000 gives 34 fC to 3.4 pC, a 3.4-340 mV step on Cf 10 pF), the comparator, and the bias regulator.
