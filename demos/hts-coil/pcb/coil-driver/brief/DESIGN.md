# hts-coil: design

This demo winds two 50-turn pancake coils from 4 mm REBCO tape, cools them in liquid nitrogen and drives them with up to 90 A from one LiFePO4 cell.
- **The pair.** One coil is wound with no insulation between turns (NI). The other has Kapton co-wound between turns (INS).
- **What it measures:**
  - critical current Ic and the n-value of each coil;
  - the field each coil makes;
  - the NI coil's charging delay (field lagging current);
  - what a heater-triggered quench does to each coil.

The reactor question it answers at bench scale: can NI windings protect themselves, and can a detector catch a quench in an insulated coil before it burns? These are the two magnet-protection strategies for an HTS tokamak. The CFS/MIT TF model coil is the full-scale reference (see `../README.md`).

Safety is in `safety.md`, written first. This file is the single spec for the CAD (`cad/`), the board (`pcb/coil-driver/`), the firmware (`sw/firmware/`) and the host software (`sw/host/`).

## 1. Coil

| Quantity | Value | Basis |
|---|---|---|
| Tape | 4 mm REBCO, 0.10-0.135 mm thick, copper stabilised | Fujikura FYSC-SCH04 is 4 mm × 0.13 mm, Ic ≥ 165 A at 77 K self-field (`../README.md` [^fuji]) |
| Turns N | 50 per coil | Decided: enough field to see with a Hall sensor outside the cryostat, short enough to fit in about 6 m of tape per coil |
| Inner radius | 15 mm | Decided: about 7× above the minimum bend radius quoted for REBCO tape by makers (typically 10-15 mm diameter; checked again against the bought tape's sheet) |
| Insulation (INS coil) | 3M 5413 polyimide tape, 1/4 in (6.35 mm) wide, 0.069 mm thick with its adhesive, co-wound | Decided: the narrowest polyimide tape found on sale (no 5 mm width was found); it overhangs the 4 mm tape by about 1.2 mm each side, so the INS former's gap is 6.8 mm instead of 4.4 mm |
| Turn pitch | NI: tape thickness, 0.10-0.135 mm. INS: tape + insulation, 0.13 + 0.069 ≈ 0.20 mm | |
| Outer radius | NI 20.0-21.75 mm; INS about 25.0 mm | r_in + N × pitch |
| Tape per coil | NI 5.5-5.8 m, INS 6.3 m wound, plus 2 × 0.25 m of tails: about 6.3 m and 6.8 m | $\sum 2\pi r_i$ |
| Inductance L | NI 124 µH (0.10 mm) to 123 µH (0.135 mm); INS 123 µH | Turn-by-turn sum of mutual inductances (elliptic integrals), each turn split into 8 filaments across the tape width, `sw/host/hts_host/coil.py`. A one-filament sum gives 152 µH and is wrong for a 4 mm tape |
| Centre field per amp | NI 1.80 mT/A (0.10 mm) to 1.72 mT/A (0.135 mm); INS 1.60 mT/A | Sum of loop fields on axis |
| Centre field at 60 A / 90 A | NI 108 mT / 162 mT; INS 96 mT / 144 mT | |
| Field on axis at the Hall sensor | NI (sensor 30.2 mm from the mid-plane): 0.227-0.240 mT/A, about 14 mT at 60 A. INS (31.4 mm): 0.241 mT/A. Firmware `cal` measures it | Sum of loop fields on axis; distances from §6 |
| Stored energy | 0.22 J at 60 A, 0.50 J at 90 A | $\tfrac12 L I^2$ |
| Expected coil Ic | 60-120 A | Decided estimate: 40-70 % of the tape's 165 A self-field Ic, because a pancake's own field cuts across the tape's face. The demo measures it up to the circuit's reach, about 82-104 A (§2, *Reach*); a coil above that is reported as "Ic above the last step" |

**Critical-current criterion.** Ic is taken at $1\ \mu\mathrm{V/cm}$ of tape. For 550 cm that is 0.55 mV across the whole coil.
- **Inductive voltage.** A ramp at 5 A/s adds $L\,dI/dt = 0.62$ mV of inductive voltage, larger than the criterion. The firmware subtracts it using the measured L, and the Ic staircase holds the current flat at each step before reading.
- **Centre tap.** A tap on turn 25 makes a bridge. Both halves carry the same $dI/dt$, so $V_{full} - k\,V_{half}$ cancels the inductive voltage with no model. The half channel reads the outer 25 turns (centre tap to coil −, so coil − is the outer end). The outer half holds $(L_{out}+M)/L = 0.528$ of the inductive voltage, so $k \approx 1.89$ for the NI coil and 1.81 for the INS coil, whose turns are spread further out (coil.py); the firmware calibrates it at low current. This is the method large magnets use for quench detection.

**NI charging delay.** With no insulation, current can cross radially from turn to turn through a contact resistance $R_c = \sum_i \rho_{ct}/(2\pi r_i w)$. The coil acts as L in parallel with $R_c$, so after a current step the field rises with time constant $\tau = L/R_c$.

| Contact resistivity $\rho_{ct}$ | $R_c$ | τ |
|---|---|---|
| 70 µΩ·cm² | 0.79 mΩ | 0.16 s |
| 700 µΩ·cm² | 7.9 mΩ | 0.016 s |

- **What sets τ.** The value depends on winding tension and surface state. The host fits τ from the field lag after a `step` (`report`), and the operator gives it to the firmware with `cal tau`. Winding tension is the knob: a tighter winding gives a lower ρct and a longer τ.
- **Decided.** The NI coil is wound at about 20 N tension, with a clamp ring pressing its outer face.

**Protection (MIITs).** If the circuit opens, the coil current decays through the freewheel Schottky diode at about 0.4 V, so $dI/dt \approx -0.4/124\ \mu\mathrm{H} = -3.2$ kA/s. That takes 60 A to zero in about 19 ms.
- The tape's copper (2 × 20 µm × 4 mm = 0.16 mm²) allows about 1000 A²s before it overheats.
- The dump at 60 A is a linear fall, so $I^2t = 60^2 \times 0.019/3 \approx 22$ A²s, well inside that.

**Heater.** A 10 Ω, 3 W metal-oxide resistor (about 5.5 mm × 16 mm) is glued with cryogenic epoxy to the outer turn of each coil, in LN2. Its body is wider than the former's gap, so it sits in a notch cut in the upper flange. It is driven at 5 V for up to 2 s to start a local normal zone.

## 2. Power circuit

```
cell + ─ 125 A fuse ─ disconnect switch (E-stop) ─┬─ lead + ─ COIL ─ lead − ─┬─ ballast 12.5 mΩ ─ Q3 series switch ─┬─ Q1 (linear) ─ shunt 1 (50 A/75 mV) ─┐
                                                  └──── freewheel Schottky ──┘                                       └─ Q2 (linear) ─ shunt 2 (50 A/75 mV) ─┴─ star = cell − = board GND
```

Decided: all the high-current parts are off the board. They are bolted with lugs on two heatsinks:
- Q1, Q2 and Q3 sit on a CPU tower cooler with a 12 V fan.
- The ballast is four 0.05 Ω, 50 W aluminium-housed resistors (Ohmite HS50 R05 J) in parallel, on a finned heatsink in the cooler fan's exhaust.

The board carries only signals: gate drive out, Kelvin sense in, coil taps, sensors. No board trace carries more than 3 A.

| Part | Choice | Why |
|---|---|---|
| Cell | LiFePO4 3.2 V, 100 Ah prismatic | Under 3.65 V, so no shock hazard. More than 1 h at 60 A |
| Fuse | 125 A ANL, in its holder on the baseboard beside the cell, the shortest lugged link from cell + (nothing else on the + terminal) | Protects the cable from a short on the cell side. It is not the stop for a transistor fault: with every transistor shorted the ballast holds the current near 175 A, which a 125 A fuse takes minutes to clear. The disconnect is that stop (`safety.md`, H7) |
| E-stop | Marine battery disconnect, ≥ 200 A continuous | Opens under load. The diode takes the coil current |
| Ballast | 12.5 mΩ (4 × 0.05 Ω, 50 W each) | Takes part of the cell voltage that the transistors would otherwise burn: $I^2R$ is 45 W at 60 A and 101 W at 90 A (25 W per resistor). Small enough that the circuit reaches past the 90 A cap (*Reach* below). With every transistor shorted it holds the current near 3.4 V / 19.25 mΩ ≈ 175 A. See *Ballast heat* below |
| Q1, Q2 | N-MOSFET, TO-247, rated for linear mode (IXYS IXTH80N075L2), one per channel, each on a TO-247 insulator kit | Each regulates its own shunt to the same setpoint, so they share current. About 63 W each at 60 A total; the most is about 69 W each near 84 A, where they drop half of what the fixed loop leaves |
| Q3 | N-MOSFET, TO-247, ≤ 2 mΩ on | Second, independent way to break the circuit. On only while the latch is set |
| Shunts | 2 × 50 A / 75 mV, Kelvin terminals | One per channel. The ADC reads each one differentially |
| Freewheel | Two IXYS DSS60-0045B Schottky diodes (60 A, 45 V, TO-247) in parallel on a 6 mm aluminium plate, wired across the coil's warm terminals | Carries the coil current while it decays: 0.5 J at 90 A is a short pulse, and one coil is in the box at a time, so one pair serves both coils |
| Leads | 4 AWG (21 mm²) fine-strand tinned copper, about 0.8 m (+) and 0.7 m (−) along the CAD route, soldered to the tape ends inside the LN2 | Up to 90 A in warm cable for short holds. The joints are inside the liquid |

Voltage budget at 60 A: the cell gives 3.25 V under load.

| Element | Drop |
|---|---|
| Coil (superconducting) | 0 V |
| Leads and joints | 0.09 V |
| Ballast | 1.50 V |
| Q3 | 0.12 V |
| Shunt | 0.045 V |
| Wiring, fuse and switch | 0.15 V |
| Q1 and Q2 (what is left) | 2.10 V, about 126 W shared, 63 W each |

**Reach.** The fixed part of the loop is 19.25 mΩ (leads 1.5, ballast 12.5, Q3 2, shunts 0.75, wiring, fuse and switch 2.5). Q1 and Q2 fully on add up to 24 mΩ each (datasheet maximum), 12 mΩ as a pair. At 3.25 V the circuit then pushes about 3.25 / 0.03125 ≈ 104 A with cool transistors and about 82 A with hot ones (on-resistance × 1.7). Firmware caps the total at 90 A. A coil whose Ic is above the reach ends its staircase in a `track` trip, and `report` gives Ic as above the last step. A lower-resistance ballast would reach further but puts more heat into the transistors; 12.5 mΩ is the Decided balance.

**Ballast heat.** The ballast heatsink (254 × 100 × 20 mm, about 0.6 kg of aluminium with the four resistors on it, so about 540 J/K):
- Decided: it stands in the exhaust of the tower cooler's fan, fins along the air flow. The transistors warm that air by about 5 K (126 W into about 20 L/s), and moving air cuts the heatsink's thermal resistance from about 1 K/W (still air, estimate) to about 0.35 K/W (estimate). At 60 A (45 W) it settles about 16 K above the room; at 90 A (101 W) about 35 K, under the 70 °C thermostat in a normal room.
- Each HS50 is rated 50 W on the maker's standard heatsink (535 cm², 1 mm thick, much smaller than this one) and runs 25 W here at 90 A. The datasheet's surface rise on that standard plate is 3.0 K/W, so even there it would sit about 75 K over room, far inside its 200 °C hot-spot limit. Without the fan, at 90 A the heatsink warms 45 K in about 4 min (540 J/K × 45 K / 101 W); the thermostat then opens the arm loop.
- Decided: a normally closed 70 °C bimetal thermostat (KSD301 class, screw-mounted) on the ballast heatsink sits in series in the arm loop with the key and the lid reed. It opens the loop, which trips the latch in hardware, with no board change. The board's NTC stays on the cooler plate under the transistors, which are the parts that fail if they overheat.

## 3. Board: coil driver and quench detector (`pcb/coil-driver/`)

Supply: USB-C 5 V, 3 A (sink only, 5.1 kΩ CC pull-downs). The board can draw 2.09 A at worst case; on a 2 A supply, don't run the fan at full and the heater together. Rails:
- 3.3 V LDO for the logic.
- 12 V boost, about 0.5 A, for the op-amps, the gate drive and the fan.
- 2.5 V reference, low-drift (REF3325), for the in-amp REF and the comparators.

**Microcontroller.** ESP32-S3-WROOM-1-N8, the module without PSRAM, so GPIO 35-37 are free. It has native USB on GPIO 19/20 for the host link and the console. It also has a boot button and a reset button.

### 3.1 Signals

| Block | Parts | Notes |
|---|---|---|
| Current setpoint | MCP4725 12-bit I2C DAC (0-3.3 V) → 1.0k in series (the divider tops sit at 3.157 V full scale, `pcb/coil-driver/architecture/blocks.md`) → one 43.2k / 1.0k divider per channel, its bottom on that shunt's Kelvin low end → 0-71.4 mV | Full scale is 47.6 A per channel, 95 A total; firmware caps the total at 90 A and scales the DAC code with these numbers (`hc_conv.h`). One DAC, so both channels carry equal current. A trip clamps the DAC output to 0 with an NMOS, whatever the firmware writes. The DAC's EEPROM is written to 0 so it powers up at zero (firmware checks and fixes it at start) |
| Channel regulator ×2 | Zero-drift op-amp on 12 V (e.g. OPA2188, dual), driving the gate through 100 Ω with a compensation RC. Its feedback is the Kelvin sense of its shunt | Shunt at 37.5 mV = 25 A per channel = 50 A total. A trip pulls the gate low through an NMOS |
| Series switch drive | Latch output → 12 V gate driver → Q3 gate | Q3 is on only while the latch is set. A spare comparator senses its gate voltage on SW_SENSE |
| Coil voltage, full | Tap pair (coil +, coil −) → 10 kΩ + clamp diodes → INA333, gain 100, REF 2.5 V, on 5 V | Common mode is about 3.2 V, inside the INA333 range on 5 V. The output goes to the ADS1220 #1 AIN0, a window comparator, and the ESP ADC (COIL_FAST) |
| Coil voltage, half | Tap pair (centre tap, coil −) → same front end → INA333 #2 | Output to ADS1220 #1 AIN1 |
| Precision ADC #1 | ADS1220, external 2.5 V REF: AIN0−AIN2 (full), AIN1−AIN2 (half), with REF on AIN2, gain 2 (±1.25 V = ±12.5 mV of coil). AIN3 to AVSS, PGA bypassed, reads the Hall output | Turbo mode, 2000 SPS single-shot, full and half alternating, the Hall every 20th conversion. The 0.55 mV criterion is 55 mV at the ADC, thousands of LSBs |
| Precision ADC #2 | ADS1220, external 2.5 V REF: AIN0−AIN1 = shunt 1 Kelvin, AIN2−AIN3 = shunt 2 Kelvin, PGA bypassed, gain 4 (±625 mV) | The PGA is bypassed because the shunt common mode (about 0 V) is under its input range. Turbo 2000 SPS, the two shunts alternating |
| Coil-voltage trip | Window comparator on the full in-amp output: outside 2.5 V ± 1.0 V (coil ±10 mV) → COIL_TRIP | A hardware quench trip, independent of firmware. Also a GPIO input (CMP_COIL) |
| Overcurrent trip | One comparator per shunt at 72 mV (48 A on the 1.5 mΩ shunt), OR'd → OC_TRIP | Also a GPIO input (CMP_OC). Firmware trips first, at 46.5 A per channel, and caps the total at 90 A |
| Heatsink temperature | 10 kΩ NTC → divider → comparator at 80 °C → OT_TRIP, and the ESP ADC (NTC_HS) | |
| Coil temperature | PT100 4-wire → MAX31865 (SPI, Rref 400 Ω) | Shows 77 K, and warming after a quench |
| Field | Ratiometric linear Hall sensor at 3.3 V, range at least ±30 mT (DRV5055A2 class, 30 mV/mT, about ±42 mT), TO-92 on a 3-wire cable, on the coil axis in a pocket cut up into the foam floor from below, about 30 mm from the coil mid-plane (§6). It stays above its −40 °C rating | Reads 13.8 mT at 60 A. Read by the ESP ADC (HALL) at 1 kHz for the NI lag, and through a 0.75 divider by ADS #1 AIN3 for precision (the divider keeps ±30 mT inside the 2.5 V reference). Firmware trims the fast reading's offset toward the precise one |
| Heater driver | Logic N-MOSFET low side from 5 V, a 0.75 A (hold) PTC fuse, and one 4-pin header with a 2-way jumper that picks heater 1 or heater 2 (one driver, HEATER_EN1) | Firmware-limited to 2 s pulses |
| Fan | 12 V fan: an open-drain NMOS on the PWM pin (so the GPIO duty is inverted) and a low-side MOSFET held on by the PWM | 4-pin CPU fan header, 25 kHz. A 3-wire fan works too, chopped at 100 Hz or less |
| Battery monitor | 100k / 300k divider to the ESP ADC (VBAT_MON): 3.65 V reads 2.74 V | Arming needs 3.0 V; under 2.8 V while energised trips |
| Safety latch | Set/reset flip-flop (e.g. 74LVC1G74, or two NOR gates) that powers up tripped. Reset input: the RESET button AND setpoint-zero. Set (trip) input: the OR of COIL_TRIP, OC_TRIP, OT_TRIP, WDOG_TRIP, LOOP_OPEN, TRIP_REQ | Firmware can trip but never clear. Its output drives the DAC clamp, both gate pull-downs, Q3 off and a red LED. TRIP_SENSE goes back to the ESP |
| Watchdog | A retriggerable monostable (e.g. 74LVC1G123), 50 ms, kicked by edges on WDOG_KICK. A timeout gives WDOG_TRIP | A firmware hang trips the hardware |
| Arm loop | A 2-pin loop through the key switch, the lid reed sensor and the ballast thermostat in series, pulled up. Open gives LOOP_OPEN | Also a GPIO input (LOOP_OK) |
| Buttons and LEDs | RESET (latch), TRIP (manual trip). LEDs: power, armed (green), tripped (red) | |

### 3.2 Connectors (off-board)

| Connector | Pins | Type |
|---|---|---|
| J_USB | USB-C | Power and data |
| J_GATE | Q1 G, Q2 G, Q3 G, Q1 S Kelvin, Q2 S Kelvin, GND | 6-pin pluggable terminal block |
| J_SHUNT | S1+, S1−, S2+, S2− | 4-pin pluggable terminal block, twisted pairs |
| J_TAP | Coil +, coil −, centre tap, shield | 4-pin pluggable terminal block, twisted pairs |
| J_RTD | 4-wire PT100 | 4-pin |
| J_HALL | 3.3 V, out, GND | 3-pin JST-XH |
| J_HEAT | Heater 1 ±, heater 2 ± | 4-pin |
| J_FAN | 4-pin fan | Standard 4-pin header |
| J_NTC | 2-pin | JST-XH |
| J_LOOP | 2-pin | JST-XH |
| J_VBAT | Cell + sense, cell − sense (star) | 2-pin. This is also the single point where board GND meets the power return |

### 3.3 ESP32-S3 pin map

| GPIO | Signal | Dir |
|---|---|---|
| 1 | COIL_FAST (ADC1) | in |
| 2 | I1_MON (ADC1, shunt 1 × 40) | in |
| 4 | I2_MON (ADC1, shunt 2 × 40) | in |
| 5 | HALL (ADC1) | in |
| 6 | NTC_HS (ADC1) | in |
| 7 | VBAT_MON (ADC1) | in |
| 8 | VREF_MON (ADC1, 2.5 V check) | in |
| 9 | DRDY_ADC1 | in |
| 10 | CS_ADC1 | out |
| 11 | SPI MOSI | out |
| 12 | SPI SCLK | out |
| 13 | SPI MISO | in |
| 14 | CS_RTD | out |
| 15 | WDOG_KICK | out |
| 16 | TRIP_REQ | out |
| 17 | I2C SDA | io |
| 18 | I2C SCL | out |
| 21 | DRDY_RTD | in |
| 35 | CS_ADC2 | out |
| 36 | DRDY_ADC2 | in |
| 37 | SW_SENSE (Q3 gate on) | in |
| 38 | TRIP_SENSE (latch tripped) | in |
| 39 | HEATER_EN1 | out |
| 40 | FAN_PWM | out |
| 41 | CMP_OT | in |
| 42 | LOOP_OK | in |
| 47 | CMP_COIL | in |
| 48 | CMP_OC | in |
| 2nd heater | HEATER_EN2 on GPIO 44 is not used. Decided: one heater driver and a 2-way jumper selects the coil | |

Do not use: GPIO 0, 3, 45, 46 (strapping), 19/20 (USB), 26-34 (flash), or 43/44 (UART0 console, kept spare).

**Polarities** (from `pcb/coil-driver/architecture/blocks.md`):
- CMP_OC, CMP_OT and CMP_COIL go LOW on a fault.
- LOOP_OK is HIGH when the loop is closed (through a Schmitt trigger).
- TRIP_SENSE is HIGH when the latch is tripped. SW_SENSE is HIGH when Q3's gate is on.
- TRIP_REQ is HIGH to trip and has a pull-up, so a reset or an unpowered ESP trips; firmware drives it LOW to let the latch clear.
- FAN_PWM duty is inverted.
- The comparators have hysteresis and no RC after them, so their edges are clean for the edge interrupts.

## 4. Firmware (`sw/firmware/`)
- **Platform.** ESP-IDF v5.5.6, target esp32s3, laid out like the fusor's:
  - `components/hts_core`: the controller, pure C with no IDF calls. Its limits are in `hc_config.h`, defaults in `hc_core.c`.
  - `components/hts_plant`: a coil-and-circuit model (latch, watchdog, comparators, NI lag, quench) for host tests and the QEMU build.
  - `main/`: the IDF glue. `hal_esp.c` drives the board; `hal_sim.c` wires the controller to the plant when `CONFIG_HTS_SIM` is set (the QEMU build).
  - `test/host`: Unity tests that wire the controller to the plant at 1 kHz. `fw.json` holds four QEMU scenarios (hold, trip-reset, loop-open, host-lost).
- **States.** SAFE (latch tripped or setpoint 0) → ARMED (latch clear, loop closed) → RAMP / HOLD → TRIP. After any reset that is not a normal power-on, it starts in TRIP (fault `reboot`).
- **Tests the controller runs:**
  - `staircase`: step the current, hold 2 s at each step, read V, and stop at 1.5 × the criterion or a set limit.
  - `step`: one current step (at most 20 A), logging the field at 1 kHz to measure the NI delay τ.
  - `heater`: hold at a set current (at most 80 A), pulse the heater for up to 2 s, and watch the bridge voltage.
  - `cal`: ramp to 10 A and back at 10 A/s to measure L and k, or set L, k and τ by hand. It runs only from zero current.
  - **Order for an NI coil.** In an NI coil the shunts see a current that the turns lag by τ, so a cal run with τ unset reads L about 15 % low (105 µH in the sim instead of 124). Run `step 15`, fit τ from its burst with `report LOG` in a second terminal, send `cal tau τ` (`{"cmd":"cal","tau_ms":τ}`), `stop` to bring the current to zero, then `cal`: the sim then gives 124.1 µH. An insulated coil needs only `cal`.
- **Quench detection.** It runs on the bridge voltage $V_b = V_{full} - k V_{half}$ and on the compensated full voltage $V_{full} - L\,dI/dt$. A trip follows when either stays above its threshold (default 2 mV) for its hold time (default 10 ms). Firmware then raises TRIP_REQ, behind the hardware trip at 10 mV. The compensated check sits out `step` (which measures τ) and `cal` (which measures L), because until each is known a wrong value reads as resistance; the bridge check and the hardware window still guard, and `cal` stays at 10 A.
- **Limits.** Each is a trip while energised:
  - Current: total setpoint at most 90 A; 46.5 A on either channel (under the hardware 48 A); measured current more than 5 A off the setpoint, or the two channels more than 5 A apart, for 300 ms.
  - The ramp rate is capped at 20 A/s, so $L\,dI/dt \le 3$ mV, under the hardware threshold. The rate changes at most 200 A/s², so dI/dt has no corners.
  - Heatsink 70 °C (hardware 80 °C; arming needs under 50 °C). Coil above 85 K (out of the liquid). Cell under 2.8 V (arming needs 3.0 V). The 2.5 V reference outside 2.45-2.55 V. A dead PT100 reading.
  - Q3's gate not on while armed (`switch`).
  - The precision ADCs not reading for 20 ms (`adc`). With the current unknown, `reset` is refused and the fan runs at full.
  - No command from the host for 3 s while current is set or flowing (`host_lost`).
- **Hardware trips.** The comparator inputs are latched by edge interrupts as well as read by level, so the record names the cause (`hw_oc`, `hw_ot`, `hw_coil`, `loop_open`) even when the comparator has already let go. A latch trip with no comparator behind it is `hw_latch` (watchdog, the TRIP button, or a glitch). The flags clear when the latch clears.
- **Reset.** `reset` is accepted only when the latch reads tripped, the ADCs read, the current is under 1 A, and 1 s has passed since the trip (the coil empties through the diode, or its own turns if NI, where the shunts cannot see it). The latch itself clears only from the RESET button with the setpoint at zero.
- **Setpoint DAC.** Written on every change and every 100 ms. Five failed writes in a row drive TRIP_REQ high in the HAL, whatever the controller does.
- **Watchdog.** It is kicked every 10 ms only while the control loop is running. After a stall the loop restarts from the current tick rather than running the missed ticks back to back, so a stall longer than 50 ms trips the latch, as it should.
- **Host link.** Newline-delimited JSON over USB serial (USB-Serial-JTAG):
  - a record at 10 Hz (state, fault, test, currents, voltages, field, temperatures, latch and loop bits, L, k, τ), plus 1 kHz bursts during `step` and `heater`, and one line per staircase point;
  - commands in, one JSON object per line, e.g. `{"cmd":"ramp","a":40,"aps":5}`: `ping`, `arm`, `disarm`, `set`, `ramp`, `stop`, `staircase`, `step`, `heater`, `trip`, `reset`, `cal`, `status`. Each command except `ping` gets `{"reply":..,"ok":..}` with an `err` text on refusal.

## 5. Host software (`sw/host/`)
- **Package.** `hts_host`, in Python:
  - `coil.py`: the coil calculations above, which the tests check against this file's table;
  - `link.py`: serial or TCP;
  - `log.py`: every line from the board into a JSONL run log, with a CSV export of the records, staircase points and bursts;
  - `analysis.py`: fits the V-I curve to $V = V_c (I/I_c)^n$ for Ic and n, fits τ from the field lag (an exact first-order lag of the measured current, searched over τ, with the Hall gain and offset fitted at each τ), and fits L and k from the slope of each steady ramp (for an NI coil it skips the first 4τ of each ramp);
  - `cli.py`: `python3 -m hts_host run LINK` drives the board (or the sim) from typed commands; `report LOG` prints Ic, n, τ, L and k from a run; `export LOG` writes the CSVs; `coil` prints the table in §1.
- **Sim.** `sw/sim/` builds the firmware's controller and the plant model into a desktop program, so the host software runs with no board (`exec:` link).
- **Tests.** Python's unittest, standard library only (no pytest, numpy or scipy needed): synthetic data from the same power-law and lag models, and whole sessions against the sim.

## 6. Mechanics (`cad/`)
Every part is drawn and placed in one bench frame (`cad/hts_cad/assembly.py`): x along the bench, z up, the coil axis at x = y = 0, the bench top at z = 0. `cad/build.sh` builds the parts, the assembly, drawings and renders, and runs the geometry checks (no two parts overlap, Hall distance, foam under the coil, lid vent gap, reed gap, leads in the lid notch, hot parts clear of the foam, rods between the fins, every printed part printable). See `cad/README.md`.

- **Cryostat.** An XPS foam box: 300 × 250 × 250 mm outside, 50 mm walls (inside 200 × 150 × 200), open top, standing on four 40 × 40 × 20 mm printed feet so room air reaches the Hall pocket. A loose 50 mm XPS lid, 340 × 290 so it overhangs 20 mm all round, rests on four 3 mm printed spacers on the rim, which leave a vent gap all round. A notch 110 × 70 × 20 mm cut into the lid's underside over the +x wall clears the lead saddle, so the lid still rests only on its spacers. The foam is cut, not printed. One coil is in the box at a time, over the Hall pocket; the coils are swapped between runs. The box stands in a plastic tray that catches a spill.
- **Printed parts (PETG):**
  - Coil former, in two parts: a base (lower flange of r = 28 mm, 2 mm thick, with the hub at r = 15 mm) and a cap (the upper flange) held by three M2 screws into the hub. The gap is 4.4 mm for the NI coil and 6.8 mm for the INS coil (its insulation is 6.35 mm wide). Slots for the tape's start and finish, a centre-tap slot, and a notch in the cap for the heater. Winding onto the base and then screwing on the cap means the tape never has to be threaded between two fixed flanges.
  - Clamp ring for the NI coil: a split ring (C shape) round the outer turn, closed by an M2 nylon screw through two tabs; the heater sits in the 20 mm split, so it touches the outer turn. The ring's bore is the wound coil's outer radius (21.75 mm for 0.135 mm tape): measure the coil after winding, set `COILS["ni"]["r_out"]` in `cad/hts_cad/custom.py` to it, rebuild, and print the ring then. PETG shrinks more than the tape when cooled, so the ring tightens in LN2. The INS coil has no ring: its heater is held on the outer turn with polyimide tape.
  - Heater: a 10 Ω 3 W axial resistor (TE ROX3SJ10R, 5.5 mm × 16 mm) laid along the outer turn at the mid-plane.
  - Locator: a 2 mm plate that drops onto the box floor and locates on the inner walls, with a hole that centres the former's lower flange over the Hall pocket. The flange sits on the foam inside the hole, so the coil mid-plane is 2 + 4.4/2 = 4.2 mm above the floor's inner face (INS coil: 2 + 6.8/2 = 5.4 mm).
  - Hall sensor holder: a plug that pushes the TO-92 flat against the top of the Hall pocket, with a groove for its leads. The pocket is a 30 mm hole cut 25 mm up into the 50 mm floor from below, on axis, leaving 25 mm of XPS under the coil. Sensor to coil mid-plane: 25 + 4.2 + 1.03 mm (the Hall element's depth under the package face, DRV5055 datasheet Fig. 6-5) ≈ 30.2 mm for the NI coil, 31.4 mm for the INS coil. The CAD check holds both to 1 mm.
  - With 25 mm of XPS ($k \approx 0.03$ W/m·K) and still air ($h \approx 3$-5 W/m²·K) a one-dimensional estimate puts the sensor face at about −22 to −42 °C, at the edge of the DRV5055's −40 °C rating. The feet leave room air under the pocket, which is the warm side of that range. On the first cold run, tape a thermocouple beside the sensor and log it; if it goes below −35 °C, add a 5-10 mm foam spacer under the plug and re-measure the Hall distance (`cal`). The Hall sensitivity changes a little when cold, so its offset and mT/A are calibrated after the bath has stood 10 min (`cal`, and the zero-current reading before each run). Frost forms in the pocket; it does not matter to the sensor, but wipe it before handling.
  - Lead saddle: a bracket over the +x wall with two 11.2 mm grooves for the 4 AWG cables and a cap that clamps them with 2 × M3 × 14 (an M3 × 16 bottoms out in the 15 mm pilot hole). If the cable bought is much thinner than 11 mm, wrap it with tape where it lies in the groove. The cables run from the coil terminals up over the wall inside the lid notch and down to the baseboard.
  - Lid interlock: a Littelfuse 59140 reed sensor on the shelf of a saddle bracket that hangs outside the +y wall, its face 1 mm below the rim, and its 57140 magnet glued flush into a pocket in the underside of the lid overhang above it. With the lid down they are 4 mm apart (the pair operates at 9-16 mm); lifting the lid about 15 mm opens the arm loop. Nothing presses on the lid, which stays loose.
  - Board enclosure (150 × 120 × 50 mm) with the arm key switch in its lid, three M16 cable glands in the −x wall (cell sense, coil, sensors) and a USB-C slot in the +x wall. The gland holes have teardrop tops so the walls print with no support.
  - Cell tray: a 30 mm deep tray that the LiFePO4 cell stands in, with slots for a strap.
  
  PETG is fine at 77 K for non-loaded parts. The former carries only winding tension.
- **Power baseboard.** A 12 mm plywood board, 500 × 400 mm, from x = 200 to 700, so every hot or live part is at least 50 mm from the foam. On it:
  - Cooler block: a 6 mm aluminium plate, 100 × 100, on four 25 mm M3 standoffs. The CPU cooler bolts on top through its bracket holes and Q1-Q3 bolt underneath at 22 mm pitch (TO-247, 3.6 mm holes), each on a TO-247 insulator kit (pad and shoulder washer), so no tab touches the plate.
  - Diode plate: a 6 mm aluminium plate, 80 × 60, on four 20 mm M3 standoffs, carrying the two freewheel diodes. It sits under the ballast heatsink, in its air.
  - Ballast heatsink: the 254 × 100 mm extrusion lies flat, fins down, in the cooler fan's exhaust, with the four ballast resistors (HS50, 72.5 mm over the terminals) on its flat top at 58 mm pitch, each on four M3 screws in tapped holes, with a thin film of thermal compound. It stands on four M4 threaded rods that pass between the fins (rod centres 44.55 mm either side of the centre line, in the 6.9 mm fin gaps) through 4.5 mm holes drilled in its base. An 8 mm aluminium tube on each rod spaces it off the board, a 20 mm penny washer spreads the load on the fin tips, and an M4 washer and nut on top, between the resistors, clamp it. The 70 °C normally closed thermostat (KSD301 class) bolts to the top beside the last resistor and is the third contact in the arm loop. No brackets.
  - Battery side: the cell in its printed tray, the ANL fuse holder, the disconnect switch and the two shunts.
  - Board enclosure at the +x end, the key facing the operator.
- **Catalogue.** `cad/hts_cad/catalog.py` records every bought part's dimensions, with sources. Where a maker does not publish a dimension (heatsink base and fin count, thermostat body) the part is drawn as an envelope and the catalogue says so: check it on the part bought before drilling.

[^fuji]: [Fujikura, MT27 talk on REBCO tape (Daibo)](https://indico.cern.ch/event/975584/contributions/4426818/attachments/2368560/4044933/TUE-OR1-602-01_Daibo_Fujikura_MT27_.pdf)
