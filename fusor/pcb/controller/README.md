# controller (rev 2.1)

The fusor's control board. An ESP32-S3 reads the HV and current monitors, the two vacuum gauges and the
neutron/GM pulse lines. It drives the HV setpoints, the gas valve, the coil of the off-board pump relay,
the pre-ramp warning sounder and the HV-ON beacon.

The safety chain needs two things at once:
- The 24 V interlock loop must be closed. It energises K1's coil.
- The MCU must hold K1_PERMIT (GPIO14) high. It closes K1's coil return.

K1's contacts then feed both ends of the inverter's enable LED:
- The high side comes straight from the K1 contact, with no logic in it.
- The low side needs the K1 contact AND the firmware's request (GPIO7) AND a live watchdog (GPIO11).

The beacon is driven and held in hardware.

No net on this board carries more than 30 V in normal operation.

- Board: 100 × 80 mm, 4 layers: F.Cu, In1 (ground planes), In2 (+3V3/GND_F), B.Cu. 1.6 mm thick, **1 oz copper on
  every layer** (JLC04161H-1080B stackup).
- Mounting: 4 × M3 at (4, 4), (96, 4), (96, 76) and (4, 76) mm from the top-left corner (board coordinates: x to the
  right, y down).
  - H1 at (4, 4) is plated and tied to GND. It is the PE bond, the only point where GND meets earth.
  - H4 at (4, 76) is unplated. It sits inside the field-ground (GND_F) corner, so **mount it on a nylon standoff and
    nylon screw**. A metal standoff there would tie the field ground to the chassis.
- Generator: `kicad/gen/root.py` produces `controller.kicad_sch` and `controller.net`. The board is `kicad/controller.kicad_pcb`.

## What changed from rev 2 (review fixes)

| Item | Rev 2 | Rev 2.1 |
|---|---|---|
| C1: K1 permit | K1's coil went straight to GND, so a closed loop always switched the high side on. One low-side fault (Q2, U10 or Q1 shorted, or U13 stuck high) then enabled HV at key-in | Q8 AO3422 is in K1's coil return (K1_RET). Its gate is GPIO14 K1_PERMIT through R83 100R, with R84 100k to GND. D29 1N4148W is the coil flyback (K1_RET → LOOP_IN). K1_RB readback: K1_EN_DIV → R85 10k → GPIO21 |
| C2: loop copper | 0.5 mm tracks | Minimum widths, enforced by DRC. LOOP_IN, VALVE_PWR, VALVE_LS: 1.0 mm. LOOP_OUT, LOOP_MID: 0.873 mm. CONT_OUT, PUMP_PWR, PUMP_LS, +24V_AUX, +24V, VIN: 0.8 mm. Neck-downs only inside the FET and buck courtyards (0.6 mm). 1 oz copper |
| S1: loop surge | D7 only | TVS within 5 mm of each loop pin: D30 SMAJ33CA at J4.1 (LOOP_OUT), D31 SMAJ33CA at J5.1 (LOOP_IN), D7 SMBJ33CA at J4.5, D8 SMBJ33CA at J6.1. Loop copper keeps 3 mm from the sense nets HV_GATE, HV_GATE_G, WDOG_Q, LOOP_SENSE, NEU_CL and GM_PULSE (2 mm pad-to-pad). C51 1 nF on Q1's gate (HV_GATE_G) |
| S2: J_HV protection | none | D32 SMAJ15A on +12V_F. U21 ESDA6V1-5SC6 on FAULT_N_F, HV_MON_F, I_MON_F, HV_SET_F and I_LIM_F. R86 1k in series ahead of U9's FAULT input (the U6/U7 inputs already sit behind 10 kΩ, and U9's outputs behind 100R). D33/D34 PESD15VL1BA on EN_LED_A/K |
| S3: J_LOOP | 4 pins, LOOP_OUT next to the returns | 5 pins: 1 LOOP_OUT, **2 GND spacer**, 3–4 LOOP_MID, 5 LOOP_IN. Loop copper keeps ≥ 2 mm from other nets (DRC rule; 0.6 mm pad-to-pad, see the barrier section) |
| S4: 24 V supply | HDR-30-24 assumed | Budget table below. **Use a 24 V supply rated ≥ 2.0 A; HDR-60-24 (2.5 A)** |
| S5: barrier rule | 7.1 mm measured, 8 mm claimed | DRC rule 7.0 mm between the GND and GND_F domains. The barrier is **functional isolation**, not basic or reinforced safety isolation. H4 uses a nylon standoff |
| S6: antenna | keep-out on some layers | U1 moved 6.4 mm up, so its antenna overhangs the top edge by the module's own margin. Keep-out on all layers at board x 40–64, y 0–0.5, with no copper beyond the board edge |
| S7: C8/C9 | 22 µF 25 V 1206 on +12V | GMK325BJ226MM-P, 22 µF 35 V 1210. Effective capacitance at 12 V in the table below |
| S8: readback sim | one LED | Both inverter EL357N LEDs (U4, U22) in series, with the inverter's D2 1N4148W antiparallel across the pair, plus a case at the lowest loop voltage (21.6 V) (see the sims) |
| Minor 1: beacon | 2 × 22 µF, 31.2 s worst case | C48/C49 2 × 47 µF 10 V 1206 (CL31A476MPHNNNE). BH_REF 100k/1k (33 mV). U15 output resistance and D23/U20 leakage are modelled. Worst case 32.6 s |
| Minor 3: J10 | rated 1 A | **0.8 A** (F8 holds 0.83 A at 50 °C) |
| Minor 4: signal ESD | PESD24VL1BA (24 V stand-off) | BSD3C301V (30 V stand-off) on P1_SIG, P2_SIG, NEU_IN and GM_IN (D25–D28) |
| Minor 5: low-side FETs | AO3400A (30 V) | AO3422, 55 V logic-level, for Q3–Q6 and Q8 |
| Minor 6: PUMP_G | 100k pull-down | R72 10k |
| Minor 7: USB CC | none | U22 USBLC6-2SC6 on CC1/CC2 next to J2 |
| Minor 8: gauge scale | × 0.300 (10 V → 3.0 V) | **× 0.25033 (10 V → 2.503 V)**, 56k/18.7k 0.1 %. The open-wire pull-up is 49.9k. Firmware must change its constant (see below) |
| Minor 11 | various | See the list under it below |

