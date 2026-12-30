title: Coil driver
sub: Control and protection board for a 50-turn superconducting coil in liquid nitrogen.

![](today/render/crop/iso.png){width=100%}

The board has not been built. Its layout is routed, and the checks still find the faults listed below. Most are small. Decide on faults 1 to 7 before ordering.

\tableofcontents

# What the board does

It sets the current in a coil of REBCO tape and shuts it off when something goes wrong. The coil current, up to 90 A, stays on the cables and never crosses the board. The board drives three MOSFETs that sit beside the coil's battery cell, and it reads two shunts, the coil's voltage taps and the temperatures.

| Item | Value |
|---|---|
| Supply | USB-C, 5 V, 3 A recommended |
| Highest voltage on the board | 12 V |
| Coil current | up to 90 A, capped by the firmware |
| Board | 100 × 100 mm, 4 layers, 1 oz outside and 0.5 oz inside, 1.6 mm |
| Mounting | 4 × M3, 5 mm in from each corner |
| Control | ESP32-S3, native USB |

# How it works

**Two current loops.** Each half of U402 (OPA2188) drives one MOSFET, Q1 or Q2, and compares the voltage on that channel's 1.5 mΩ shunt with the setpoint. Both loops share one setpoint, 0 to 71.4 mV, from the DAC U401. Full scale is 47.6 A per channel.

**Series switch.** Q3 is in series with both channels. U403 drives it straight from the hardware latch, so the firmware can't hold it on.

**Latch.** The board powers up tripped. The RESET button arms it, and only when the setpoint is zero. The firmware can trip the latch and can't clear it. A trip clamps the setpoint, pulls the gates of Q1 and Q2 low and turns Q3 off.

**Measuring.** U301 and U302 amplify the coil's taps. Two ADS1220 converters (U303, U304) read the coil and the shunts. U307 reads a PT100 in the bath, and a Hall sensor reads the field.

**Ground.** The board's ground meets the power return at one point only, the negative cell sense on J607.

## What trips it

| Cause | Level |
|---|---|
| Voltage across the coil | 9.5 to 10 mV |
| Current in either channel | 48 A (71.9 mV on the shunt) |
| Heatsink temperature | 78.3 to 79.9 °C |
| Heatsink sensor unplugged | reads near −9 °C and trips |
| Firmware stops | 50 ms without a watchdog pulse |
| Arm loop open | key switch, lid switch or the 70 °C thermostat on the ballast |
| Firmware request | GPIO16 high |
| TRIP button | pressed |

# Open faults

These come from the checks run on 27 December 2026 and from the board's own notes. The appendix has every finding with its position.

## Fix or decide before ordering

1. **U308 pin 5 has no place in the schematic.** U308 is the surge clamp on the PT100 connector. The layout has a pad 5 and the schematic symbol has no such pin, so nothing says what it should connect to.
2. **Two bits of copper are 0.053 mm apart at U307 pin 20.** The factory's minimum is 0.1016 mm. Both are on the same net, so a bridge there would do no harm. Closing the gap clears the fault.
3. **Two unplated holes are 0.18 mm from copper.** The factory's minimum is 0.2 mm.
4. **The USB supply has 4 vias where it changes layer.** It needs 5 for 2.5 A.
5. **A fault in R104 can push the 12 V rail far too high.** R104 sets the boost converter's output together with R103. D102 limits the rail to 16.7 V if R103 opens. Nothing limits it if R104 shorts or the feedback track opens.
6. **C101 is larger than USB allows.** A USB device may put at most 10 µF on the supply when it is plugged in. C101 is 47 µF. Some ports may cut out.
7. **A weak USB port isn't detected.** The board can draw 2.09 A. A port that gives 0.5 or 0.9 A sags, and the board can't tell beforehand.

## Needs a second look

