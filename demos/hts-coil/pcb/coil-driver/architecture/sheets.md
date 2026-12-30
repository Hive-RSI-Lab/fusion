# coil-driver: schematic sheets (P2)

Six sheets under the root. Refdes ranges are unique across sheets; each
sheet numbers every class (R, C, U, Q, D, J, SW, FB, L, F, JP, TP, LED as D)
inside its own hundred. #PWR symbols use the same hundred.

| sheet | blocks | refdes range | #PWR range |
|---|---|---|---|
| power | USB-C entry, ESD, VBUS bulk, +3V3 LDO, +12V boost, +12V_A filter, +5V_A LDO, +3V3_A LDO | x101-x199 (J101, U101-U105, L101, FB101-FB102) | #PWR0101-#PWR0199 |
| mcu | ESP32-S3 module, EN/BOOT, UART header, power LED | x201-x299 (U201, SW201-SW202, J201) | #PWR0201-#PWR0299 |
| analog_front | INA333 x2, tap clamps, ADS1220 x2, REF3325, x40 amps, Hall divider, MAX31865 | x301-x399 (U301-U307) | #PWR0301-#PWR0399 |
| safety | threshold ref, comparators x4, NTC bias, latch, Schmitt, watchdog, supervisor, trip bus diodes, RESET/TRIP buttons, armed/tripped LEDs | x501-x599 (U501-U509, SW501-SW502) | #PWR0501-#PWR0599 |
| loop | MCP4725, setpoint dividers, OPA2188, DAC and gate clamps, Q3 driver, gate pull-downs/zeners | x401-x499 (U401-U403, Q401-Q405) | #PWR0401-#PWR0499 |
| io | J_TAP, J_SHUNT, J_GATE, J_HALL, J_RTD, J_NTC, J_VBAT, J_LOOP, J_HEAT, J_FAN, cable ESD, heater PTC/NMOS/jumper, fan drive, VBAT divider, mounting holes | x601-x699 (J601-J610, JP601, F601, Q601-Q603, H601-H604) | #PWR0601-#PWR0699 |

Key refdes (other sheets and constraints.json refer to these):
U101 +3V3 LDO, C101 47 uF VBUS bulk, U102 USB ESD, U103 boost, L101 boost
inductor, D101 boost Schottky, U104 +5V_A LDO, U105 +3V3_A LDO, J101 USB-C;
U201 ESP32-S3-WROOM-1-N8;
U301/U302 INA333, U303 ADS1220 #1, U304 ADS1220 #2, U305 REF3325,
U306 OPA2333 x40, U307 MAX31865;
U401 MCP4725, U402 OPA2188, U403 Q3 driver, Q401 DAC clamp, Q402/Q403 Q1/Q2
gate clamps, Q404 CLAMP_G inverter;
U501-U504 comparators, U505 threshold ref, U506 74LVC1G74, U507 74LVC2G14,
U508 74LVC1G123, U509 TPS3106 supervisor, Q501 TRIP_REQ NMOS, SW501 RESET,
SW502 TRIP, D510 green ARMED, D511 red TRIPPED;
J601 J_TAP, J602 J_SHUNT, J603 J_GATE, J604 J_HALL, J605 J_RTD, J606 J_NTC,
J607 J_VBAT, J608 J_LOOP, J609 J_HEAT, J610 J_FAN, JP601 heater select,
F601 heater PTC, Q601 heater NMOS, Q602 fan low side, Q603 fan PWM.

## Power nets (bare, global)

GND, VBUS, +3V3, +12V, +12V_A, +5V_A, +3V3_A, HEAT_P (io, after F601),
REF_2V5 (the REF3325 output, used on analog_front and safety).

## Interface nets (hierarchical labels; canonical names)

Final net names: the root sheet puts a local label with the canonical name on
every interface wire, so each interface net is "/NAME" in the netlist (for
example /USB_DP, /S1_P). A net that stays on one sheet is "/<sheet>/NAME"
(for example /io/VBAT_P, /power/BST_SW, the boost switch node). Power nets
are bare. constraints.json uses these names.

