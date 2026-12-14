# Fusor F1: system split and interfaces (a8917, 2026-12-14)

Fixed so the mechanical, electronics and software work can run in parallel. Change it by editing this file and saying so in thread 12141709570f.

## Architecture (Decided, a8917)
- D-D IEC fusor, spherical stainless chamber (6 in. or 8 in. ConFlat class), cathode grid at up to -50 kV, anode = grounded chamber.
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
| INTERLOCK_LOOP | in | 24 V series loop, hardware | door/cage, key switch, E-stop, oil temp, vacuum OK; opens HV_ENABLE in hardware without firmware |
| VAC_P1, VAC_P2 | in | analog 0-10 V | rough and operating gauges |
| D2_VALVE | out | PWM, 0-12 V | gas feed |
| PUMP_ON | out | relay | roughing pump |
| NEUTRON_PULSE | in | 3.3 V logic pulse, >= 1 us | one count per discriminated He-3 event |
| GM_PULSE | in | 3.3 V logic pulse | X-ray area monitor (Geiger) |
| FAULT | in | open-drain | inverter fault, arc detected |

## Rules all three share
- The interlock loop works with the ESP32 removed: firmware can drop HV but can never hold it on.
- Every HV-side ground is bonded to one earth point; the chamber is earthed.
- Host protocol: newline-delimited JSON over Wi-Fi (TCP) and USB-CDC, one record per 100 ms: `{"t":ms,"kv":..,"ma":..,"p1":..,"p2":..,"n_cps":..,"gm_cps":..,"state":"..."}`.
