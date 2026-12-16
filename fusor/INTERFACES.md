# Fusor F1: system split and interfaces (a8917, 2026-12-14)

Fixed so the mechanical, electronics and software work can run in parallel. Change it by editing this file and saying so in thread 12141709570f.

## Architecture (Decided, a8917)
- D-D IEC fusor, chamber a 6 in. CF 304 SS 6-way cross (mechanical, `cad/`), cathode grid at up to -50 kV supply capability, anode = grounded chamber.
- Target operating point: -40 kV, 10-20 mA, 5-20 mTorr D2. Max supply 50 kV / 20 mA (1 kW).
- Vacuum: 2-stage rotary vane roughing pump + small diffusion or turbo pump; Pirani (rough) and a capacitance manometer or thermocouple gauge in the operating range; D2 fed by a needle or piezo valve from a lecture bottle.
- HV supply: mains-isolated, current-regulated. Low-voltage resonant inverter (PCB) driving a HV transformer and a Cockcroft-Walton multiplier, oil-immersed, with a ballast resistor stack at the output (the electronics agent sizes it and may choose another topology if it is safer or cheaper; record why).
- Controller: ESP32-S3 (Wi-Fi, logging to host), on its own board, isolated from the HV return by design.
- Neutron detector: He-3 proportional tube (surplus) or BF3, with charge preamp + shaper + discriminator board; bubble detectors as an independent cross-check.

## Controller signals (ESP32-S3 board <-> other boards)
| Signal | Dir | Kind | Meaning |
|---|---|---|---|
| HV_ENABLE | out | opto/fibre, active high | inverter may run; dropped by any interlock |
| HV_SETPOINT | out | PWM 0-100 percent, isolated | voltage setpoint 0-50 kV |
| I_LIMIT | out | PWM 0-100 percent, isolated | current limit 0-20 mA |
| HV_MON | in | isolated analog 0-3.0 V = 0-60 kV | divider on output |
| I_MON | in | isolated analog 0-3.0 V = 0-30 mA | return-leg shunt |
| INTERLOCK_LOOP | in | 24 V series loop, hardware | door/cage, key switch, E-stop on the enclosure, second E-stop at the operator station, oil temp, vacuum OK; opens HV_ENABLE in hardware without firmware |
| VAC_P1, VAC_P2 | in | analog 0-10 V | rough and operating gauges |
| D2_VALVE | out | PWM, 0-12 V | gas feed: a proportional solenoid behind the regulator, relief valve and ~0.1 mm orifice, in series with the manual leak valve (`safety.md` s.6.1) |
| PUMP_ON | out | 24 V coil drive | roughing pump, through an off-board relay at the pump; no mains on the controller board |
| EN_READBACK | in | isolated logic | state of the HV_ENABLE drive to the inverter: high = the loop side is on and the logic side is off |
| NEUTRON_PULSE | in | 3.3 V logic pulse, >= 1 us | one count per discriminated He-3 event |
| GM_PULSE | in | 3.3 V logic pulse | X-ray area monitor (Geiger) |
| FAULT | in | open-drain | inverter fault, arc detected |
| HV_WARN | out | 3.3 V logic to a sounder driver | on from `start` until HV is enabled (at least 10 s), the pre-ramp warning in `safety.md` |

## Rules all three share
- The interlock loop works with the ESP32 removed: firmware can drop HV but can never hold it on.
- Every HV-side ground is bonded to one earth point; the chamber is earthed.
- Hardware over-voltage trip on HV_MON, independent of firmware: 44 kV (2.20 V) for first light; raised to 48 kV (2.40 V) at most, and only after the added lead shielding and a resurvey (`safety.md` s.3.5, s.9). Operating point stays at or below 45 kV.
- The HV-ON beacon is driven in hardware from HV_ENABLE and HV_MON, not by firmware, and holds for at least 30 s after either last called for it.
- HV_MON and I_MON are valid only while the inverter's 12 V is up. With the loop open that supply dies, FAULT reads low and HV_MON reads 0: show "reading invalid", never "0 kV, safe".
- The inverter's FAULT latch clears **while HV_ENABLE is low** (not on the next rising edge), so FAULT reads inactive before the firmware re-enables after an arc (`sw/SAFETY-LOGIC.md` s.5).
- HV is raised only from the wired USB operator station (USB cable up to 5 m with a USB isolator, the second E-stop and the key beside it, at or beyond the 3 m radiation line). Wi-Fi/TCP can only watch, `stop` and `off`.
- Host protocol: newline-delimited JSON over Wi-Fi (TCP) and USB-CDC, one record per 100 ms: `{"t":ms,"kv":..,"ma":..,"p1":..,"p2":..,"n_cps":..,"gm_cps":..,"state":"..."}`.

## Controller GPIO map (firmware; ESP32-S3-WROOM-1)
The firmware (`sw/firmware/main/hal_pins.h`) uses these pins; the controller board should match.

| Signal | GPIO | Electrical need at the MCU pin |
|---|---|---|
| HV_MON | 1 (ADC1_CH0) | 0-3.0 V |
| I_MON | 2 (ADC1_CH1) | 0-3.0 V |
| VAC_P1 | 4 (ADC1_CH3) | gauge 0-10 V divided by 0.300 (10 V = 3.0 V). Open gauge wire must read high (>= 3.05 V, e.g. weak pull-up), so a disconnect is a fault, not "good vacuum" |
| VAC_P2 | 5 (ADC1_CH4) | as VAC_P1 |
| INTERLOCK_SENSE | 6 | opto from the 24 V loop: high = closed; low when the loop is open or the sense is unpowered |
| HV_ENABLE | 7 | active high, external pull-down (off in reset and boot) |
| NEUTRON_PULSE | 8 | 3.3 V pulses, pull-down |
| GM_PULSE | 9 | 3.3 V pulses, pull-down |
| FAULT | 10 | open drain, low = fault, pull-up to 3.3 V |
| WDOG_KICK | 11 | toggles every 1 ms control tick while firmware is healthy. Toggle it only from the safety task's own code, never from a PWM, timer or RMT peripheral that keeps running when the CPU hangs. Recommended: a hardware retriggerable monostable (about 100 ms) gates HV_ENABLE with it, so a hung MCU drops HV |
| HV_WARN | 12 | active high, external pull-down; drives the pre-ramp sounder |
| EN_READBACK | 13 | pull-down. Loop open: must be low (high = the loop-side switch is shorted; test it in the 20-200 ms after the loop opens, while the inverter's 12 V is still up). Loop closed and HV_ENABLE low: must be high (low = the logic-side switch is shorted, or J_HV is unplugged). HV_ENABLE high: must be low. A mismatch for more than 50 ms is a fault that blocks arming |
| HV_SETPOINT | 15 | 3.3 V PWM 1 kHz, pull-down |
| I_LIMIT | 16 | 3.3 V PWM 1 kHz, pull-down |
| D2_VALVE | 17 | 3.3 V PWM 1 kHz to the valve driver, pull-down (closed) |
| PUMP_ON | 18 | 24 V coil driver, pull-down |
| USB D-/D+ | 19/20 | native USB (CDC-ACM) to the host |

Host protocol: the record also carries `n_tot`, `gm_tot` (cumulative pulse counts, so a lost line loses no counts), `set_kv`, `target_kv`, `p_sp`, `valve`, `il`, `arcs`, `pump`, `hv`, `armed`, `warn`, `fault`. Commands that can raise HV are accepted over USB only; TCP is read-only plus `stop` and `off`.
