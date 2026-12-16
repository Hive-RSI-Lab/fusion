# glow-paschen CAD

Parametric build123d models of the glow-paschen demo. The parts are the earthed base plate and its feet, the polycarbonate cover on a printed rim, and the glass tube between two aluminium end plates. The tube stack also has gaskets, tie rods, electrodes, stems and sleeves. Then come the tube's cradles, the KF16 cross with the Pirani gauge and the hose to the valve stand, and the HV module, ballast plate and dump/bleeder perfboard. A printed valve stand beside the base, outside the cover, holds every valve. The glow-ctl board, the lid interlock, the control box and the gap gauges complete the set. Bought parts are modelled to catalogue dimensions. Every custom part has a dimensioned drawing, a material and a quantity. Read `../safety.md` first. The design these follow is `../DESIGN.md` §2, §3 and §7.

## Build

```
./build.sh            # everything: STEP, STL, drawings, renders, then the tests
./build.sh --quick    # STEP/STL only, then the tests
python build.py --templates   # only the 1:1 drilling templates
```

It needs build123d, matplotlib and pytest. In the lab these come from the `mech` module (`~/modules/mech/bin/mech python`). Elsewhere, set `MECH` to any command that runs a Python with those packages, e.g. `MECH=python3 ./build.sh`.

Output in `out/`:

| path | what |
|---|---|
| `step/<part>.step` | each custom part in its own frame |
| `step/assembly.step` | the whole bench at a 10 mm gap, cover on |
| `stl/<part>.stl` | each custom part (printed parts at 0.05 mm tolerance) |
| `drawings/<part>.pdf` | a dimensioned drawing per custom part: 3 views and an iso, key dimensions, material, quantity, notes. Drilled parts have further pages: each drilled face with its holes labelled, and a table of hole centres |
| `templates/*.pdf` | each drilled face at 1:1 on A4 sheets with a 50 mm check bar. Print at 100 % and measure the bar before using it |
| `renders/*.png` | `iso` (cover see-through), `front`, `side`, `top` (cover off), `chamber_gap5`, `chamber_gap10`, `chamber_gap20`, `hv`, `control` |
| `parts.csv` | every assembly item: group, bought or custom, bounding box |

Git keeps the drawings, renders, `parts.csv` and STEP files. It ignores `out/stl/`, which `./build.sh` remakes.

## Frame

Millimetres, +Z up, the bench top at z = 0. The base plate's front-left corner is on the origin. x runs along the tube, with the grounded plate and gas train at low x and the anode plate at high x. y runs from the front of the base to the back.

- Base plate: x 0..600, y 0..350, on 10 mm feet, so its top is at z = 13.
- Rim: z 13..53, with a lip to z 61. Cover: 600 × 350 × 250 outside, z 53..303.
- Tube axis: y = 240, z = 133, which is 120 above the base.
- Grounded plate: x 190..202. Glass: x 205..505. Anode plate: x 508..520.
- Cathode face: x 350. The anode face is at 350 + gap.
- The valve stand is on the bench at x < 0, outside the cover.
- In the front half of the base, under the cover: the glow-ctl board, the HV module, the perfboard and the ballast plate.
- The control box and the gap gauges sit on the bench in front of the base (y < 0), outside the cover.

`glow_cad/assembly.py` builds the bench for one gap: `build(5)`, `build(10)` or `build(20)`. Each item is in one group: `base`, `enclosure`, `cover`, `chamber`, `gas`, `hv`, `control`, `interlock` or `tools`.

## Bought parts (modelled)

Dimensions and their sources live in `glow_cad/catalog.py`, one place per part. Prices (CAD) and links are in `../BOM.csv`. A figure marked "envelope" is a box or cylinder drawn round the part to check fit. **Confirm it on the part bought** before drilling the base plate or printing a bracket.

