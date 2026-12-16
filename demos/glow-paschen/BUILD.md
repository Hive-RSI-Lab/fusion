# glow-paschen: build and bring-up

A step starts only when the step before it has passed. Each pass mark cites `safety.md` or `DESIGN.md`, or is marked **judgement** where neither sets a number. Read `safety.md` in full before step 0.

The order keeps high voltage out of the picture as long as possible: the vacuum is proved with no HV module fitted, the HV chain is proved into a dummy load with no chamber on it, and the first discharge is in air, the gas the gauge reads truly.

---

## 0. Before anything is bought

| Gate | Pass mark | Source |
|---|---|---|
| `safety.md` read in full by whoever will run it | Signed and dated on a printed copy kept with the rig | `safety.md` |
| A room with a door or window to open, not a basement, with a bench that takes a strapped cylinder | All three yes | `safety.md`, H3, H4 |
| A second person in the house during sessions | Yes | `safety.md`, *HV rules* 8 |
| Mains parts certified: the 24 V supply and the pump carry a Canadian mark (cUL, CSA, ETL with a C) | Checked on the listing and again on the label when it arrives | `safety.md`, *Regulation* |
| Gas: argon and helium bought only after the air sweep (step 7) has passed | The air run comes first | **judgement** |

---

## 1. Print, cut and machine the parts

`cad/` builds every part (`cad/README.md`). The printed parts are PETG, 3 perimeters, 30 % infill.

| Part | Qty | Notes |
|---|---|---|
| Base plate, 3 mm aluminium, 600 × 350 mm | 1 | Holes from the CAD drawing; earth stud near the board end. Deburr every edge |
| Polycarbonate cover, 3 mm sheet, 600 × 350 × 250 mm | 1 | Five panels, joined at the edges (solvent cement or printed corner brackets) |
| Printed rim | per CAD | Holds the cover on the base; the two cable glands and the hose slot are in it. 20 M4 × 10 screws with nuts hold it to the base |
| End plates, 6061, 100 × 100 × 12 mm | 2 | Faces flat, no scratch across the gasket ring. Grounded plate: 1/4 NPT through, 12 mm below centre; M6 in the centre from the inside, **blind** (drill 9.5 mm deep, 8 mm of thread: do not break through). Anode plate: a plain 6.5 mm hole in the centre. Both: an M4 tapped hole in the front edge for the lug. Hole tables are on the drawings |
| Electrode discs, aluminium, 40 mm × 8 mm | 2 | Edges rounded to 2 mm radius, faces polished, M6 in the centre of the back, drilled 6.5 mm deep and finished with a bottoming tap; nothing shows on the face (`DESIGN.md` §2) |
| Gaskets, 3 mm silicone, 60 mm OD × 44 mm ID | 2 + spares | Cut with a sharp knife against the 1:1 template (`cad/out/templates/`). Not 40 mm: that would cover the edge of the gas port; no nicks on the inner edge |
| Glass tube, 50-51 mm OD, about 2 mm wall, 300 mm | 1 | Ends cut square, ground flat, then fire-polished (the supplier or a glass shop does this): a raw cut edge starts cracks. The polish must leave the ends flat: lay each on a flat plate, no 0.1 mm feeler goes under. Inspect: no chips, no scratches |
| Stem sleeves, 8 mm borosilicate tube | 2 + 2 spacers | Cathode 135 mm, anode 128.4 mm; spacers 5 mm and 10 mm. Ends square, flat and fire-polished. A PTFE tube, 8 mm OD and 6 mm ID, is a fair swap if glass keeps cracking |
| Tube cradles, KF16 bracket, valve stand, hose clamp, control box, gauge blocks 5/10/20 mm, standoffs | per CAD | PETG. The control box takes the key switch and E-stop |
| Ballast heatsink plate, 6 mm aluminium, 150 × 100 mm | 1 | Four standoff holes and 16 × M3 tapped holes for the resistors, from the hole table on its drawing; check the pitch against the resistor you bought first. Thermal paste under each. It stands on 50 mm **nylon** standoffs with nylon screws and counts as live: no steel screw through it into the base |

**Pass mark:** the assembly in `cad/` matches what is on the bench: the anode end plate at least 50 mm from the cover and from any grounded part other than the tube, the ballast plate at least 50 mm from the polycarbonate and from every earthed part, the base under it included (`DESIGN.md` §7). Measure with a ruler.

