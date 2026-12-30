"""cw-bleeder hand layout (KiCad python: kicad-10.0.6/bin/python3.11).

62 x 54 mm, two columns of five 100M CRHV2512 joined by a U-turn at the
bottom. H1 (node A) and H2 (node B) are M4 ring-lug eyelets 50 mm apart
centre to centre on the top edge: the board bolts straight across one CW
capacitor's terminals. A 2 mm routed notch from the top edge down the
middle (cut by board_init --cutout 30,0,2,42) puts the surface path from
the A column to the B column around its bottom end.

Run from the board folder:
  ~/tools/hive-tools/kicad-10.0.6/bin/python3.11 kicad/gen/layout.py
"""
import sys
from pathlib import Path

import pcbnew

BOARD = Path(__file__).resolve().parents[2]
PCB = BOARD / "kicad" / "cw-bleeder.kicad_pcb"
X0, Y0 = 10.2, 5.0          # outline top-left from board_init
TRACK_W = 0.6
PITCH = 9.0                 # resistor pitch along a column
YS = [9.0 + PITCH * i for i in range(5)]
COL_A, COL_B = 18.0, 44.0   # column x (board coords)
HOLES = {"H1": (6.0, 7.0), "H2": (56.0, 7.0)}
UTURN_Y = 50.5


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))


def main():
    b = pcbnew.LoadBoard(str(PCB))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for t in list(b.GetTracks()):
        b.Remove(t)
    # column A runs down (R1..R5, pin 1 on top); column B runs up
    # (R6 at the bottom .. R10 at the top, pin 1 at the bottom).
    for i in range(5):
        for ref, x, y, rot in ((f"R{i + 1}", COL_A, YS[i], 270),
                               (f"R{10 - i}", COL_B, YS[i], 90)):
            f = fps[ref]
            f.SetOrientationDegrees(rot)
            f.SetPosition(P(x, y))
    for ref, (x, y) in HOLES.items():
        fps[ref].SetPosition(P(x, y))
    for f in fps.values():
        f.SetLayerAndFlip(pcbnew.F_Cu) if f.IsFlipped() else None

    def pad(ref, num):
        return fps[ref].FindPadByNumber(num)

    def track(a, bpos, net):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(a)
        t.SetEnd(bpos)
        t.SetWidth(pcbnew.FromMM(TRACK_W))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(net)
        b.Add(t)

    # check orientation: R1 pin 1 must be above pin 2
    a1, a2 = pad("R1", "1").GetPosition(), pad("R1", "2").GetPosition()
    assert a1.y < a2.y, "R1 pin 1 not on top"
    b1, b2 = pad("R10", "1").GetPosition(), pad("R10", "2").GetPosition()
    assert b1.y > b2.y, "R10 pin 1 not at the bottom"
    chain = [f"R{i}" for i in range(1, 11)]
    for r0, r1 in zip(chain, chain[1:]):
        p0, p1 = pad(r0, "2"), pad(r1, "1")
        if r0 == "R5":          # U-turn along the bottom
            q0 = pcbnew.VECTOR2I(p0.GetPosition().x, pcbnew.FromMM(Y0 + UTURN_Y))
            q1 = pcbnew.VECTOR2I(p1.GetPosition().x, pcbnew.FromMM(Y0 + UTURN_Y))
            for s, e in ((p0.GetPosition(), q0), (q0, q1), (q1, p1.GetPosition())):
                track(s, e, p0.GetNet())
        else:
            track(p0.GetPosition(), p1.GetPosition(), p0.GetNet())
    # eyelets to the column tops
    for h, r, num in (("H1", "R1", "1"), ("H2", "R10", "2")):
        hp, rp = pad(h, "1"), pad(r, num)
        corner = pcbnew.VECTOR2I(hp.GetPosition().x, rp.GetPosition().y)
        track(hp.GetPosition(), corner, hp.GetNet())
        track(corner, rp.GetPosition(), hp.GetNet())
    b.Save(str(PCB))
    print("layout ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
