# coil-driver: block architecture (P2)

Source: brief/DESIGN.md 3.x and brief/safety.md (both refreshed from the
project copies with the 72 mV OC change, the single heater driver and the
edge-interrupt CMP_* lines). P1 research was skipped: the brief fixes the
blocks. Part names below are classes or examples; P3 picks the MPNs and
must keep the function and the margins given here. Numbers are backed by
design/calcs.yaml (ledger passes).

## Diagram

```mermaid
flowchart LR
  subgraph PWR[power]
    USB[J101 USB-C 5V sink\n5.1k CC, ESD, 47u bulk] --> LDO33[U101 LDO +3V3 1A]
    USB --> BST[U103 boost 5->12V 0.4A]
    BST --> LDO5A[U104 LDO +5V_A low noise]
    BST --> V12A[FB +12V_A filter]
    LDO5A --> LDO33A[U105 LDO +3V3_A]
  end
  subgraph MCU[mcu]
    ESP[U201 ESP32-S3-WROOM-1-N8\nUSB host link]
  end
  subgraph AFE[analog_front]
    TAP[coil taps] --> INA[U301/U302 INA333 G=100\nREF 2.5V]
    INA --> ADC1[U303 ADS1220 #1]
    HALL[Hall /0.75] --> ADC1
    SHUNT[shunt Kelvin S1,S2] --> ADC2[U304 ADS1220 #2 PGA bypass G4]
    SHUNT --> X40[U306 OPA2333 x40 diff amps]
    REF[U305 REF3325 2.5V]
    RTD[U307 MAX31865 PT100]
  end
  subgraph SAF[safety]
    THR[U505 threshold ref 3.5V and 2.5V buffer]
    CMP[U501-U504 comparators\nwindow, OC x2, OT, NTC open,\nSW_SENSE, SP_ZERO]
    LATCH[U506 74LVC1G74 latch]
    WDOG[U508 74LVC1G123 watchdog 50ms]
    POR[U509 TPS3106 dual supervisor]
  end
  subgraph LOOP[loop]
    DAC[U401 MCP4725] --> SPDIV[setpoint dividers 43.2k/1k]
    SPDIV --> OPA[U402 OPA2188 x2]
    OPA --> GATES[J_GATE Q1G Q2G]
    CLAMPS[DAC clamp + gate pull-downs]
    Q3DRV[U403 UCC27517 Q3 driver]
  end
  subgraph IO[io]
    HEAT[PTC 0.75A + NMOS + JP heater select]
    FAN[fan low side + PWM]
  end
  INA -->|COIL_FAST| ESP
  INA --> CMP
  X40 -->|I1_MON I2_MON| ESP
  X40 --> CMP
  ADC1 & ADC2 & RTD -->|SPI| ESP
  ESP -->|I2C| DAC
  ESP -->|WDOG_KICK| WDOG
  ESP -->|TRIP_REQ| LATCH
  CMP -->|/COIL_OK /OC_OK /OT_OK| LATCH
  CMP -->|CMP_COIL CMP_OC CMP_OT| ESP
  WDOG --> LATCH
  POR --> LATCH
  LATCH -->|ARMED / CLAMP_G| CLAMPS
  LATCH -->|ARMED| Q3DRV
  LATCH -->|TRIP_SENSE| ESP
  ESP -->|HEATER_EN1 FAN_PWM| IO
  REF --> INA & THR & ADC1 & ADC2
```

## Blocks

**USB-C power entry (power).** USB-C receptacle, sink only, 5.1k on CC1 and
CC2, USB 2.0 D+/D- to the ESP native USB through a USBLC6-2-class ESD array.
The input ceramic (10 uF, about 6 uF at 5 V) rings to 8.7 V on a hot plug
(hotplug calc: zeta 0.17), over the 6.5 V LDO abs-max. Fixed with a 47 uF
bulk cap with 0.1-0.3 ohm ESR (polymer or tantalum, 10 V or more): the ring
is fully damped, peak 5.5 V, headroom 1.0 V. No TVS needed for the plug
event; the ESD array covers the data pins. VBUS budget is in power_tree.md.

**+3V3 logic LDO (power).** 1 A-class LDO, VIN abs-max >= 6.5 V, dropout
<= 0.6 V at 0.6 A, SOT-223 (prefer, for heat). 0.4 A average gives Pd 0.78 W,
Tj 87 C at 40 C ambient (38 C headroom). Feeds the ESP, latch logic, comparator
pull-ups, x40 amps (through an RC branch), ADS1220 DVDD, MAX31865.

