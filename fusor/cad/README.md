# F1 fusor CAD

Parametric build123d models of the F1 garage D-D fusor: chamber, HV stack,
ports, pumps, stand, interlocked cage, HV oil tank and controller enclosure.
Bought parts are modelled to catalogue dimensions; every custom part has a
dimensioned drawing, a material and a quantity. Read `../safety.md` first;
the shielding and clearances here come from it. Interfaces (signals, earth
point, enclosure position) are in `../INTERFACES.md`.

## Build

```
./build.sh            # everything: STEP, STL, drawings, renders, then the tests
./build.sh --quick    # STEP/STL only, then the tests
```

It needs build123d, matplotlib and pytest. In the lab these come from the
`mech` module (`~/modules/mech/bin/mech python`); elsewhere set `MECH` to any
command that runs a Python with those packages, e.g. `MECH=python3 ./build.sh`.
A full build takes about 30 s plus about 20 s of tests.

Output in `out/`:

| path | what |
|---|---|
| `step/<part>.step` | each custom part in its own frame |
| `step/assembly.step` | the whole machine, placed |
| `stl/<part>.stl` | each custom part (printed parts at 0.05 mm tolerance) |
| `drawings/<part>.pdf` | dimensioned drawing per custom part: 3 views + iso, key dimensions, material, qty, notes |
| `renders/*.png` | iso, iso_cage, front, side, top, chamber, hv_stack |
| `parts.csv` | every assembly item: group, potential (ground/hv/insulator/none), bought/custom, bounding box |

Git keeps drawings, renders, `parts.csv` and STEP. It ignores `out/stl/` except
the two printed enclosure parts; `./build.sh` remakes the rest.

## Frame

Millimetres. The chamber centre is the origin and the floor is z = -1000. +Z
is up. The six arms of the cross are +X, -X, +Y, -Y, +Z and -Z. The cage door
and the controller box are on the -Y side.

| arm | what is on it |
|---|---|
| +Z | 6.00-2.75 reducer, then HV feedthrough with the lead collar |
| -Z | 6.00-4.50 reducer, then turbo with the lead band. Rough pump is on the shelf |
| +X | 6.00-2.75 reducer, then viewport, then lead-glass shield, then camera hood |
| -X | 6.00-2.75 reducer, then 2.75 tee, then Pirani + capacitance gauge on KF16 |
| +Y | 6.00-2.75 reducer, then D2 leak valve |
| -Y | 6.00 blank (faces the door) |

The He-3 tube sits in its HDPE moderator, beside the chamber.

## Bought parts (modelled)

Dimensions and their sources live in `fusor_cad/catalog.py`, one place per
part. Prices and links are in `../BOM.csv`.

| item | modelled as | dimension source |
|---|---|---|
| cross | 6.00 CF 6-way, 304 SS, 270 mm face to face | Metallic Flex CF table |
| reducer ×5 | zero-length 6.00-2.75 (×4), 6.00-4.50 (×1) | Accu-Glass 200317; thickness assumed 0.88 in. |
| blank-Y | 6.00 CF blank | ConFlat std |
| hv_feedthrough, hv_pin | 50 kV single-pin, 2.75 CF, 1.245 in. plug, 0.062 in. pin | SST KT44581 / SST HV datasheet; lengths are envelopes |
| viewport | 2.75 CF zero-length, 1.40 in. view | Accu-Glass 112402 |
| lead_glass | 2 mm Pb-eq. shield, 2.75 CF | Accu-Glass 115001 LGS-150-275; thickness assumed |
| gauge_tee | 2.75 CF tee | Nor-Cal 3T-150 class |
| kf16_pirani, kf16_cdg | 2.75 CF to KF16 adapter | Nor-Cal ANC-NW-16-275 class |
| pirani, cdg | gauge envelopes | Pfeiffer TPR 280 / Inficon CDG025D class |
| leak_valve | envelope on 2.75 CF | class |
| turbo | 97 mm body, 155.2 mm, DN63 CF-F | Pfeiffer HiPace 80 manual |
| rough_pump | 385 × 210 × 315 mm box | VEVOR VP245 page |
| he3_tube | 1 in. × 200 mm | surplus class |

## Custom parts (19, each with a drawing)

| part | qty | material |
|---|---|---|
| grid | 1 | Tantalum wire 1.0 mm (practice grid: 304 SS wire 1.0 mm), 38 mm sphere, 4 rings |
| stalk_rod | 1 | 316 SS rod 3.2 mm |
| stalk_sleeve | 1 | Alumina 99.5 % tube 6.35 OD × 3.4 ID |
| coupler | 1 | 303 SS, edges radiused 1 mm |
| ft_collar | 1 | 6061-T6 cup with a 3 mm lead sleeve inside |
| turbo_band | 1 | 1.6 mm lead sheet in a 1.0 mm 6061 split sleeve, two hose clamps |
| camera_hood | 1 | 6061-T6, black anodised |
| top_plate | 1 | 6061-T6 plate 10 mm, 500 × 500 |
| saddle | 4 | 6061-T6 block with a 2 mm silicone pad |
| shelf | 1 | 6061-T6 plate 6 mm |
| leg | 4 | 30 × 30 T-slot aluminium, ends tapped M8 (plus 8 rails of 440 mm) |
| cage_frame | 1 | 30 × 30 T-slot, galvanised welded mesh panels, each bonded to earth |
| door | 1 | 25 × 25 × 2 steel tube frame with mesh, tongue interlock switch |
| tank_body | 1 | 5052-H32 aluminium 3 mm, TIG welded, 650 × 290 × 250 inside, kerosene/chalk leak test |
| tank_lid | 1 | 5052 aluminium 8 mm, 3 mm nitrile gasket |
| bushing | 1 | Acetal (POM), 280 mm creepage path, bore potted with Sylgard 184 |
| encl_base | 1 | PETG, printed |
| encl_lid | 1 | PETG, printed. Holes for the E-stop and key switch |
| moderator | 1 | HDPE (or 6 glued layers of 3/4 in. sheet) |

