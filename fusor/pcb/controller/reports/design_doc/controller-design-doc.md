title: Fusor controller
sub: Reads the vacuum and high-voltage signals and holds the interlock chain. Rev 2.1.

![](today/render/crop/iso.png){width=100%}

The board is not finished. 26 connections are missing in the layout, and the order list still belongs to the revision before. Do not order it. It has not been built and no engineer has reviewed it.

\tableofcontents

# What the board does

An ESP32-S3 reads the high-voltage and current monitors, two vacuum gauges, and the neutron and Geiger pulse lines. It sets the high voltage, and drives the gas valve, the pump relay, a warning sounder and the HV-ON beacon.

| Item | Value |
|---|---|
| Supply | 24 V, 2 A or more (HDR-60-24, 2.5 A) |
| Highest voltage in normal use | 30 V |
| Board | 100 × 80 mm, 4 layers, 1 oz copper on every layer, 1.6 mm |
| Mounting | 4 × M3 at (4, 4), (96, 4), (96, 76) and (4, 76) mm |
| Control | ESP32-S3, native USB-C |

H1 at (4, 4) is plated and bonds the board's ground to earth. **H4 at (4, 76) sits in the field ground. Use a nylon standoff and a nylon screw there.** A metal one would tie the field ground to the chassis.

# How it works

**Safety chain.** Two things must be true before the high voltage can start. The 24 V interlock loop must be closed, and the microcontroller must hold K1_PERMIT (GPIO14) high. The loop feeds the coil of relay K1. K1_PERMIT closes the coil's return through Q8.

**High-voltage enable.** K1 then feeds both ends of the LED in the inverter's enable input. The high side comes straight from the K1 contact, through U19 and Q7. The low side also needs the firmware's request (GPIO7) and a live watchdog (GPIO11), through U13, U10 and Q2.

**Watchdog.** The firmware sends a pulse every millisecond. If the pulses stop, U12 lets go after about 96 ms and the low side turns off.

**Loop.** +24 V leaves through fuse F2 on J4 pin 1. It runs through the cage E-stop, door, key switch, thermostat and vacuum switch, and comes back on pin 3. A second E-stop sits between pins 4 and 5. Opening the loop always drops K1.

**Isolation.** The inverter's side has its own ground, GND_F, in the lower left corner. U6 and U7 carry the analog signals across, U9 the digital ones, U10 and U19 the enable. A 1.6 × 42 mm slot runs under all five. This keeps arc noise out of the logic. **It is not safety isolation.** Nothing that people touch may rely on it.

**Beacon.** Hardware drives the beacon whenever high voltage is enabled or the monitor reads above about 2 kV. C48 and C49 keep it lit for at least 32.6 s after that (simulated worst case).

**Supplies.** U2 makes 12 V for the valve. U3 makes 3.3 V. The inverter powers the field side.

# Open faults

These come from the checks run on 27 December 2026 and from the board's own notes. The appendix has every finding with its position.

## Fix before ordering

1. **26 connections are missing.** The factory files have 22 nets in two or three pieces. K1_PERMIT and HV_GATE are two of them, and both are in the safety chain. The others are +3V3, GND, BH_INP, CC1, CMP_REF, GM_CL, GM_PULSE, HV_ACTIVE, HV_MON_ADC, HV_MON_L, HV_ON_CMP, I_INM, I_INP, I_MON_L, K1_EN_DIV, LS_OA, NEU_CL, NEU_IN, NEU_PULSE and PWR_LED.
2. **The order list is out of date.** 42 parts on the board are not in it. 19 parts have a different order number than in the schematic. C8, C9, C48 and C49 would arrive as 0805 parts and don't fit their pads.
3. **The 24 V and 12 V tracks are too thin.** 21 pieces sit on inner layer 2. The 24 V input tracks are 0.8 mm wide and need 1.84 mm for 1.5 A at a 10 °C rise. The 12 V tracks are 0.5 mm wide and need 1.15 mm for 1 A. The notes worked out the heating for outer copper only, and they add up the 24 V load to 1.81 A. 31 places also have too few vias.
4. **The 24 V and 3.3 V copper areas are cut by their own vias.** The check finds a neck of about 0 mm in each one.
5. **The pump relay can switch on for a moment at power-up.** GPIO18 pulses high for about 60 µs when the chip starts, and it drives Q6. Move the pump to another pin.
6. **C46 is too far from U17.** Its copper path is 25.5 mm long. The limit is 15 mm.
7. **The USB clamp is rated too low.** U22 stands off 5 V. USB power can reach 5.25 V.
8. **The two monitor pairs have uneven lengths.** The high-voltage pair differs by 13.1 mm and the current pair by 16.8 mm. The limit is 5 mm.
9. **Printing covers bare pads.** The factory check counts 51 places and the layout check 56. 94 pieces of printing overlap each other. Two are cut off by the board edge at J4.
10. **Six parts would be placed turned the wrong way:** C48, C49, D7, D8, D9 and R48. The placement file needs new angles for them.
11. **The gauge scaling differs from the interface document.** The board gives gauge voltage × 0.25033. The document still says × 0.300. The firmware would read the wrong pressure.
12. **GPIO21 is not in the interface document.** The board uses it to read back the K1 contact.

## Needs a decision or a second look