**+12V boost (power).** Non-synchronous boost IC, 1.2 MHz class, switch limit
>= 2 A, VIN to >= 6.5 V abs-max (MT3608 / TPS61085 class), 10 uH, Schottky,
>= 10 uF effective at 12 V. Worst case at 4.5 V in: duty 0.68, peak inductor
1.38 A (49 % under a 2 A limit), max 0.6 A out. Loads: fan 0.3 A, OPA2188,
Q3 driver, CLAMP_G pull-up, +5V_A LDO. +12V_A for the OPA2188 goes through a
ferrite and 10 uF.

**+5V_A analog LDO (power).** Low-noise LDO from +12V, VIN max >= 16 V
(LP2985-5.0 class; P4 re-review W2 moved it to the 30 V TPS70950 so the
16.7 V D102 clamp is inside its rating), after a ferrite + 1 uF prefilter. 40 mA gives 0.31 W,
Tj 101 C in SOT-23-5 (24 C headroom; prefer a SOT-89 or DFN with pad if P3
finds theta_ja over 200 C/W). Feeds both INA333, the comparators, REF3325,
ADS1220 AVDD, the threshold buffer and +3V3_A.

**+3V3_A LDO (power).** Small LDO from +5V_A, 15 mA, for the Hall sensor on
J_HALL and the MCP4725 (and its I2C pull-ups). Quiet and isolated from the
ESP's WiFi/USB current steps.

**MCU (mcu).** ESP32-S3-WROOM-1-N8, GPIO map exactly as brief 3.3 (see
sheets.md). EN RC 10k/1 uF plus reset button, BOOT button on GPIO0, UART0
(43/44) to a test header, power LED. Antenna at a board edge with the module's
keepout. Pin notes for the firmware HAL:
- CMP_COIL (47), CMP_OC (48), CMP_OT (41) are open-drain comparator groups
  pulled up to +3V3: HIGH = OK, LOW = fault (a falling edge is the trip
  cause). No RC on them; 33 mV hysteresis on every comparator.
- LOOP_OK (42) comes from a 74LVC2G14 Schmitt output: HIGH = loop closed.
- TRIP_SENSE (38): HIGH = tripped.
- TRIP_REQ (16): HIGH = trip; 10k pull-up so a reset or unprogrammed ESP trips.
  Firmware drives it LOW to allow arming.
- WDOG_KICK (15): toggle every 10 ms (a rising edge every 20 ms); 100k pull-down.
- HEATER_EN1 (39): HIGH = heater on; 100k pull-down.
- FAN_PWM (40): HIGH = fan powered and pin 4 pulled low; firmware writes the
  inverted duty at 25 kHz (4-wire) or uses <= 100 Hz chopping (3-wire). 10k
  pull-up so the fan is powered while the ESP is in reset.
- ADS1220 #2 must use PGA bypass (gain 1, 2 or 4; gain 4 chosen) and both
  ADS1220 use the external REF (REFP0/REFN0). The Hall conversion on #1
  (AIN3-AVSS) also needs PGA bypass.
- MCP4725: write EEPROM 0 so the DAC powers up at zero.
- Setpoint: cap the DAC code at the 69.8 mV firmware limit (full scale is
  71.4 mV, the OC trip 72 mV). Write DAC 0 before a latch RESET: SP_ZERO
  releases at 32.8-44.2 mV and turns off by about 65 mV, so a live setpoint
  must not be left on. Bring-up: measure DAC_VOUT at code 0 (must read under
  the 24.75 mV that SP_ZERO allows).
- Re-arm no sooner than 30 ms after a trip (loop integrator unwind).
- ADS1220 #2 runs at 20 SPS, not the 2000 SPS turbo mode. Drive each ADC CS
  high when idle and never tri-state it.
- Fan duty at most about 95 %. On a 2 A USB supply, don't run the fan at
  full and the heater together (3 A supply recommended).
- Trip thresholds the firmware should expect: coil window 9.5-10 mV, OC
  71.9 mV per shunt (48 A), OT 78.3-79.9 C, NTC open near -9 C.
- J_HALL keeps the DESIGN.md pin order, so the sensor cable crosses two wires.

**Coil front end (analog_front).** J_TAP (coil+, coil-, centre tap, shield)
-> 10k series per tap + BAV99-class clamp to +5V_A/GND -> two INA333 (INA1
across the whole coil, INA2 across one half), G = 100 (Rg 1.01k 0.1 %), REF pin on REF_2V5 directly (the node ADS AIN2 measures, so INA REF and the AIN2 return track each other; P4 decision). Inputs
sit at about 3.2 V CM on a 5 V supply (INA333 CM limit about V+ - 0.1 V at
Vout = REF; P4 sim candidate). Outputs 0-5 V: ADS1220 #1 AIN0/AIN1, AIN2 =
REF; the window comparators see the undivided output; COIL_FAST to GPIO1
through 10k/15k (0.6, 3.0 V at 5 V in) and 10 nF (fc 2.65 kHz). The
anti-alias settle-time check is overridden in the ledger: the 10 nF is about
5000x the ESP sample cap, so the sample is charge-shared (0.8 LSB).