Minor 11 details:
- The U4 SOT-89 and C1 courtyards now cover the tab and the body.
- The K1 3D model was checked: body z 0.1–10.1 mm, pins to −3.5 mm, so offset 0 is right and was kept.
- The "E-STOP 2" silk is 1.0 mm tall.
- TP1 is a VBUS test pad.
- The fab job has no impedance control.
- The via drill is 0.3 mm.
- The KF2EDGK mating plugs are in the BOM.

Parts:
- Added: Q8, R83–R86, D29–D34, U21, U22, C51, TP1.
- Changed: AO3400A → AO3422 (Q3–Q6); PESD24VL1BA → BSD3C301V; C48/C49; R72; the gauge dividers and pull-ups;
  C8/C9; J4 (4P → 5P).

**Firmware/doc impact:**
- GPIO14 K1_PERMIT is as `fusor/INTERFACES.md` line 58.
- Proposed: GPIO21 K1_RB (not yet in INTERFACES.md).
- The VAC_P ratio changes to 0.25033, so INTERFACES.md line 48 (× 0.300, 10 V = 3.0 V) needs updating. The open-wire
  threshold stays at ≥ 3.05 V.

## K1 permit, GPIO14 (C1)

```
+24V → F2 → J4.1 LOOP_OUT → external chain → J4.3/4 LOOP_MID → E-STOP 2 → J4.5 LOOP_IN
LOOP_IN → K1 coil (pins 1–16) → K1_RET → Q8 AO3422 drain;  Q8 source → GND
GPIO14 K1_PERMIT → R83 100R → K1_PG (Q8 gate) ; R84 100k K1_PG → GND
D29 1N4148W: anode K1_RET, cathode LOOP_IN (coil flyback)
K1 contact 1: LOOP_IN → K1_EN (high side, low side, beacon divider)
K1 contact 2: LOOP_IN → CONT_OUT (J6, HV contactor coil)
K1_EN → 100k/15k → K1_EN_DIV → R85 10k → GPIO21 K1_RB
```

- **K1_PERMIT low, or the MCU in reset, unpowered or removed:**
  - R84 holds Q8 off, so K1 cannot pull in even with the loop closed.
  - K1_EN, CONT_OUT and EN_LED_A are dead, and K1_RB reads low.
  - The dump solenoid (J5) is on LOOP_IN, so the loop alone still decides dump/no-dump.
- **K1_PERMIT high:**
  - Q8 is on (AO3422: Vgs(th) ≤ 1.5 V, Rds(on) ≤ 0.2 Ω at 2.5 V; the coil draws 10 mA).
  - K1 follows the loop.
  - The loop opening still drops K1 whatever GPIO14 does, because the coil's supply is the loop.
- **K1_RB on GPIO21:**
  - High (3.13 V at 24 V, 3.44 V at 26.4 V; the 10 kΩ series resistor and the ESP32 clamp bound it) means K1
    contact 1 is closed.
  - Firmware can check K1_RB = K1_PERMIT AND loop closed. A welded contact 1 shows as K1_RB high with K1_PERMIT low.
  - **This pin is a proposal: GPIO21 is not in INTERFACES.md yet.** Unused, it is harmless: an input with a 10 kΩ
    series resistor.
- K1 pull-in is ≤ 10 ms (HFD2). EN_READBACK goes high within K1's operate time plus U19's response (≪ 100 ms), as the
  firmware's 100 ms check expects.

### Single faults with the loop closed

The operator has keyed in, so the loop is closed.