**Drilling from the drawings.** Each drilled part's drawing (`cad/out/drawings/`) has a table of hole centres from a stated corner, and `cad/out/templates/` has the same face at 1:1 on A4 sheets. Print at 100 %, measure the 50 mm bar, tape the sheet to the stock, centre-punch through it, then check two far holes against the table before drilling.

**Screws.** Rim M4 × 10 with nuts (20). Cradles, KF16 bracket and hose clamp M4 × 16 with nuts (8). D4NS and reed post M4 × 10 to M4 × 20 to suit the switch (4). Board, module and perfboard standoffs M3 × 16 with nuts (12). Resistors M3 × 8 into the plate (16). Key and magnet brackets on the cover M3 × 12 with nuts (4). Control box lid M3 × 10 (4). Ballast plate M4 nylon (8).

---

## 2. The board on USB only

The board comes from the fab assembled except for the through-hole connectors (`pcb/glow-ctl/`). Solder those, wash off the flux, then check with no 24 V, no module and nothing on the HV entries.

| Check | Pass mark | Source |
|---|---|---|
| Short check: 24 V input, 5 V and 3.3 V to GND | Each above 100 Ω with a meter | **judgement** |
| Bench supply at 24 V, current limit 200 mA | Draws under 100 mA idle; 5 V and 3.3 V within 3 % | **judgement** |
| Reverse the 24 V leads for one second | Nothing happens, draws nothing | `DESIGN.md` §4 |
| Dump relay coil (J_DUMP) with no VPS | No voltage across J_DUMP: the dump stays closed | `safety.md`, *HV rules* 2 |
| SDN at J_HVM at power-up and with the ESP held in reset | Under 0.8 V | `DESIGN.md` §4.1, *Module shutdown* |
| CTRL at J_HVM at power-up | 0 V | `DESIGN.md` §4.1, *Voltage setpoint* |
| Each HV divider: apply 100.0 V from a bench supply through a 1 MΩ resistor to J_HV_OUT, then J_HV_AN | The bottom node reads 100 V / 2001 within 1 %; the ratio goes into config with `set` | `DESIGN.md` §3, *HV dividers* |
| Creepage across the HV area | At least 10 mm from HV copper to any low-voltage copper, measured with calipers; coating applied after the divider check | `safety.md`, *Electrical design rules* |

---

## 3. Firmware

Install ESP-IDF v5.5.6, then from `sw/firmware/`:

```
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash
```

Check that "Run against the plant model" (`GLOW_SIM`) is off in menuconfig: with it on, no pin is driven (`sw/README.md`). Check the pin map in `sw/firmware/main/hal_pins.h` against `DESIGN.md` §4.3 before the first power-up.

The host software needs Python 3.10 or newer and `pyserial`. Before touching hardware, run the whole sweep against the sim (`sw/README.md`):

```
make -C sw/sim
cd sw/host
python3 -m glow_host sweep "exec:../sim/build-host/glow_sim --speed 4" --gas air --gap 20 --from 20 --to 3000 --points 15 --shots 5 --log sim.jsonl
python3 -m glow_host report sim.jsonl
```

The sim's plant follows the textbook formula with Chen's A and B, whose minimum for air is about 207 V, not the 327 V measured; the report shows that gap (`sw/README.md`). A slower `--speed` helps on a busy computer: the board trips `host_lost` after 3 s of its own time without a command.

Then on the board, with nothing connected but 24 V and USB:

| Check | Pass mark | Source |
|---|---|---|
| `{"cmd":"status"}` | State SAFE, the watchdog bit high | `DESIGN.md` §5, *States* |
| `arm` with the loop open | Refused, `err` names the loop | `DESIGN.md` §5, *Arming* |
| Loop closed (key, lid reed, E-stop wired to J_LOOP), `arm` | The relay clicks, the lamp on J_LAMP lights, VPS reads 24 V, the dump coil is energised | `DESIGN.md` §4.1 |
| Press the E-stop while armed | The relay drops at once; state TRIP | `safety.md`, *Electrical design rules* |
| Open the lid (the D4NS on J_LIDB) while armed | VPS goes to zero even with the loop jumpered closed | `safety.md`, *HV rules* 1 |
| Stop the host for 3 s while armed | Trip `host_lost` | `DESIGN.md` §5, *Limits* |
| Unplug the Pirani | Trip `gauge` | `DESIGN.md` §5, *Limits* |
| Hold the ESP in reset while armed | The relay drops within 100 ms (watchdog) | `safety.md`, *Watchdog* |

---

## 4. The vacuum, with no HV module fitted

