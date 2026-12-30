# Schematic review - coil-driver (P4)

Reviewer: schematic-reviewer. Inputs: kicad/coil-driver.kicad_sch (root + power, mcu,
analog_front, loop, safety, io), kicad/coil-driver.net, reports/erc-root.json,
reports/netlist-audit-root.json, reports/check-calcs-root.json, parts/*.json,
brief/DESIGN.md, brief/safety.md, requirements.md, architecture/*.md.
PDF rendered by the reviewer: reports/schematic.pdf (7 pages, all read).
Build mode: none / full board - no relaxation applied.

GATE: 1 error / 3 warnings

## Findings

### E1 (error) - latch arms at any setpoint: SP_ZERO senses the clamped node
- Refs U504B, Q401, R403, U401, U506. Net /DAC_OUT.
- U504B (TLV7022) compares SPZ_P (24.75 mV) against /DAC_OUT on IN- (pin 6),
  and SP_ZERO -> U511 -> SP_ZERO_D is the D input of the latch U506.
- /DAC_OUT is the node after R403 (1k from DAC_VOUT). Q401 (gate CLAMP_G)
  clamps exactly that node to GND while the latch is tripped. Ledger entry
  loop-dac-clamp gives 16.4 mV (3.28 mA in 5 ohm Rds) - below the 24.75 mV
  threshold. So while tripped SP_ZERO is always true, whatever U401 outputs.
- Result: RESET arms the latch with any DAC code, including the MCP4725
  EEPROM power-up value or a setpoint the firmware wrote while tripped. On
  arming, Q401 releases and the whole setpoint steps onto both loops.
- Breaks requirements.md ("RESET clears it only while the setpoint is zero")
  and brief/safety.md ("only the board's RESET button clears it, and only
  while the setpoint is zero").
- The architecture is wrong as well: sheets.md routes "DAC_OUT | loop ->
  safety | for SP_ZERO". Fix: sense DAC_VOUT (U401 pin 1, before R403), then
  bring the new net through the loop/safety sheet pins and the ledger
  sp-zero entry.

### W1 (warning) - firmware can mask a trip source
- Refs U201, D501, D502, U501-U503, U507. CMP_COIL (IO47), CMP_OC (IO48),
  CMP_OT (IO41) and LOOP_OK (IO42) are BAT54A cathodes on the trip bus, and
  they go to ESP32-S3 GPIOs with no series resistor.
- If a GPIO is set to output-high (firmware bug, wrong pin init), it fights
  the TLV7022 open-drain sink (the part JSON has no sink-current spec) or the
  74LVC2G14 push-pull LOOP_OK. That can hold the node above the U510 VT+ and
  mask a hardware trip, which breaks "firmware can trip, never clear".
- TRIP_SENSE already has R546 1k. Suggest 1k-10k in series at each of these
  four GPIOs.

### W2 (warning) - LP2985 output cap at the minimum before derating
- Refs U104, C113, C114. C113 is 2.2 uF X5R 0603 16 V (C23630), exactly the
  LP2985 2.2 uF minimum COUT. At 5 V bias it derates to well under 2.2 uF
  (estimate, the part JSON has no bias curve), so stability depends on C114
  1 uF (the XC6206 CIN) and the scattered 100 nF decouplers.
- Ledger pwr-fixed-ldo-caps derates the LDL1117 COUT but not the LP2985.
  Suggest 4.7 uF, or a 1206 / 25 V 2.2 uF part, plus a derated-COUT ledger
  row.

### W3 (warning) - INA333 REF pins not buffered
- Refs U301, U302, U305, U505. Both INA333 REF pins (pin 5) sit on REF_2V5,
  the REF3325 output, which also feeds the ADS1220 REFP0/AIN2 and the
  comparators.
- blocks.md says "REF pin from the 2.5 V buffer", and the INA333 datasheet
  asks for a low-impedance, op-amp-driven REF. The buffer U505B exists
  (REF_BUF_2V5), but only the safety dividers use it.
- Risk is low: the REF3325 output is low impedance and the REF currents are
  small. Either move the REF pins to a buffered net, or record the deviation
  with a CMRR/gain-error figure.

## Look-hardest items

### 1. Hardware safety latch vs brief/safety.md
| Requirement | Verdict | Evidence |
|---|---|---|
| Powers up tripped | PASS | U509 TPS3106 POR_OK_N low for about 130 ms (open drain, verified vs C129324.json); TRIP_REQ pulled up by R543 10k so ESP reset/unpowered drives Q501 on; bus low -> U510 -> TRIP_RD_N low -> U506 /RD. |
| RESET arms only at zero setpoint | FAIL | E1. |
| Firmware can trip, never clear | PASS with W1 | Firmware trips via TRIP_REQ/Q501 and by stopping WDOG_KICK (U508 74LVC1G123, edge-triggered B, so a static level cannot hold it; tW = 49.9k x 1 uF = 49.9 ms, K=1 is a typical graph value). Firmware has no path to CP or /SD (/SD tied +3V3). |
| Every trip source pulls the bus | PASS | D501 (CMP_COIL, CMP_OC), D502 (CMP_OT, LOOP_OK), D503 (WDOG_OK_N, POR_OK_N), Q501 (TRIP_REQ), SW502 TRIP (A,B=TRIP_BUS, C,D=GND), R542 10k pull-up. |
| Clamps on by default | PASS | R416 100k pulls CLAMP_G to +12V; only Q404 (gate ARMED, R417 10k pull-down) removes it. Q401/Q402/Q403 clamp DAC_OUT/Q1G/Q2G. U403 UCC27517 IN+ = ARMED, IN- = GND, so Q3G is low when not armed. |
| Latch pinout | PASS | U506 74LVC1G74 vs C458768.json: 1 CP, 2 D, 3 /Q=TRIPPED, 5 Q=ARMED, 6 /RD, 7 /SD, 8 VCC. U507/U510/U511 74LVC2G14 vs C6085.json: pass. |
| RESET edge | PASS | SW501 low -> U507 inverts -> rising CP on press; R548/C511 10k/1 uF debounce. At power-up CP falls (no edge), and /RD is held low by POR. |

### 2. Analog current loops
- U402 OPA2188 on +12V_A. Inputs sit at 0-75 mV, inside V- .. V+ - 1.5 V.
  The output swings to within 0.35 V of the rail into 10k, which is below the
  MOSFET Vth. PASS.
- Integrators: Rin 1k, Cf 10 nF, Rf 1k (R408/R409, C406/C407, R410/R411).
  R412/R413 100 ohm to Q1G/Q2G, R414/R415 10k G-S, D401/D402 BZT52C15 gate
  clamps. C408/C409 are DNP, which matches the blocks.md AC-tie option. PASS.
- Anti-windup: R420/R421 1M from CLAMP_G into INN1/INN2. While tripped they
  drive the integrators to output low. When armed, CLAMP_G sits at about
  0 V, so the input error is 0.17 mV (ledger loop-aw-*). PASS.
- Setpoint divider: R404/R406 43.2k 0.1 % and R405/R407 1.0k 0.1 % return
  to S1_N/S2_N, the shunt Kelvin low side, not GND. PASS.

### 3. Abs-max on IC pins vs rails
| Part | Rail | Rating | Verdict |
|---|---|---|---|
| MT3608 U103 | VBUS 5 V, EN tied to VBUS | EN 26 V | PASS; FB 0.6 V -> 11.79 V (ledger 11.34-12.26 V) |
| UCC27517 U403 | +12V | VDD 20 V | PASS; C404 100 nF + C405 1 uF |
| OPA2188 U402 | +12V_A | 36 V | PASS |
| LP2985 U104 | LDO5_IN about 11 V | VIN 16 V | PASS |
| XC6206 U105 | +5V_A | VIN 7 V | PASS |
| LDL1117 U101 | VBUS | - | PASS |
| INA333 U301/U302 | +5V_A | 7 V; inputs rail +0.3 V | PASS: BAV99 clamps to +5V_A plus 10k series (R303-R305) keep the clamp current under 10 mA |
| ADS1220 U303/U304 | AVDD +5V_A, DVDD +3V3 | 7 V | PASS |
| REF3325 U305 | +5V_A | - | PASS; total COUT 1 uF (0.1-10 uF allowed) |
| OPA2333 U306/U505 | +5V_A / X40_VCC | 7 V | PASS |
| TLV7022 U501-U504 | +5V_A; open-drain outputs pulled to +3V3 | pull-up up to 7 V | PASS |
| MAX31865 U307 | +3V3 | - | PASS |
| MCP4725 U401 | +3V3_A | - | PASS; clamp draws 3.3 mA vs 25 mA abs |
| 74LVC parts, TPS3106 | +3V3 | - | PASS; TPS3106 SENSE about 0.49 V at the 4.22 V trip |
| ESP32-S3 VBAT_MON | 100k/300k, 3.65 V cell -> 2.74 V | VDD + 0.3 V | PASS |

### 4. Connectors, diodes and LEDs
- Connector pin order vs the mating part: J101 USB-C (CC 5.1k Rd, USBLC6 on
  D+/D-), J201 UART, J601 J_TAP, J602 J_SHUNT, J603 J_GATE (Q1G, Q2G, Q3G,
  Q1S, Q2S, GND), J604 J_HALL, J605 J_RTD, J606 J_NTC, J607 J_VBAT (cell-
  is the star point via NT601), J608 J_LOOP, J609 J_HEAT, J610 J_FAN
  (GND-sw, +12V, TACH, PWM = standard 4-pin). PASS, as listed in
  requirements.md and DESIGN.md.
- Polarity: D101 SS14 boost (A=BST_SW, K=+12V); D601 (K=HEAT_P, A=HEAT_D);
  D602 (K=+12V, A=FAN_RTN); D603 BAT54A (A=FAN_CHG, K=FAN_LS_G peak hold);
  D604 BAV99 (GND / FAN_TACH / +3V3); D301-D303 BAV99 tap clamps; D401/D402
  zener; LEDs D201, D510, D511 anode to source; C101 tantalum + to VBUS.
  PASS.
- Library pin numbering for BAT54A (1 K, 2 K, 3 A), BAV99 and USBLC6-2SC6
  matches the netlist use and parts/*.json. Only USBLC6 (C7519) has a
  datasheet pinout in its JSON. BAT54A and BAV99 have no datasheet pin table
  on file: UNVERIFIED.
- Switches: TS-1187A C318884 (A-B and C-D internally joined). SW501/SW502
  wire A,B vs C,D; SW201/SW202 are wired diagonally (A vs D). Both work.
  PASS.

## ESP32-S3 pin map (DESIGN.md sec 3.3)
The netlist matches the fixed map: IO1 COIL_FAST, IO2 I1_MON, IO4 I2_MON,
IO5 HALL, IO6 NTC_HS, IO7 VBAT_MON, IO8 VREF_MON, IO9-IO14 and IO21 SPI/ADC,
IO15 WDOG_KICK, IO16 TRIP_REQ, IO17/18 I2C, IO19/20 USB, IO35-IO42 as listed,
IO47/48 CMP_COIL/CMP_OC, IO0 BOOT. IO3, IO45 and IO46 (strapping pins) are
unconnected. PASS.

## netlist_audit verdicts (23 findings)
- 0-4 diffpair_naming (USB_DP/DN, COIL_P/CT/N, Q1G/Q1S, Q2G/Q2S): harmless,
  naming only. The pairs are declared in constraints.
- 5-16 "looks differential, partner missing" (USB_DP, COILHI_P, COILLO_P,
  NOPEN_P, OC1_P, OC2_P, OT_P, POR_OK_N, SPZ_P, SWS_P, WDOG_OK_N, HEAT_P):
  harmless. These are single-ended nodes whose names end in _P or _N
  (comparator + inputs, active-low names).
- 17 power_undeclared /power/LDO5_IN: harmless. It is about 11 V, under the
  LP2985 16 V abs max. Suggest declaring it in constraints power[].
- 18-21 symbol_pinmap BAV99 D301-D303, D604: the topology used is right for
  the aiee pin order (1 A, 2 K, 3 common). Datasheet UNVERIFIED (no pin
  table in the part JSON).
- 22 info pin_open U509.3 /MR: harmless. /MR has an internal pull-up
  (C129324.json).
- not_judged rail_over +3V3_A: harmless. The loads are MCP4725 (under 1 mA)
  and the Hall sensor. Ledger pwr-ldo-3v3a gives 24 mW.
- power_switches_not_judged (5): these are the clamp/trip NMOS with gates on
  internal logic nets (CLAMP_G, ARMED, TRIP_REQ, FAN_PWM). Reviewed by hand
  above: harmless.

## ERC
0 errors / 0 warnings, and reports/erc-waivers.md keeps no waivers.

## Ledger (check-calcs-root.json)
- Status pass: 0 errors, 8 warnings, 2 info.
- The 8 warnings are all target_missing on the top-level entries
  oc-threshold, win-low, ina-gain, setpoint-div, ot-threshold and cmp-hyst
  (R_HYST, R_IN_CMP, R_PU_CMP). Each has a bound sheet-level twin
  (safety-oc1-threshold, safety-win-low, af-ina1-gain,
  loop-setpoint-div-1/2, safety-ot-threshold, safety-hyst-*). Verdict:
  harmless stale duplicates; suggest deleting them from design/calcs.yaml.
- The 2 info rows (coil-fast-aa, af-coil-fast-aa, settle_headroom -0.996
  with override): accepted. The 10 nF hold cap charge-sharing error is 2e-4,
  and the comparator, not the ESP ADC, makes the trip.
- Note: loop-dac-clamp (16.4 mV) is the number that proves E1. No ledger row
  ties it against sp-zero.

## Notes (not gated)
- MAX31865: the optional 10M RTDIN+ -> BIAS resistor for broken-lead
  detection is not fitted. Open-RTD detection then relies on the REFIN/RTDIN
  thresholds alone.
- USB-C: sink with 5.1k Rd only. The board cannot see the source's current
  advertisement, and DESIGN.md already documents the 2 A supply caveat.
- PDF: no unconnected-looking wires or overlapping labels were found that
  change the netlist. Root sheet: HEAT_P carries a PWR_FLAG. Page 3 has
  overlapping text near R106/FB102 ("600R/100MHz" over LDO5_DROP); cosmetic.

## UNVERIFIED
- BAT54A and BAV99 pinouts against a maker datasheet (none on file).
- LP2985 COUT effective value after DC bias (no bias curve in C23630.json).
- TLV7022 output sink capability against a GPIO driving high (not in
  C2862588.json).
- 74LVC1G123 K factor at 1 uF (typical graph only).
- MCP4725 EEPROM power-up behaviour is from the part family, not a quoted
  JSON field.