| Fault | Effect | How it is caught |
|---|---|---|
| Q2 D–S short, U10 C–E short, Q1 short, or U13 stuck high (low side always on) | With K1_PERMIT low, K1 is off and neither end of the inverter LED is powered: no HV | Firmware raises K1_PERMIT with HV_ENABLE low; EN_READBACK must go high within 100 ms. With the low side shorted it stays low → fault, K1_PERMIT dropped, arming blocked |
| U13 stuck high during a run (watchdog defeated) | HV stays enabled while the MCU runs | A hung MCU no longer drives K1_PERMIT's task. A reset or brown-out drops GPIO14 (R84) and K1. A stuck-on output pin needs a second fault |
| Q8 D–S short | K1 follows the loop alone, as rev 2: K1 pulls in at key-in, the contactor closes. HV still needs HV_GATE (request AND watchdog) on the low side | K1_RB and EN_READBACK high while K1_PERMIT is low → fault, arming blocked |
| Q8 open, R83 open, or GPIO14 dead low | K1 never closes: no HV (fail-safe) | EN_READBACK stays low after K1_PERMIT rises |
| R84 open | Q8 floats only while the MCU is out; with the MCU running, GPIO14 drives it | Needs a second fault (MCU absent) to matter |
| D29 open | K1 turn-off spike goes to Q8's drain; D7 (SMBJ33CA on LOOP_IN) does not clamp K1_RET. Q8 (55 V, avalanche rated) takes the 10 mA coil energy | None needed for safety; K1 still drops |
| K1 contact 1 welded | High side stays powered while the loop is closed and K1_PERMIT is low; the low side still needs HV_GATE | K1_RB high with K1_PERMIT low; EN_READBACK high with K1 commanded off |
| K1 contact 2 welded | Contactor fed from LOOP_IN; opening the loop still drops it | K1_RB/EN_READBACK disagree with K1_PERMIT only if contact 1 also welds; contactor state is checked by the HV side |
| U19 C–E or Q7 D–S short | High side on whenever +12V_F is up, independent of K1; the low side still needs K1_EN | EN_READBACK high in the 20–200 ms after K1 drops (INTERFACES.md line 57) |
| MCU hangs with HV on | WDOG_KICK stops; U12 times out in 96 ms and HV_GATE drops (low side off) | Hardware |
| MCU resets with HV on | GPIO7 and GPIO14 go low: low side off and K1 drops (high side and contactor off) | Hardware |
| J_HV unplugged | No inverter LED circuit | EN_READBACK low with K1 on and HV_ENABLE low |

## 24 V supply budget (S4)

| Load | At rating | Expected | Note |
|---|---|---|---|
| Interlock loop (K1, contactor, dump solenoid, LOOP OK, K1_EN loads) | 0.45 A | 0.39 A | at 26.4 V; table under "Loop and output current budget" |
| Pump relay coil (J11) | 0.08 A | 0.07 A | T92S7D22-24 |
| Beacon (J12) | 0.20 A | 0.10–0.20 A | F4 shared |
| Sounder (J13) | 0.05 A | 0.03 A | only before a ramp |
| Gauges (J7, J8) | 2 × 0.20 A (PTC) | 2 × 0.05–0.10 A | gauge datasheet decides |
| +12V buck: valve 0.8 A + NEU_PWR 0.2 A at 12 V, η 0.9 | 0.56 A | 0.20–0.45 A | valve PWM duty |
| +3V3 buck (ESP32 Wi-Fi peaks 0.35 A at 3.3 V), η 0.85 | 0.07 A | 0.04 A | |
| **Total** | **1.81 A** | **0.9–1.4 A** | |

The HDR-30-24 (1.5 A) is below the total at the ratings. **Use a 24 V supply of ≥ 2.0 A continuous: the
HDR-60-24 (2.5 A).** That leaves about 40 % headroom for the PTC trip currents and the contactor inrush.

The field side (+12V_F) comes from the inverter through J_HV, not from this supply. F1 (3 A PTC), D1 (SS54, 5 A) and
the 0.8 mm VIN/+24V tracks carry 2.5 A.

## Ground domains and the barrier (S5)

| Domain | Where | Crossed by |
|---|---|---|
| GND (logic, USB, 24 V, loop, outputs) | right of the barrier | — |
| GND_F (field, faces the HV box via J_HV) | lower-left block, x < 20.5 mm, y > 30.5 mm | U6/U7 AMC1311 (HV_MON, I_MON), U9 ISO7742F (2 PWM out, FAULT and EN_READBACK in), U10 and U19 TLP385 (HV_ENABLE low and high side) |

The barrier is **functional isolation**. It keeps the inverter's field ground (which can jump during an arc) out
of the logic ground. It is not basic or reinforced safety isolation, and nothing touchable relies on it. The board
holds no mains, and the HV cage, interlocks and PE bond do the protection.

The layout:
- An L-shaped keep-out with no copper on any layer: board x 20.5–29.5 down the side of the field block, y 21.5–30.5
  across its top.
- A 1.6 × 42 mm routed slot in Edge.Cuts at x 24.2–25.8, y 28–70, under all five isolators.

The DRC rule `aiee_iso_field_outer` keeps **7.0 mm** between GND-domain and GND_F-domain copper on the outer layers.
The isolators' own pads are exempt (the package rating applies to them).

The measured minimum is the one below. TBD-ISO

H4 sits inside the GND_F corner and is unplated. Use a nylon standoff and screw.

## MCU GPIO map (matches `fusor/INTERFACES.md`, plus the proposed GPIO21)

