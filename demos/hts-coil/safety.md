# hts-coil: safety case

This was written before any hardware. Read it all before buying a part, and again before every session.

## What the demo is

Two small pancake coils wound from 4 mm REBCO superconducting tape sit in an open foam box of liquid nitrogen (LN2, 77 K).
- **Power.** One 3.2 V lithium iron phosphate (LiFePO4) cell drives up to 90 A through a coil, by way of a fuse, a hand switch and a ballast resistor. A board controls the current with two transistors and watches for a quench.
- **No hazards from the other demos.** There is no high voltage, no vacuum, no radioactive source and no ionising radiation.

## Hazards and controls

| # | Hazard | How bad | Controls |
|---|---|---|---|
| H1 | **Asphyxiation.** LN2 boils off as nitrogen gas, which has no smell and no warning sign | Can kill. 1 L of LN2 becomes 696 L of gas[^ubco], and below 19.5 % oxygen the air is unsafe, with no human sense to warn you[^guelph] | See *Oxygen rules* below: a room-size limit, an open door, an oxygen alarm, never a closed car |
| H2 | **Pressure burst.** LN2 in any closed vessel | Can kill (a sealed container bursts) | Open foam box with a loose lid that is never fastened. Only a vented dewar[^cornell]. No caps, tape or clamps on anything holding LN2 |
| H3 | **Cold burns.** Splashes, or touching cold metal | Serious burns to skin and eyes | Face shield or goggles, loose cryogenic gloves, long sleeves, closed shoes, trousers over the shoe tops. Pour slowly into a foam box standing in a tray. Handle the coil only with tongs or by its warm lead ends |
| H4 | **Battery short circuit.** A 100 Ah cell can drive thousands of amps into a short | Fire, burns, metal splatter | A 125 A fuse in its holder on the baseboard beside the cell, joined to the cell's + terminal by the shortest lugged link, with nothing else on that terminal. Terminal covers. Insulated tools. No rings or watches. Connect the cell last and disconnect it first. Cables sized for 125 A |
| H5 | **Hot parts.** The ballast and transistors turn up to about 300 W into heat (the whole cell output at 90 A) | Burns, melted plastic | Both on aluminium heatsinks in the cooler fan's air flow. An 80 °C sensor on the transistor plate and a 70 °C thermostat on the ballast heatsink each latch the current off. Heatsinks are kept off the foam box and away from paper |
| H6 | **Battery fire.** Cell abuse or overcharging | Fire | LiFePO4 chemistry. Charged with its own charger, unplugged during runs, never left charging unattended. The cell sits in a metal tray on a non-flammable surface |
| H7 | **Quench energy and runaway current.** A coil stores up to about 0.5 J at 90 A. If the series switch and the control transistors all fail short, about 175 A flows and nothing on the board can stop it | The quench damages the coil, not the person. The runaway heats the ballast and cables fast (about 380 W in the ballast) | A freewheel diode across each coil. A hardware trip (see below). The hand switch is the only stop after a double transistor fault, and the 125 A fuse takes minutes at 175 A, so **the operator stays at the bench, within reach of the hand switch, whenever the cell is connected** |
| H8 | **Oxygen enrichment.** Air condenses onto very cold surfaces, and the liquid that drips off is rich in oxygen, which feeds fires. An open bath also gets richer in oxygen as it stands | Fire with oil, grease or organics (the box, the printed parts) | The copper leads leave the bath through the lid notch, so they are cold metal above the liquid by design: keep flames, soldering irons and sparking contacts away from the notch, and wipe off drips. No oil or grease near the bath. Don't top up a bath that has stood for hours: let it boil off and start with fresh LN2. Let the leads warm and dry before handling them. Leave the box to boil dry outdoors or in a ventilated room |
| H9 | **Magnetic field.** About 0.16 T at the coil centre at 90 A, a little under the surface of a small neodymium magnet (and 15-80 times a fridge magnet's). It falls fast outside: about 1 mT at 10 cm | Small. It pulls steel tools and can wipe magnetic-stripe cards close to the coil | Keep steel tools off the box. Keep pacemakers and implanted devices 0.5 m away, and cards and watches off the bench |
| H10 | **Lead solder.** Sn63Pb37 joints | Lead exposure | Solder in a ventilated area with fume extraction. Wash hands. No eating at the bench |

### Oxygen rules (H1)
In a closed, fully mixed room of volume $V$, $x$ litres of LN2 boiled off bring the oxygen fraction to about
$$20.9\,\% \times \left(1 - \frac{0.696\,x}{V}\right).$$
That reaches 19.5 % at $x \approx 0.096\,V$ (with $V$ in m³).

| Room (m³) | Most LN2 that may boil off in a closed room (L) |
|---|---|
| 30 (a small bedroom) | 2.9 |
| 60 (a one-car garage) | 5.8 |
| 100 | 9.6 |

The rules:
1. **Where to run.** Run in a garage or room of at least 60 m³ with a door or window open. A whole session uses about 3-5 L.
2. **Oxygen alarm.** Run a battery oxygen monitor low in the room (see rule 4), set to alarm at 19.5 %. If it alarms, leave and ventilate.
3. **Dewar size.** Keep the supply dewar outdoors or in a ventilated garage and bring into the room only the session's 3-5 L. A full 10 L dewar indoors needs a room of at least 105 m³.
4. **Low points.** Cold nitrogen is denser than room air and pools near the floor, so the oxygen there falls first. The alarm sits low (below bench height if you can), and nobody sleeps or keeps pets in a low room or basement next to the run.
5. **Transport.** Never carry LN2 inside a car with people in it. Use an open truck bed or a trailer, with the dewar strapped upright, or let the supplier deliver.
6. **Not alone.** Never work alone: a second person stays in the house and knows what is happening.

## Electrical design rules (H4, H5, H7)
- **Battery side.** The high-current loop is all under 3.65 V DC (one LiFePO4 cell), so there is no shock hazard. The hazard is current, so every high-current connection is bolted with a ring lug and crimped, never twisted.
- **Ballast.** A fixed 12.5 mΩ ballast is in series with the coil. With every transistor shorted it still holds the current near 175 A, well below a short at the cell. The fuse protects the wiring against a short on the cell side; it is too slow to stop a transistor fault (H7).
- **Series switch.** A separate transistor in series is held on only while the safety latch is set. If a control transistor fails short, the latch still breaks the circuit. Every trip acts through this one transistor, so if it also fails short only the hand switch stops the current (H7).
- **The hardware latch.** It powers up tripped, and only the board's RESET button clears it, and only while the setpoint is zero. Firmware can trip the latch but cannot clear it. Any one of these trips it:
  - coil voltage over 10 mV (a quench);
  - either channel over 48 A (firmware trips first at 46.5 A per channel and never sets more than 90 A in total);
  - heatsink over 80 °C;
  - the firmware watchdog missed for 50 ms;
  - the arm loop opened (the arm key, the box-lid reed sensor, or the 70 °C thermostat on the ballast heatsink);
  - a firmware trip request.
- **Firmware checks, inside the hardware ones.** Firmware asks for a trip earlier on its own limits (DESIGN.md §4): a quench voltage over 2 mV for 10 ms, heatsink over 70 °C, the coil warming above 85 K, a low cell, a bad reference, the precision ADCs going quiet, the series switch reading off, the host link silent for 3 s, or the current DAC failing five writes in a row. The trip request line has a pull-up, so a reset or unpowered microcontroller also trips.
- **Freewheel diode.** A Schottky diode bolted across each coil's warm terminals carries the coil current when the circuit opens. The coil then discharges in about 20-30 ms at about 0.4 V (longer at higher current), so a broken circuit never makes a voltage spike.
- **Hand switch.** A battery-disconnect switch within reach of the operator is the emergency stop. The diode makes opening it under load safe.
- **Heater.** The quench heater (a 10 Ω resistor on the coil) runs from the 5 V USB rail, at 2.5 W at most. A resettable fuse protects it, and firmware limits each pulse to 2 s.

## Before every session
- [ ] Door or window open, oxygen monitor on and reading about 20.9 %
- [ ] Face shield, cryogenic gloves, long sleeves, closed shoes
- [ ] Second person in the house, told what is happening
- [ ] Fuse in its holder beside the cell, terminal covers on, hand switch off
- [ ] Supply dewar outside the room; only the session's LN2 inside
- [ ] Foam box in its tray, lid loose, nothing fastened
- [ ] Board self-test passed: the latch tripped at power-up, the RESET button clears it, and pressing TRIP sets it again
- [ ] Fan running, heatsink temperature showing

## After every session
- Hand switch off. Disconnect the cell. Unplug the USB.
- Leave the LN2 to boil off in the open box, in a ventilated place, lid loose. Never pour it down a drain or into a sink.
- Wait until the coil has warmed to room temperature before touching it bare-handed. Frost turns to water on it, so dry it before storage.

## Regulation in Canada (general terms)
This demo uses no nuclear substance, no radioactive source and no X-ray or radiation-emitting device, so the Canadian Nuclear Safety Commission's licensing does not apply to it. The general rules that do apply:
- **Buying and carrying LN2.** Follow the supplier's rules, including their safety data sheet. Liquid nitrogen is a dangerous good for transport (UN1977, class 2.2), so the federal Transportation of Dangerous Goods Regulations apply when you carry it yourself: an approved, vented dewar, strapped upright, outside the passenger space. Ask the supplier what they require for self-collection.
- **Mains equipment.** Mains-powered equipment is limited to certified products: the USB charger, the cell charger and the laptop. Check for a Canadian certification mark (cUL, CSA, ETL with a C) on the cell charger and the USB power supply before use; BOM.csv notes which listings did not show one. The demo's own boards are low-voltage.
- **Workplace rules.** If the demo is ever shown at a school or workplace, provincial occupational health and safety rules for cryogens and oxygen-deficient atmospheres apply. Bring this file and the supplier's safety data sheet.

[^ubco]: [UBC Okanagan, C6 Handling cryogenic materials](https://operations.ok.ubc.ca/wp-content/uploads/sites/200/2025/04/C6-Handling-Cryogenic-Materials.pdf)
[^guelph]: [University of Guelph, liquid nitrogen SOP](https://www.uoguelph.ca/aac/sites/default/files/public/AAC%20Liquid%20Nitrogen%20SOP%20AODA_1.pdf)
[^cornell]: [Cornell EHS, liquid nitrogen](https://ehs.cornell.edu/book/export/html/1459)