13. **Fuse and rail budgets disagree.** The check says all seven resettable fuses, F2 to F8, trip in normal running. It uses the budget in the board's settings, 2.2 A for the loop. The notes give 0.45 A for the loop, and F2 holds 0.83 A at 50 °C. Put the real currents in the settings and run the check again.
14. **Six connector pins show no surge clamp:** J7.3, J8.3, J9.3, J9.4, J12.2 and J13.2. The notes list D25 to D28 on the first four. J12.2 and J13.2 have none.
15. **Five parts may have the wrong pin spacing:** U6, U7, U10, U11 and U19. The check works from package names. Compare each footprint with its datasheet drawing.
16. **USB plug space.** The radio module U1 sits in the space a plug and a hand need at J2. Try it with a real cable.
17. **Six parts reach past the board outline.** U1 does so on purpose, for its antenna. U6, U7, U9, U10 and U19 cross the isolation slot, which the check counts as an outside edge.
18. **Nine rails have no capacitor.** They only feed coils, terminals and fuses, and no chip sits on them.
19. **U9's pads are 7.1 mm apart** across the barrier. The part itself is rated for 8 mm.
20. **Copper under a screw head.** Three tracks pass within 3.2 mm of the centre of H2. The screw could short them.

## Smaller faults

21. **Untidy tracks.** 67 findings: small sidesteps and width changes that do nothing. HV_INM takes 52.2 mm where 23.9 mm would do.
22. **3D shapes.** K1's shape reaches 0.5 mm into the board. 18 groups of shapes are offset. This affects the 3D view and not the board.
23. **Nothing on the board gives its name or revision.** J1 has no pin names, and J1, J5, J6 and J10 to J13 use the same connector.
24. **Ceramic capacitors near the edge.** C16 is 1.8 mm from it and C38 is 4.1 mm. They can crack when the board bends.
25. **The schematic check covered little.** 115 of the 144 chip pins are typed "passive", and the check can't compare those.
26. **Three results in the notes were never filled in:** the measured isolation gap, the converter check and the status.

# Check results

Run on 27 December 2026 on a copy of the current board files.

{{gates}}

The simulation run covers the six circuits listed further down.

# Single faults in the safety chain

This table assumes the operator has turned the key, so the loop is closed. It comes from the design notes. Nobody has tested it on hardware.

{{table:Single faults with the loop closed}}

# Supplies and currents

## 24 V supply

{{table:24 V supply budget}}

## Interlock loop

{{table:Loop and output current budget}}

F2 holds 0.83 A at 50 °C.

## Output limits

| Output | Limit |
|---|---|
| J5 dump solenoid | 600 mA |
| J10 gas valve | 0.8 A |
| J11 pump relay | 400 mA |
| J12 beacon | 200 mA |
| J13 sounder | 50 mA |
| J7, J8 gauge supply | 0.2 A fuse each |
| J9 detector supply | 0.2 A fuse |

# Connectors

Positions are in millimetres from the board's top left corner.

| Ref | Name | Edge | Pins |
|---|---|---|---|
| J1 | 24 V in | left | 1 +24 V, 2 GND |
| J2 | USB-C | top | device only, does not power the board |
| J3 | Inverter | left | 2 × 10 header, see below |
| J4 | Interlock loop | right | 1 LOOP_OUT, 2 GND (leave empty), 3 and 4 LOOP_MID, 5 LOOP_IN |
| J5 | Dump solenoid | top | 1 LOOP_IN, 2 GND |
| J6 | HV contactor | right | 1 CONT_OUT, 2 GND |
| J7, J8 | Gauges 1 and 2 | top | 1 +24 V, 2 GND, 3 signal (0 to 10 V) |
| J9 | Pulse inputs | right | 1 +12 V, 2 GND, 3 neutron, 4 Geiger (3.3 to 5 V pulses) |
| J10 | Gas valve | bottom | 1 +12 V, 2 switched return |
| J11 | Pump relay | bottom | 1 +24 V, 2 switched return |
| J12 | Beacon | bottom | 1 +24 V, 2 switched return |
| J13 | Sounder | bottom | 1 +24 V, 2 switched return |

## J3, to the inverter

{{table:Pinouts}}

# Pins for the firmware

{{table:MCU GPIO map}}

## Enable readback on GPIO13

{{table:Hardware HV_ENABLE path}}

# Scaling

{{table:Divider ratios and analog scaling}}

# Simulations

Run again on 27 December 2026. All six pass. The numbers are from the design notes.

{{table:Simulations}}

# Not verified

- No board has been built or tested, and the two converters have had no load test.
- The enable readback assumes the inverter has two EL357N inputs in series with a diode across them. Run `en_readback` again if the inverter changes.
- The beacon's hold time assumes C48 and C49 lose half their value at 3 V. That is a general figure and not the part's own curve.
- The contactor's coil current at 26.4 V is scaled up from its 24 V rating.
- K1's second contact sees about 63 V for a few milliseconds when the contactor lets go.
- The isolation figures come from datasheets. Nobody has done a high-voltage test.
- Each gauge must sink about 0.5 mA at 0 V. Check the gauge's datasheet.
- The gauge and beacon currents depend on the parts chosen.

# Board pictures

The schematic comes after the pictures. It is one large sheet, so zoom in to read it.

\begin{center}
Top:\par\nopagebreak
\includegraphics[width=1.00\linewidth]{today/render/crop/top.png}
\end{center}

\begin{center}
Bottom:\par\nopagebreak
\includegraphics[width=1.00\linewidth]{today/render/crop/bottom.png}
\end{center}

\includepdf[pages=-,fitpaper=true,addtotoc={1,section,1,Schematic,schem}]{../docs/controller-schematic.pdf}

# Appendix A: every failure

{{failures}}

# Appendix B: every warning and note

{{warnings}}