| Signal | GPIO | Direction | Polarity | Pull on the board | Board net / path |
|---|---|---|---|---|---|
| HV_MON | 1 | in, ADC | 0–3.0 V = 0–60 kV | — (1 kΩ + 10 nF RC) | J_HV.3 → 10k/20k → AMC1311 U6 → TLV9062 ×1.5. Invalid (reads ≈ 0) while the field side is unpowered |
| I_MON | 2 | in, ADC | 0–3.0 V = 0–30 mA | — (1 kΩ + 10 nF RC) | J_HV.5, same chain through U7 |
| VAC_P1 | 4 | in, ADC | **gauge V × 0.25033 (10 V → 2.503 V)**; open wire ≥ 3.05 V | 49.9 kΩ pull-up on the gauge side to P_PWR | J7.3 → 56k/18.7k 0.1 % → 10k → BAT54S clamp, 100 nF; BSD3C301V at J7.3 |
| VAC_P2 | 5 | in, ADC | as VAC_P1 | as VAC_P1 | J8.3, same chain |
| INTERLOCK_SENSE (LOOP_SENSE) | 6 | in | high = loop closed | 10 kΩ pull-down | EL817S U11 from LOOP_IN |
| HV_ENABLE (HV_EN_REQ) | 7 | out | active high | 10 kΩ pull-down | into U13 74LVC1G08 AND |
| NEUTRON_PULSE | 8 | in | 3.3 V pulses, active high | 100 kΩ pull-down (both sides) | J9.3 → 1 kΩ → BAT54S → 74LVC1G17; BSD3C301V at J9.3 |
| GM_PULSE | 9 | in | 3.3 V pulses, active high | 100 kΩ pull-down (both sides) | J9.4, same chain |
| FAULT (FAULT_L) | 10 | in | low = fault | 10 kΩ pull-up to 3.3 V | J_HV.9 → R86 1k → U9 OUTC. Field side unpowered → low (default-low output) |
| WDOG_KICK | 11 | out | rising edges retrigger; toggle every 1 ms | 100 kΩ pull-down | U12 74LVC1G123 B input |
| HV_WARN | 12 | out | active high = sounder on | 10 kΩ pull-down | 100R → AO3422 Q4 → J13 |
| EN_READBACK | 13 | in | see the readback table | 10 kΩ pull-down (R77) | EN_LED_K → 100k/150k → U9 IND → OUTD |
| **K1_PERMIT** | **14** | out | **active high = K1 coil return closed** | **100 kΩ pull-down at Q8's gate (R84)** | **100R R83 → Q8 AO3422 in K1's coil return** |
| HV_SETPOINT (HV_SET_L) | 15 | out | 3.3 V PWM 1 kHz | 10 kΩ pull-down | U9 ch A → J_HV.7 at 5 V logic |
| I_LIMIT (I_LIM_L) | 16 | out | 3.3 V PWM 1 kHz | 10 kΩ pull-down | U9 ch B → J_HV.8 |
| D2_VALVE (VALVE_PWM) | 17 | out | PWM 1 kHz, high = valve on | 100 kΩ pull-down at the gate | 100R → AO3422 Q5 → J10 |
| PUMP_ON | 18 | out | active high = pump relay coil on | **10 kΩ pull-down at the gate (R72)** | 100R → AO3422 Q6 → J11.2 |
| USB D− / D+ | 19 / 20 | USB | native USB CDC-ACM | — | J2 USB-C via USBLC6-2SC6 U5; CC 5.1 kΩ pull-downs and U22 USBLC6-2SC6 |
| K1_RB (proposed) | 21 | in | high = K1 contact 1 closed | — (divider 100k/15k to GND) | K1_EN_DIV → R85 10k |

EN (reset) has a 10 kΩ pull-up, 1 µF and a button. GPIO0 (BOOT) has a 10 kΩ pull-up and a button.

## Hardware HV_ENABLE path

1. Loop: +24 V → F2 1.1 A PTC → J4.1 LOOP_OUT → external chain → J4.3 = J4.4 LOOP_MID (bridged on the board) →
   E-STOP 2 → J4.5 LOOP_IN.
   - LOOP_IN feeds the K1 coil (HFD2/024-M) → K1_RET → Q8 (K1_PERMIT) → GND.
   - LOOP_IN also feeds the dump solenoid (J5) and the LOOP OK sense.
2. The contacts:
   - K1 contact 1: LOOP_IN → K1_EN.
   - K1 contact 2: LOOP_IN → CONT_OUT (J6, contactor coil).
3. HV_GATE = U13 74LVC1G08 (HV_EN_REQ AND WDOG_Q).
   - WDOG_Q comes from U12 74LVC1G123 (100 kΩ / 1 µF).
   - t_hold ≈ 96 ms (sim).
4. Low side: K1_EN → D11 1N4148W → R 4.7 kΩ → red HV EN LED → U10 TLP385 LED → Q1 2N7002 → GND.
   - Q1's gate is HV_GATE through 100R, with a 100 kΩ pull-down and C51 1 nF.
   - Field side: U10 → EN_GATE_F → Q2 2N7002, which sinks J_HV.12 (EN_LED_K).
