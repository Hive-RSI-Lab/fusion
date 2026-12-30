# cw-bleeder

In-oil bleeder for one Cockcroft-Walton capacitor: 10 × 100 MΩ CRHV2512 in
series (1 GΩ) between two M4 ring-lug eyelets. Six are built, one bolted
straight across each CW capacitor's two terminals. At 20 kV per stage it
draws 20 µA, which puts 2 kV and 40 mW on each resistor (part rating: 3 kV,
1 W).

## Board

- Outline 62 × 54 mm, 2 layers, 1.6 mm FR4, 2 mm corner radius.
- Two columns of five resistors at a 9 mm pitch. Column A (R1-R5) runs down from H1 and column B (R6-R10) runs up to H2. A U-turn track joins them at the bottom.
- Routed notch: 2 mm wide, from the top edge 42 mm down between the columns (Edge.Cuts).
- Holes, measured from the outline's top-left corner:
  - H1 (node A) at (6, 7);
  - H2 (node B) at (56, 7), 50 mm from H1 centre to centre.
  - Both use the MountingHole_4.3mm_M4_Pad footprint: 4.3 mm plated hole with an 8.6 mm pad on both sides.
  - They match the 50 mm terminal pitch of the stacked TDK UHV-6A capacitors.
- Height including parts: 1.6 mm board + 0.6 mm parts ≈ 2.2 mm; ≈ 6 mm with M4 nuts and lugs.

## Measured on the layout (kicad/gen/hv_measure.py → reports/hv-creepage.json)

| Pair | ΔV | Through oil | Along the surface |
|---|---|---|---|
| A to B, the open end, across the notch | 20 kV | 22.5 mm = 0.89 kV/mm | 75.8 mm = 0.26 kV/mm (3.8 mm/kV) |
| Worst adjacent node pair (across one resistor's own pads) | 2 kV | 4.86 mm = 0.41 kV/mm | 0.41 kV/mm |
| Worst non-adjacent pair | 4 kV | 12.6 mm | 12.6 mm = 0.32 kV/mm |

- Limits (HV-DESIGN.md §8): ≤ 2 kV/mm across an oil gap, ≤ 1 kV/mm along a surface.
- The coordinator's target of ≥ 1 mm/kV between the rows at the open end is met.
- Hole to hole across the board face: 50 mm centre to centre, 41.4 mm edge to edge in a straight line. The notch makes the surface path 75.8 mm.

## Flow and results

- Generator: `kicad/gen/root.py` (schematic), `kicad/gen/layout.py` (placement and straight tracks).
- HV rules: `kicad/gen/hv_rules.py` reads `kicad/hv_nets.json` and adds the oil block to `kicad/cw-bleeder.kicad_dru`. It sets 0.5 mm/kV clearance and 1 mm/kV creepage for each net pair, which KiCad's creepage check runs.
- Measurement: `kicad/gen/hv_dump.py` (KiCad python) then `kicad/gen/hv_measure.py` (shapely).
- Gates (reports/):
  - ERC PASS
  - sim_due PASS (n/a)
  - place PASS
  - drc_routed PASS (0 errors, 0 warnings, 0 unconnected, 0 parity issues)
  - verify PASS
  - dfm PASS
- Fab package: `fab/cw-bleeder_gerbers.zip`, `fab/BOM.csv`, `fab/CPL.csv`.

## BOM (per board; 6 boards)

| Part | MPN | LCSC | Qty | Unit USD |
|---|---|---|---|---|
| 100 MΩ 1 % 3 kV 2512 | CRHV2512AF100MFKE5 | C2073729 | 10 | 2.91 |

## Decided

- Decided: two vertical columns with the U-turn at the bottom and a notch between them (62 × 54 mm), not two horizontal rows (about 60 × 25 mm).
  - The eyelets must be the chain's two ends and 50 mm apart. Horizontal rows with a U-turn would put both ends on the same short side.
  - With columns, one hangs under each eyelet.
  - The board is 54 mm tall, within the capacitor's 60 mm diameter.
- Decided: 9 mm resistor pitch. At 8 mm the parts' silkscreen boxes touched and DRC flagged them.
- Decided: hand-placed straight tracks rather than route_auto (a single chain).
- Decided: oil spacing as per-pair DRC rules rather than rules_gen voltages, which are IPC-2221 in air only.

## Unverified

- Fit against the real stack: the capacitor terminal thread and lug stack-up, and whether the board can lie flat at the 50 mm pitch next to the brass spacers.
- Whether to conformal-coat the board. Oil impregnation is assumed; no coating is in the fab files.
- No silkscreen labels A and B yet beyond the reference designators.