| item | dimension source |
|---|---|
| Glass tube | Corning Pyrex BS-051, 51 mm OD × 2.0 mm wall, cut to 300 (BOM line 6) |
| Stem sleeves | 8 mm OD borosilicate tube (BOM line 46); ID 6.4 an envelope |
| M6 nuts, washers, nylon tie rods | ISO 4032 / ISO 7089 M6 |
| M6 bonded washer | BOM line 66, an envelope |
| KF16 flanges, clamps | ISO-KF DN16, 30 mm flange, 19.05 tube; flange thickness and clamp an envelope |
| 4-way KF16 crosses (2) | BOM line 8; centre-to-face 40 an envelope |
| NPT-KF16 adapters | 1/4 NPT per ASME B1.20.1; hex and lengths an envelope (BOM lines 7, 13) |
| Pirani gauge | Thyracont VCP63MV (BOM line 3), an envelope; confirm against the manual's drawing |
| Right-angle valve | GDJ-16 (BOM line 9), an envelope |
| Solenoid valve | 24 V NC, 1/8 NPT (BOM line 15), an envelope |
| Needle valve | 1/8 NPT (BOM line 14), an envelope |
| KF16 bellows hose, blank flange | BOM lines 65, 67; OD and bend radius an envelope |
| Vent needle valve, inlet filter | 1/4 NPT (BOM lines 68, 69), an envelope |
| Flare adapter, charging hose | 1/4 SAE flare (BOM lines 11, 12), an envelope |
| HV module | AHV24V2KV10MAW datasheet, 82 × 55 × 28 (BOM line 2) |
| Ballast resistors | 10 W aluminium-housed, HS10/RH-10 class (BOM line 29), an envelope |
| HV wire | silicone, ≥ 10 kV, 3.5 OD envelope |
| Dump/bleeder perfboard parts | reed relay, 100 k dump, 10 × 2 M bleeder: 12 mm high envelope |
| glow-ctl board | placeholder outline until `../pcb/glow-ctl/` has its layout |
| Ballast standoffs | M4 × 50 nylon hex (BOM line 61), 8 AF an envelope |
| Earth wire | 2.5 mm², 3.5 OD envelope (BOM line 48) |
| Earth stud | M6 × 25 kit (BOM line 47), an envelope |
| Cable glands | PG9 and PG7 nylon (BOM lines 62, 70), an envelope |
| Door switch | Omron D4NS-1CF (BOM line 35); body and key an envelope |
| Lid reed and magnet | Littelfuse 59070 / 57070 (BOM line 52); both 8 mm × 38.1 from the maker's datasheet; operate gap up to 3.7 mm (its least sensitive change-over version). **Confirm on the pair bought** |
| Key switch | Omron A22NK (BOM line 33), 22.3 cut-out; depth an envelope |
| E-stop | IDEC AB6E (BOM line 34), 22 mm; head and depth an envelope |
| Armed lamp | Schneider XB5EVB4 (BOM line 36), 22 mm; an envelope |
| Feet | 25 × 10 rubber bumpers, an envelope |
| Loop cable | an envelope |

## Custom parts (each with a drawing)

| part | qty | material |
|---|---|---|
| base_plate | 1 | Aluminium 5052 or 6061, 3 mm, cut and drilled |
| cover | 1 | Polycarbonate, 3 mm, cut and solvent-bonded |
| rim_long, rim_long_glands, rim_short, rim_short_slot | 5, 1, 3, 1 | PETG, printed |
| ground_plate, anode_plate | 1 each | Aluminium 6061, 12 mm, machined |
| electrode_disc | 2 | Aluminium 6061, 40 mm round bar, turned |
| gasket | 2 | Silicone sheet, 3 mm, cut |
| cradle | 2 | PETG, printed |
| pad | 2 | Silicone sheet, 3 mm, cut |
| cross_bracket | 1 | PETG, printed |
| valve_stand, hose_clamp | 1 each | PETG, printed |
| ballast_plate | 1 | Aluminium 6061, 6 mm, machined |
| standoff_m3 | 12 | PETG, printed |
| key_bracket, magnet_bracket, reed_post | 1 each | PETG, printed |
| ctrl_box, ctrl_lid | 1 each | PETG, printed |
| gauge_5, gauge_10, gauge_20 | 1 each | PETG, printed |