Assemble the tube stack (`DESIGN.md` §2): gasket, tube, gasket between the plates, the four nylon rods hand-tight then a quarter turn each, the same on all four. Glass touches only the gaskets. Discs on their stems, the gap set to 20 mm by the spacer stack (none on the anode stem for 20 mm), then checked with the 20 mm gauge block.

Build the two stems first:

1. **Cathode.** File a small flat along the last 10 mm of thread at each end, so air trapped in the blind holes can get out. Screw the stem into the grounded plate's blind hole until it stops, back off a quarter turn, and lock it with the nut on the inside. Slide on the 135 mm sleeve, then screw on the disc.
2. **Anode.** File the same flat on the disc end only. Screw the disc on until the stem stops, slide on the 128.4 mm sleeve, the spacers for the gap and the inside washer, and push the stem through the plate. Outside: a smear of vacuum grease on the thread, the M6 bonded (Dowty) washer, the nut. The bonded washer seals the plate; the grease seals the thread, which the washer alone does not.
3. **Torque.** The glass sleeves carry the clamp load, so both discs and the anode's outside nut go **finger-tight plus 1/8 turn**, no more. If a sleeve cracks, swap it for PTFE tube of the same size. The bonded washer seals at that load; if step 4 finds a leak there, re-grease it, do not tighten it.
4. **The gap is set only by the spacers.** The outside nut holds the stack; turning it does not adjust the gap. If the gauge block does not fit, change a spacer.

Then the valve stand, on the bench outside the cover: the KF16 bellows hose from the cross under the cover, out through the rim's slot, to the second cross on the stand. Isolation valve and pump hose on one arm, solenoid and gas needle valve on the second, the **vent needle valve with its inlet filter** on the third. Tie the hose down in its clamp just inside the slot (two cable ties), and pull it from outside: the cross must not move. Leave at least the hose maker's minimum bend radius. The solenoid's lead goes out through a rim gland.

**The cover goes on before the pump starts and never comes off while the tube is under vacuum.** Isolation, gas and vent valves are all outside it. To open: vent first (step 9), then lift. If a valve cannot be reached with the cover on, stop and fix the layout.

| Check | Pass mark | Source |
|---|---|---|
| Cover on, safety glasses on, vent valve shut. Pump down with the isolation valve (on the stand) open | Base pressure under 5 Pa within 10 min | `DESIGN.md` §1, *Coverage* (the sweep starts at a few pascals) |
| Close the isolation valve, the cover still on; the host logs the rise for 2 min | Under 1 Pa/min | **judgement** (a 15-point sweep then drifts under 1 % per point) |
| `fill` to 100 Pa in air, from the host | Stops at 100 Pa ± 10 %; never above 3 kPa | `DESIGN.md` §5, *fill* |
| Close the isolation valve, open the vent valve a crack, the cover on | The gauge climbs to atmosphere over about a minute; only then does the cover come off | `safety.md`, H2 |

A rise above 1 Pa/min: leak-check the joints on the stand with a squirt of isopropyl alcohol (the gauge jumps when it reaches the leak; HV module not fitted, no flame near). For the joints under the cover, vent, lift the cover, remake the suspect joint, cover back on, pump again: do not lift the cover to spray. The usual suspects are the NPT threads, the gaskets and the anode stem's bonded washer.

---

## 5. The HV chain into a dummy load

Fit the module, the bleeder and the dump relay. Connect the ballast's far end to earth through a **dummy load** in place of the chamber: 408 kΩ, eight of the ballast's 51 kΩ 10 W parts in series (at 2 kV through the 204 kΩ ballast each sees about 167 V and 0.55 W; even with the ballast shorted, 250 V and 1.2 W), on a second heatsink plate or a scrap aluminium bar. The chamber is not connected.

