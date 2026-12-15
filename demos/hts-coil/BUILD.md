# hts-coil: build and commissioning guide

The order to build, test and run the HTS coil demo described in `DESIGN.md`, `safety.md`, `cad/`, `pcb/coil-driver/` and `sw/`. A step starts only when the step before it has passed. Write every pass mark in a run log with the date, the readings and who checked it. A missed pass mark sends you back to fix and repeat that step, never forward.

Where a pass mark comes from `safety.md` or `DESIGN.md`, the section is named. Where it is our own judgement, it says **judgement**. Parts, prices and links are in `BOM.csv`.

---

## 0. Before anything is bought

| Gate | Pass mark | Source |
|---|---|---|
| Read | Everyone who will be at the bench has read `safety.md` | `safety.md` (top) |
| Room | The room is at least 60 m³ with a door or window that stays open, and a second person can be in the house during runs | `safety.md`, Oxygen rules 1 and 6 |
| LN2 | A supplier fills a vented dewar of 10 L or less, the dewar can stay outside the run room, and you have a way to carry it with nobody in the same closed car (or they deliver) | `safety.md`, H2, Oxygen rules 3 and 5, Regulation in Canada |
| Instruments | The oxygen monitor, face shield and cryogenic gloves arrive before the first LN2 | `safety.md`, H1, H3 |

No licence is needed: the demo has no radiation source (`safety.md`, Regulation in Canada).

**Tools and consumables.** `BOM.csv` lists the parts plus the consumables a build eats: heat-shrink, flux, hook-up wire, M3/M4/M2 hardware, TO-247 insulator kits, thermal compound, cable glands, the cell strap, the sense-lead inline fuse and a 4 AWG lug crimper. It assumes you already own a basic bench: a digital multimeter, a temperature-controlled soldering iron, a drill with 3.2, 4.5 and 2.5 mm bits and an M3 tap, a fine saw or hot-wire cutter for XPS, feeler gauges, insulated spanners, a hair dryer and a 3D printer for PETG. Signal runs (J_TAP, J_SHUNT, J_GATE, J_HALL) use twisted pairs made from the hook-up wire.

---

## 1. Print and cut the parts

**Print** (PETG, `cad/out/step/` or `cad/out/stl/` after `cad/build.sh`; drawings in `cad/out/drawings/`):

| Part | Qty | Notes |
|---|---|---|
| `former_base_ni`, `former_base_ins` | 1 each | Flange down. Tap the three M2 pilots (1.8 mm) |
| `former_cap` | 2 | One per coil |
| `clamp_ring` | 1 | NI coil only |
| `hall_plug` | 1 | |
| `locator` | 1 | |
| `foot` | 4 | 20 % infill |
| `lid_spacer` | 4 | |
| `reed_saddle` | 1 | On its side |
| `lead_saddle`, `lead_cap` | 1 each | Saddle upside down |
| `encl_base`, `encl_lid` | 1 each | The gland holes have teardrop tops: no supports |
| `cell_tray` | 1 | |

Every printed part passes the overhang check in `cad/tests/` (no face steeper than 45° without support).

**Cut** from 50 mm XPS board with a hot wire or a fine saw (drawings `xps_box`, `xps_lid`):
1. Box: a floor and four walls, 300 × 250 × 250 mm outside, glued with a PU or foam-safe adhesive. No solvent glue: it eats XPS.
2. The Hall pocket: a 30 mm hole, 25 mm deep, cut up into the floor from below, on the box's centre line. A 30 mm Forstner bit with a depth stop does it.
3. Lid: 340 × 290 mm, with the 110 × 70 × 20 mm notch under its +x edge and the 24 × 15 × 6.5 mm magnet pocket under its +y edge (the drawing places both).

