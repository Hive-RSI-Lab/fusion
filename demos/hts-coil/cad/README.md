# hts-coil CAD

Parametric build123d models of the hts-coil demo: the foam cryostat, the two coil formers, the sensor and lead fittings, the lid interlock, the power baseboard with its heatsinks, and the board enclosure. Bought parts are modelled to catalogue dimensions. Every custom part has a dimensioned drawing, a material and a quantity. Read `../safety.md` first. The design these follow is `../DESIGN.md` §6.

## Build

```
./build.sh            # everything: STEP, STL, drawings, renders, then the tests
./build.sh --quick    # STEP/STL only, then the tests
```

It needs build123d, matplotlib and pytest. In the lab these come from the `mech` module (`~/modules/mech/bin/mech python`). Elsewhere, set `MECH` to any command that runs a Python with those packages, e.g. `MECH=python3 ./build.sh`.

Output in `out/`:

| path | what |
|---|---|
| `step/<part>.step` | each custom part in its own frame |
| `step/assembly_ni.step` | the whole bench with the NI coil in the box |
| `stl/<part>.stl` | each custom part (printed parts at 0.05 mm tolerance) |
| `drawings/<part>.pdf` | a dimensioned drawing per custom part: 3 views and an iso, key dimensions, material, quantity, notes |
| `renders/*.png` | `iso`, `front`, `side`, `top`, `coil_ni`, `coil_ins`, `power` |
| `parts.csv` | every assembly item: group, bought or custom, bounding box |

Git keeps the drawings, renders, `parts.csv` and STEP files. It ignores `out/stl/`, which `./build.sh` remakes.

## Frame

Millimetres, +Z up, the bench top at z = 0. The coil axis is x = y = 0, at the centre of the foam box. The power baseboard runs from x = 200 to 700, so every hot or live part is at least 50 mm from the foam. The lead saddle sits on the +x wall, toward the baseboard; the reed sensor hangs outside the +y wall.

`hts_cad/assembly.py` builds the bench for either coil: `build("ni")` or `build("ins")`. One coil is in the box at a time. Each item is in one group: `cryostat`, `coil`, `sensor`, `lead`, `power` or `control`.

## Bought parts (modelled)

Dimensions and their sources live in `hts_cad/catalog.py`, one place per part. Prices and links are in `../BOM.csv`.

| item | dimension source |
|---|---|
| REBCO tape (4 × 0.13 mm) | Fujikura FYSC-SCH04 (Daibo, MT27) |
| Hall sensor, TO-92 | TI DRV5055 datasheet, LPG0003A outline |
| Q1-Q3, diodes, TO-247 | JEDEC TO-247AD as drawn in the IXTH80N075L2 datasheet |
| LiFePO4 cell | EVE LF105 datasheet |
| ANL fuse holder | envelope, **confirm on the holder bought** |
| Disconnect switch | Blue Sea 6006 body; depth an envelope |
| Ballast resistors | Ohmite/Arcol HS series datasheet, HS50 row (via the Digi-Key HS50-R05-J page); M3 fixings |
| Ballast heatsink | ATS-EXL2-254-R0 overall size; base thickness and fin count an envelope, **confirm before drilling** |
| CPU cooler | Cooler Master Hyper 212 product page |
| Shunts | Accuenergy 50 A / 75 mV drawing |
| Current leads | 4 AWG welding cable class; 11 mm over the jacket is an envelope, **confirm on the cable bought** |
| Reed sensor and magnet | Littelfuse 59140 / 57140 datasheet |
| Key switch | E-Switch KO128 series cut-out; body an envelope |
| PT100 | cryogenic 4-wire probe page |
| Heater | TE ROX3 series, an envelope |
| Board | placeholder until `../pcb/coil-driver/kicad/` has its outline (4 × M3 plated holes) |
| Thermostat | KSD301 class, an envelope |
| Standoffs, rods, tube, washers | M3 and M4 hardware |

## Custom parts (each with a drawing)

| part | qty | material |
|---|---|---|
| former_base_ni, former_base_ins | 1 each | PETG, printed |
| former_cap | 2 | PETG, printed |
| clamp_ring | 1 | PETG, printed |
| hall_plug | 1 | PETG, printed |
| locator | 1 | PETG, printed |
| foot | 4 | PETG, printed |
| lid_spacer | 4 | PETG, printed |
| reed_saddle | 1 | PETG, printed |
| lead_saddle, lead_cap | 1 each | PETG, printed |
| encl_base, encl_lid | 1 each | PETG, printed |
| cell_tray | 1 | PETG, printed |
| xps_box, xps_lid | 1 each | 50 mm XPS foam board, cut and glued |
| cooler_plate | 1 | 6061 aluminium, 6 mm |
| diode_plate | 1 | 6061 aluminium, 6 mm |
| power_base | 1 | Plywood, 12 mm |

## Checks (`tests/test_cad.py`, run by `./build.sh`, for both coils)

| test | what it checks |
|---|---|
| all_valid | every assembly item is a valid solid with positive volume |
| no_interference | no two items overlap by more than 1 mm³, except the listed pairs that touch by design (rods and heatsink) |
| hall_distance | Hall element to coil mid-plane is 30.2 mm (NI) or 31.4 mm (INS), within 1 mm (`../DESIGN.md` §1) |
| coil_on_axis_and_on_floor | the winding is on the axis and the former base sits on the box floor |
| foam_over_pocket | at least 25 mm of XPS between the coil and the Hall pocket |
| lid_vents | the lid stands at least 3 mm off the rim, so it vents |
| reed_closes_with_lid | with the lid on, the magnet is over the reed and inside its worst-case operate distance |
| leads_leave_through_notch | the leads pass inside the lid notch, so the lid rests only on its spacers |
| hot_parts_off_the_foam | every power part is at least 40 mm clear of the box |
| on_baseboard | every power and control part is inside the baseboard's footprint |
| rods_between_fins | each M4 rod clears the heatsink fins by at least 1 mm |
| printable | each printed part passes the `mech` module's printability check (no unsupported overhang over 45°) |
| spec_dims_resolved | every named dimension in a part spec is a positive number |

## Not modelled

- The tape's solder joints to the leads, the centre-tap wire, the sensor cables
- Small wiring (gate, Kelvin, tap, sensor) and the arm-loop cable
- The LN2 and its dewar; the spill tray (any plastic tray at least 350 × 300 mm)
- Fasteners other than the heatsink rods and standoffs

## Decided

- Decided: the cryostat is an open XPS box with a loose lid on 3 mm spacers, never a closed vessel (`../safety.md`, H2).
- Decided: the former is two parts (base with hub, and a cap on 3 × M2), so the tape winds onto an open flange.
- Decided: the reed sensor and its magnet make the lid interlock. Nothing presses on the lid.
- Decided: the ballast heatsink lies flat, fins down, on four M4 rods that pass between its fins, with no brackets.
- Decided: the board enclosure's gland holes have teardrop tops, so the walls print with no support.
- Decided: git keeps STEP, drawings and renders and ignores STL (they are rebuilt).