**Hall (analog_front).** DRV5055A2-class on +3V3_A, 30 mV/mT, about +/-42 mT
(brief needs >= +/-30 mT; 27.5 mT at 120 A). A3 (about +/-85 mT) is the
fallback. Output through 10k/30k (0.75): +42 mT = 2.33 V, under the 2.5 V
ADS1220 reference (a 1:1 feed would clip at +28 mT, under the 30 mT spec).
The divided node goes to ADS1220 #1 AIN3 (vs AVSS, PGA bypass) and to
GPIO5 (HALL).

**Shunt measurement (analog_front).** J_SHUNT S1+/S1-/S2+/S2- Kelvin pairs
from the off-board 1.5 mOhm (50 A / 75 mV) shunts. Two paths:
- ADS1220 #2, AIN0-1 and AIN2-3, PGA bypassed, gain 4 (+/-625 mV FS).
  RC 1k + 100 nF differential filters.
- OPA2333-class dual, each a difference amp Rg 4.99k / Rf 200k 0.1 %
  (gain 40.08), on +3V3. 72 mV (48 A) gives 2.886 V, 0.36 V under the
  3.25 V output swing; full scale before the rail is 54 A (12.6 % over 48 A).
  Decision: keep x40 on +3V3 (the output can never exceed the ESP's 3.6 V,
  so no clamp needed). Bandwidth 8.5 kHz. Outputs feed the OC comparators
  directly and I1_MON/I2_MON (GPIO2/4) through 1k + 10 nF.

**REF (analog_front).** REF3325 2.5 V, 0.15 % on +5V_A. Feeds the INA333
REF pins (directly: two 100k-class REF loads, 50 uA, on a 10 mA reference), both ADS1220 REFP0, VREF_MON (GPIO8 via 10k;
firmware window 2.45-2.55 V) and the threshold reference.

**RTD (analog_front).** MAX31865 on +3V3 for the PT100 on J_RTD (4-wire),
Rref 400 ohm 0.1 %, SPI shared with the ADS1220s (CS_RTD 14, DRDY_RTD 21).

**Threshold reference (safety).** OPA2333-class dual on +5V_A. A: 1.388 x REF
= 3.470 V (3.92k / 10.1k; window high). B: unity buffer of REF. All thresholds are
ratiometric to REF, each from its own divider (no cross-coupling). The window,
OC and OT dividers are 0.1 % thin film so the worst-case trips stay on the safe
side of each limit (log/P4):
| threshold | from | divider | value |
|---|---|---|---|
| window high | 3.47 V | direct | 3.470 V (+0.97 V; trips 9.5-10 mV of coil) |
| window low | 3.47 V | 12.4k / 10k | 1.549 V (-0.95 V; trips 9.5-10 mV of coil) |
| OC (each shunt) | 3.47 V | 2.05k / 10k | 2.880 V = 71.9 mV at the shunt |
| OT 80 C | 2.5 V | 23.7k / 10k | 0.742 V (trips 78.3-79.9 C with hysteresis) |
| NTC open | 2.5 V | 1.0k / 15k | 2.344 V (trips near -9 C) |
| SW_SENSE | 2.5 V | 10k / 10k | 1.25 V |
| SP_ZERO | 2.5 V | 100k / 1.0k | 24.8 mV |

**Comparators (safety).** Four dual open-drain rail-to-rail-input
comparators on +5V_A (TLV7022 class; P3 checks the 0-5 V CM range and the
pull-up rail), 10k pull-ups to +3V3. Every channel has hysteresis: 10k in
series with the threshold (or signal) on +, 1M from the output to +
(33 mV at the comparator = 0.33 mV of coil voltage, 0.55 A of shunt current).
Channels: COIL_HI, COIL_LO, OC1, OC2, OT, NTC_OPEN, SW_SENSE, SP_ZERO. The
outputs of a group are wire-ANDed: COIL_HI+COIL_LO -> /COIL_OK (GPIO47),
OC1+OC2 -> /OC_OK (GPIO48), OT+NTC_OPEN -> /OT_OK (GPIO41). No RC after
the comparators, so the GPIO edge-interrupt inputs see one clean edge.