| net | from -> to | meaning |
|---|---|---|
| USB_DP, USB_DN | power -> mcu | USB 2.0 pair, 90 ohm |
| COIL_FAST | analog_front -> mcu | GPIO1, INA out x0.6 |
| I1_MON, I2_MON | analog_front -> mcu | GPIO2/GPIO4, x40 out after 1k/10n |
| HALL | analog_front -> mcu | GPIO5, Hall x0.75 |
| NTC_HS | safety -> mcu | GPIO6 |
| VBAT_MON | io -> mcu | GPIO7 |
| VREF_MON | analog_front -> mcu | GPIO8, REF via 10k |
| DRDY_ADC1, CS_ADC1 | mcu <-> analog_front | GPIO9/10 |
| SPI_MOSI, SPI_SCLK, SPI_MISO | mcu <-> analog_front | GPIO11/12/13 |
| CS_RTD, DRDY_RTD | mcu <-> analog_front | GPIO14/21 |
| CS_ADC2, DRDY_ADC2 | mcu <-> analog_front | GPIO35/36 |
| WDOG_KICK | mcu -> safety | GPIO15 |
| TRIP_REQ | mcu -> safety | GPIO16, high = trip |
| I2C_SDA, I2C_SCL | mcu -> loop | GPIO17/18 |
| SW_SENSE | safety -> mcu | GPIO37 |
| TRIP_SENSE | safety -> mcu | GPIO38, high = tripped |
| HEATER_EN1 | mcu -> io | GPIO39 |
| FAN_PWM | mcu -> io | GPIO40 |
| CMP_OT | safety -> mcu | GPIO41, /OT_OK, low = fault |
| LOOP_OK | safety -> mcu | GPIO42, high = closed |
| CMP_COIL | safety -> mcu | GPIO47, /COIL_OK, low = fault |
| CMP_OC | safety -> mcu | GPIO48, /OC_OK, low = fault |
| UART_TX, UART_RX | mcu local | GPIO43/44 test header |
| INA1_OUT | analog_front -> safety | window comparator input (full coil; INA2_OUT stays on the sheet, ADC only) |
| OC1_AMP, OC2_AMP | analog_front -> safety | x40 outputs before the RC |
| COIL_P, COIL_N, COIL_CT, TAP_SHLD | io -> analog_front | taps |
| S1_P, S1_N, S2_P, S2_N | io -> analog_front, loop | shunt Kelvin pairs |
| HALL_RAW | io -> analog_front | Hall output |
| RTD_FP, RTD_FN, RTD_SP, RTD_SN | io -> analog_front | PT100 force/sense |
| NTC | io -> safety | NTC node |
| LOOP_IN | io -> safety | arm loop node |
| VBAT_P, VBAT_N | io | cell sense; VBAT_N is the GND star tie |
| DAC_VOUT | loop -> safety | for SP_ZERO: the DAC pin before R403 and the Q401 clamp (the clamped DAC_OUT would read zero at any code) |
| ARMED | safety -> loop | latch Q (loop makes CLAMP_G from it with Q404; CLAMP_G stays on loop) |
| Q1G, Q2G, Q3G, Q1S, Q2S | loop <-> io | J_GATE |
| ARM_LED, TRIP_LED | safety local | LEDs |

## GPIO map (brief 3.3, unchanged)

1 COIL_FAST, 2 I1_MON, 4 I2_MON, 5 HALL, 6 NTC_HS, 7 VBAT_MON, 8 VREF_MON,
9 DRDY_ADC1, 10 CS_ADC1, 11 MOSI, 12 SCLK, 13 MISO, 14 CS_RTD,
15 WDOG_KICK, 16 TRIP_REQ, 17 SDA, 18 SCL, 21 DRDY_RTD, 35 CS_ADC2,
36 DRDY_ADC2, 37 SW_SENSE, 38 TRIP_SENSE, 39 HEATER_EN1, 40 FAN_PWM,
41 CMP_OT, 42 LOOP_OK, 47 CMP_COIL, 48 CMP_OC. All analog inputs are on ADC1
(GPIO1-10), usable with WiFi on. No pin had to move.