5. High side: K1_EN → D21 → R73 4.7 kΩ → U19 TLP385 LED → GND.
   - U19 pulls HS_G low against R74 10k, so Q7 BSS84 connects +12V_F → R42 1 kΩ → J_HV.11 (EN_LED_A).
6. The inverter's opto LEDs (J_HV.11 → 12) light only if both Q7 and Q2 conduct.
   - Both need K1 on, which needs the loop AND K1_PERMIT.

High-side margin (hand calculation):
- U19 LED current = (21.6 − 0.75 − 1.25) V / 4.7 kΩ ≈ 4.1 mA at the lowest loop voltage.
- The TLP385 GB has CTR ≥ 100 % at 5 mA, and ≥ 30 % saturated at 1 mA.
- Pulling HS_G against R74 needs ≥ 1.2 mA.

Readback (EN_READBACK, GPIO13):
- R75 100k + R76 150k run from EN_LED_K to GND_F. The tap is clamped to +5V_F by D22 and drives U9 IND.
- The sim `en_readback` gives these tap voltages:
  - high side on, low side off: 5.13 V (clamped by D22);
  - low side on: 0.020 V;
  - K1 off: 0.011 V.
- With the high side on and the low side off, 48 µA leaks through the LEDs into the divider. Even at CTR 600 % that
  is 0.29 mA at the inverter's opto transistors.
- The inverter LED string (2 × EL357N) carries 9.5 mA when enabled (8.6 mA at the weak corner).
- At the lowest loop voltage (21.6 V): U19 carries 4.2 mA, Q7's V_GS is 11.7 V (fully on), and the LEDs carry 8.6 mA.

| State | K1 | High side | Low side | EN_READBACK |
|---|---|---|---|---|
| Loop open, or K1_PERMIT low | off | off | off | low |
| Loop closed, K1_PERMIT high, HV_ENABLE low | on | on | off | high |
| as above, HV_ENABLE high, watchdog live | on | on | on | low |
| Low side shorted, HV_ENABLE low | on | on | on | low (mismatch: arming blocked) |
| High side failed off | on | off | x | low (mismatch: arming blocked) |
| High side shorted, K1 off | off | on | off | high in the 20–200 ms after K1 drops (mismatch) |

## Beacon

BEACON_DRV = (K1_EN_DIV AND HV_GATE) OR HV_ON_CMP:
- K1_EN_DIV = K1_EN × 15k/115k. U14 74LVC1G08 makes HV_ACTIVE.
- HV_ON_CMP = U16 TLV7031. It trips when the logic-side HV_MON exceeds 0.099 V (≈ 2 kV).
- U15 74LVC1G32 makes BEACON_DRV.

Hold path: BEACON_DRV → R78 100R → D23 BAV199 → BH_C.
- BH_C carries **C48 + C49, 2 × 47 µF 10 V X5R 1206**, in parallel with R79 1.5 MΩ.
- BH_C → R80 10k → U20 TLV7031 IN+.
- IN− = BH_REF = 3.3 V × 1k/101k = 33 mV.
- BEACON_OR = BEACON_DRV OR BEACON_HOLD (through D24 BAT54C). It drives Q3 AO3422 → J12.

The hold is retriggerable. Every time BEACON_DRV goes true it recharges the capacitors, and the beacon stays on
afterwards.

Hold time (sim `beacon_hold`):

| Corner | Assumptions | Hold |
|---|---|---|
| Worst short | 3V3 = 3.20 V; Vf 0.9 V; 94 µF −20 %, −50 % DC bias at 3 V, −5 % at 50 °C (35.7 µF); R79 −1 %; end-of-life leakage IR 25 MΩ·µF; threshold dividers ±1 %, +8 mV offset; U15 ≈ 50 Ω + R78; D23 20 nA at 50 °C, U20 input 1 nA | **32.6 s** |
| Nominal | 3.30 V, Vf 0.65 V, 56 µF effective, IR 100 MΩ·µF | 155 s |
| Longest | 3.40 V, 85 µF, R79 +1 %, IR 1000 MΩ·µF, −8 mV offset | 578 s |

D24's leakage and Q3's gate leakage load U20's push-pull output, not BH_C, so they do not shorten the hold.

Failure directions:
- The beacon stays on (fails on) if R79 opens, R81 opens or R82 shorts.
- The hold is lost if C48 and C49 both open, D23 opens or U20 dies. The beacon still follows BEACON_DRV.

## Loop and output current budget

| Load | Datasheet | At 24 V | At 26.4 V |
|---|---|---|---|
| K1 HFD2/024-M coil (via Q8) | 2880 Ω ±10 % | 8.3 mA | 10.2 mA |
| Contactor Finder 22.32.0.024.1340 (J6) | 83 mA at 24 V | 83 mA | 91 mA |
| Dump solenoid Ledex 195205-233 (J5) | 83.5 Ω ±5 % | 287 mA | 333 mA |
| LOOP OK sense | — | 4.3 mA | 4.8 mA |
| K1_EN loads (U10, U19 LED paths, beacon divider) | — | 9 mA | 10 mA |
| Total | | 391 mA | **449 mA** |