| Check | Pass mark | Source |
|---|---|---|
| Earth bond, meter on the stud: the base, the grounded end plate, the KF16 cross under the cover, then every fitting on the valve stand (second cross, isolation valve, solenoid body, both needle valves) | Under 1 Ω each. The cross is earthed by the ring lug under its KF clamp, not through the taped NPT thread; the stand is earthed through the bellows hose and its clamps. A fitting behind a taped thread that reads open gets its own earth wire | `safety.md`, *HV rules* 5 |
| The ballast plate to the stud | Open circuit: the plate is live in use and must not touch earth | `DESIGN.md` §3 |
| `decay` at 500 V, then at 1000 V | The host fits τ and C. **C under 1 µF**, else add a second dump path before going on. Write the value into `DESIGN.md` §3 | `safety.md`, *HV rules* 4 |
| Ramp to 1000 V into the dummy load | OUT reads 1000 V ± 2 %; ANODE reads 1000 × 408/(408 + 204) = 667 V ± 2 % | `DESIGN.md` §3 |
| Disarm from 1000 V | OUT under 50 V within 300 ms (the firmware's dump test passes) | `DESIGN.md` §5, *Limits* |
| Open the lid at 1000 V | The module loses 24 V, the dump closes, OUT under 50 V within 300 ms | `safety.md`, *HV rules* 1, 2 |
| Ramp to 2000 V | Reaches the cap; no `track` trip; the ballast plate under 40 °C after 60 s (3.3 mA through 612 kΩ is 2.2 W in the ballast) | `DESIGN.md` §5; **judgement** for the temperature |
| Meter on the anode after every disarm, with the grounding stick hooked on | Under 10 V | `safety.md`, *HV rules* 6 |

---

## 6. First discharge, in air

HV off, lid open, grounding stick on (`safety.md`, *HV rules* 6). Remove the dummy load; connect the HV lead to the anode plate's lug. Gap 20 mm. Pump to base, then `fill` to 300 Pa (air, right of the minimum: about 530 V expected, `DESIGN.md` §1).

| Check | Pass mark | Source |
|---|---|---|
| One `shot` at 50 V/s | Breaks down between 300 and 900 V; the photodiode and the current both see it; CTRL back to 0 within one ADC sample of detection | `DESIGN.md` §1 table, **judgement** for the band (the simple model is off near the minimum) |
| `series` of 5 | Spread under 10 % of the mean | **judgement** |
| `glow` at 2 mA for 30 s | Holds 2 mA ± 10 %; a sustaining voltage of a few hundred volts; the cathode dark space, negative glow and positive column are visible | `DESIGN.md` §1, *Glow region* |

---

## 7. The air sweep

From `sw/host/`:

```
python3 -m glow_host sweep /dev/ttyACM0 --gas air --gap 20 --from 20 --to 3000 --points 15 --shots 5 --log air-20mm.jsonl
python3 -m glow_host report air-20mm.jsonl
python3 -m glow_host plot air-20mm.jsonl
```

Then reset the gap to 10 mm and run it again: `safety.md`, *After every session*, first (HV off, vented with the cover on, cover off, stick on the anode). Undo the four tie-rod nuts at the anode end and draw the anode plate off with its stem; take off the outside nut, put the 10 mm spacer on behind the sleeve, and rebuild as in step 4 with fresh grease.

**Pass mark:** the measured minimum within 30 % of 327 V and its $pd$ within a factor of 2 of 0.567 Torr·cm (Chen's table, `DESIGN.md` §1); the two gaps' curves overlap when plotted against $pd$ (Paschen's similarity law). **Judgement** for both tolerances: the electrodes' surface and the gauge's 10 % set them.

---

## 8. Argon and helium

Only now buy and fit the cylinder (step 0), strapped upright, the cylinder regulator at its lowest setting and the 0-15 psi regulator after it backed right off.

| Check | Pass mark | Source |
|---|---|---|
| Relief valve: needle valve shut, raise the 0-15 psi regulator slowly while watching its outlet gauge | Lifts at 35 kPa ± 10 %; then set that regulator to 20 kPa (3 psi) | `safety.md`, H5 |
| Leak check of the cylinder side with soapy water, the 0-15 psi regulator at 20 kPa | No bubbles | **judgement** |


1. Flush three times: `fill` to 1 kPa, pump out (`DESIGN.md` §2, *Pressure sweep*).
2. Sweep with `--gas ar` or `--gas he`, both gaps.
3. The report marks points above 10 Pa as `pirani_uncorrected` (`DESIGN.md` §2, *Pirani gauge*): the curve's shape and the minimum's voltage are good, the minimum's $pd$ is not. With the capacitance gauge fitted on J_GAUGE2 (the upgrade row in `BOM.csv`) every point is true.

**Pass mark:** the measured minimum voltage within 30 % of 137 V (argon) and 156 V (helium) (**judgement**, as in step 7).

---

## 9. After every session

`safety.md`, *After every session*: HV to zero, disarm, key out, 24 V off; wait a minute; cylinder valve closed and both regulators bled; isolation valve closed before the pump is switched off; vent slowly with the vent valve, **the cover still on**. Only when the gauge reads atmosphere: lift the cover, grounding stick on the anode.

---

## 10. Cost

`BOM.csv` lists every part with its supplier, link and price in CAD. Nothing is bought by this project: the list is handed over for the person to order.
