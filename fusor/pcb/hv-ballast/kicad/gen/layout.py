"""hv-ballast hand layout (KiCad python: kicad-10.0.6/bin/python3.11).

130 x 280 mm, 105 x MOF3WS 470R in 21 rows of 5 (part pitch 23 mm, row
pitch 12 mm), a serpentine: odd rows run left to right, even rows right to
left, joined by short vertical U-turn tracks at the row ends. Between every
two rows a 2 mm routed slot (closed Edge.Cuts rectangle) runs from the
U-turn end to 4 mm short of the open edge, so the surface path between the
two row ends that differ most (10 parts, 2.5 kV in the arc case) goes
round the slot end. H1 (IN) and H2 (OUT) are M4 ring-lug eyelets at the
two ends; H3..H6 are bare M4 holes in the corners for the standoffs that
stack the two boards.

Run from the board folder after board_init:
  ~/tools/hive-tools/kicad-10.0.6/bin/python3.11 kicad/gen/layout.py
"""
import sys
from pathlib import Path

import pcbnew

BOARD = Path(__file__).resolve().parents[2]
PCB = BOARD / "kicad" / "hv-ballast.kicad_pcb"
X0, Y0 = 88.75, 5.0          # outline top-left from board_init
W, H = 130.0, 280.0
TRACK_W = 1.0
XS = [19.0 + 23.0 * i for i in range(5)]      # part centres in a row
ROWS = 21
YS = [20.0 + 12.0 * k for k in range(ROWS)]   # row centres
PAD_L, PAD_R = XS[0] - 9.75, XS[-1] + 9.75    # 9.25, 120.75
SLOT_W = 2.0
BRIDGE = 4.0                                   # board left at the open end
SLOT_TO_UTURN = 3.75                           # slot end to U-turn centre
HOLES = {"H1": (26.0, 8.0), "H2": (104.0, 272.0),
         "H3": (6.0, 6.0), "H4": (124.0, 6.0),
         "H5": (6.0, 274.0), "H6": (124.0, 274.0)}
LABELS = {"IN": (36.0, 8.0), "OUT": (92.0, 272.0),
          "hv-ballast 105 x 470R 3W (2 boards in series)": (65.0, 2.5)}


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))


def main():
    b = pcbnew.LoadBoard(str(PCB))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for t in list(b.GetTracks()):
        b.Remove(t)
    for d in list(b.GetDrawings()):      # old slots and labels from this script
        if (d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE"
                and d.GetShape() == pcbnew.SHAPE_T_RECT) or \
                (d.GetClass() == "PCB_TEXT" and d.GetText() in LABELS):
            b.Remove(d)
    for k in range(ROWS):
        for j in range(5):
            n = 5 * k + j + 1
            f = fps[f"R{n}"]
            if f.IsFlipped():
                f.SetLayerAndFlip(pcbnew.F_Cu)
            ltr = k % 2 == 0
            f.SetOrientationDegrees(0 if ltr else 180)
            f.SetPosition(P(XS[j] if ltr else XS[4 - j], YS[k]))
    for ref, (x, y) in HOLES.items():
        fps[ref].SetPosition(P(x, y))

    def pad(ref, num):
        return fps[ref].FindPadByNumber(num)

    def track(pts, net):
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(a)
            t.SetEnd(c)
            t.SetWidth(pcbnew.FromMM(TRACK_W))
            t.SetLayer(pcbnew.F_Cu)
            t.SetNet(net)
            b.Add(t)

    assert pad("R1", "1").GetPosition().x < pad("R1", "2").GetPosition().x
    assert pad("R6", "1").GetPosition().x > pad("R6", "2").GetPosition().x
    for n in range(1, 105):
        p0, p1 = pad(f"R{n}", "2"), pad(f"R{n + 1}", "1")
        track([p0.GetPosition(), p1.GetPosition()], p0.GetNet())
    # eyelets
    h1, r1 = pad("H1", "1"), pad("R1", "1")
    track([P(26, 8), P(26, 13), P(PAD_L, 13), r1.GetPosition()], h1.GetNet())
    h2, r105 = pad("H2", "1"), pad("R105", "2")
    track([r105.GetPosition(), P(PAD_R, 267), P(104, 267), P(104, 272)],
          h2.GetNet())
    # slots between rows k and k+1; the U-turn is on the right after an
    # odd (left-to-right) row, on the left after an even one
    for k in range(ROWS - 1):
        yc = YS[k] + 6.0
        if k % 2 == 0:          # U-turn right, open end left
            x0, x1 = BRIDGE, PAD_R - SLOT_TO_UTURN
        else:
            x0, x1 = PAD_L + SLOT_TO_UTURN, W - BRIDGE
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.05))
        s.SetStart(P(x0, yc - SLOT_W / 2))
        s.SetEnd(P(x1, yc + SLOT_W / 2))
        b.Add(s)
    for txt, (x, y) in LABELS.items():
        t = pcbnew.PCB_TEXT(b)
        t.SetText(txt)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(P(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.5), pcbnew.FromMM(1.5)))
        t.SetTextThickness(pcbnew.FromMM(0.2))
        b.Add(t)
    b.Save(str(PCB))
    print("layout ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
