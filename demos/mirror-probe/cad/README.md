# mirror-probe CAD

Parametric build123d models of the mirror-probe demo. It is the glow-paschen glass tube with its electrodes taken out. The two aluminium end plates are now the electrodes: the grounded plate (the anode, low x) and the HV plate (the cathode, high x, at -2 kV). Two N42 ring magnets in printed holders sit on the plates' outer faces and make a magnetic mirror. A Langmuir probe on a 500 mm alumina tube slides along the axis through a guide tube in the grounded plate. Its rail, handle and probe board stay on an open deck at the low-x end of the base, outside the cover. The cover holds the tube, the magnets and a back row of electronics: the glow-ctl board, the HV module, the dump/bleeder perfboard and the live ballast plate. The KF16 gas train stands on the bench in front of the base, at the end of a 300 mm bellows. The control box is carried over from glow-paschen. The lid interlock is two D4NS safety switches, with no reed switch. Bought parts are modelled to catalogue dimensions. Every custom part has a dimensioned drawing, a material and a quantity. Read `../safety.md` first. The design these follow is `../DESIGN.md`.

The code was copied from `../../glow-paschen/cad/` and adapted. It does not import anything from there: `cad/` stands on its own.

## Build

```
./build.sh            # everything: STEP, STL, drawings, renders, then the tests
./build.sh --quick    # STEP/STL only, then the tests
```

It needs build123d, matplotlib and pytest. In the lab these come from the `mech` module, which `build.sh` calls as `$MECH python ...`. Elsewhere, set `MECH` to any command that runs `python` with those packages on the path, e.g. `MECH=env ./build.sh`.

Output in `out/`:

| path | what |
|---|---|
| `step/<part>.step` | each custom part in its own frame |
| `step/assembly.step` | the whole rig, probe parked (z = 0), cover on, in the bench frame |
| `stl/<part>.stl` | each custom part (printed parts at 0.05 mm tolerance) |
| `drawings/<part>.pdf` | a dimensioned drawing per custom part: 3 views and an iso, key dimensions, material, quantity, notes |
| `renders/*.png` | `iso` (cover see-through), `front`, `side`, `top` (cover off), `chamber_probe_parked`, `chamber_probe_inserted`, `gas_and_probe`, `hv`, `control` |
| `parts.csv` | every assembly item: group, bought or custom, bounding box, material, notes |

Git keeps the drawings, renders, `parts.csv` and STEP files. It ignores `out/stl/`, which `./build.sh` remakes.

## Frame

Millimetres, +Z up, the bench top at z = 0. The base plate's front-left corner is on the origin. x runs along the tube, with the grounded plate and the probe at low x and the HV plate (cathode) at high x. y runs from the front of the base to the back.

