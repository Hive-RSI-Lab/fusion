"""Measure clearance and creepage between HV net groups on the layout.

Reads reports/hv-geom.json (from hv_dump.py) and kicad/hv_nets.json. For
every pair of groups: clearance = straight distance between their copper
(through oil), creepage = shortest path between them that stays on the
board surface (inside the Edge.Cuts outline, so it goes round routed slots
and notches; a visibility graph over the outline's corners). Each is
divided into the pair's worst-case voltage to give kV/mm. Writes
reports/hv-creepage.json and prints the worst pairs.

  $HWDE_PY kicad/gen/hv_measure.py [--top N]
"""
import heapq
import json
import sys
from itertools import combinations
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union

BOARD = Path(__file__).resolve().parents[2]


def polys(items):
    return unary_union([Polygon(i["ring"], i["holes"]).buffer(0) for i in items])


def main(argv):
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 10
    geom = json.loads((BOARD / "reports" / "hv-geom.json").read_text())
    spec = json.loads((BOARD / "kicad" / "hv_nets.json").read_text())
    board = polys(geom["outline"])
    inside = board.buffer(1e-3)
    # corners a surface path can bend round: every vertex of the outline
    # (cheap to include the convex ones; they are never used)
    corners = []
    for g in getattr(board, "geoms", [board]):
        for ring in [g.exterior, *g.interiors]:
            corners += [Point(c) for c in list(ring.coords)[:-1]]
    vis = {}

    def seen(a, b):
        return inside.contains(LineString([a, b]))

    cu = {}
    for g in spec["groups"]:
        items = [p for n in g["nets"] for p in geom["nets"].get(n, [])]
        if items:
            cu[g["name"]] = (g, polys(items))

    def creep(A, B):
        pa, pb = nearest_points(A, B)
        if seen(pa, pb):
            return pa.distance(pb)
        # Dijkstra: source A -> corners -> B
        n = len(corners)
        dist = [float("inf")] * n
        h = []
        for i, c in enumerate(corners):
            q = nearest_points(A, c)[0]
            if seen(q, c):
                dist[i] = q.distance(c)
                heapq.heappush(h, (dist[i], i))
        best = float("inf")
        done = set()
        while h:
            d, i = heapq.heappop(h)
            if i in done or d >= best:
                continue
            done.add(i)
            c = corners[i]
            q = nearest_points(B, c)[0]
            if seen(c, q):
                best = min(best, d + c.distance(q))
            for j in range(n):
                if j in done:
                    continue
                key = (min(i, j), max(i, j))
                if key not in vis:
                    vis[key] = seen(c, corners[j])
                if vis[key]:
                    nd = d + c.distance(corners[j])
                    if nd < dist[j]:
                        dist[j] = nd
                        heapq.heappush(h, (nd, j))
        return best

    rows = []
    for (n1, (g1, A)), (n2, (g2, B)) in combinations(cu.items(), 2):
        dv = max(abs(g1["vmax"] - g2["vmin"]), abs(g2["vmax"] - g1["vmin"]))
        if dv <= 0:
            continue
        cl = A.distance(B)
        cr = creep(A, B) if dv / max(cl, 1e-9) > 0.05 else cl
        rows.append({"a": n1, "b": n2, "dv_kv": round(dv, 3),
                     "clearance_mm": round(cl, 2), "creepage_mm": round(cr, 2),
                     "gap_kv_per_mm": round(dv / cl, 3) if cl else None,
                     "surface_kv_per_mm": round(dv / cr, 3) if cr else None})
    rows.sort(key=lambda r: -(r["surface_kv_per_mm"] or 0))
    worst_gap = max(rows, key=lambda r: r["gap_kv_per_mm"] or 0)
    out = {"script": "hv_measure", "board": geom["board"],
           "limits": "HV-DESIGN.md s8: <= 2 kV/mm across an oil gap, "
                     "<= 1 kV/mm along a surface under oil",
           "worst_surface": rows[0], "worst_gap": worst_gap, "pairs": rows}
    (BOARD / "reports" / "hv-creepage.json").write_text(json.dumps(out, indent=1))
    print("worst gap:", json.dumps(worst_gap))
    for r in rows[:top]:
        print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