8. **U103's input loop is long.** The check estimates 10.4 nH and its limit is 3 nH. This is the boost converter, so expect more noise.
9. **The boost converter's switching track runs 0.14 mm from its feedback track.** The check wants 2 mm.
10. **Two surge clamps are far from their connectors.** U102 is 20.1 mm from the USB connector J101. U308 is 32.7 mm of track from J605.
11. **INA2_OUT is 38.4 mm long,** 3.7 times what it needs. It carries the amplified signal from half of the coil.
12. **C308 is far from the pins it serves:** 13.3 mm from U303 pin 7 and 72.9 mm from U505 pin 3.
13. **U103's pad rows are 2.3 mm apart.** The check expects 2.6 mm for the package. Compare the footprint with the datasheet drawing.
14. **J101 has 16 pads by the check's count, and it expects 12.** Compare it with the connector's drawing.
15. **J101 reaches 0.76 mm past the board edge.** USB connectors often do. Check it against the enclosure.
16. **The holes for J604, J606 and J608 are tight.** Try the real connectors before ordering a batch.
17. **C108, C109 and C110 lose about 60 % of their value at 12 V.** Count them at 40 % in any new calculation.
18. **7 open vias sit in pads.** Solder can run down them.
19. **The cable to J604 crosses two others.**
20. **The notes for the switch connectors are missing.** The key and lid switches use XH-type plugs and no page says how to wire them.

## Smaller faults

21. **Untidy tracks.** 28 findings: small sidesteps and width changes that do nothing. There are also 8 sharp notches in the copper.
22. **3D shapes.** J603's shape is turned, and 16 shapes are offset. J603 also shows in bright blue in the pictures. This affects the 3D view and not the board.
23. **Nothing on the board gives its name or revision.** The buttons and LEDs have no labels.
24. **J201 has no pin names and its plug fits both ways round.**
25. **D102, U105, U305 and U401 have no pin 1 mark.**
26. **40 printed strokes are thinner than the factory prints well.**
27. **Test points reach 61.1 % of the nets.**

# Check results

Run on 27 December 2026 on a copy of the current board files.

{{gates}}

The simulation run covers 22 circuits. The six notes in that row are explained under Simulations.

# Supplies and currents

Everything runs from USB.

| Rail | Made by | Load | Feeds |
|---|---|---|---|
| +3V3 | U101 | 0.40 A average, 0.6 A peak | ESP32-S3, latch, digital side of the converters |
| +12V | U103 | 0.40 A | fan, MOSFET drive, the 5 V analog supply |
| +5V_A | U104, from +12V | 40 mA | amplifiers, comparators, reference |
| +3V3_A | U105, from +5V_A | 15 mA | Hall sensor, DAC |
| HEAT_P | fuse F601, from USB | 0.50 A for 2 s | heater, 10 Ω |

With everything on, the board takes 2.09 A from USB: 0.40 A for +3V3, 1.19 A for +12V and 0.50 A for the heater. Use a 3 A USB-C supply. On a 2 A supply, don't run the fan at full speed and the heater together.

+3V3 comes up first, then +12V, then the two analog rails. U509 holds the latch tripped until +3V3 and +5V_A have both been good for 65 ms.

# Connectors

| Ref | Name | Edge | Pins |
|---|---|---|---|
| J101 | USB-C | right | power and data |
| J609 | Heaters | right | 1 supply, 2 heater 1 return, 3 supply, 4 heater 2 return |
| J610 | Fan | right | 1 return, 2 +12 V, 3 speed signal, 4 speed control |
| J601 | Coil taps | bottom | 1 coil +, 2 coil −, 3 centre tap, 4 shield |
| J603 | Gates | bottom | 1 Q1 gate, 2 Q2 gate, 3 Q3 gate, 4 Q1 source, 5 Q2 source, 6 GND |
| J602 | Shunts | bottom | 1 shunt 1 +, 2 shunt 1 −, 3 shunt 2 +, 4 shunt 2 − |
| J607 | Cell sense | bottom | 1 cell +, 2 cell − |
| J604 | Hall sensor | left | 1 +3.3 V, 2 output, 3 GND |
| J606 | Heatsink sensor | left | 1 NTC, 2 GND |
| J605 | PT100 | left | 1 force +, 2 sense +, 3 sense −, 4 force − |
| J608 | Arm loop | left | 1 loop, 2 GND |
| J201 | Serial | top | 1 TX, 2 RX, 3 GND |