**Heatsink NTC (safety).** 10k B3950 on J_NTC, low side, 3.3k bias from REF
(ntc calc: 2.28 V at 0 C, 1.88 V at 25 C, 0.44 V at 100 C; 0.695 V at 80 C;
>= 16 counts/C on the ESP). Node to NTC_HS (GPIO6) and the OT and NTC-open
comparators.

**Safety latch (safety).** 74LVC1G74 on +3V3: Q = ARMED, /Q = TRIPPED, /PRE
tied high. /CLR is the trip bus (10k pull-up to +3V3), a diode-AND (BAT54A
class, anodes on the bus): /COIL_OK, /OC_OK, /OT_OK, LOOP_OK, /WDOG_OK and
/POR_OK each pull it low. The TRIP_REQ NMOS (gate = GPIO16, 10k pull-up) and
the TRIP button pull the bus directly. D = SP_ZERO (high when the DAC output
is under 25 mV, sensed at the DAC pin DAC_VOUT before R403 and the clamp), CLK = RESET button through 10k/1 uF and a 74LVC2G14 Schmitt
gate (the other half makes LOOP_OK). So:
- power-up: /POR_OK (TPS3106 dual supervisor: VDD on +3V3, SENSE on +5V_A via 100k/15k (trips by 3.77 V, releases by 4.64 V), open-drain pulled to +3V3 only, 65 ms
  delay) holds /CLR low; the 10k pull-down on ARMED (R417, loop sheet, at the UCC27517 input) covers the time before
  +3V3 is valid -> powers up tripped.
- /WDOG_OK is low until the first kick, so nothing arms before firmware runs.
- RESET clocks D: arms only while the setpoint is zero and every trip source
  is released (/CLR dominates the clock).
- Firmware can pull the bus (TRIP_REQ) but has no path to CLK or D except
  the setpoint itself, which must be zero: it can trip, never clear.
- Clean edges into the latch: the trip bus reaches /CLR through U510 and
  SP_ZERO reaches D through U511 (each a 74LVC2G14 with its two Schmitt
  gates in series, so the sense is kept). The diode-AND bus and the
  open-drain comparator outputs ramp slowly; the 74LVC1G74 inputs are not
  Schmitt.

**Latch outputs (safety/loop).** ARMED drives an NMOS that pulls CLAMP_G low;
CLAMP_G has a 100k pull-up to +12V, so the clamps are on by default
(including while +12V rises). CLAMP_G drives three NMOS clamps: the DAC
output (after a 1k series R), Q1 gate and Q2 gate (at the J_GATE side of the
100 ohm). ARMED also drives the Q3 driver input and the green LED. TRIPPED
drives TRIP_SENSE (GPIO38, 1k) and the red LED (680 ohm, 1.9 mA).

**Watchdog (safety).** 74LVC1G123 retriggerable one-shot: B = WDOG_KICK,
/A = GND, /CLR = /POR_OK, Rext 49.9k / Cext 1 uF -> tw about 50 ms (P3 checks
the datasheet K at 1 uF). Q = /WDOG_OK. A stuck-high, stuck-low or reset ESP
stops the edges and trips in <= 50 ms.

**Arm loop (safety).** J_LOOP 2 pins: the loop node has a 10k pull-up to
+3V3 and the far pin goes to GND through three contacts in series, all off the board:
the key, the lid reed sensor and a normally closed 70 C ballast thermostat. Open = high.
RC 1k / 100 nF (ESD and bounce) into the 74LVC2G14 Schmitt -> LOOP_OK
(high = closed) to GPIO42 and to the trip bus. The Schmitt gives clean edges
behind the RC.

**Setpoint DAC (loop).** MCP4725 on +3V3_A, I2C at 400 kHz (2.2k pull-ups to
+3V3_A, rise 93 ns), 0-3.3 V, 3.157 V at the divider tops after the 1k series R -> per channel
43.2k / 1.0k 0.1 % -> 0-71.4 mV (over the 69.8 mV firmware limit, under the
72 mV trip; firmware caps the DAC code).
The divider bottom returns to the Sx- Kelvin, so the setpoint is referred to
the shunt's own low end (cancels about 97.7 % of the cable drop). The DAC
clamp NMOS sits after a 1k series R at the divider top.

