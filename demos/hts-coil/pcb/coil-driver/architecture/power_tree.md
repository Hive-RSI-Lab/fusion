# coil-driver: power tree (P2)

All rails come from USB-C VBUS (5 V, sink, 5.1k CC). The coil current
(up to 90 A) never touches the board: it flows on the cell / coil / ballast /
Q1-Q3 / shunt cables. The highest board current is VBUS at the entry (about
2 A, traces sized for 3 A).

```
J101 USB-C VBUS 5 V (4.75-5.5 V)  --- C101 47 uF, ESR 0.1-0.3 ohm (hotplug damping)
 |
 +-- U101 LDO 1 A class ----------- +3V3     0.4 A avg (WiFi off), 0.6 A peak
 |                                    +-- RC branch -> U306 x40 amps
 |                                    +-- ESP32-S3, latch logic, comparator pull-ups,
 |                                        ADS1220 DVDD, MAX31865, LEDs
 +-- U103 boost 1.2 MHz ----------- +12V     0.4 A design (fan 0.3 A)
 |                                    +-- FB101 + 10 uF -> +12V_A   OPA2188 (2 mA)
 |                                    +-- U403 Q3 driver, CLAMP_G pull-up, SW_SENSE div
 |                                    +-- J610 fan (through Q602)
 |                                    +-- FB102 + 1 uF -> U104 LDO -> +5V_A   40 mA
 |                                                              +-- INA333 x2, comparators x4,
 |                                                              |   REF3325, ADS1220 AVDD x2,
 |                                                              |   U505 threshold ref
 |                                                              +-- U105 LDO -> +3V3_A  15 mA
 |                                                                               Hall, MCP4725, I2C pull-ups
 +-- F601 PTC 0.75 A hold --------- HEAT_P   0.5 A, 2 s pulses (heater 10 ohm)
```

## Budget (design loads, ledger entries in design/calcs.yaml)

| rail | load | source draw | ledger |
|---|---|---|---|
| +3V3 | 0.40 A avg | 0.40 A from VBUS, LDO Pd 0.78 W, Tj 87 C | budget-3v3-in, ldo-3v3 |
| +12V | 0.40 A (4.8 W) | 1.19 A from VBUS at 4.75 V, eff 0.85 | budget-boost-in, boost-12v |
| +5V_A | 40 mA | 40 mA from +12V, LDO Pd 0.31 W, Tj 101 C | budget-5va-in, ldo-5va |
| +3V3_A | 15 mA | 15 mA from +5V_A | ldo-3v3a |
| HEAT_P | 0.50 A pulses | 0.50 A from VBUS | heater-ptc |

VBUS total at design loads: 0.40 + 1.19 + 0.50 = 2.09 A. Expected (fan
0.2 A typical, +3V3 0.25 A): about 1.75 A with the heater on, 1.25 A without.
The brief asks for a >= 2 A source. Conditions: firmware keeps WiFi off (the
host link is USB) and the heater pulse is only 2 s, so a 2 A supply is
enough in practice; a 3 A USB-C supply is recommended (risk in OPEN).

## Checks

- Hot plug: 10 uF input ceramic alone rings to 8.7 V (zeta 0.17). With C101
  47 uF / 0.2 ohm ESR the step is fully damped, peak 5.5 V, 1.0 V under the
  6.5 V LDO abs-max (ledger vbus-hotplug). The boost IC and the heater NMOS
  also see VBUS: P3 must pick a boost with VIN abs-max >= 6.5 V.
- Boost at 4.5 V in: duty 0.68, inductor peak 1.38 A, 49 % under a 2 A switch
  limit; ripple 30 mV with 10 uF effective (ledger boost-12v).
- Power-up order: +3V3 comes up first, then +12V, then +5V_A and +3V3_A.
  The U509 supervisor watches +3V3 and +5V_A and holds the latch clear
  (tripped) until both are good for 65 ms; CLAMP_G rises with +12V so the
  gate and DAC clamps are on while +12V comes up; the OPA2188 can't drive a
  gate before +12V_A exists, and the 10k G-S resistors hold the gates low.
  The ESP's TRIP_REQ pull-up and the watchdog (low until the first kick) keep
  it tripped until firmware runs.
- Separation: the boost (U103, L101, D101, its loop) sits at least 15 mm from
  the INA333 / ADS1220 / REF block and from the J_TAP / J_SHUNT inputs, with
  the In1.Cu GND plane solid under both.
