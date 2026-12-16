# glow-paschen: safety case

This was written before any hardware. Read it all before buying a part, and again before every session.

## What the demo is

A glass tube about 50 mm across and 300 mm long, closed by two aluminium end plates, is pumped down to between about 3 Pa and 3 kPa (roughly 0.02-20 Torr). A 2 kV DC supply puts a slowly rising voltage across two disc electrodes inside it until the gas breaks down and glows. Repeating this at many pressures traces the Paschen curve of air, argon and helium, and the steady glow shows the cathode dark space, negative glow and positive column.
- **Power.** A certified 24 V supply feeds a small board and a sealed 0-2 kV, 10 mA high-voltage module (Analog Technologies AHV24V2KV10MAW[^ahv]). The board sets the voltage, measures current, and holds a dump relay that shorts the output whenever the system is not armed.
- **Gases.** Room air, argon and helium only. **No hydrogen, deuterium or tritium** in this demo, and no flammable gas of any kind.
- **No hazards from the other demos.** There is no cryogen, no high-current battery, no radioactive source and no neutron output. The X-rays a 2 kV discharge can make are too soft to leave the glass (H6).

## Hazards and controls

| # | Hazard | How bad | Controls |
|---|---|---|---|
| H1 | **Electric shock.** Up to 2 kV DC on the anode, its lead and the board's HV section. The module can push up to 1 A for an instant into a short[^ahv], and its output holds charge after switch-off | Treat as lethal. The stored energy is small (an estimated 0.4 J; measured at bring-up, see *HV rules*) but the steady 10 mA through a body is not | See *HV rules* below: everything at HV inside an interlocked, earthed enclosure; a dump relay that shorts the output unless armed; a permanent bleeder; one hand rule; never work on it live |
| H2 | **Implosion.** The tube carries about 1 atm (about 20 kg of force on each end plate) when pumped down. A scratched, chipped or point-loaded tube can fail suddenly and throw glass | Cuts, eye injury | Borosilicate tube with ground ends, checked for chips and scratches before each session. Glass only touches gaskets, never metal. Even rod tension (hand-tight, then a quarter turn, the same on all four). A polycarbonate enclosure round the whole tube, and safety glasses whenever it is pumped down |
| H3 | **Asphyxiation.** Argon and helium have no smell and displace oxygen[^ar][^he] | Can kill in a closed space | The chamber holds under a litre at low pressure, so the risk is the cylinder: a leak or a valve left open. Small cylinders only (≤ 40 ft³ class for either gas), the valve closed whenever not filling, the second-stage regulator set to 20 kPa gauge, below the 35 kPa relief valve. Run in a ventilated room with a door or window open. Argon pools low, so not in a basement or pit[^ar2]. An oxygen monitor low in the room is advised if the cylinder lives indoors |
| H4 | **Cylinder handling.** A falling cylinder can shear its valve | Serious injury | Cylinder strapped or chained upright to a wall or bench, cap on when moved[^he]. Never lift by the valve. Store out of the sun |
| H5 | **Over-pressure.** A regulator fault or a misread gauge can push gas into a tube built for vacuum | The end plates lift off their seals and the tube can crack | A 35 kPa (5 psi) relief valve on the gas line after the second-stage regulator, which runs at 20 kPa (3 psi) so the valve stays shut in normal use; BUILD.md step 8 checks that it lifts. A needle valve and a normally closed solenoid between line and chamber, so the board admits gas only in short pulses while the pressure reads below 3 kPa. A Pirani gauge under-reads argon above about 10 Pa, so the firmware scales its reading by a fill factor for the gas (argon 2.6) and uses the capacitance gauge instead when one is fitted, whichever reads higher. Never fill above about half an atmosphere |
| H6 | **X-rays.** Electrons in the gap gain at most 2 keV | Negligible outside the tube. Photons of 2 keV or less are absorbed within a few micrometres of glass, so the 2 mm borosilicate wall stops them completely | No ionising radiation reaches the operator, and the supply is fixed at 2 kV by the module, so no higher energy is possible. Never fit a higher-voltage module to this chamber without a new safety case and a survey meter |
| H7 | **Ultraviolet.** Glows in air and argon give off UV | Mild; most is stopped by the borosilicate wall and the polycarbonate enclosure | Look through the polycarbonate, not an open end. Safety glasses |
| H8 | **Ozone and nitrogen oxides.** A glow in air makes small amounts | Irritation; tiny quantities at these powers (a few watts) | The pump exhausts the chamber gas: run its exhaust outside or into an oil-mist filter in a ventilated room. Vent the chamber to air only after the HV has been off for a minute, with the vent valve outside the cover |
| H9 | **Pump.** A mains rotary-vane pump with oil | Oil mist, hot casing, a mains appliance | Certified pump only (see *Regulation*). Exhaust vented, an oil-mist filter on the outlet. Close the pump valve before switching the pump off, so oil is not sucked back into the line. Oil changes outdoors; old oil to a hazardous-waste depot |
| H10 | **Hot ballast.** The 200 kΩ ballast turns up to 20 W into heat at 10 mA | Burns, melted plastic | Built from several resistors in series on an aluminium heatsink plate inside the HV enclosure, away from the polycarbonate. The plate stands on nylon standoffs, 50 mm from every earthed part: treat it as live and as hot. Firmware limits the current to 5 mA by default (5 W), 10 mA only by explicit setting and for at most the glow time limit |
| H11 | **Sputtered metal and hot electrodes.** A long glow sputters the cathode onto the glass and heats the electrodes | Hot parts; a darkened tube | Glow runs are limited by firmware (default 60 s). Let the chamber cool before venting and opening. Wipe the glass with a damp cloth, gloved |
| H12 | **Lead solder.** Sn63Pb37 joints on the board | Lead exposure | Solder in a ventilated area with fume extraction. Wash hands. No eating at the bench |