## Checks (`tests/test_cad.py`, run by `./build.sh`)

| test | what it checks |
|---|---|
| all_valid | every assembly item is a valid solid with positive volume |
| no_interference | no two items overlap by more than 1 mm³, except the gas tube's end inside the needle valve |
| no_interference_other_gaps | the chamber, HV and gas groups also clear each other at 5 and 20 mm gaps |
| printable | each printed part passes the `mech` module's printability check (overhang, bridge, wall) |
| fits_bed | each printed part fits a 250 × 210 × 220 bed |
| machinable | no machined or cut part has an inside radius under 1.25 mm |
| spec_dims_resolved | every named dimension in a part spec is a positive number |
| gap_from_stack | the anode spacer stack gives each gap (5, 10, 20) |
| stems_engage | each stem has its full thread in its disc without bottoming; the anode stem passes its plate, bonded washer and nut; the cathode stem has 8 mm in its blind hole |
| disc_clears_glass | each disc clears the glass bore by at least 3 mm, measured on the bodies |
| port_in_bore | the gas port's edge is at least 3 mm inside the gasket's bore, clear of the stem hole and not covered |
| tie_rods_fill_nuts | each tie rod passes its plate, washer and nut at both ends with at least 1 mm proud |
| valves_outside_cover | every valve is off the base, outside the cover |
| kf_joints_clamped | every KF joint has one clamp, and the hose ends in two of them |
| earth_bonds | every earthed metal part reaches the earth stud through parts that touch (fittings behind a taped thread are metered instead) |
| hole_tables | every row of a hole table is a hole in the model, and every round hole has a row |
| templates_cover_face | the 1:1 sheets cover each drilled face |
| glass_seats_on_gaskets | the glass ends sit on the gaskets, the gaskets on the plates |
| axis_height | the tube axis is 120 mm above the base (`../DESIGN.md` §7) |
| anode_end_from_cover | anode plate, lug, nut and stem stub at least 50 mm from the cover, at every gap |
| anode_plate_from_ground | anode plate at least 50 mm from every grounded part except the tube stack |
| anode_stub_from_ground | anode stem stub at least 50 mm from every grounded part |
| hv_inside_cover | every HV part is inside the rim and under the cover |
| ballast_from_polycarbonate | ballast plate and resistors at least 50 mm from the cover |
| ballast_from_ground | ballast plate and resistors at least 50 mm from every earthed part |
| hv_wire_from_ground | each HV wire run is at least 30 mm from grounded metal, and at least 10 mm over the last 30 mm at each end |
| wires_land_on_terminals | both ends of each wire are on a terminal |
| hv_wires_apart | the HV runs do not cross each other |
| reed_closes_with_cover | with the cover on, the magnet is over the reed and within its operate gap |
| key_in_switch | with the cover on, the D4NS key is fully in the head |
| outside_parts | the control box and gauges are in front of the base, outside the cover |
| cover_on_rim | the cover rests on the rim inside its lip |

## Not modelled

- The photodiode and its mount
- The cathode return wire, the resistor links on the ballast plate, small wiring and the 24 V and USB cables
- The pipe-thread bushings, PTFE tape and vacuum grease
- The pump and its hose beyond the valve stand
- The gas line upstream of the needle valve
- Fasteners other than the M6 stack, the tie-rod nuts and the standoffs

## Decided