- Base plate: x 0..960, y 0..571, 3 mm, on eight 10 mm feet, so its top is at z = 13. The low-x 405 mm is the open deck.
- Rim: x 405..960, z 13..53, with a lip to z 61. Cover: 555 × 571 × 250 outside, x 405..960, z 53..303.
- Tube axis: y = 105, z = 133, which is 120 above the base.
- Grounded plate: x 529..554 (25 thick). Glass: x 557..857. HV plate: x 860..872 (12 thick). The plates' inner faces are 306 apart.
- Probe position z is measured from the glass end at the grounded plate (x 557, 3 mm past the plate's inner face and the gasket), the same z as `../DESIGN.md` §1 and the field model in `../sw/host/mirror_host/field.py`. z runs 0 (parked, tip at the glass end, 3 mm inside the plate) to 270 (inserted, tip 33 from the cathode plate).
- Ring magnets: x 478.2..529 on the grounded plate, x 872..922.8 on the HV plate, both on the tube axis.
- Guide tube: x 444..554, flush with the grounded plate's inner face. The compression union is at x 418..463, outside the plate.
- Open deck (x 0..405): the probe rail (x 13..398), the handle and the probe board.
- Back row under the cover: the glow-ctl board (x 428..548, y 421..511), the HV module (x 556..611, y 434..516), the ballast plate (x 623..773, y 414..514, at z 63) and the perfboard (x 780..880, y 466..546). A D4NS safety switch is in each back corner (x 442 and x 903, y 534).
- In front of the base (y < 0), on the bench: the gas train on x = 541.5 (crosses at y -252.3 and -332.3, valve at y -412.3) and the control box (x 405..525, y -130..-50).

`mirror_cad/assembly.py` builds the rig for one probe position: `build(0)` to `build(270)`. Each item is in one group: `base`, `enclosure`, `cover`, `chamber`, `magnet`, `probe`, `gas`, `hv`, `control` or `interlock`.

## Bought parts (modelled)

Dimensions and their sources live in `mirror_cad/catalog.py`, one place per part. Prices (CAD) and links are in `../BOM.csv` and, for the parts carried over, in glow-paschen's BOM. A figure marked "envelope" is a box or cylinder drawn round the part to check fit. **Confirm it on the part bought** before drilling the base plate or printing a bracket.

| item | dimension source |
|---|---|
| Ring magnets (2) | K&J Magnetics RY04Y0, 2 in OD × 1/4 in ID × 2 in long (BOM) |
| Glass tube | Corning Pyrex BS-051, 51 mm OD × 2.0 mm wall, cut to 300 (glow-paschen BOM line 6) |
| M6 nuts, washers, nylon tie rods | ISO 4032 / ISO 7089 M6 |
| M6 set screw | ISO 4026 M6 × 10, closes the HV plate's old centre hole |
| Cup screws | M4 × 12 brass countersunk, ISO 2009; an envelope |
| Guide tube | 304 stainless, 3/16 in OD × 0.028 in wall (BOM) |
| PTFE liner | 3/16 in ID × 1/4 in OD, OD sanded to 6.2 to slide into the ring's 6.35 bore; an envelope |
| Compression union | 3/16 × 1/8 in brass, 7/16 in hex, 45 long, PTFE ferrules both ends; an envelope, no drawing found |
| Alumina tube | single bore, 3.2 OD × 1.6, one 500 length |
| Probe tip | tungsten wire 0.25 mm, 4 mm exposed |
| Probe pin, coax | bare tin-plated 0.5 mm² ferrule crimped on the tungsten and the coax's centre conductor (envelope); RG-174, 2.8 OD |
| Probe board | `../pcb/probe-drv/constraints.json`: 120 × 80, BNC jack on the left edge; heights an envelope |
| KF16 flanges, clamps | ISO-KF DN16, 30 mm flange, 19.05 tube; flange thickness and clamp an envelope |
| KF16 bellows | stainless, 300 long; 25 OD and 40 bend radius an envelope |
| 4-way KF16 crosses (2) | glow-paschen BOM line 8; centre-to-face 40 an envelope |
| NPT-KF16 adapters | 1/4 NPT per ASME B1.20.1; hex and lengths an envelope |
| KF16 blank | 4 thick, an envelope |
| Pirani gauge | Thyracont VCP63MV (glow-paschen BOM line 3), an envelope; confirm against the manual's drawing |
| Right-angle valve | GDJ-16 (glow-paschen BOM line 9), an envelope |
| Solenoid valve | 24 V NC, 1/8 NPT (glow-paschen BOM line 15), an envelope |
| Needle valve | 1/8 NPT (glow-paschen BOM line 14), an envelope |
| Vent needle valve, inlet filter | 1/4 NPT, an envelope |
| Flare adapter, charging hose | 1/4 SAE flare (glow-paschen BOM lines 11, 12), an envelope |
| HV module | AHV24VN2KV10MAW (negative; the same case as the AHV24V2KV10MAW datasheet), 82 × 55 × 28 (glow-paschen BOM line 2) |
| Ballast resistors | 10 W aluminium-housed, HS10/RH-10 class (glow-paschen BOM line 29), an envelope |
| Ballast standoffs | M4 × 50 nylon hex, 8 AF |
| HV wire | silicone, ≥ 10 kV, 3.5 OD envelope |
| Dump/bleeder perfboard parts | reed relay, 100 k dump, 10 × 2 M bleeder: 12 mm high envelope |
| glow-ctl board | placeholder outline until `pcb/glow-ctl/` has its layout |
| HV lugs | M4 screw head plus a ring lug, an envelope |
| Earth stud | M6 × 25 kit, an envelope |
| Cable glands | PG9 and PG7 nylon, an envelope |
| Door switches | 2 × Omron D4NS-1CF (one from glow-paschen BOM line 35, one new in `../BOM.csv`); body and key an envelope |
| Key switch, E-stop, armed lamp | Omron A22NK, IDEC AB6E, Schneider XB5EVB4; 22 mm cut-outs, depths an envelope |
| Feet | 25 × 10 rubber bumpers, an envelope |
| Loop cable, gas tube | envelopes |

## Custom parts (each with a drawing)

| part | qty | material |
|---|---|---|
| base_plate | 1 | Aluminium 5052 or 6061, 3 mm, cut and drilled |
| cover | 1 | Polycarbonate, 3 mm, cut and solvent-bonded |
| rim_long, rim_long_glands, rim_short, rim_short_probe | 5, 1, 5, 1 | PETG, printed |
| probe_shutter, bellows_shutter | 1 each | PETG, printed |
| ground_plate | 1 | Aluminium 6061, 25 mm, machined |
| cathode_plate | 1 | Aluminium 6061, 12 mm (glow-paschen's HV plate, reworked) |
| magnet_cup_ground | 1 | PETG, printed |
| magnet_cup_cathode | 1 | PETG, printed, 100 % infill, at least 3 walls |
| screw_cap | 4 | PETG, printed, 100 % infill |
| cup_foot | 2 | PETG, printed (the cathode one at 100 % infill) |
| gasket | 2 | Silicone sheet, 3 mm, cut |
| cradle | 2 | PETG, printed |
| pad | 2 | Silicone sheet, 3 mm, cut |
| probe_rail_out, probe_rail_in, probe_handle | 1 each | PETG, printed |
| cross_stand | 2 | PETG, printed |
| valve_stand | 1 | PETG, printed |
| ballast_plate | 1 | Aluminium 6061, 6 mm, machined |
| standoff_m3 | 16 | PETG, printed |
| key_bracket | 2 | PETG, printed |
| ctrl_box, ctrl_lid | 1 each | PETG, printed |

## Checks (`tests/test_cad.py`, run by `./build.sh`)

| test | what it checks |
|---|---|
| all_valid | every assembly item is a valid solid with positive volume |
| no_interference | no two items overlap by more than 1 mm³, except the listed joints (fittings screwed into each other, the hose on its flare) |
| no_interference_probe_moved | the probe, handle and coax at z = 135 and 270 clear everything round them |
| printable | each printed part passes the `mech` module's printability check (overhang, bridge, wall) |
| fits_bed | each printed part fits a 250 × 210 × 220 bed |
| machinable | no machined or cut part has a hole under a 2.5 mm drill; flat stock |
| spec_dims_resolved | every named dimension in a part spec is a number |
| glass_seats_on_gaskets | the glass ends sit on the gaskets, the gaskets on the plates |
| axis_height | the tube axis is 120 mm above the base |
| cathode_end_from_cover | the HV plate and its lug are 50 mm or more from the cover |
| cathode_cup_from_polycarbonate | the cathode magnet holder, its ring and screws are 30 mm or more from the cover |
| cathode_cup_from_ground | the same parts are 30 mm or more from every grounded part |
| cathode_plate_from_ground | the HV plate is 50 mm or more from every grounded part except through the tube |
| magnet_keep_out | the Pirani, valves, side adapters, vent parts, blank, gas-train clamps, boards, HV module and ballast are 300 mm or more from both rings |
| switch_keep_out | both D4NS switches, their keys and the perfboard (the dump reed relay) are 350 mm or more from both rings (`../safety.md`, rule 4) |
| bellows_length | the bellows centre line is no longer than the 300 mm part |
| probe_axis_through_bores | the alumina and the tip run down the middle of both rings' bores and the tube |
| tip_from_cathode | the tip is never closer than 30 mm to the HV plate |
| stops_set_the_travel | the handle's front face meets the inner rail's block at z = 270 (X_STOP 338) and its back face the outer rail's end block at z = 0; the travel is exactly 270 |
| handle_outside_cover | the handle never enters the cover or its wall, parked or fully in |
| coax_reaches | the RG-174 from the pin to the probe board's jack is within its length at every z |
| probe_board_outside_hv | the probe board is 50 mm or more from every HV part |
| hv_inside_cover | every HV part is inside the rim and under the cover |
| ballast_from_polycarbonate | the ballast plate and resistors are 50 mm or more from the cover |
| hv_wire_from_ground | each HV wire run is 30 mm or more from grounded metal, except the last 30 mm at each end |
| wires_land_on_terminals | both ends of each HV run are on a terminal |
| hv_wires_apart | the HV runs do not cross each other |
| no_reed | there is no reed switch or reed magnet in the model (`../safety.md`, rule 4) |
| key_in_switch | with the cover on, each D4NS key is fully in its head and hangs from its bracket's arm |
| outside_parts | the control box is in front of the base, outside the cover |
| cover_on_rim | the cover rests on the rim inside its lip |
| cup_screws_clear | the four M4 screws through each cup land in the plate clear of the gas port, the tie rods and the lug |
| screws_in_plate | each M4 tap is 3 mm or more inside the plate and clear of the rod square |
| axial_port_inside_gasket | the grounded plate's axial gas port opens 3 mm or more inside the gasket's bore |
| tie_rods | four 400 mm nylon rods pass both plates with their washers and nuts |
| alumina_budget | the 500 mm alumina reaches from the handle (15 mm held) to the tip at full travel |
| pin_creepage | the probe pin is 10 mm or more inside the printed handle on every side but the open pocket |
| cup_feet | a printed foot under each cup; the cathode foot gives 30 mm or more from the cup's metal to the base |
| cathode_cup_walls | the cathode cup's walls are 3 mm or more and its parts list note says 100 % infill |
| ballast_clearances | the live ballast plate is 50 mm or more from grounded metal and the polycarbonate |
| shutters_close_slots | each printed shutter covers its slot below the part that passes through |

## Not modelled

- The Langmuir probe's electrical parts beyond the pin, the coax and the probe board's outline
- The cathode return wire, the resistor links on the ballast plate, small wiring and the 24 V and USB cables
- The pipe-thread bushings, PTFE tape, vacuum epoxy and vacuum grease
- The pump and its hose beyond the valve, and the gas line upstream of the needle valve
- Fasteners other than the M6 stack, the tie-rod nuts, the cup screws and the standoffs
- The steel in the bench and the field of the rings (see `../DESIGN.md`)

## Decided

- Decided: the base is 960 × 571. The cover is 555 × 571 × 250 over x 405..960. It holds the tube, both magnets and a back row of electronics. The low-x 405 mm of the base is an open deck for the probe rail, outside the cover.
- Decided: the grounded plate's outer face is at x 529 and its inner face at x 554. The HV plate is x 860..872, so the plates' inner faces are 306 apart, not 300. The 3 mm gaskets at both ends of the 300 mm glass make the difference. Probe z = 0 is the glass end (x 557), so the CAD, the field table and the scale on the rail all use one z.
- Decided: the grounded plate is 25 mm thick so the gas port can enter its front edge at mid-thickness and turn into the tube 14 mm off the axis, inside the 44 mm gasket bore. The HV plate is glow-paschen's 12 mm plate, reworked. Its centre M6 hole is closed with a set screw.
- Decided: each ring sits in a printed cup held by four M4 × 12 brass countersunk screws. They go into blind taps 8 deep at y ±12, z ±38 on the plate's outer face, clear of the tie rods (80 mm square) and the lug.
- Decided: the cathode cup is at -2 kV. It is printed at 100 % infill with at least 3 walls and a closed 3 mm cap, and its screw heads are recessed under pressed-in printed caps. It is 30 mm or more from the cover and from every grounded part.
- Decided: a printed foot sits under each cup's lower ear, bolted to the base. The cathode foot is the insulator between the live cup and the earthed base, with 30 mm or more of path.
- Decided: four 400 mm nylon M6 tie rods (x 500.5..900.5) clamp the stack and pass through both plates and outside both cups.
- Decided: the 110 mm guide tube runs from the grounded plate's inner face out to x 444, through the ring's bore. The compression union (x 418..463) sits outside it: PTFE ferrules on both sides, so it seals on the guide tube and still comes off it to fit the grounded ring, and seals on the alumina as the sliding seal. A 50 mm PTFE liner (3/16 in ID × 1/4 in OD, OD sanded to 6.2) sits in the ring's 6.35 mm bore round the guide tube, so the tube cannot rattle against the magnet.
- Decided: the probe is a 500 mm alumina tube (3.2 OD) with 4 mm of 0.25 mm tungsten exposed. The handle holds 15 mm of the alumina. Travel is z 0..270, set by the outer rail's end block (parked) and by a fixed block in the inner rail's channel meeting the handle's front face (inserted). The alumina is epoxied into the handle, so neither stop can slip; the inner rail's post only steadies the alumina (6 mm clearance bore). At 270 the tip is 33 mm from the HV plate's inner face.
- Decided: the handle, rail and probe board stay on the open deck. The handle is printed and holds the pin 10 mm or more inside it, with the coax in a pocket open at the top. The cover's low-x wall has a slot for the alumina, closed below it by a printed shutter.
- Decided: the gas train is outside the cover, in front of the base. The grounded plate's port goes through an NPT-KF16 adapter into the 300 mm bellows. The bellows leaves through a slot in the front wall, closed by a printed shutter, and ends at cross 1 (y -252.3), which carries the Pirani gauge (+x) and the vent valve with its filter (-x). Cross 2 (y -332.3) has a blank (+x) and the gas solenoid and needle valve (-x). The right-angle valve (y -412.3) has the flare and charging hose to the pump on its -x side. All of these are on axis x 541.5, z 36. Both crosses sit on printed cross stands and the valve on a printed valve stand.
- Decided: the magnet keep-out is 300 mm from either ring's nearest face for the Pirani, the valves, the side adapters, the vent parts, the blank, the gas-train clamps, the boards, the HV module and the ballast. It is 350 mm for both D4NS switches, their keys and the perfboard, which carries the dump reed relay (the perfboard is at 351.5). The plate adapter, the bellows, its two clamps and the cross bodies are stainless and exempt. The closest parts are the glow-ctl board at 308.7, the ballast plate at 305.0 and the HV module at 314.8.
- Decided: the back row is the glow-ctl board at x 428, y 421, the HV module (turned so 55 runs along x) at x 556, y 434, and the perfboard (100 × 80) at x 780, y 466. All three sit on printed standoffs. Together with the two D4NS switches, they clear the rim's tabs.
- Decided: the ballast plate is at x 623, y 414, on four 50 mm nylon standoffs, 50 mm or more from every earthed part and from the cover. It counts as live, as in glow-paschen.
- Decided: the cathode lead lands on a lug on the HV plate's back edge (x 866, y 155, z 160). The grounded plate's lug is on its front edge. HV wires keep 30 mm from earthed metal along their run, and the two leads at the last ballast tab are 10 mm apart.
- Decided: the lid interlock is two Omron D4NS safety switches in series, one in each back corner of the cover (x 442 and x 903, y 534), each with its key on a bracket inside the cover's back wall. glow-paschen's lid reed is not used: a reed switch near these magnets could be held closed by their field (`../safety.md`, rule 4). The right-hand switch sits clear of the perfboard (x 880) and 385 mm or more from the HV ring.
- Decided: the control box is printed, 120 × 80 × 57, on the bench in front of the base at x 405, y -130. It carries the key switch, the E-stop and the armed lamp, and a PG7 gland for the loop cable to the PG9 gland in the front rim bar.
- Decided: git keeps STEP, drawings and renders and ignores STL (they are rebuilt).