F2 (SMD1812P110TF) holds 0.83 A at 50 °C, a 1.85× margin.

Output ratings:
- **J_DUMP: 600 mA continuous** (silk "J5 MAX DUMP 0.6 A").
- **J_PUMP: 400 mA** (F3 0.5 A PTC holds 430 mA at 50 °C). The T92S7D22-24 draws 75 mA.
- **J10 valve: 0.8 A** (F8 1.1 A PTC holds 0.83 A at 50 °C; silk "J10 VALVE 0.8 A").
- J12 beacon ≤ 200 mA and J13 buzzer ≤ 50 mA share F4 (0.5 A, +24V_AUX).
- J7/J8 gauge supplies: 0.2 A PTC each.
- J9 NEU_PWR: 0.2 A PTC on +12V.

Track temperature rise at these currents, 1 oz outer copper (IPC-2221):
- 0.8 mm at 2.2 A (+24V near F1): ≈ +12 °C.
- 1.0 mm LOOP_IN at 0.45 A: < +1 °C.
- 1.0 mm valve at 0.8 A: ≈ +2 °C.

Flyback clamps:
- The contactor coil (J6) is clamped by D8 SMBJ33CA.
- K1's coil is clamped by D29.
- The whole loop is clamped by D7 and D31 (LOOP_IN) and D30 (LOOP_OUT).

## C8/C9 on +12V (S7)

