"""hv-metering hand layout (KiCad python: kicad-10.0.6/bin/python3.11).

320 x 40 mm. The 30 x CRHV2512 100M chain runs in one straight line along
y = 8 from the HV_IN eyelet (H1, x = 8) to the low end (R30 pad 2 at
x = 283), 9 mm part pitch, 2.0 kV per part at 60 kV. Everything else sits
in the low-end block at x >= 262 (>= 250 mm from the HV_IN eyelet's edge):
the divider foot (100k, 90 V GDT, 1k, SMBJ5.0CA to J_OUT pin 1), the
return shunt (COM eyelet H2, 2 x 200R, 90 V GDT, 1k, SMBJ5.0CA to J_OUT
pin 2), the EARTH eyelet H3, J_OUT (J1) and two bare M4 holes (H4, H5)
that hold the low end. A 2 mm routed slot (closed Edge.Cuts rectangle,
x 240..285, y 14..16) runs between the last chain parts and the shunt
block. No copper within 40 mm of HV_IN except the chain.

Run from the board folder after board_init:
  ~/tools/hive-tools/kicad-10.0.6/bin/python3.11 kicad/gen/layout.py
"""
import json
import sys
from pathlib import Path

import pcbnew

BOARD = Path(__file__).resolve().parents[2]
PCB = BOARD / "kicad" / "hv-metering.kicad_pcb"
X0, Y0 = json.loads((BOARD / "reports" / "board-init.json").read_text())[
    "outline_origin"]
CHAIN_W, LOW_W = 1.0, 0.5
CHAIN_Y = 8.0
CHAIN_X = [15.0 + 9.0 * k for k in range(30)]
SLOT = (240.0, 14.0, 285.0, 16.0)
# ref: (x, y, rotation, which side pad 1 must be on: L, R, T, B)
PLACE = {
    "H1": (6.0, 8.0, 0, None), "H2": (267.0, 23.0, 0, None),
    "H3": (267.0, 34.0, 0, None), "H4": (311.0, 7.5, 0, None),
    "H5": (311.0, 24.0, 0, None),
    "R34": (288.5, 13.0, 90, "T"), "R31": (293.0, 11.0, 90, "T"),
    "GDT1": (300.0, 7.0, 0, "L"), "D1": (303.0, 18.0, 0, "L"),
    "R32": (274.0, 28.5, 90, "T"), "R33": (279.0, 28.5, 90, "T"),
    "GDT2": (286.0, 28.5, 90, "T"), "R35": (287.0, 21.5, 0, "L"),
    "D2": (293.0, 28.5, 90, "T"), "J1": (306.0, 34.0, 0, "L"),
}
VIA = (295.5, 21.5)
# reference texts moved clear of the neighbours' silk (rotated parts)
REFS = {"R32": (274.0, 35.3), "R33": (279.0, 35.3), "GDT2": (285.5, 35.3),
        "D2": (291.5, 35.3)}
EARTH_X, EARTH_Y = 316.5, 37.5
LABELS = {"HV_IN 60 kV": (8.0, 16.0), "COM": (257.0, 23.0),
          "EARTH": (256.0, 34.0),
          "hv-metering 30 x 100M (3 G) divider + 100R shunt, in oil":
              (130.0, 30.0),
          "J_OUT 1 MON_HV 2 MON_I 3 EARTH 4 SHIELD": (220.0, 37.0)}


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))


