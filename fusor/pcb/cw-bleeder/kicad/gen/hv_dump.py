"""Dump the board outline and each net's copper as polygons for hv_measure.py.

KiCad python (kicad-10.0.6/bin/python3.11), run from the board folder:
  python3.11 kicad/gen/hv_dump.py   -> reports/hv-geom.json
"""
import json
import sys
from pathlib import Path

import pcbnew

BOARD = Path(__file__).resolve().parents[2]


def poly_set(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        ring = [(pcbnew.ToMM(o.CPoint(j).x), pcbnew.ToMM(o.CPoint(j).y))
                for j in range(o.PointCount())]
        holes = []
        for h in range(ps.HoleCount(i)):
            hh = ps.Hole(i, h)
            holes.append([(pcbnew.ToMM(hh.CPoint(j).x), pcbnew.ToMM(hh.CPoint(j).y))
                          for j in range(hh.PointCount())])
        out.append({"ring": ring, "holes": holes})
    return out


def main():
    pcb = next((BOARD / "kicad").glob("*.kicad_pcb"))
    b = pcbnew.LoadBoard(str(pcb))
    outline = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outline, False)
    nets = {}
    err = pcbnew.FromMM(0.005)
    for f in b.GetFootprints():
        for p in f.Pads():
            if not p.GetNetname():
                continue
            ps = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(ps, pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu)
                                      else pcbnew.B_Cu, 0, err, pcbnew.ERROR_INSIDE)
            nets.setdefault(p.GetNetname(), []).extend(poly_set(ps))
    for t in b.GetTracks():
        ps = pcbnew.SHAPE_POLY_SET()
        t.TransformShapeToPolygon(ps, t.GetLayer(), 0, err, pcbnew.ERROR_INSIDE)
        nets.setdefault(t.GetNetname(), []).extend(poly_set(ps))
    out = {"board": pcb.name, "outline": poly_set(outline), "nets": nets}
    (BOARD / "reports" / "hv-geom.json").write_text(json.dumps(out))
    print(json.dumps({"nets": len(nets), "outlines": len(out["outline"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