### HV rules (H1)
1. **Enclosure.** The tube, the anode plate, the HV lead, the ballast and the HV module sit inside one polycarbonate enclosure on an earthed aluminium base. The lid has two door interlock switches (one in the board's arm loop, one breaking the HV module's 24 V directly through the interlock relay). Opening the lid removes the module's power and releases the dump relay, which shorts the output. The isolation, gas and vent valves are all outside the enclosure, so the cover is never lifted while the tube is under vacuum: it is also the shield against an implosion (H2).
2. **Dump relay.** A normally closed HV reed relay with a 100 kΩ, 2 W, HV-rated resistor connects the module output to earth whenever it is not energised. It opens only while the system is armed, the lid is shut and the key is on. A dead board, an unplugged cable or a lost 24 V supply all leave it closed.
3. **Bleeder.** A permanent 20 MΩ string (10 resistors in series) across the output, so the HV still decays if the dump relay ever fails open. With the dividers in parallel the string is about 17 MΩ; at the estimated 0.2 µF (rule 4) the time constant is about 3-4 s, and 2 kV falls below 50 V in about 15 s. That is why the shutdown waits a full minute before a hand goes in, and why the grounding stick is still used (rule 6).
4. **Stored energy.** The module's datasheet gives a fall time of 100 ms from 1800 V to 200 V into 200 kΩ[^ahv], which suggests an output capacitance near 0.2 µF and about 0.4 J at 2 kV. This is an estimate: at bring-up, measure the decay through the 20 MΩ bleeder and the dividers alone (dump relay held open, module shut down by its SDN pin: the firmware's `decay` command), and write the measured capacitance into DESIGN.md. If it is over 1 µF, add a second dump path before running.
5. **Earth.** The chamber's grounded end plate, the enclosure base, the board ground and the module's GND (which is also its input return[^ahv]) are bonded to a single earth stud, each with its own short, heavy wire. So is the KF16 pipework, with a ring lug under a KF clamp: PTFE tape on a pipe thread is not a bond. The 24 V supply must have an earthed output or the stud goes to a mains earth through a certified earth lead.
6. **Grounding stick.** Before any hand goes inside the enclosure: HV off, lid open (which dumps it), then touch the anode with an earthed grounding stick and leave the stick hooked on the anode while working.
7. **One hand.** With the lid open, keep one hand in a pocket. Never reach into the enclosure while the 24 V is on.
8. **Never alone.** A second person in the house who knows where the 24 V switch and the E-stop are.