def main():
    b = pcbnew.LoadBoard(str(PCB))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    # list everything before the first Remove: after it swig can no longer
    # list the board's items in this KiCad build
    old_tracks, old_drawings = list(b.GetTracks()), list(b.GetDrawings())
    for d in old_drawings:               # old slot and labels from this script
        if (d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == "PCB_SHAPE"
                and d.GetShape() == pcbnew.SHAPE_T_RECT) or \
                (d.GetClass() == "PCB_TEXT" and d.GetText() in LABELS):
            b.Remove(d)
    for t in old_tracks:
        b.Remove(t)

    def pp(ref, num):
        v = fps[ref].FindPadByNumber(num).GetPosition()
        return pcbnew.ToMM(v.x) - X0, pcbnew.ToMM(v.y) - Y0

    def put(ref, x, y, rot, side=None):
        f = fps[ref]
        if f.IsFlipped():
            f.SetLayerAndFlip(pcbnew.F_Cu)
        f.SetPosition(P(x, y))
        f.SetOrientationDegrees(rot)
        if side:
            (x1, y1), (x2, y2) = pp(ref, "1"), pp(ref, "2")
            ok = {"L": x1 < x2, "R": x1 > x2, "T": y1 < y2, "B": y1 > y2}[side]
            if not ok:
                f.SetOrientationDegrees(rot + 180)

    for k, x in enumerate(CHAIN_X):
        put(f"R{k + 1}", x, CHAIN_Y, 0, "L")
    for ref, (x, y, rot, side) in PLACE.items():
        put(ref, x, y, rot, side)
    for ref, (x, y) in REFS.items():
        r = fps[ref].Reference()
        r.SetPosition(P(x, y))
        r.SetTextAngleDegrees(0)
    j = [pp("J1", str(n)) for n in range(1, 5)]
    assert j[0][0] < j[1][0] < j[2][0] < j[3][0], j

    def net(ref, num):
        return fps[ref].FindPadByNumber(num).GetNet()

    def track(pts, n, w=LOW_W, layer=pcbnew.F_Cu):
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(P(*a))
            t.SetEnd(P(*c))
            t.SetWidth(pcbnew.FromMM(w))
            t.SetLayer(layer)
            t.SetNet(n)
            b.Add(t)

    # the chain: HV_IN eyelet -> R1 -> ... -> R30 -> DIV_LO
    track([(6.0, CHAIN_Y), pp("R1", "1")], net("H1", "1"), CHAIN_W)
    for k in range(1, 30):
        track([pp(f"R{k}", "2"), pp(f"R{k + 1}", "1")], net(f"R{k}", "2"),
              CHAIN_W)
    # divider foot: DIV_LO along y = 8 to GDT1, stubs to R34 and R31
    dl = net("R30", "2")
    g1 = pp("GDT1", "1")
    track([pp("R30", "2"), (g1[0], CHAIN_Y)], dl)
    for ref in ("R34", "R31"):
        x, y = pp(ref, "1")
        track([(x, CHAIN_Y), (x, y)], dl)
    # EARTH: R31 and GDT1 to a y = 14.5 run, right-hand riser, bottom bus
    ea = net("H3", "1")
    r31 = pp("R31", "2")
    g12 = pp("GDT1", "2")
    track([r31, (r31[0], 14.5), (EARTH_X, 14.5)], ea)
    track([g12, (g12[0], 14.5)], ea)
    track([(EARTH_X, 14.5), (EARTH_X, EARTH_Y), (267.0, EARTH_Y)], ea)
    d12 = pp("D1", "2")
    track([d12, (EARTH_X, d12[1])], ea)
    for ref, num in (("R32", "2"), ("R33", "2"), ("GDT2", "2"), ("D2", "2"),
                     ("J1", "3"), ("J1", "4")):
        x, y = pp(ref, num)
        track([(x, y), (x, EARTH_Y)], ea)
    # MON_HV: R34 pad 2 -> D1 pad 1, branch down to J1 pin 1
    mh = net("R34", "2")
    r34 = pp("R34", "2")
    d11 = pp("D1", "1")
    track([r34, (r34[0], d11[1]), d11], mh)
    track([(j[0][0], d11[1]), j[0]], mh)
    # COM: eyelet H2 -> bus at y = 21.5 -> R35 pad 1; shunt and GDT2 stubs
    co = net("H2", "1")
    r35 = pp("R35", "1")
    track([(267.0, r35[1]), r35], co)
    for ref in ("R32", "R33"):
        x, y = pp(ref, "1")
        track([(x, y), (x, r35[1])], co)
    g21 = pp("GDT2", "1")
    track([(r35[0], g21[1]), r35], co)
    # MON_I: R35 pad 2 -> D2 pad 1, via, B.Cu under MON_HV to J1 pin 2
    mi = net("R35", "2")
    r352 = pp("R35", "2")
    d21 = pp("D2", "1")
    track([r352, (d21[0], r352[1]), d21], mi)
    track([(d21[0], r352[1]), VIA], mi)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(*VIA))
    v.SetWidth(pcbnew.FromMM(0.8))
    v.SetDrill(pcbnew.FromMM(0.4))
    v.SetNet(mi)
    b.Add(v)
    track([VIA, (j[1][0], VIA[1]), j[1]], mi, layer=pcbnew.B_Cu)

    x0, y0, x1, y1 = SLOT
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.05))
    s.SetStart(P(x0, y0))
    s.SetEnd(P(x1, y1))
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
    print(json.dumps({"layout": "ok", "J1": j,
                      "pads": {r: [pp(r, "1"), pp(r, "2")] for r in PLACE
                               if not r.startswith(("H", "J"))}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