**Machine** (6 mm aluminium, drawings `cooler_plate`, `diode_plate`): drill and deburr. On the ballast heatsink's flat top, drill and tap M3 (2.5 mm drill) the four holes for each of the four HS50 resistors at the `power_base` drawing's positions (58 mm pitch; each resistor's holes 39.7 × 21.4 mm apart), and deburr so each resistor sits flat. Drill the four 4.5 mm rod holes through the ballast heatsink's base between the fins, at the positions on the `power_base` drawing. **Check the heatsink's fin positions on the part you bought before drilling**: the maker publishes no fin drawing, so the CAD uses an envelope (`cad/hts_cad/catalog.py`).

**Pass mark:** the former's cap screws onto its base with the gap within 0.2 mm of 4.4 mm (NI) and 6.8 mm (INS), measured with feeler gauges at three places. **Judgement**: the tape is 4 mm wide and the polyimide 6.35 mm.

---

## 2. The board, on USB only

The board is `pcb/coil-driver/`: its fabrication files are in `pcb/coil-driver/fab/` and its own README says how they were checked. Order it assembled, or assemble it by hand.

With only USB-C plugged in (a 5 V, 3 A supply or a laptop port), J_LOOP jumpered and nothing else connected:

| Check | Pass mark | Source |
|---|---|---|
| Rails | 3.3 V ± 3 %, 12 V ± 5 %, the reference 2.500 V ± 0.2 % (the REF3325 is ± 0.15 % from the factory) | `DESIGN.md` §3; **judgement** for the bands |
| Power-up | The red (tripped) LED is on | `safety.md`, Electrical design rules |
| RESET | Clears the latch (green LED) with the setpoint at zero | same |
| TRIP button | Sets it again | same |
| Loop | Pull the J_LOOP jumper: the latch trips and will not clear until it is back | `DESIGN.md` §3.1, Arm loop |
| TRIP_REQ pull-up | Hold the ESP32 in reset (its EN button): the latch trips | `DESIGN.md` §3.3, Polarities |
| Coil window | With coil− (J_TAP) wired to board GND for the test: +15 mV across coil+ to coil− (a 1.5 V cell through 10 kΩ, with 100 Ω across the pins), then −15 mV with the cell reversed: the latch trips each time. Without the GND link the inputs float and may trip for the wrong reason | `DESIGN.md` §3.1, Coil-voltage trip (10 mV) |
| Overcurrent | With S1− (J_SHUNT) wired to board GND for the test: 80 mV across S1+ to S1− (1.5 V through 1.8 kΩ, 100 Ω across), then the same on S2 with S2− to GND: the latch trips each time. Remove the GND links afterwards | `DESIGN.md` §3.1, Overcurrent trip (72 mV) |
| Over-temperature | Warm the NTC with a hair dryer next to a thermometer: the latch trips near 80 °C | `DESIGN.md` §3.1, Heatsink temperature |

---

## 3. Firmware

With ESP-IDF v5.5.6 installed and its environment loaded (Espressif's *Get Started* guide), from `sw/firmware/`:

```sh
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash
```

`sw/README.md` (Build and flash) also names `fw`, a wrapper that does the same steps; it is optional.

Plug into the board's built-in USB port. Before flashing, check that `HTS_SIM` is **off** (`sw/README.md`, Build and flash). Then, from `sw/host/`:

```sh
python3 -m hts_host run /dev/ttyACM0
```

| Check | Pass mark | Source |
|---|---|---|
| Records | 10 per second; `vref` 2.45-2.55 V; `t_coil` near 293 K with the PT100 on J_RTD | `DESIGN.md` §4 |
| Arming refused warm | `arm` answers "coil not in liquid nitrogen" | `DESIGN.md` §4, Limits |
| Host lost | Kill the program: the board reports `host_lost` within 3 s once current is set (checked in §5) | `DESIGN.md` §4 |
| Watchdog | Covered by the QEMU and host tests (`sw/README.md`, Test); no bench check | |

---

## 4. Power baseboard

Lay out the parts as the `power` render and the `power_base` drawing show (500 × 400 mm plywood, at least 50 mm from the foam box).

1. **Cooler block.** Q1, Q2, Q3 under the 6 mm cooler plate, each on a TO-247 insulator kit (silicone pad plus shoulder washer) with a thin film of thermal compound, at 22 mm pitch. Check each tab is insulated from the plate: over 1 MΩ with a meter. The NTC goes beside Q2. The CPU cooler bolts on top through its bracket holes. The plate stands on four 25 mm M3 standoffs.
2. **Freewheel diodes.** The two DSS60-0045B on the diode plate, each on a TO-247 insulator kit (their tab is the cathode: insulate it and check over 1 MΩ), on four 20 mm standoffs, under the ballast heatsink.
3. **Ballast heatsink.** Four M4 rods up through the baseboard, each with an 8 mm aluminium tube spacer, a 20 mm penny washer on the fin tips, then the heatsink, fins down, through its drilled base, with a washer and nut on top. The four 0.05 Ω HS50 resistors on the top at 58 mm pitch, each on four M3 screws in the tapped holes with a thin film of thermal compound, wired in parallel with 4 AWG cable or bus bar (12.5 mΩ in all). The 70 °C thermostat bolts beside the last resistor.
4. **Battery side.** Measure the cell before printing its tray (the tray is sized for an EVE LF105 with 0.5 mm clearance; change `CELL` in `cad/hts_cad/catalog.py` if yours differs). The cell stands in its printed tray, strapped. The ANL fuse holder screws to the baseboard beside the cell; a short lugged 4 AWG link joins it to the cell's + terminal, and nothing else goes on that terminal (`safety.md`, H4). Then the disconnect switch and the two shunts. The cell-sense lead (J_VBAT +) gets its own 1 A inline fuse at the cell end.
5. **High-current wiring** (crimped ring lugs, never twisted; 4 AWG): cell + → fuse → disconnect → lead +; lead − → ballast → Q3 → Q1/shunt 1 and Q2/shunt 2 → star point at cell −. The diodes across lead + and lead − at the baseboard, cathodes to lead +. Schematic: `DESIGN.md` §2.
6. **Signal wiring** into the enclosure through its three glands: gate and Kelvin wires (J_GATE), shunt Kelvin pairs twisted (J_SHUNT), cell sense (J_VBAT, the one place board ground meets the power return), the NTC, the fan, and the arm loop (key in the enclosure lid, lid reed, ballast thermostat, in series on J_LOOP).

**Connect the cell last, disconnect it first.** Terminal covers on.

| Check | Pass mark | Source |
|---|---|---|
| Fuse | The first thing after the cell's + terminal, by the shortest link; nothing else on that terminal | `safety.md`, H4 |
| Lugs | Each crimp holds a firm hand pull; no bare copper past the lug | **judgement** |
| Diode polarity | With the cell off: meter diode test reads about 0.2-0.4 V from lead − to lead +, open the other way | `DESIGN.md` §2 |
| Thermostat | Closed cold; open with the heatsink warmed past 70 °C (a hair dryer); the latch trips | `DESIGN.md` §2, Ballast heat |

---

## 5. Dummy-load run (no coil, no LN2)

This proves the current loop, the sharing, the trips under load and the E-stop with nothing precious connected.

- **Dummy load.** Bolt lead + and lead − to a short copper bar. Take all three tap wires (coil +, coil −, centre tap) to one bolt on the bar, so the taps read zero. Plug a **20 Ω resistor in place of the PT100** on J_RTD, wired 4-wire: FORCE+ and RTDIN+ together on one end of the resistor, RTDIN− and FORCE− together on the other. The board reads about 75 K, as if in LN2. Tie the resistor's plug to the copper bar with a red tag, so it cannot stay in when a coil goes on.
- **Decided:** the fake-cold resistor is the only way to arm with no LN2, and it is used only with the dummy bar. With a coil, the PT100 is the real check that the coil is in the liquid.

| Check | How | Pass mark | Source |
|---|---|---|---|
| Arm | Press RESET, then `arm` | ARMED, green LED | `DESIGN.md` §4 |
| Ramp and share | `ramp 20 5`, `ramp 60 5`, hold 2 min | Each channel within 1 A of half the total; total within 1 A of the setpoint | `DESIGN.md` §4 (trip at 5 A) and **judgement** |
| Heat | Hold 60 A for 15 min with the fan on | Transistor-plate NTC under 70 °C; ballast heatsink settles about 16 K over the room | `DESIGN.md` §2, Ballast heat |
| Top current | Straight after the heat test (transistors warm): `ramp 90 10`, hold 10 s, `ramp 0 10` | 90 A ± 1 A with no `track` trip. If it trips on `track`, write down the highest current reached: that is your circuit's reach when hot, and the Ic staircase can't measure above it. Check every lug for heat with the back of a finger after `ramp 0`, and fix any joint that is warm | `DESIGN.md` §2, Reach |
| Trip under load | At 40 A: `trip` | Current reads zero by the next record (0.1 s) and the record names the trip; the freewheel diodes carry the decay, so nothing sparks and the coil voltage shows no spike | `safety.md`, Electrical design rules |
| E-stop under load | At 40 A: open the disconnect switch | Current to zero; the board trips on `track` (current 5 A off the setpoint for 300 ms) | `safety.md`, Hand switch |
| Lid | At 20 A: lift the lid off the reed saddle | Latch trips, `loop_open` | `DESIGN.md` §6, Lid interlock |
| Host lost | At 20 A: kill the host program | `host_lost` within 3 s | `DESIGN.md` §4 |

Then take out the 20 Ω resistor and refit the PT100.

---

## 6. Wind the coils

Work clean and dry; no oil or grease near the coils (`safety.md`, H8). Handle the tape by its edges, superconducting side out as the maker marks it, and never bend it tighter than the maker's minimum radius (the hub is 15 mm).

1. **NI coil.** Start the tape through the slot by the hub, solder the start to its current lead (Sn63Pb37, flux, the lead pre-tinned, over 30 mm of tape). Wind 50 turns at about 20 N of tension (a 2 kg weight on a pulley, **judgement** for the rig). At turn 25 solder a thin tap wire to the outer face of the tape and lead it out of the centre-tap slot. Finish through the finish slot and solder the second lead. Fit the cap (3 × M2 nylon). Measure the wound coil's outer diameter, set `COILS["ni"]["r_out"]` in `cad/hts_cad/custom.py` to half of it, rebuild (`cad/build.sh`) and only then print `clamp_ring`. Fit it round the outer turn, with the heater in the split.
2. **INS coil.** The same, with the 6.35 mm polyimide tape co-wound from a second spool so every turn is separated. The heater is held on the outer turn with polyimide tape.
3. **Heater.** The 10 Ω resistor along the outer turn at the mid-plane, glued with cryogenic epoxy (Stycast), in the cap's heater notch.
4. **PT100** glued to the outside of the flange with the same epoxy. Twisted pairs for the taps and the PT100.

| Check | Pass mark | Source |
|---|---|---|
| Turn count | 50 turns, the tap on 25 | `DESIGN.md` §1 |
| Outer radius | NI 20.0-21.75 mm, INS about 25 mm; the clamp ring printed for the measured NI radius | `DESIGN.md` §1 and §6 |
| Warm resistance | Coil + to coil −: a fraction of an ohm, steady (it is the copper and silver of the tape); tap to each end about half of it | **judgement** |
| Heater | 10 Ω ± 5 %, and over 1 MΩ to the coil for the INS coil | **judgement** |
| INS winding | Turn-to-turn insulation cannot be measured once wound (the turns are in series), so watch the polyimide feed on every turn while winding: no gap, no fold | **judgement** |

---

## 7. First cold run

**NI coil first.** **Decided:** its turns share current if the detection fails, so it is the safer coil to prove the system on.

Go through `safety.md`, *Before every session*, item by item. Then:

1. Box on its feet in the spill tray, locator in, the coil on the locator, the Hall plug in its pocket, leads up through the lead saddle, cap screwed down. Lid on its spacers, reed and magnet aligned.
2. Pour LN2 slowly to about 50 mm over the coil. Wait for the boiling to settle, then 10 minutes more (`DESIGN.md` §6, Hall sensor).
3. Run the host program and check `t_coil` reads 77 ± 2 K.
4. RESET, `arm`, `ramp 10 2`. Hold.
5. **NI order** (`sw/README.md`, Run): `step 15` from the hold at 10 A; in a second terminal `python3 -m hts_host report run-*.jsonl` for τ; back in `run`, `cal tau τ`, `stop` (`cal` runs only from zero current), then `cal`.

| Check | Pass mark | Source |
|---|---|---|
| L | 123 µH ± 10 % | `DESIGN.md` §1; **judgement** for the band |
| k | 1.89 ± 0.1 (NI), 1.81 ± 0.1 (INS) | `DESIGN.md` §1 |
| Field per amp at the Hall | 0.227-0.240 mT/A (NI), about 0.241 (INS), from the zero-current-corrected reading | `DESIGN.md` §1 |
| τ (NI) | 0.016-0.16 s | `DESIGN.md` §1, NI charging delay |

Stop at 10 A on the first day. Check the bench heatsink, the frost on the box and the oxygen monitor before going higher.

---

## 8. The measurements

| Measurement | Command | What it shows |
|---|---|---|
| Ic and n | `staircase 2 90`: it stops itself at 1.5 × the criterion | The V-I curve. Expect 60-120 A, but the circuit reaches only about 82-104 A (90 A cap; your reach from §5, Top current). A coil above the reach ends in a `track` trip and `report` says Ic is above the last step. Above 80 A keep holds short and let the transistors cool between runs (`DESIGN.md` §2, Reach and Ballast heat) |
| NI charging delay | `step 15` from 10 A, at two winding states if you rewind | τ, and how winding tension sets it |
| Field | `ramp`, then read `b_mt` in the records | mT per amp against `python3 -m hts_host coil` |
| Quench, INS coil | Hold at 50 % of its measured Ic: `heater 200`, then longer pulses | Detection time; the firmware trips at 2 mV for 10 ms |
| Quench, NI coil | The same | Current bypasses the hot spot through the turns; the field sags and recovers |

After each quench test, run the staircase again. **Pass mark:** Ic within 5 % of the first measurement (**judgement**). If it falls, the coil was damaged: stop quench tests on it.

`python3 -m hts_host report run-*.jsonl` prints Ic, n, τ, L and k; `export` writes CSVs for a plot.

---

## 9. After every session

`safety.md`, *After every session*: switch off, cell off, USB out, the LN2 boils off in the open box in a ventilated place, coil dried before storage.

---

## 10. Cost

`BOM.csv` lists every part with its supplier, link and price in CAD. Nothing is bought by this project: the list is handed over for the person to order.
