"""One dimensioned drawing (PDF) per custom part.

Three orthographic views in third-angle layout (front, top above it, right
side to its right) plus an isometric, each a hidden-line projection
(visible black, hidden grey dashed). Every view carries its overall
dimensions; the key dimensions, material, quantity and notes from the
part's Spec go in the table and title block. Units: mm.
"""
from __future__ import annotations

import datetime as _dt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from build123d import Part  # noqa: E402

PROJECT = "Fusion lab demo - magnetic mirror and Langmuir probe"
# (eye direction, page-up) for each view; third-angle projection
VIEWS = {"FRONT": ((0, -1, 0), (0, 0, 1)), "TOP": ((0, 0, 1), (0, 1, 0)),
         "RIGHT": ((1, 0, 0), (0, 0, 1)), "ISO": ((1, -1.3, 0.9), (0, 0, 1))}


def _lines(edges, n=24):
    out = []
    for e in edges:
        try:
            if e.geom_type == "LINE":
                pts = [e.position_at(0), e.position_at(1)]
            else:
                pts = e.positions([i / n for i in range(n + 1)])
        except Exception:
            continue
        out.append(([p.X for p in pts], [p.Y for p in pts]))
    return out


def project(part: Part, view: str):
    d, up = VIEWS[view]
    bb = part.bounding_box()
    c = bb.center()
    size = max(bb.size.X, bb.size.Y, bb.size.Z)
    origin = (c.X + d[0] * 4 * size, c.Y + d[1] * 4 * size, c.Z + d[2] * 4 * size)
    vis, hid = part.project_to_viewport(origin, up, (c.X, c.Y, c.Z))
    return _lines(vis), _lines(hid)


def _extent(lines):
    xs = [x for l in lines for x in l[0]]
    ys = [y for l in lines for y in l[1]]
    return min(xs), max(xs), min(ys), max(ys)


def _shift(lines, dx, dy):
    return [([x + dx for x in a], [y + dy for y in b]) for a, b in lines]


def _dim_h(ax, x0, x1, y, text, gap):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=0.5, color="#1565c0", shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y - gap * 0.15, text, ha="center", va="top", fontsize=6.5, color="#1565c0")


def _dim_v(ax, y0, y1, x, text, gap):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", lw=0.5, color="#1565c0", shrinkA=0, shrinkB=0))
    ax.text(x - gap * 0.15, (y0 + y1) / 2, text, ha="right", va="center", rotation=90, fontsize=6.5, color="#1565c0")


def draw(spec, part: Part, out: Path, rev: str = "A") -> Path:
    views = {v: project(part, v) for v in VIEWS}
    ext = {v: _extent(views[v][0] + views[v][1]) for v in VIEWS}
    w = {v: ext[v][1] - ext[v][0] for v in VIEWS}
    h = {v: ext[v][3] - ext[v][2] for v in VIEWS}
    gap = 0.35 * max(max(w.values()), max(h.values()))
    # slot origins (lower-left of each view's extent) in page-mm
    slot = {"FRONT": (0, 0), "TOP": (0, h["FRONT"] + gap), "RIGHT": (w["FRONT"] + gap, 0),
            "ISO": (w["FRONT"] + gap, h["FRONT"] + gap)}

    fig = plt.figure(figsize=(16.54, 11.69))       # A3 landscape
    ax = fig.add_axes([0.04, 0.22, 0.62, 0.72])
    for v, (vis, hid) in views.items():
        dx, dy = slot[v][0] - ext[v][0], slot[v][1] - ext[v][2]
        for xs, ys in _shift(hid, dx, dy):
            ax.plot(xs, ys, color="#9e9e9e", lw=0.35, ls=(0, (3, 2)))
        for xs, ys in _shift(vis, dx, dy):
            ax.plot(xs, ys, color="black", lw=0.6)
        x0, y0 = slot[v]
        ax.text(x0 + w[v] / 2, y0 + h[v] + gap * 0.12, v, ha="center", fontsize=8, weight="bold")
        if v != "ISO":
            _dim_h(ax, x0, x0 + w[v], y0 - gap * 0.18, f"{w[v]:.1f}", gap)
            _dim_v(ax, y0, y0 + h[v], x0 - gap * 0.18, f"{h[v]:.1f}", gap)
    ax.set_aspect("equal")
    ax.axis("off")

    # key dimension table and notes (right column)
    tx = fig.add_axes([0.68, 0.22, 0.30, 0.72])
    tx.axis("off")
    rows = [[k, (f"{v:g}" if isinstance(v, (int, float)) else str(v))] for k, v in spec.dims.items()]
    bb = part.bounding_box()
    rows.append(["overall X x Y x Z", f"{bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f}"])
    tab = tx.table(cellText=rows, colLabels=["key dimension", "mm"], loc="upper left", colWidths=[0.55, 0.45])
    tab.auto_set_font_size(False)
    tab.set_fontsize(8)
    tab.scale(1, 1.4)
    import textwrap
    note = "\n".join(textwrap.wrap(spec.notes, 62)) if spec.notes else ""
    general = ("General: mm; break sharp edges 0.5 unless noted; tolerances +/-0.2 machined, "
               "+/-1 fabricated; Views are not to a standard scale; "
               "dimensions govern.")
    tx.text(0.0, 0.40, "Notes:\n" + note + "\n\n" + "\n".join(textwrap.wrap(general, 62)),
            fontsize=8, va="top", family="monospace")

    # title block
    tb = fig.add_axes([0.04, 0.03, 0.94, 0.15])
    tb.axis("off")
    tb.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=1.2, transform=tb.transAxes))
    cells = [("PART", f"{spec.name}  -  {spec.title}"), ("MATERIAL", spec.material),
             ("QTY", str(spec.qty) + ("   (3D printed)" if spec.printed else "")),
             ("PROJECT", PROJECT), ("SOURCE", "projects/fusion/demos/mirror-probe/cad/mirror_cad/custom.py"),
             ("REV / DATE", f"{rev}   {_dt.date.today().isoformat()}"), ("PROJECTION", "third angle, mm")]
    for i, (k, v) in enumerate(cells):
        y = 0.86 - i * 0.125
        tb.text(0.01, y, k, fontsize=7, color="#555", transform=tb.transAxes, va="center")
        tb.text(0.12, y, v, fontsize=9, transform=tb.transAxes, va="center")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out
