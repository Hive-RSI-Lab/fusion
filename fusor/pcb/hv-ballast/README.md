# hv-ballast

The in-oil series ballast between the HV stack output and the cathode
feedthrough. HV-DESIGN.md §5 sets it at 210 × 470 Ω MOF 3 W in series
(98.7 kΩ). It is built as two identical boards of 105 parts each
(49.35 kΩ each), wired in series.

| Case | Per board | Per part |
|---|---|---|
| Arc (0.53 A) | 26.1 kV | 248.6 V, 12.7 mJ |
| Running (20 mA) | 0.99 kV | 9.4 V, 0.19 W |

## Board (one design, build 2)

- Outline 130 × 280 mm, 2 layers, 1.6 mm FR4, 3 mm corner radius. This fits the 140 mm wide 60 kV zone (each board ≤ 130 mm wide, ≤ 300 mm long).
- Layout: 21 rows of 5 resistors at a 23 mm pitch along the row and a 12 mm row pitch, run as a serpentine.
  - Row 1 runs left to right, row 2 right to left, and so on.
  - Straight tracks 1 mm wide join the parts, including the U-turns at the row ends.
- Routed slots (Edge.Cuts), 2 mm wide, run between every pair of rows. Each is open on the U-turn side of the row pair above it and leaves a 4 mm bridge at the other edge, so every surface path between rows goes round a slot end.
- Holes, measured from the outline's top-left corner:

| Hole | Position | Purpose | Footprint |
|---|---|---|---|
| H1 | (26, 8) | IN eyelet | MountingHole_4.3mm_M4_Pad: 4.3 mm plated, 8.6 mm pad |
| H2 | (104, 272) | OUT eyelet | as H1 |
| H3 | (6, 6) | corner standoff hole | MountingHole_4.3mm_M4, NPTH |
| H4 | (124, 6) | corner standoff hole | as H3 |
| H5 | (6, 274) | corner standoff hole | as H3 |
| H6 | (124, 274) | corner standoff hole | as H3 |

  Use nylon or PEEK standoffs and screws: the corners sit at chain potential.
- Height including parts: 1.6 mm board + 5 mm MOF body lying flat + about 2 mm of lead and solder below ≈ 9 mm. With the M4 lug hardware it is about 13 mm.

## Stacking the two boards

- Both boards stack in the same orientation, one above the other on standoffs at the 4 corner holes. Board 2 then sits a uniform 26.1 kV above board 1 at every point (arc case).
- The link from board 1 OUT (H2, far end) to board 2 IN (H1, near end) is a lead of insulated HV wire about 270 mm long. Route it outside the boards' footprint where the tank allows, or along the gap's centre line.

| Board pitch | Oil gap (body tops to the upper board's lead tips) | Field |
|---|---|---|
| 25 mm | ≈ 16.4 mm | ≈ 1.6 kV/mm: under the 2 kV/mm oil limit, above the 1.5 kV/mm design-table figure |
| 30 mm | ≈ 21.4 mm | ≈ 1.2 kV/mm (recommended) |

- Along a standoff (copper → hole edge → standoff → copper) the path is about 48 mm for 26 kV ≈ 0.54 kV/mm.
- Rejected: rotating board 2 by 180°. It would put board 2 OUT (52.2 kV) over board 1 IN (0 kV), 52 kV across one gap.

## Measured on the layout (kicad/gen/hv_measure.py → reports/hv-creepage.json)

Groups are the 21 rows (5 nodes each), with worst-case ΔV taken from arc voltages relative to IN; there are 210 pairs.

| Pair | ΔV | Through oil | Along the surface |
|---|---|---|---|
| Worst (row 1 to row 3, round a slot end at the U-turn) | 3.73 kV | 9.71 mm = 0.38 kV/mm | 14.2 mm = 0.26 kV/mm |
| Adjacent rows (spec: ≥ 8 mm creepage) | 2.49 kV | 9.71 mm | 14.2 mm min |
| Rows 2..19 to two rows on | 3.48 kV | 9.71 mm = 0.36 kV/mm | 14.2 mm = 0.25 kV/mm |
| IN end to OUT end (row 1 to row 21) | 26.1 kV | 225.7 mm = 0.12 kV/mm | 230.2 mm = 0.11 kV/mm |
| Across one resistor's own pads | 0.25 kV | 17.2 mm | |

Limits (HV-DESIGN.md §8): ≤ 2 kV/mm across an oil gap, ≤ 1 kV/mm along a surface. Every pair is under 0.4 kV/mm.

The spec's ≥ 52 mm surface path from IN to OUT is met: it is 230 mm per board, and the two boards are in series.

## Flow and results

- Generator: `kicad/gen/root.py` (schematic), `kicad/gen/layout.py` (KiCad python: placement, straight tracks, slots, labels).
- HV rules: `kicad/gen/hv_rules.py` reads `kicad/hv_nets.json` and appends 210 per-pair rules to `kicad/hv-ballast.kicad_dru`. Each rule sets 0.5 mm/kV clearance and 1 mm/kV creepage, with an 8 mm floor on creepage.
- Raw KiCad DRC: 0 violations, 0 unconnected, 0 parity issues.
- Gates (reports/):
  - erc PASS
  - sim_due PASS
  - place PASS
  - drc_routed PASS
  - verify PASS, with 105 warnings that C121824's ratings were not extracted from a datasheet
  - dfm PASS
- Fab package: `fab/hv-ballast_gerbers.zip`, `fab/BOM.csv`, `fab/CPL.csv` (BOM built for qty 2).

## BOM (per board; build 2 boards)

| Part | MPN | LCSC | Qty per board | Unit USD |
|---|---|---|---|---|
| 470 Ω 5 % 3 W metal oxide, axial | MOF3WS-470Ω±5%T | C121824 | 105 | 0.047 |

## Decided

- Decided: one 130 × 280 mm design built twice (2 × 105 × 470 Ω in series), not one 210-part board or two different designs. The tank's 60 kV zone limits each board to 130 mm wide. Spec change: pcb/README.md says each board is ≤ 220 × 160 mm. The tank-fit constraint (≤ 130 wide, ≤ 300 long) replaces that.
- Decided: a 21 × 5 serpentine with routed slots between rows, using hand-placed straight tracks (no route_auto for a single chain).
- Decided: oil spacing as per-pair DRC rules from hv_nets.json rather than rules_gen voltages, which are IPC-2221 in air only.
- Decided: stack in the same orientation and join the boards with an insulated HV link lead. A 30 mm board pitch is recommended over 25 mm.

## Unverified

- The MOF3WS pulse rating for 12.7 mJ / 248.6 V per part in a µs-scale arc. The datasheet's pulse curve was not checked, and verify could not extract ratings.
- The HV link lead's type, rating and path in the real tank.
- The standoff material and length (nylon or PEEK, 25-30 mm).
- Lead forming: whether the parts should sit 1-2 mm off the board for oil flow and cooling. The layout assumes they lie flat.
- No conformal coating is in the fab files; oil impregnation is assumed.