GMK325BJ226MM-P (Taiyo Yuden, 22 µF 35 V X5R 1210).
- `mlcc_dcbias` at 12 V (generic X5R 1210 curve, not the part's own): 14.7 µF each (low bound 11.9 µF), 67 % of
  nominal. That is 29 µF for the pair (24 µF at the low bound).
- Report: `reports/mlcc_dcbias_c8c9.json`.

## Buck layout

The bucks are unchanged from rev 2. `check_converter` result: TBD-CONV.
- U2 LMR16030 makes +12V (L1 22 µH, 500 kHz).
- U3 LMR16006 makes +3V3 (L2 22 µH, 700 kHz).

## Connectors (board coordinates, mm; origin top-left, x to the right, y down)

| Ref | Name | Edge | Pin positions | Part | Rev 2.1 move |
|---|---|---|---|---|---|
| J1 | J_24V | left | x 2.3; pin 1 y 11.5, pin 2 y 16.5 | KF2EDGR-5.08-2P | — |
| J2 | USB | top | centre x 68.0 (x 63.7–72.3) | TYPE-C-31-M-12 | — |
| J3 | J_HV | left | centre (5, 55), rotated 90° | DC3-20P 2×10 box header | — |
| J4 | J_LOOP | right | x 97.7; pin 1 y 31.56, 2 y 26.48, 3 y 21.40, 4 y 16.32, 5 y 11.24 | **KF2EDGR-5.08-5P** | **was 4P, pin 1 at y 29.0 … pin 4 at 13.8** |
| J5 | J_DUMP | top | y 2.3; pin 1 x 86.5, pin 2 x 81.5 | KF2EDGR-5.08-2P | — |
| J6 | J_CONT | right | x 97.7; pin 1 y 67.14, pin 2 y 62.06 | KF2EDGR-5.08-2P | **+5.4 mm (was 61.7/56.7)** |
| J7 | J_P1 | top | y 2.3; pin 1 x 22.1, 2 x 17.0, 3 x 11.9 | KF2EDGR-5.08-3P | — |
| J8 | J_P2 | top | y 2.3; pin 1 x 38.6, 2 x 33.5, 3 x 28.4 | KF2EDGR-5.08-3P | — |
| J9 | J_NEU | right | x 97.7; pin 1 y 56.12, 2 y 51.04, 3 y 45.96, 4 y 40.88 | KF2EDGR-5.08-4P | **+6.1 mm (was 50.0 … 34.8)** |
| J13 | J_WARN | bottom | y 77.7; pin 1 x 33.0, pin 2 x 38.0 | KF2EDGR-5.08-2P | — |
| J12 | J_BEACON | bottom | y 77.7; pin 1 x 44.5, pin 2 x 49.5 | KF2EDGR-5.08-2P | — |
| J10 | J_VALVE | bottom | y 77.7; pin 1 x 56.0, pin 2 x 61.0 | KF2EDGR-5.08-2P | — |
| J11 | J_PUMP | bottom | y 77.7; pin 1 x 73.5, pin 2 x 78.5 | KF2EDGR-5.08-2P | — |
| U1 | ESP32-S3 module | top | centre (52, 10); the antenna overhangs the top edge | ESP32-S3-WROOM-1 | **6.4 mm up** |

Mating plugs (KF2EDGK, in `fab/BOM-full.csv` and `fusor/tools/bom/board_controller.csv`): 7 × 2P, 2 × 3P, 1 × 4P,
1 × 5P.

### Pinouts

**J1 J_24V**: 1 VIN_RAW (+24 V in: F1 3 A PTC → D1 SS54 → +24V, D2 SMBJ30A), 2 GND.

**J3 J_HV** (to the inverter's J_CTRL): pinout unchanged.

| Pin | Net | Dir | Electrical |
|---|---|---|---|
| 1, 4, 6, 10, 13–20 | GND_F | — | field ground |
| 2 | +12V_F | in | U4 78L05 makes +5V_F; D32 SMAJ15A clamp |
| 3 | HV_MON | in | 0–3.0 V = 0–60 kV; 30 kΩ load; U21 ESD |
| 5 | I_MON | in | 0–3.0 V = 0–30 mA; 30 kΩ load; U21 ESD |
| 7 | HV_SETPOINT | out | 5 V PWM, 100R series; U21 ESD |
| 8 | I_LIMIT | out | 5 V PWM, 100R series; U21 ESD |
| 9 | FAULT_n | in | 10 kΩ pull-up to +5V_F, low = fault; R86 1k to U9; U21 ESD |
| 11 | EN_LED_A | out | +12V_F through Q7 BSS84 and 1 kΩ; D33 PESD15VL1BA |
| 12 | EN_LED_K | in | sunk by Q2 2N7002; 250 kΩ readback divider; D34 PESD15VL1BA |

**J4 J_LOOP** (24 V interlock loop, **5 pins in rev 2.1**):

| Pin | Net | Wire to |
|---|---|---|
| 1 | LOOP_OUT | +24 V through F2; start of the external chain (cage E-stop, door, key switch, KSD301, vacuum switch) |
| 2 | GND | **spacer: leave empty** (it keeps the loop source away from the returns; a stray strand shorts to GND and trips F2 instead of bypassing the chain) |
| 3 | LOOP_MID | end of the external chain |
| 4 | LOOP_MID | (bridged to pin 3) E-STOP 2, terminal A |
| 5 | LOOP_IN | E-STOP 2, terminal B |

For bench use without the operator station, link pins 4–5.

**J5 J_DUMP**: 1 LOOP_IN, 2 GND. Max 600 mA. D31 SMAJ33CA at pin 1.

**J6 J_CONT**: 1 CONT_OUT (LOOP_IN through K1 contact 2), 2 GND. D8 SMBJ33CA at pin 1.

**J7 J_P1 / J8 J_P2**: 1 P_PWR (+24 V through 0.2 A PTC), 2 GND, 3 P_SIG (0–10 V; BSD3C301V).
- An open signal wire reads ≥ 3.21 V.
- The gauge output must sink up to ≈ 0.5 mA from the 49.9 kΩ pull-up at 0 V.

**J9 J_NEU**: 1 NEU_PWR (+12 V through 0.2 A PTC), 2 GND, 3 NEU_IN, 4 GM_IN (3.3–5 V pulses; BSD3C301V each).

**J10 J_VALVE**: 1 VALVE_PWR (+12V through F8 1.1 A PTC), 2 VALVE_LS (Q5 AO3422, SS34 flyback). **≤ 0.8 A.**

**J11 J_PUMP**: 1 PUMP_PWR (+24 V through F3 0.5 A PTC), 2 PUMP_LS (Q6 AO3422, D20 SS34 flyback). Max 400 mA.

**J12 J_BEACON**: 1 +24V_AUX (F4 0.5 A PTC), 2 BEACON_LS (Q3 AO3422, SS34). ≤ 200 mA.

**J13 J_WARN**: 1 +24V_AUX, 2 WARN_LS (Q4 AO3422, 1N4148W). ≤ 50 mA.

**J2 USB-C**: device. 5.1 kΩ CC pull-downs, U5 on D±, U22 on CC1/CC2. VBUS does not power the board; TP1 is
a test pad on VBUS.

## Divider ratios and analog scaling

| Chain | Values | Ratio |
|---|---|---|
| Gauge P_SIG → VAC_P | 56.0 kΩ / 18.7 kΩ, 0.1 % | × 0.25033 (10 V → 2.503 V); calibrate the offset and gain in firmware |
| Gauge open-wire pull-up | 49.9 kΩ 1 % from P_PWR | open → 3.23 V at 21.6 V (corner 3.22 V), clamped by the BAT54S at 26.4 V |
| HV_MON / I_MON in → AMC1311 | 10 kΩ / 20 kΩ | × 0.667 |
| AMC1311 out → ADC | TLV9062 10 kΩ / 15 kΩ | × 1.5 |
| HV-ON comparator ref | 3.09 kΩ / 100 kΩ | 0.099 V (≈ 2 kV) |
| Beacon hold ref | 1 kΩ / 100 kΩ | 33 mV |
| EN_LED_K → EN_RB_F | 150 kΩ / 250 kΩ, clamped | × 0.6 |
| K1_EN → K1_EN_DIV (and K1_RB) | 100 kΩ / 15 kΩ | × 0.130 (24 V → 3.13 V) |
| +12V buck FB | 150 kΩ / 10 kΩ | 12.00 V |
| +3V3 buck FB | 33.2 kΩ / 10 kΩ | 3.305 V |

## Simulations

The sims are in `sim/`. They run with ngspice through `pcb-flow sim_run` and the results are in `reports/sim.json`.
All 6 testbenches pass with 0 bound violations (`reports/sim.json`, sim_run with ngspice 45, 2026-12-16).

| Sim | Checks | Result |
|---|---|---|
| `gauge_input.cir` | 10 V → 2.501 V (corner ≤ 2.6 V); open wire 3.233 V at 21.6 V, 3.216 V at the corner | PASS |
| `hvmon_chain.cir` | 3.0 V in → ADC 2.989 V; the comparator trips at 0.0988 V | PASS |
| `wdog_monostable.cir` | the gate drops 96 ms after the last kick | PASS |
| `pulse_input.cir` | a 5 V pulse peaks at 3.56 V at the buffer | PASS |
| `en_readback.cir` | tap 5.13 / 0.020 / 0.011 V; 2-LED string 9.5 mA nominal, 8.6 mA at the weak corner (≥ 5 mA); at 21.6 V loop: U19 4.2 mA, Q7 V_GS 11.7 V, LEDs 8.6 mA; off-state LED leak 48 µA | PASS |
| `beacon_hold.cir` | worst 32.6 s, nominal 155 s, longest 578 s | PASS |

`en_readback` models the hv-inverter rev 2 enable path:
- Two EL357N optos (U4, U22) with their LEDs in series between J_CTRL 11 and 12 (about 1.2 V each).
- The inverter's D2 1N4148W antiparallel across the pair (not in series).
- **Assumed: 2 LEDs in series plus D2 antiparallel**, as the inverter's owner stated for rev 2.

## Decided

- Decided: K1_PERMIT switches K1's coil return with an AO3422. The pull-down is 100 kΩ at the gate (INTERFACES.md
  says "external pull-down"), and the coil flyback is D29 1N4148W.
- Decided: K1 contact readback K1_RB on GPIO21 (cheap: K1_EN_DIV already exists; one 10 kΩ). It is a proposal until
  INTERFACES.md lists it.
- Decided: J_LOOP becomes 5 pins with a GND spacer at pin 2, instead of a wider gap. J4 grew downwards and J9 and J6
  moved down to make room. J_LOOP's pin 1 moved from y 29.0 to y 31.56.
- Decided: the gauge chain scales 10 V to 2.503 V (56k/18.7k), and the open-wire pull-up is 49.9 kΩ (≥ 3.21 V open).
- Decided: rate J10 at 0.8 A and keep the 1.1 A PTC.
- Decided: AO3422 (55 V) for every low-side FET; BSD3C301V (30 V) on the signal terminals.
- Decided: the beacon hold uses 2 × 47 µF and a 33 mV reference (worst case 32.6 s).
- Decided: the 24 V supply is ≥ 2.0 A (HDR-60-24).
- Decided: the barrier is functional isolation at 7.0 mm by DRC rule.
- Decided: H1 is the PE bond; H4 (field corner) takes a nylon standoff.
- Decided: U1 moved up so its antenna overhangs the top edge, the ESP32-S3-WROOM-1's preferred placement.

## Two long ground paths, left as they are

pcb-flow's `check_decoupling` warns when a capacitor's ground pad has more than 5 mm of copper to run before the next
ground via. Two capacitors do that, and both stay (2027-01-01, sums at 0.7 nH per mm):

- C3 (10 µF 50 V, +24V input of the buck U2): 5.3 mm, 3.7 nH. C4 (10 µF) and C5 (100 nF) are on the same pin with
  shorter ground paths, and they carry the fast part of the current.
- C47 (100 nF, +3V3 of the buffer U18): 9.5 mm, 6.7 nH, more than the capacitor's own impedance above 6 MHz. A via
  beside the pad would break this board's own rule of 2.0 mm between the current loop and other copper
  (`ad6f1B_loop_2mm`): only 0.60 mm would be left. U18 buffers one detector pulse line.


## Where this differs from `pcb/README.md`

- High side: opto + BSS84 P-FET, not the opto's transistor in series.
- Gauge chain: 56k/18.7k and 49.9 kΩ (× 0.25033), not 70k/30k and 124k (× 0.300).
- J_LOOP has 5 pins (GND spacer, E-STOP 2 pair).
- K1_PERMIT (GPIO14) gates K1's coil; K1_RB (GPIO21) is proposed.

## Status

TBD-STATUS

## Unverified

- The inverter's enable path (2 × EL357N in series, D2 antiparallel) is taken from its owner's rev 2 statement; re-run
  `en_readback` if the inverter changes.
- The MLCC DC-bias figures for C48/C49 (−50 % at 3 V) are a conservative figure for X5R 1206 10 V. They are not the
  part's own curve.
- The Finder coil current at 26.4 V is scaled from its 24 V rating.
- K1 contact 2 sees ≈ 63 V for a few ms when the contactor releases (D8 clamp), at 91 mA.
- The isolation ratings are from the datasheets; there is no hipot test. The barrier is functional isolation only.
- The gauge output must sink ≈ 0.5 mA at 0 V (49.9 kΩ pull-up). Check the gauge datasheet.
- The 24 V budget's expected column is an estimate. The gauge and beacon currents depend on the parts chosen.
- K1_RB on GPIO21 is not in INTERFACES.md.
- No load test of the bucks. Nothing has been built or tested on a bench. Nothing has been ordered.
