"""slots.py - routed slots under the four HV divider resistors (safety.md:
slots under the dividers).

Run with KiCad's python (pcbnew). Each slot is a closed Edge.Cuts rectangle
SLOT_W wide, centred between the two pads of R44, R45, R50 and R51 and
SLOT_L long across the part, so the surface path between the pads (and under
the body, where conformal coat does not reach) goes around the slot ends.
The R2512 pads sit at +-3.07 mm, 1.283 mm wide: the inner pad edges are at
+-2.43 mm, so a 1.5 mm slot leaves 1.68 mm of board to each pad.

Re-running replaces the slots this script drew (Edge.Cuts rectangles inside
the HV area, x < HV_X1) and leaves the board outline alone.

usage: python3 slots.py PATH/TO/glow-ctl.kicad_pcb
"""
import sys

import pcbnew

REFS = ("R44", "R45", "R50", "R51")
SLOT_W = 1.5     # mm, across the resistor axis (x)
SLOT_L = 8.0     # mm, along y; the pads are 3.456 mm tall
HV_X1 = 140.0    # mm, right edge of the HV area


def mm(v):
    return pcbnew.ToMM(v)


def main(path):
    b = pcbnew.LoadBoard(path)
    old = list(b.GetDrawings())
    for d in old:
        if (d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE"
                and d.GetShape() == pcbnew.SHAPE_T_RECT
                and mm(d.GetBoundingBox().GetRight()) < HV_X1):
            b.Remove(d)
    for ref in REFS:
        fp = b.FindFootprintByReference(ref)
        if fp is None:
            raise SystemExit(f"{ref} not on the board")
        if int(round(fp.GetOrientationDegrees())) % 180 != 0:
            raise SystemExit(f"{ref} is not horizontal; the slot assumes it is")
        p1 = fp.FindPadByNumber("1").GetPosition()
        p2 = fp.FindPadByNumber("2").GetPosition()
        cx, cy = mm(p1.x + p2.x) / 2, mm(p1.y + p2.y) / 2
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.05))
        s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(cx - SLOT_W / 2),
                                   pcbnew.FromMM(cy - SLOT_L / 2)))
        s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(cx + SLOT_W / 2),
                                 pcbnew.FromMM(cy + SLOT_L / 2)))
        b.Add(s)
        print(f"{ref}: slot {SLOT_W}x{SLOT_L} mm at ({cx:.2f}, {cy:.2f})")
    b.Save(path)


if __name__ == "__main__":
    main(sys.argv[1])
