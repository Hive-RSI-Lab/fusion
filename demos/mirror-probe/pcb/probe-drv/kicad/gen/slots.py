"""slots.py - routed slots under the two 2512 resistors on /PROBE
(safety.md M6; the glow-ctl pattern).

Run with KiCad's python (pcbnew). The parts are found by net, not by ref:
every R2512 footprint with a pad on /PROBE (R_PROT 1 kOhm 2 W and the
HV121 10 MOhm divider top). Each slot is a closed Edge.Cuts rectangle
SLOT_W wide, centred between the two pads and SLOT_L long across the part,
so the surface path between the pads (and under the body, where conformal
coat does not reach) goes around the slot ends. The R2512 pads sit at
+-3.07 mm, 1.283 mm wide: the inner pad edges are at +-2.43 mm, so a
1.5 mm slot leaves 1.68 mm of board to each pad.

Re-running replaces the slots this script drew (Edge.Cuts rectangles whose
centre lies between the pads of one of these parts) and leaves the board
outline alone.

usage: python3 slots.py PATH/TO/probe-drv.kicad_pcb
"""
import sys

import pcbnew

NET = "/PROBE"
SLOT_W = 1.5     # mm, across the resistor axis
SLOT_L = 8.0     # mm, along the pads; the pads are 3.456 mm tall


def mm(v):
    return pcbnew.ToMM(v)


def targets(b):
    out = []
    for fp in b.GetFootprints():
        if "R2512" not in fp.GetFPIDAsString():
            continue
        if any(p.GetNetname() == NET for p in fp.Pads()):
            out.append(fp)
    return out


def main(path):
    b = pcbnew.LoadBoard(path)
    fps = targets(b)
    if len(fps) != 2:
        raise SystemExit(f"expected 2 R2512 parts on {NET}, found {len(fps)}")
    centres = []
    for fp in fps:
        p1 = fp.FindPadByNumber("1").GetPosition()
        p2 = fp.FindPadByNumber("2").GetPosition()
        centres.append((fp, mm(p1.x + p2.x) / 2, mm(p1.y + p2.y) / 2))
    for d in list(b.GetDrawings()):
        if (d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE"
                and d.GetShape() == pcbnew.SHAPE_T_RECT):
            c = d.GetBoundingBox().GetCenter()
            if any(abs(mm(c.x) - cx) < 0.5 and abs(mm(c.y) - cy) < 0.5
                   for _f, cx, cy in centres):
                b.Remove(d)
    for fp, cx, cy in centres:
        deg = int(round(fp.GetOrientationDegrees())) % 180
        if deg not in (0, 90):
            raise SystemExit(f"{fp.GetReference()} is not axis-aligned")
        w, h = (SLOT_W, SLOT_L) if deg == 0 else (SLOT_L, SLOT_W)
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.05))
        s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(cx - w / 2),
                                   pcbnew.FromMM(cy - h / 2)))
        s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(cx + w / 2),
                                 pcbnew.FromMM(cy + h / 2)))
        b.Add(s)
        print(f"{fp.GetReference()}: slot {w}x{h} mm at ({cx:.2f}, {cy:.2f})")
    b.Save(path)


if __name__ == "__main__":
    main(sys.argv[1])