## Checks (`tests/test_cad.py`, run by `./build.sh`)

| test | what it checks |
|---|---|
| all_valid | every assembly item is a valid solid with positive volume |
| grid_centred | the grid sphere is centred on the chamber centre within 1 mm |
| cathode_clear_of_chamber | the grid, stalk and coupler are ≥ 20 mm from the grounded chamber |
| no_interference | no two items overlap by more than 1 mm³, except listed mating joints |
| hv_terminal_air_gap | the air-side HV terminal is ≥ 100 mm from every earthed part |
| inside_cage | chamber, HV, port, pump, detector and tank items lie inside the cage |
| controller_outside_cage | the controller enclosure is outside the -Y face |
| bushing_creepage | the tank bushing creepage path is ≥ 250 mm (it is 280 mm) |
| tank_fits_boards | the tank is at least boards.md's 650 × 290 × 240 inside, oil ≥ 215 mm deep (25-45 L) with ≥ 25 mm head space, and the bushing sits over the cathode node with its spigot ≥ 20 mm under the oil |
| shielding_present | the lead-glass shield, feedthrough lead collar and turbo lead band are in the assembly; the glass covers the viewport flange |
| metal_earthed | every chamber, stand, cage and tank metal part, and each shield, is at ground potential |
| hv_inside_earthed_barrier | nothing at HV potential reaches past the cage walls |
| printable | the two printed parts pass the `mech` module's printability check |
| spec_dims_resolved | every named dimension in a part spec resolves to a positive constant |

## Not modelled

- HV cable and its corona ball
- D2 lecture bottle and the gas train (regulator, relief valve, orifice, D2_VALVE): `../safety.md` s.6.1
- DN63CF manual gate valve between the 6.00-4.50 reducer and the turbo, and the KF16 foreline valve. A gate valve fits in the 192 mm gap above the rough pump if it is ≤ 100 mm face to face; check the bought valve before ordering
- Hoses, KF clamps and bolts
- Switch bodies: E-stop, key switch, door switch
- Board outlines: the enclosure bosses are placeholders; `boards.md` (electronics track) sets the tank but not yet the controller board
- HV multiplier inside the tank: electronics track (`boards.md`); the tank gives it room and puts the bushing over its cathode node
- Cable trays

## Decided

- Decided: the controller enclosure is outside the cage at the door (-Y). HV is raised only from the wired USB operator station (≤ 5 m cable with a USB isolator, beside the second E-stop and the key, at the 3 m radiation line); Wi-Fi can only watch and stop. Nobody reaches inside the cage while it is live.
- Decided: the cage is 1300 × 900 × 1700 mm, built from T-slot and mesh with a 600 mm interlocked door. Every panel is bonded to the single earth point.
- Decided: practice grids are 304 SS wire. The tantalum grid comes once the glow is right.
- Decided: added X-ray shielding: a lead-glass shield on the viewport, a 3 mm lead collar on the feedthrough and a 1.6 mm lead band on the turbo. Sizes are confirmed or changed by the survey in `../safety.md` s.9.
- Decided: the HV exit is an acetal bushing with skirts, giving 280 mm of creepage against a 250 mm test floor (7 mm/kV at 40 kV, 5.8 mm/kV at the 48 kV most the hardware trip is ever set to).
- Decided: assumed thicknesses (reducers, lead-glass shield) and gauge envelopes are flagged in `catalog.py`. Confirm them against the delivered parts before machining anything that mates with them.
- Decided: the oil tank is 650 × 290 × 250 inside, sized to `boards.md` (the finished hv-ballast and hv-metering boards set the length; the layout needs 240 high once every HV item stands 60 mm up on its standoffs); oil 215 mm deep, 40.5 L gross and about 38.7 L to fill, with 35 mm head space. The bushing sits over the cathode node at (+265, -30) from the tank centre and its 80 mm spigot ends about 37 mm under the oil.
- Decided: the tank's penetrations follow `boards.md` s.5. The LV primary feedthrough (two studs) and the 4-pin sense feedthrough are pads at z 150 on the T1-end wall, with an M8 star-point stud above the oil line. The KSD301 oil-temperature switch clamps to a solid pad on the outside of the other end wall, below the oil, so the tank has no thermowell hole and nothing for temperature enters the oil. The lid keeps only the bushing and the fill/breather plug.
- Decided: the tank stands with its length along Y (rotated 90°, T1 and LV end toward the door side), centred at x 560. Lengthwise along X its 706 mm lid would not fit the 600 mm between the stand and the +X panel; along Y it fits the 900 mm cage depth with no cage change. The bushing lands about 185 mm from the +Y mesh (it was 100 mm from the +X mesh). The inverter box (not modelled) goes beside the tank on the -X side (about 135 mm free between the tank flange and the stand legs) or outside the cage with the LV leads through a gland.
- Decided: the turbo gets a manual DN63CF gate valve as a throttle and isolation valve, and the foreline a KF16 valve (envelopes not yet modelled; see Not modelled).
- Decided: git keeps STEP, drawings and renders; it ignores most STL (they are rebuilt).