JP601 picks which of the two heaters runs.

# Pins for the firmware

| GPIO | Signal | Use |
|---|---|---|
| 1 | COIL_FAST | coil voltage, fast reading (× 0.6) |
| 2, 4 | I1_MON, I2_MON | channel currents (shunt voltage × 40) |
| 5 | HALL | Hall sensor (× 0.75) |
| 6 | NTC_HS | heatsink temperature |
| 7 | VBAT_MON | cell voltage (3.65 V reads 2.74 V) |
| 8 | VREF_MON | 2.5 V reference |
| 9, 10 | DRDY_ADC1, CS_ADC1 | converter U303 |
| 11, 12, 13 | SPI_MOSI, SPI_SCLK, SPI_MISO | SPI bus |
| 14, 21 | CS_RTD, DRDY_RTD | PT100 converter U307 |
| 15 | WDOG_KICK | watchdog pulse |
| 16 | TRIP_REQ | high trips the latch |
| 17, 18 | I2C_SDA, I2C_SCL | DAC U401 |
| 35, 36 | CS_ADC2, DRDY_ADC2 | converter U304 |
| 37 | SW_SENSE | high when Q3's gate is driven |
| 38 | TRIP_SENSE | high when tripped |
| 39 | HEATER_EN1 | heater on |
| 40 | FAN_PWM | fan speed |
| 41 | CMP_OT | low when the heatsink is too hot |
| 42 | LOOP_OK | high when the arm loop is closed |
| 43, 44 | UART_TX, UART_RX | serial header J201 |
| 47 | CMP_COIL | low when the coil voltage is too high |
| 48 | CMP_OC | low when a channel's current is too high |

## What the firmware must do

- Keep the setpoint at or below 69.8 mV, so the loops stay under the over-current trip.
- Write zero to the DAC before anyone presses RESET. The latch ignores RESET otherwise.
- Wait 30 ms after a trip before trying again.
- Run U304 at 20 samples per second. Its input filter is too slow for 2000.
- Drive the converters' chip select pins high. Don't leave them floating.
- Keep the fan's duty at or below 95 %.
- Keep WiFi off. The supply figures assume it.
- Set the fan and trip pins early. While the chip resets, the fan runs and the latch stays tripped. That is on purpose.

# Simulations

All 22 circuits ran again on 27 December 2026 with no failure.

| Result | Value |
|---|---|
| Current loop, phase margin | 66.2° and 64.3° |
| Current loop, overshoot on a step | 4.1 % and 5.5 % |
| Coil current just after a trip, lowest point | −2.06 mA |

The run left six notes, about four things:

- U105 has 0.68 µF at its own output capacitor and its datasheet tests with 1 µF. It also needs C402, which is on the same rail.
- If the firmware lets a chip select pin float, the pin rises in 120 ns. The converter allows 50 ns.
- In a 12 V fault, U304's inputs reach 5.69 V, and at −1 V they reach −0.61 V. The resistors limit the current. Check the datasheet to see whether that is enough.
- U304's filter takes 2 ms to settle to 1 % and 5 ms to settle fully.

# Not verified

- No board has been built or tested.
- The trip levels are calculated and simulated. Nobody has measured one.
- The factory limits in this document are the check's own numbers, and the part limits come from the design notes. They were not compared with the datasheets again for this document.

# Board pictures

The schematic comes after the pictures.

\begin{center}
Top:\par\nopagebreak
\includegraphics[width=0.78\linewidth]{today/render/crop/top.png}
\end{center}

\begin{center}
Bottom:\par\nopagebreak
\includegraphics[width=0.78\linewidth]{today/render/crop/bottom.png}
\end{center}

\includepdf[pages=-,fitpaper=true,addtotoc={1,section,1,Schematic,schem}]{../docs/coil-driver-schematic.pdf}

# Appendix A: every failure

{{failures}}

# Appendix B: every warning and note

{{warnings}}