- Decided: the grounded plate's -x face is at x = 190 (glass x 205..505, anode plate x 508..520). This keeps the anode end, stem stub included, at least 50 mm from the cover's end wall at every gap.
- Decided: both stems are fixed. The anode stem (170 mm) passes through its plate and is sealed outside by a nut on an M6 bonded washer, with grease on the thread. The cathode stem (153 mm) sits in a **blind** M6 hole from the plate's inner face with a lock nut. It has no outside nut, because the hex of the 1/4 NPT adapter would overlap one; with no through hole there is also nothing to leak.
- Decided: discs are 8 mm thick, M6 drilled 6.5 mm deep, 5 mm of thread used. Sleeves are 135 mm (cathode) and 128.4 mm (anode).
- Decided: gasket ID is 44, and the gas port is 12 mm off the axis. At 10 mm the web between the port and the M6 hole would be 0.15 mm; at 12 mm it is 2.1 mm, and the port's edge is 3.1 mm inside the gasket's bore.
- Decided: the gap is set only by the spacer stack on the anode stem (none for 20, 10 for 10, 5 + 10 for 5), with the cathode face fixed at x = 350. Check it with the printed gauge blocks (`gauge_5/10/20`, slotted for the stem).
- Decided: the cradles' -x faces are at x = 245 and 445, each 20 mm thick with a 3 mm silicone pad.
- Decided: every valve is outside the cover. The KF16 cross under the cover carries only the Pirani gauge (top), a blank (left) and a KF16 bellows hose (down). The hose leaves through the slot in the low-x rim bar to a second cross on a printed stand on the bench, with the isolation valve, the gas solenoid and needle valve, and the vent valve with its filter. The cover never has to come off under vacuum.
- Decided: the bellows hose is tied into a printed clamp on the base just inside the slot, so a pull on the hose does not reach the glass.
- Decided: the KF16 pipework is earthed by a ring lug under the blank's clamp and a 2.5 mm² wire to the earth stud. PTFE tape on the 1/4 NPT thread is not a bond. Fittings behind a taped thread on the stand are metered in `../BUILD.md` step 5.
- Decided: the glow-ctl board is at x 15, y 25 (low-x front corner), the HV module at x 170, y 30, and the perfboard (100 × 80) at x 160, y 95. All three sit on 10 mm printed standoffs.
- Decided: the ballast plate is at x 330, y 70, on four 50 mm nylon standoffs with nylon screws, 50 mm or more from every earthed part. It counts as live. A resistor with a stated case insulation of 3 kV or more on an earthed plate stays as the alternative (`../DESIGN.md` §3).
- Decided: HV wires keep 30 mm from earthed metal along their run and 10 mm over the last 30 mm at each end. The module's and the perfboard's own terminals sit closer than 30 mm to the base, so a 30 mm rule cannot hold there; 10 mm is the HV-to-LV creepage figure of `../safety.md`.
- Decided: the D4NS switch is at the front-right corner, with its key on a bracket inside the cover. Its two base holes are 4.5 mm for M4 screws, as are the reed post's.
- Decided: the lid reed is the Littelfuse 59070 change-over switch with the 57070 magnet, both M8 × 1.25 × 38.1 mm. The datasheet's average activate distance is 3.7 to 6.5 mm by sensitivity letter, and the part number in the BOM does not show its letter. The gap is therefore 3 mm, inside the least sensitive one. Confirm it on the pair bought.
- Decided: the control box is printed, 120 × 80 × 57, on the bench in front of the base at x 20, y -130. It carries the key switch, the E-stop and the armed lamp beside the E-stop, and a PG7 gland for its cable.
- Decided: two PG9 glands sit in the front rim bar (`rim_long_glands`): one for the loop cable, one for 24 V, USB and the solenoid lead. The left short rim bar (`rim_short_slot`) has the slot for the bellows hose, with a grommet.
- Decided: every drilled flat part has hole tables on its drawing, measured from a stated corner, and 1:1 templates on A4 sheets.
- Decided: git keeps STEP, drawings, templates and renders and ignores STL (they are rebuilt).