**Channel loops (loop).** OPA2188 dual on +12V_A. Per channel: + = SETx,
- = Sx+ Kelvin through 1k, integrator compensation (Rf 1k + Cf 47 nF from
output to the summing node INNx, zero at 3.4 kHz), and a 1k series R from
INNx to the amp's - pin (R422/R423) that keeps the input diode current
under 5 mA on a trip; output -> 100 ohm -> J_GATE QxG. Anti-windup: 1M from CLAMP_G to each -IN
(R420/R421), so while the clamps are on the integrator runs down to GND
instead of up into the gate clamp; armed, it adds <= 0.24 % setpoint error.
The 100 ohm and the MOSFET Ciss form the
pole the compensation works around: P4 sim (phase margin >= 45 deg, step
overshoot < 10 %). Cf was 10 nF and gave 36 deg and 34 %; at 47 nF
kicad/sims/u402_loop.cir and u402_step.cir give 64-66 deg and 4-5.5 %.

**Gate return and Kelvin topology.** QxS (J_GATE) carries only a 10k G-S
pull-down and a 15 V G-S zener at the board; it has no DC tie to board GND (a
DNP 100 nF to GND is the AC tie option). The J_GATE GND pin is the cable
shield, tied at the board end only. Board GND meets the power return at one
point only: J_VBAT cell- (>= 0.5 mm^2 lead, twisted with cell+). The cell+
sense lead is fused at the cell end. Shunt and tap pairs route as Kelvin pairs
(constraints.json).

**Q3 switch drive (loop).** UCC27517-class low-side driver on +12V (UVLO
about 4 V, TTL input from ARMED, 10k input pull-down), 10 ohm gate R, 10k G-S
at the connector. Q3's source sits 0.2-3.4 V above GND, so Vgs = 8.6-11.8 V:
fine for a standard 10 V-rated TO-247 (prefer one with Rds(on) given at 8 V or
accept about +10 %). Peak 0.96 A (4x under 4 A). SW_SENSE (GPIO37) = Q3G / 4
(30k/10k) vs 1.25 V on the spare comparator, push-pull pull-up to +3V3.

**Heater (io).** VBUS -> PTC (0.75 A hold, see below) -> HEAT_P -> J_HEAT
H1+ and H2+. AO3400-class logic NMOS, gate = HEATER_EN1 (GPIO39) via 100 ohm,
100k pull-down. JP601 (3-pin, 2-way jumper) connects the NMOS drain to H1- or
H2-. Schottky freewheel across HEAT_P to the drain. Firmware limits pulses to
2 s.

**Fan (io).** J_FAN 4-pin: pin 1 GND (through the low-side NMOS), 2 +12V,
3 tach (test point only, 10k pull-up to +3V3 via a 3.3 V clamp), 4 PWM. FAN_PWM
drives an open-drain NMOS on pin 4 (inverted duty) and the low-side NMOS
gate through a diode with fast charge and a ~1 ms hold (100k / 10 nF). At
25 kHz the low side stays on (4-wire PWM); at <= 100 Hz it chops GND
(3-wire fans). Freewheel diode.

**VBAT monitor (io/mcu).** J_VBAT cell+ sense -> 100k / 300k -> 100 nF ->
VBAT_MON (GPIO7): 3.65 V reads 2.74 V.

## Decisions and changes against the brief

- OC trip moved to 72 mV per shunt (48 A) per coordinator: x40 stays on
  +3V3, 2.886 V threshold with 0.36 V swing headroom (ledger shunt-x40,
  opamp-x40, safety-oc1-threshold).
- One heater driver (HEATER_EN1) plus a 2-way jumper on J_HEAT.
- Clean edges on CMP_OC/CMP_OT/CMP_COIL/LOOP_OK: hysteresis on every
  comparator, no RC after a comparator, LOOP_OK behind a Schmitt.
- Spec relaxed: ADS1220 #2 "PGA on, gain 16-32" -> PGA bypassed, gain 4, because
  the shunt common mode (about 0 V vs AVSS) is outside the PGA input range
  (AVSS + 0.2 V). 24-bit at +/-625 mV still resolves 75 uV of shunt to well
  under 1 mA.
- Spec changed: heater PTC 500 mA -> 0.75 A hold, because a 0.5 A heater load
  on a 500 mA hold PTC at 40 C would trip on its own load (fuse calc: 0.54 A
  allowed, 8.7 % headroom with 0.75 A).
- Hall fed through a 0.75 divider so the +/-30 mT spec fits the 2.5 V
  ADS1220 reference.
- No power part on the board; no board trace over 2 A (VBUS entry); the coil
  current lives on the cables.

## Rejected

- Two-NOR latch: the 74LVC1G74 gives the D-gated RESET (setpoint zero) in one
  part and a dominant asynchronous clear.
- Bootstrap or isolated Q3 drive: not needed, Q3's source is under 3.4 V.
- x40 on +5V_A: would let I1_MON/I2_MON exceed the ESP's 3.6 V abs-max.
- 2-layer: see stackup.md.