## Electrical design rules (H1, H10)
- **SELV input.** The board and the module run from a certified 24 V supply with SELV output. Nothing on the board is mains.
- **Interlock relay.** The module's 24 V passes through a relay held on by the arm loop: the key switch, the lid switches and the E-stop in series. The board can drop it (watchdog, firmware), but it cannot hold it on if the loop is open.
- **Shutdown pin.** The module's SDN input is on when left open[^ahv], so the board holds it low through a transistor whose gate is pulled up from 3.3 V: the module is off unless firmware actively enables it, and a reset or dead microcontroller turns it off.
- **Control voltage.** The CTRL input is pulled down, so a floating DAC means 0 V. Firmware ramps the setpoint at no more than 100 V/s and caps it at 2000 V.
- **Current limit.** A ballast of 200 kΩ in series with the anode limits the current into a breakdown and keeps the discharge from arcing. Even a dead short across the gap at 2 kV draws only 10 mA through it, the module's rated maximum[^ahv]. Firmware limits the steady current to 5 mA by default and trips above it.
- **Watchdog.** A hardware watchdog drops the interlock relay if firmware stops kicking it for 100 ms.
- **Creepage.** On the board, everything above 50 V sits in a marked HV area with at least 10 mm between HV copper and low-voltage copper, slots under the HV dividers, and conformal coating. The HV lead is silicone-insulated wire rated 10 kV or more.

## Before every session
- [ ] Door or window open; pump exhaust vented
- [ ] Safety glasses on
- [ ] Second person in the house, told what is happening
- [ ] Tube checked for chips and scratches; rods even; polycarbonate enclosure closed
- [ ] Gas cylinder strapped upright, regulator at its lowest setting, relief valve fitted
- [ ] Earth bond checked: under 1 Ω from the grounded end plate, the base, the KF16 cross and the valve stand's fittings to the earth stud
- [ ] Cover on before the pump starts, and on until the tube is vented
- [ ] Board self-test passed: dump relay closed at power-up, lid open shows the loop open, E-stop drops the interlock relay
- [ ] Grounding stick on its hook inside reach

## After every session
- HV to zero, disarm, key out, 24 V off.
- Wait one minute. Leave the cover on: the tube is still under vacuum.
- Close the gas cylinder valve, then bleed the regulator.
- Close the pump's isolation valve, then switch off the pump. Open the vent valve a crack and let the chamber rise slowly to air, with the cover still on.
- When the gauge reads atmosphere, lift the cover (the relay dumps) and touch the anode with the grounding stick before anything else.

## Regulation in Canada (general terms)
This demo uses no nuclear substance and no radioactive source, and makes no ionising radiation that leaves the glass, so the Canadian Nuclear Safety Commission's licensing does not apply. Do not change the supply to a higher voltage without a new safety case (H6). The general rules that do apply:
- **Compressed gases.** Argon (UN1006) and helium (UN1046) are class 2.2 non-flammable gases[^ar][^he], so the federal Transportation of Dangerous Goods Regulations apply when carrying cylinders: upright, strapped, cap on, outside the passenger space where possible and with a window open if not. Ask the supplier what they require for self-collection, and follow their safety data sheet.
- **Mains equipment.** Mains-powered equipment is limited to certified products: the 24 V supply, the vacuum pump and the laptop. Check for a Canadian certification mark (cUL, CSA, ETL with a C) before use; BOM.csv notes which listings did not show one. The demo's own board and the HV module run from the 24 V supply.
- **Radiation Emitting Devices Act.** Health Canada's act covers devices that give off X-rays or other radiation, including UV. This demo is a one-off built for its owner, not sold or imported, and at 2 kV its X-rays do not leave the glass (H6), so no device-specific regulation is expected to apply; it is named here because a higher-voltage chamber would change that.
- **Provincial electrical code.** Each province adopts the Canadian Electrical Code for fixed wiring and has its own rules for uncertified equipment. Keeping everything mains-powered to certified products, and the rest at 24 V SELV, keeps the build outside the parts that need an inspection; plug the pump and the supply into an ordinary earthed GFCI outlet.
- **Workplace rules.** If the demo is shown at a school or workplace, provincial occupational health and safety rules for electrical work and compressed gases apply. Bring this file and the gas suppliers' safety data sheets.

[^ahv]: [Analog Technologies, AHV24V2KV10MAW datasheet](https://www.analogtechnologies.com/document/AHV24V2KV10MAW.pdf)
[^ar]: [Linde, argon compressed gas safety data sheet](https://www.physics.purdue.edu/primelab/safety/MSDS/SDS/argon%20-%20compressed%20gas%20-%20Linde.pdf)
[^ar2]: [Matheson, argon safety data sheet](https://archpdfs.lps.org/Chemicals/ArgonGasMatheson.pdf)
[^he]: [Airgas, helium safety data sheet](https://www.airgas.com/msds/001025.pdf)
