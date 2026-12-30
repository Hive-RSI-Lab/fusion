# coil-driver: requirements

Source: `brief/DESIGN.md` sections 2 and 3, and `brief/safety.md` "Electrical design rules". Where this file and the brief differ, the brief wins. Change the brief first, then this file.

## 1. Function

This is the control and protection board for the hts-coil demo, which drives a 50-turn REBCO pancake coil in LN2.
- **Power.** The coil current, up to 90 A (firmware cap), comes from one 3.2 V LiFePO4 cell through parts that are all off the board: a fuse, an E-stop, a 12.5 mOhm ballast, a series switch Q3, two linear-mode MOSFETs Q1 and Q2, two 50 A/75 mV shunts and a freewheel Schottky.
- **Regulation.** The board closes two analog current loops, one per Q1/Q2 channel. Each regulates its shunt's Kelvin voltage to one shared setpoint, from 0 to 71.4 mV (47.6 A per channel).
- **Q3.** It drives Q3 from a hardware safety latch.
- **Measurement.** It reads the coil voltage (full and centre tap) through two INA333 in-amps into an ADS1220. Both shunts go into a second ADS1220. It also reads a PT100 (MAX31865), a Hall field sensor, a heatsink NTC and the cell voltage.
- **Trips.** It trips the latch in hardware on any one of: a quench, overcurrent, overtemperature, the watchdog, the arm loop opening, or a firmware request.
- **Outputs.** It drives a quench heater and a 12 V fan.
- **MCU.** An ESP32-S3-WROOM-1-N8 runs it and talks to a host over native USB.

Build mode: none (a normal full design, not a learning or bare-bones build). Scope: the full board as specified. Geometry: no hard size cap.

## 2. Interfaces

The connectors are all off-board, per brief section 3.2. Pin order is as listed.
- **J_USB.** USB-C receptacle, device/sink only, with 5.1 k CC pull-downs. It carries USB 2.0 FS data to ESP32-S3 GPIO19/20 and 5 V power, at least 2 A from the charger. ESD protection on D+/D-/VBUS.
- **J_GATE.** 6-pin pluggable terminal block, 3.5 or 5.08 mm: Q1G, Q2G, Q3G, Q1S Kelvin, Q2S Kelvin, GND.
- **J_SHUNT.** 4-pin pluggable terminal block: S1+, S1-, S2+, S2-. Twisted pairs.
- **J_TAP.** 4-pin pluggable terminal block: coil+, coil-, centre tap, shield. Twisted pairs.
- **J_RTD.** 4-pin (pluggable terminal block or header): PT100 4-wire for the MAX31865 (FORCE+, RTDIN+, RTDIN-, FORCE-).
- **J_HALL.** 3-pin JST-XH: 3.3 V, OUT, GND.
- **J_HEAT.** 4-pin: heater 1 +/-, heater 2 +/-. One driver, with a 2-way jumper to pick which heater it drives.
- **J_FAN.** Standard 4-pin PC fan header: GND, +12 V, TACH, PWM. The low-side MOSFET is PWM-switched per the brief. ASSUMED: a 4-wire fan's own PWM pin is also driven, so either fan type works. Tach is not on the pin map.
- **J_NTC.** 2-pin JST-XH: a 10 k NTC on the heatsink.
- **J_LOOP.** 2-pin JST-XH: the arm loop (key switch plus lid switch, in series).
- **J_VBAT.** 2-pin: cell+ sense and cell- sense. Cell- sense is the single point where board GND meets the power return (star).
- **Buttons.** RESET (latch), TRIP (manual trip), ESP BOOT, ESP EN/reset.
- **LEDs.** Power, ARMED (green), TRIPPED (red).
- **ESP32-S3 GPIO map.** Fixed by brief section 3.3, and the firmware is being written to it. Change it only if a pin cannot work, and then edit the brief.

## 3. Power

- **Input.** USB-C 5 V, at least 2 A, sink only. No battery or charging on the board.
- **Board rails:**
  - 3.3 V LDO for the logic: the ESP32-S3 (500 mA peaks), the ADS1220s, MAX31865, DAC, logic and Hall. ASSUMED budget: 0.6 A peak.
  - 12 V boost, about 0.5 A, for the op-amps, the Q1/Q2/Q3 gate drive and the fan. ASSUMED fan: 0.3 A at 12 V or less.
  - 5 V raw from USB for the INA333s and the heater. The heater takes 0.5 A at 5 V, so 2.5 W, for 2 s at a time.
  - 2.5 V precision reference, REF3025-class, low drift. It feeds the in-amp REF, the comparator thresholds and VREF_MON.
- **Budget guess.** The 5 V input peak is about 2 A with the heater on, the fan full and the ESP transmitting. That is within a 2 A charger only if the boost load stays near the guess. Confirm it at P2 with calcs.
- **Cell.** The cell is sensed only, through J_VBAT, about 2.5-3.65 V, by a divider to VBAT_MON. The board never draws its supply from the cell.

## 4. Environment

Indoor bench, room temperature. The board sits beside a foam box of LN2: cold air and condensation are possible. ASSUMED: 0-40 C ambient, no enclosure rating. The heatsink NTC trips at 80 C.

## 5. Size and mounting

No HARD outline cap. ASSUMED: four plated M3 holes on GND, the board_init default. Pluggable terminal blocks and JST connectors go on the board edges. Connectors for the high-side and analog signals (J_TAP, J_SHUNT, J_GATE) go on one edge, away from the boost and the ESP antenna.

## 6. Quantity and budget

Quantity 5, the JLC minimum, for one demo plus spares. ASSUMED target: under about $60 per board assembled. Quotes only: nothing is ordered.

## 7. Assembly

JLC PCBA, single-sided top. Through-hole connectors and buttons may be JLC THT-assembled or hand-soldered. Mark which in the BOM.

## 8. Compliance and safety flags

- **Battery.** One LiFePO4 cell, off board, sensed only. No charging on the board. The cell's 90 A circuit (about 175 A if every FET fails short) never passes through the board.
- **High current (over 3 A).** None on the board: no board trace carries more than 3 A (brief section 2). The board controls a 90 A circuit, so its protection logic is safety-relevant. The latch rules in `brief/safety.md` are hard requirements:
  - It powers up tripped.
  - RESET clears it only while the setpoint is zero.
  - Firmware can trip it but never clear it.
  - It trips on any of: coil over 10 mV, either channel over 48 A (72 mV on a 1.5 mΩ shunt; firmware trips first at 46.5 A), heatsink over 80 C, a watchdog miss of 50 ms, the arm loop open, or a firmware request.
  - A trip clamps the setpoint, pulls both Q1/Q2 gates low and turns Q3 off.
  - CMP_OC, CMP_OT, CMP_COIL and LOOP_OK go to firmware edge interrupts that record the trip cause. Each needs a clean logic edge: comparator hysteresis, and no RC slow enough to chatter.
- **Not present.** No mains, no voltage over 30 V (12 V is the highest rail), no RF transmit beyond the ESP32-S3 module's own certified radio.

## 9. Open questions

None for the person: the brief says "build everything, don't ask". Every delegate answer below is PROVISIONAL and is re-confirmed at H1 by the run lead:
1. Fan type: 4-wire PWM fan, with the low-side switch as well. Default: drive both.
2. Assembly: JLC PCBA top side, with THT connectors by hand if JLC lacks them. Default: yes.
